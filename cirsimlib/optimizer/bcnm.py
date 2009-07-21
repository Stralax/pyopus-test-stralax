# Nelder-Mead optimizer (bound constrained)

from base import BoxConstraints, Optimizer
from sanm import SANelderMeadOptimizer

from numpy import abs, log, argsort, zeros, ones, where, tile, array, floor, ceil, diag, linalg, concatenate, dot, sqrt	, sign

__all__ = [ 'BCSANelderMeadOptimizer' ]

# ---------
# Nelder-Mead optimizer class
class BCSANelderMeadOptimizer(SANelderMeadOptimizer, BoxConstraints):
	"Bound constrained successive approximation Nelder-Mead optimizer class"
	
	# Constructor
	def __init__(self, function, xlo=None, xhi=None, debug=0):
		SANelderMeadOptimizer.__init__(self, function, debug)
		BoxConstraints.__init__(self, xlo, xhi)
		
		# Override stopping conditions
		self.reltol=1e-16
		self.ftol=1e-16
		self.xtol=1e-16
		
	# Checks
	def check(self):
		SANelderMeadOptimizer.check(self)
		BoxConstraints.check(self)

	# Set initial simplex
	def setSimplex(self, sim):
		self.npts=sim.shape[0]
		# At least one point must be inside constraints
		outside=(sim<tile(self.xlo, (self.npts, 1))) | (sim>tile(self.xhi, (self.npts, 1)))
		ok=False
		for pointStatus in outside:
			if not pointStatus.any():
				ok=True
		if not ok:
			raise Exception, "All simplex points violate constraints."  
			
		SANelderMeadOptimizer.setSimplex(self, sim)
		
	# Build initial simplex
	def buildSimplex(self, x0, rel=0.1, abs=0.00025): 
		npts=x0.size+1
		# Check if point is inside constraints
		if ((x0<tile(self.xlo, (npts, 1))) | (x0>tile(self.xhi, (npts, 1)))).any():
			raise Exception, "Initial point violates constraints."
		
		ndim=x0.shape[0]
		sim=zeros([ndim+1, ndim])
		sim[0,:]=x0
		
		c=(self.xhi-self.xlo)
		for i in range(1,ndim+1):
			x=x0.copy()
			if c[i-1]==0.0:
				x[i-1]+=abs
			else:
				x[i-1]+=c[i-1]*rel
			sim[i,:]=x
		
		return sim

	def buildGrid(self, density=10):
		if self.debug:
			print "BCNM: Building initial grid for initial simplex."
			
		# return (self.xhi-self.xlo)*1.0/(2**ceil(log(density)/log(2)))
		return (self.xhi-self.xlo)*1.0/density
		
	# Reset
	def reset(self, x0):
		# Debug message
		if self.debug:
			print "BCNM: Resetting bound-constrained successive approximation Nelder-Mead."
		
		# Call SANM reset
		SANelderMeadOptimizer.reset(self, x0)
		
		# Set grid origin to lower bound
		self.z=self.xlo.copy()
		
	# Move a point outside boundaries to boundary
	def snapOnBoundary(self, x):
		# Make a copy of x
		xout=x.copy()
		
		# Snap parts that are below boundary to boundary
		indices=where(x<self.xlo)[0]
		xout[indices]=self.xlo[indices]
		
		# Snap parts that are above boundary to boundary
		indices=where(x>self.xhi)[0]
		xout[indices]=self.xhi[indices]
		
		return xout
	
	# Evaluate function approximation with boundary snapping
	def bsgrfun(self, x, count=True):
		# Do grid restrainment first, then boundary snapping
		return self.fun(self.snapOnBoundary(self.gridRestrain(x)), count)
	
	# Get active constraint indices (for both lower and upper bound active, the same index applies)
	# Assumes the simplex is ordered. 
	# Signature is -1 for lower boudn and +1 for upper bound
	def activeConstraints(self):
		# Best point
		xb=self.simplex[0,:]
		
		# Get side vectors
		(sv, l)=self.sortedSideVectors()
		
		# Maximal values of side vector absolute components
		svmax=abs(sv).max(0)
		
		# Absolute span tolerance (scalar)
		tol=svmax/10.0
		
		# Simplex points excluding the best point
		# reconstructed from side vectors
		pts=tile(xb, (self.npts-1, 1))+sv
		
		# Check where they intersect the lower/upper bound
		mask_plus=(pts<(tile(self.xlo+tol, (self.npts-1, 1))))|(pts>(tile(self.xhi-tol, (self.npts-1, 1))))
		
		# Simplex points excluding the best point
		# reconstructed from negative side vectors
		pts=tile(xb, (self.npts-1, 1))-sv
		
		# Check where they intersect the lower/upper bound
		mask_minus=(pts<(tile(self.xlo+tol, (self.npts-1, 1))))|(pts>(tile(self.xhi-tol, (self.npts-1, 1))))
		
		# Join both masks, extract active constraints (bool vector with ndim entries)
		mask=(mask_plus | mask_minus).max(0)
		
		# Get signature depending on the position of the best point
		# -1 means lower bound closer and therefore active
		# +1 means upper bound closer and therefore active
		center=(self.xlo+self.xhi)/2.0
		signature=where(xb<center, array(-1), array(1))
		
		return (mask, signature)
	
	# Reshape simplex, takes into account active constraints
	# Assumes the simplex is ordered
	def reshape(self, sv, mask, signature):
		# Active and inactive constraint indices
		activeIndices=where(mask)[0]
		inactiveIndices=where(~mask)[0]
		
		# Active constraint count
		nActive=activeIndices.size
		nInactive=self.ndim-nActive
		
		# Get constraint normals (pointing into the acceptable region) as rows
		activeNormals=diag(-signature)[activeIndices]
		
		# Get inactive normals
		inactiveNormals=diag(ones(self.ndim))[inactiveIndices]
		
		# Get absolute side vector bounding box dimensions
		bbox=abs(sv).max(0)
		
		# Remove active constraint normals from side vectors
		for normal in activeNormals:
			projections=dot(sv, normal)
			
			projectedComponents=dot(projections.reshape((self.npts-1,1)), normal.reshape((1, self.ndim)))
			sv-=projectedComponents
		
		# Projected side vectors lie in linear space. 
		# Sort them, longest first. 
		l=sqrt((sv*sv).sum(1))
		indices=(l.argsort(0))[-1::-1]
		sv=sv[indices,:]
		
		# Get bound delta and normalize it
		(delta_work, ndx_cont)=self.continuityBound()
		# delta_work=self.delta
		delta_norm=sqrt(sum(delta_work**2).sum())
		
		# Build nInactive vectors in linear space
		if nInactive>0:
			# Transform projected side vectors to a basis defined by inactive constraint normals
			# Result's n rows are transformed side vectors with nInactive components (columns)
			vectors=dot(sv, inactiveNormals.T)
			
			# QR reshape transformed vectors
			# Need to transpose so that columns become our transformed side vectors
			(q,r)=linalg.qr(vectors.T)
			
			# Get scaling factors, first nInactive of them
			scale=diag(r)[0:nInactive]
			
			# Get signs of scaling factors, fix zero sign to +1
			signs=sign(scale)
			signs[where(signs==0)[0]]=1
			
			# Absolute scale factors
			scale=abs(scale)
			
			# Bound scaling factors from above
			upper=self.Lam*delta_norm*sqrt(self.ndim)
			scale=where(scale>upper, upper, scale)
			
			# Bound scaling factors from below
			lower=array([self.lam*delta_norm*sqrt(self.ndim), scale.mean()/10]).max()
			scale=where(scale<lower, lower, scale)
			
			# Put sign to scale factors
			scale*=signs
			
			# Build vectors (columns of q are the reshaped unit vectors)
			# Transpose the result - rows are the reshaped side vectors
			# It has nInactive rows with nInactive components - 
			#  nInactive vectors in transformed nInactive-dimensional space
			# With matrix multiplication we scale columns of Q
			qrvec=(dot(q, diag(scale))).T
			
			# Transform vectors back to original basis
			# Rows are reshaped side vectors
			vecLin=dot(qrvec, inactiveNormals)
		else:
			vecLin=zeros((0,self.ndim))
		
		# Build the cone generated by active constraint normals
		if nActive>0:
			# Scaling factors
			lower=array([self.lam*delta_norm*sqrt(self.ndim), bbox.mean()/10]).max()
			scale=where(bbox<lower, lower, bbox)
			
			upper=self.Lam*delta_norm*sqrt(self.ndim)
			scale=where(scale>upper, upper, scale)
			
			# Build cone, vectors are rows of activeNormals, they are scaled componentwise by scale
			vecCone=dot(activeNormals, diag(scale))
		else:
			vecCone=zeros((0,self.ndim))
		
		# Join vectors
		v=concatenate((vecLin, vecCone), 0)
		
		# Side length
		l=sqrt((v*v).sum(1))
		
		# Calculate log determinant
		logDet=l.prod()
		
		return (v, logDet, l)
	
	# Main algorithm
	def run(self):
		# Debug message
		if self.debug:
			print "BCNM: Starting a run at i="+str(self.niter)
			
		# Checks
		self.check()
		
		# Reset stop flag
		self.stop=False
		
		# Evaluate initial simplex if needed
		if self.simplexf is None:
			self.simplexf=zeros(self.npts)
			for i in range(0, self.ndim+1):
				self.simplexf[i]=self.bsgrfun(self.simplex[i,:])
				
				if self.debug:
					print "BCNM: Initial simplex point i="+str(self.niter)+": f="+str(self.simplexf[i])
		
		# Loop
		while not self.stop:
			# Order simplex (best point first)
			self.orderSimplex()
			
			# Centroid
			xc=self.simplex[:-1,:].sum(0)/self.ndim
			
			# Worst point
			xw=self.simplex[-1,:]
			fw=self.simplexf[-1]
			
			# Second worst point
			xsw=self.simplex[-2,:]
			fsw=self.simplexf[-2]
			
			# Best point
			xb=self.simplex[0,:]
			fb=self.simplexf[0]
			
			# No shrink
			shrink=False
			
			# Reflect
			xr=xc+(xc-xw)*self.reflect
			fr=self.bsgrfun(xr)
			if self.debug:
				print "BCNM: Iteration i="+str(self.niter)+": reflect   : f="+str(fr)
			
			if fr<fb:
				# Try expansion
				xe=xc+(xc-xw)*self.expand
				fe=self.bsgrfun(xe)
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": expand    : f="+str(fe)
				
				if fe<fr:
					# Accept expansion
					self.simplex[-1,:]=xe
					self.simplexf[-1]=fe
					self.logDet+=log(abs(self.expand))
					
					if self.debug:
						print "BCNM: Iteration i="+str(self.niter)+": accepted expansion"
				else:
					# Accept reflection
					self.simplex[-1,:]=xr
					self.simplexf[-1]=fr
					self.logDet+=log(abs(self.reflect))
					
					if self.debug:
						print "BCNM: Iteration i="+str(self.niter)+": accepted reflection after expansion"
			elif fb<=fr and fr<fsw:
				# Accept reflection
				self.simplex[-1,:]=xr
				self.simplexf[-1]=fr
				self.logDet+=log(abs(self.reflect))
				
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": accepted reflection"
			elif fsw<=fr and fr<fw:
				# Try outer contraction
				xo=xc+(xc-xw)*self.outerContract
				fo=self.bsgrfun(xo)
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": outer con : f="+str(fo)
				if fo<fw:
					# Accept
					self.simplex[-1,:]=xo
					self.simplexf[-1]=fo
					self.logDet+=log(abs(self.outerContract))
					
					if self.debug:
						print "BCNM: Iteration i="+str(self.niter)+": accepted outer contraction"
				else:
					# Shrink
					shrink=True
			elif fw<=fr:
				# Try inner contraction
				xi=xc+(xc-xw)*self.innerContract
				fi=self.bsgrfun(xi)
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": inner con : f="+str(fi)
				if fi<fw:
					# Accept
					self.simplex[-1,:]=xi
					self.simplexf[-1]=fi
					self.logDet+=log(abs(self.innerContract))
					
					if self.debug:
						print "BCNM: Iteration i="+str(self.niter)+": accepted inner contraction"
				else:
					# Shrink
					shrink=True
			
			self.checkSimplex()
			
			(mm,dummy)=self.activeConstraints()
			print "Nac", mm.sum()
			
			# OK, it is time for shrink in the original NM algorithm
			# We are going to reshape the simplex and do something else with the result. 
			if shrink:
				# No reshape happened yet
				x0=None
				
				# Check shape
				(v, l)=self.sortedSideVectors()
				if self.logDet-log(l).sum()<log(self.c)*self.ndim:
					# Need to reshape
					
					# Get active constraints and signature
					(mask, signature)=self.activeConstraints()
					
					# Shape not good, reshape
					(v, self.logDet, l)=self.reshape(v, mask, signature)
										
					# Origin for building the new simplex
					x0=self.simplex[0,:]
					f0=self.simplexf[0]
					
					# Build new simplex
					self.simplex[1:,:]=v+x0
					
					# Evaluate new points
					for i in range(1, self.ndim+1):
						f=self.bsgrfun(self.simplex[i,:])
						self.simplexf[i]=f
						if self.debug:
							print "BCNM: Iteration i="+str(self.niter)+": reshape   : f="+str(f)
					
					self.checkSimplex()
					
				# Order simplex (best point first)
				self.orderSimplex()
				
				# Centroid of the n worst points
				xcw=self.simplex[1:,:].sum(0)/self.ndim
				
				# Best point (possibly new)
				xbpe=self.simplex[0,:]
				fbpe=self.simplexf[0]
				
				# Pseudo-expand point
				xpe=xbpe+(self.expand/self.reflect-1.0)*(xbpe-xcw)
				fpe=self.bsgrfun(xpe)
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": pseudo exp: f="+str(fpe)
				
				# Do we have improvement over old best point?
				if min(fpe, fbpe)<fb:
					# Yes, replace new best point if psudo-expand is better
					if fpe<fbpe:
						self.simplex[0,:]=xpe
						self.simplexf[0]=fpe
						# Error in the paper - should be gammae/gammar, not gammae/gammar-1
						self.logDet+=log(abs(self.expand/self.reflect))		
						if self.debug:
							print "BCNM: Iteration i="+str(self.niter)+": accepted pseudo exp"
					else: 
						if self.debug:
							print "BCNM: Iteration i="+str(self.niter)+": accepted reshape"
						
					self.checkSimplex()
				else:
					# No improvement, enter shrink loop
					
					# Even though we had a reshape and the simplex was reordered, 
					# if we end up here the ordering didn't change the first point 
					# of the simplex (it must still be the best point). If not, 
					# we would end up in the if branch. 
					
					if x0 is None:
						# No reshape yet, reshape now
						(v, l)=self.sortedSideVectors()
						
						# print "before ", v
						
						# Get active constraints and signature
						(mask, signature)=self.activeConstraints()
						
						(v, self.logDet, l)=self.reshape(v, mask, signature)
						
						# Origin for building the new simplex and for shrink steps
						x0=self.simplex[0,:]
						f0=self.simplexf[0]
						
						if self.debug:
							print "BCNM: Iteration i="+str(self.niter)+": reshape"
						
						# print "after ", v
						
						# This is the first shrink step
						shrink_step=0
					else:
						# This is the second shrink step 
						# (first one happened at reshape and failed to produce improvement)
						shrink_step=1
					
					self.checkSimplex()
					
					# Shrink loop
					while self.simplexf.min()>=f0:
						# Reverse side vectors if this is not the first shrink step
						if shrink_step>0:
							v=-v
						
						# If not first even shrink step, shrink vectors and check grid
						if shrink_step>=2 and shrink_step % 2 == 0:
							# Shrink vectors
							v=v*self.shrink
							l=l*self.shrink
							self.logDet+=log(abs(self.shrink))*self.ndim
							if self.debug:
								print "BCNM: Iteration i="+str(self.niter)+": shrink vectors"
							
							# Find shortest side vector
							i=argsort(l, 0, 'mergesort')
							lmin=l[i[0]]
							vmin=v[i[0],:]
							
							# Get delta norm
							delta_norm=sqrt((self.delta**2).sum())
							
							# Do we need a new grid?
							if lmin < self.lam*sqrt(self.ndim)*delta_norm:
								# New grid origin
								self.z=self.snapOnBoundary(self.gridRestrain(x0))
								
								# New (refined) grid
								vmin_norm=sqrt((vmin**2).sum())/sqrt(self.ndim)
								abs_vmin=abs(vmin)
								newdelta=1.0/(128.0*self.lam*self.ndim)*where(abs_vmin>vmin_norm, abs_vmin, vmin_norm)
								
								# self.delta=2**floor(log(newdelta)/log(2))
								self.delta=newdelta
								
								# Move x0 (simplex origin) to grid origin to resolve inconsistency between 
								# the old and the new grid-restrained value of f. 
								self.simplex[0,:]=self.z
								x0=self.simplex[0,:]
								
								# Is the boundary-snapped grid-restrained simplex origin same as grid origin?
								# (note that the grid has changed)
								if ((self.z-self.snapOnBoundary(self.gridRestrain(x0)))!=0).any():
									# No it is not, reevaluate f at x0
									f0=self.bsgrfun(x0)
									self.simplexf[0]=f0
									
									print "BCNM: Iteration i="+str(self.niter)+": reev x0 : f="+str(f)
									
								if self.debug:
									print "BCNM: Iteration i="+str(self.niter)+": refine grid"
								
						# Evaluate points
						self.simplex[1:,:]=x0+v
						for i in range(1, self.ndim+1):
							f=self.bsgrfun(self.simplex[i,:])
							self.simplexf[i]=f
							if self.debug:
								print "BCNM: Iteration i="+str(self.niter)+(": shrink %1d: f=" % (shrink_step % 2))+str(f)
					
						self.checkSimplex()
						# self.checkLogDet()
						
						# if f0!=self.simplexf[0] or (x0!=self.simplex[0,:]).any():
						# 	raise Exception, "x0, f0 not matching."
						
						# Stopping condition
						if (self.checkFtol() and self.checkXtol()) or self.stop:
							break
						
						# Increase shrink step counter
						shrink_step+=1
				
				# self.plotSimplex()
			
			# Check stopping condition
			if self.checkFtol() and self.checkXtol():
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": simplex x and f tolerance reached, stopping."
				break
				
		# Debug message
		if self.debug:
			print "BCNM: Finished."
			
	# Simplex consistency check (for developement purposes)
	def checkSimplex(self):
		for i in range(0, self.ndim+1):
			ff=self.simplexf[i]
			f=self.bsgrfun(self.simplex[i,:], False)
			
			if ff!=f and self.debug:
				print "BCNM: Simplex consistency broken from member #", i
				raise Exception

if __name__=='__main__':
	from base import OptReporter
	from mgh import *
	from time import clock
	
	# Reduce gradient
	def reduceGradient(x, g, xlo, xhi, tol=1e-6):
		# Get tolerance
		xtol=(xhi-xlo)*tol
		
		# Make a copy of gradient
		gout=g.copy()
		
		# Check if x is at a lower bound
		gout[where((x<=xlo+xtol) & (g<0))[0]]=0.0
		
		# Check if x is at a lower bound
		gout[where((x>=xhi-xtol) & (g>0))[0]]=0.0
		
		return gout
	
	# D. M. Gay suite
	
	# Original
	# suite=[ 
	# 	[ HelicalValley(n=3) ],
	# 	[ BiggsEXP6(n=6) ], 
	# 	[ Gaussian(n=3) ], 
	# 	[ PowellBadlyScaled(n=2) ], 
	# 	[ Box3D(n=3) ], 
	# 	[ VariablyDimensioned(n=10) ]
	# 	[ Watson(n=9) ], 
	# 	[ Watson(n=12) ], 
	# 	[ PenaltyI(n=10) ], 
	# 	[ PenaltyII(n=1) ], 
	# 	[ PenaltyII(n=4) ], 
	# 	[ PenaltyII(n=10) ], 
	# 	[ BrownBadlyScaled(n=2) ], 
	# 	[ BrownAndDennis(n=4) ], 
	# 	[ GulfResearchAndDevelopement(n=3) ], 
	# 	[ Trigonometric(n=10) ],
	# 	[ ExtendedRosenbrock(n=2) ], 
	# 	[ ExtendedPowellSingular(n=4) ], 
	# 	[ Beale(n=2) ], 
	# 	[ Wood(n=4) ], 
	# 	[ Chebyquad(n=7) ], 
	# 	[ Chebyquad(n=8) ], 
	# 	[ Chebyquad(n=9) ], 
	# 	[ Chebyquad(n=10) ], 
	# 	
	# 	[ LinearFullRank(n=5) ],
	# 	[ LinearRank1(n=5) ], 
	# 	[ LinearRank1ZeroColumnsAndRows(n=5) ], 
	# 	# Rosenbrock 2 repeated
	# 	# Helical valley 3 repeated
	# 	# Powell singular 4 repeated
	# 	[ FreudensteinAndRoth(n=2) ], 
	# 	[ Bard(n=3) ], 
	# 	[ KowalikAndOsborne(n=4) ], 
	# 	[ Meyer(n=3) ], 
	# 	[ Watson(n=6) ], 
	# 	# Watson 9 repeated
	# 	# Watson 12 repeated
	# 	# Box 3D repeated
	# 	[ JennrichAndSampson(n=2) ], 
	# 	# Brown and Dennis 4 repeated
	# 	[ Chebyquad(n=1) ], 
	# 	# Chebyquad 8 repeated
	# 	# Chebyquad 9 repeated
	# 	# Chebyquad 10 repeated
	# 	[ BrownAlmostLinear(n=10) ], 
	# 	[ BrownAlmostLinear(n=30) ], 
	# 	[ BrownAlmostLinear(n=40) ], 
	# 	[ Osborne1(n=5) ], 
	# 	[ Osborne2(n=11) ], 
	# ]
	
	suite=[ 
		[ PenaltyII(n=1) ], 
		[ Chebyquad(n=1) ], 
		[ PowellBadlyScaled(n=2) ], 
		[ BrownBadlyScaled(n=2) ], 
		[ ExtendedRosenbrock(n=2) ], 
		[ Beale(n=2) ], 
		[ FreudensteinAndRoth(n=2) ], 
		[ JennrichAndSampson(n=2) ], 
		[ HelicalValley(n=3) ],
		[ Gaussian(n=3) ], 
		[ Box3D(n=3) ], 
		[ GulfResearchAndDevelopement(n=3) ], 
		[ Bard(n=3) ], 
		[ Meyer(n=3) ], 
		[ PenaltyII(n=4) ], 
		[ ExtendedPowellSingular(n=4) ], 
		[ BrownAndDennis(n=4) ], 
		[ Wood(n=4) ], 
		[ KowalikAndOsborne(n=4) ], 
		[ LinearFullRank(n=5) ],
		[ LinearRank1(n=5) ], 
		[ LinearRank1ZeroColumnsAndRows(n=5) ], 
		[ Osborne1(n=5) ], 
		[ BiggsEXP6(n=6) ], 
		[ Watson(n=6) ], 
		[ Chebyquad(n=7) ], 
		[ Chebyquad(n=8) ], 
		[ Chebyquad(n=9) ], 
		[ Watson(n=9) ],
		[ VariablyDimensioned(n=10) ], 
		[ PenaltyI(n=10) ], 
		[ PenaltyII(n=10) ], 
		[ Trigonometric(n=10) ],
		[ Chebyquad(n=10) ], 
		[ BrownAlmostLinear(n=10) ], 
		[ Osborne2(n=11) ], 
		[ Watson(n=12) ], 
		[ BrownAlmostLinear(n=30) ], 
		[ BrownAlmostLinear(n=40) ], 
		[ Quadratic(n=4) ], 
		[ Quadratic(n=16) ], 
		[ Quadratic(n=32) ], 
		[ Quadratic(n=64) ]
	]
	
	t1=clock()
	
	indices=[2]
	indices=range(30,35)
	indices=range(35,len(suite))
	indices=range(len(suite))
	# indices=range(0,20)
	indices=[36]
	
	results=[None]*len(suite)

	for i in indices: 
		probdef=suite[i]
		prob=probdef[0]
		
		# Some problems have xinitial violating [xl,xh]
		# Components outside [xl,xh] are set to (xl+xh)/2
		center=(prob.xl+prob.xh)/2
		ind=where((prob.initial<prob.xl) | (prob.initial>prob.xh))[0]
		ini=prob.initial.copy()
		ini[ind]=center[ind]
		
		print "\nProcessing", i, ": ", prob.name, " (", prob.n, ") ", 
		
		opt=BCSANelderMeadOptimizer(prob.f, prob.xl, prob.xh, debug=1)
		# opt.installTrigger(OptReporter())
		opt.maxiter=100000
		if len(probdef)==1:
			print "ini", prob.initial, "low", prob.xl, "high", prob.xh
			opt.reset(ini)
			opt.delta=opt.buildGrid(100)
		else:
			opt.reset(probdef[1])
			opt.delta=opt.buildGrid(100)
		
		dt=clock()
		opt.run()
		dt=clock()-dt
		
		gini=reduceGradient(prob.initial, -prob.g(prob.initial), prob.xl, prob.xh)
		gend=reduceGradient(opt.x, -prob.g(opt.x), prob.xl, prob.xh)
		
		result={ 
			'i': opt.niter, 
			'x': opt.x, 
			'f': opt.f, 
			'gi': sqrt((gini**2).sum()), 
			'gr': sqrt((gini**2).sum())/sqrt((gend**2).sum()), 
			't': dt
		}
		
		print opt.x
		
		results[i]=result
		

	print "\n"
	for i in indices:
		prob=suite[i][0]
		print "%2d: %30s (%2d) : ni=%6d f=%16.8e gi=%11.3e gr=%11.3e  %9.1f iter/s" % (
			i, 
			prob.name[:30], 
			prob.initial.size, 
			results[i]['i'], 
			results[i]['f'], 
			results[i]['gi'], 
			results[i]['gr'], 
			results[i]['i']/results[i]['t']
		)
	
	t2=clock()
	
	print "time=", t2-t1
