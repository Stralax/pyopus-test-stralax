# Successive approximation Nelder-Mead optimizer

from nm import NelderMeadOptimizer

from numpy import abs, argsort, where, round, sign, diag, sqrt, log, array
from numpy.linalg import qr, det

# import matplotlib.pyplot as pl

__all__ = [ 'SANelderMeadOptimizer' ]

import pdb

# ---------
# Successive approximation Nelder-Mead optimizer class
class SANelderMeadOptimizer(NelderMeadOptimizer): 
	"Successive approximation Nelder-Mead optimizer class"
	
	# Constructor
	def __init__(self, function, debug=0):
		NelderMeadOptimizer.__init__(self, function, debug)
		
		# Simplex
		self.simplex=None
		
		# Side vector determinant
		self.logDet=None
		
		# Grid origin and scaling
		self.z=None
		self.Delta=None
		
		# Override Nelder-Mead scaling factors
		self.expand=1.2
		self.shrink=0.25
		
		# Shape bounds
		self.lam=2.0
		self.Lam=2.0**52
		self.c=1e-6
		
		# Grid continuity bound
		self.tau_r=2.0e-52
		self.tau_a=1e-100
		
		# Override stopping conditions
		self.reltol=1e-16
		self.ftol=1e-16
		self.xtol=1e-9
		
	# Checks
	def check(self):
		NelderMeadOptimizer.check(self)
		
		if self.lam<=0:
			raise Exception, "lambda should be positive."
			
		if self.Lam<=0:
			raise Exception, "Lambda should be positive."
			
		if self.lam>self.Lam:
			raise Exception, "Lambda should be greater or equal lambda."
		
		if self.c<0:
			raise Exception, "c should be greater or equal zero."
		
		if self.tau_r<0 or self.tau_a<0:
			raise Exception, "Relative and absolite grid continuity bounds should be positive."

	def buildGrid(self, density=10.0):
		if self.debug:
			print "SANM: Building initial grid for initial simplex."
		# Side vectors (to the first point)
		v=self.simplex[1:,:]-self.simplex[0,:]
		
		# Maximal absolute components
		vmax=abs(v).max(0)
		
		# Mean maximal absolute component
		vmax_mean=vmax.mean()
		
		# If any component maximum is 0, set it to the mean vmax value
		ndx=where(vmax==0.0)[0]
		vmax[ndx]=vmax_mean
		
		return vmax/density
	
	# Bound delta from below by continuity bound
	def continuityBound(self):
		# Find continuous components (delta below grid continuity or 0.0)
		rtol=abs(self.z*self.tau_r)
		conttol=where(rtol>self.tau_a, rtol, self.tau_a)
		ndx_cont=where((self.delta<conttol) | (self.delta==0.0))[0]
		
		# If below tolerance, set delta to tolerance
		delta_work=where(self.delta>conttol, self.delta, conttol)
		
		return (delta_work, ndx_cont)
		
	# Grid-restrain point
	def gridRestrain(self, x):
		# Get bound delta and indices where delta was bound
		(delta_work, ndx_cont)=self.continuityBound()
		
		# Grid-restrain
		xgr=round((x-self.z)/delta_work)*delta_work+self.z
		
		# Copy continuous components
		xgr[ndx_cont]=x[ndx_cont]
		
		return xgr
		
	# Evaluate function at grid-restrained point
	def grfun(self, x, count=True):
		return self.fun(self.gridRestrain(x), count)
	
	# Return sorted side vectors and their lengths
	def sortedSideVectors(self):
		# Side vectors
		v=self.simplex[1:,:]-self.simplex[0,:]
		
		# Get length
		l2=(v*v).sum(1)
		
		# Order by length (longest first)
		i=argsort(l2, 0, 'mergesort')	# shortest first
		i=i[-1::-1]	# longest first
		
		vsorted=v[i,:]
		lsorted=sqrt(l2[i])
		
		return (vsorted, lsorted)
		
	# Reshape ordered side vectors
	def reshape(self, v):
		# Rows are side vectors
		
		# QR decomposition of a matrix with side vectors as columns
		(Q, R)=qr(v.T)
		
		# Get scaling factors and their signs signs
		Rdiag=R.diagonal()
		Rsign=sign(Rdiag)
		Rsign=where(Rsign!=0, Rsign, 1.0)
		
		# Get side lengths
		l=abs(Rdiag)
		
		# Calculate side length bounds
		norm_delta=sqrt((self.delta**2).sum())
		lower=self.lam*sqrt(self.ndim)*norm_delta
		upper=self.Lam*sqrt(self.ndim)*norm_delta
				
		# Bound side length
		l=where(l<=upper, l, upper)
		l=where(l>=lower, l, lower)
		
		# Scale vectors
		# Vectors are in columns of Q. Therefore transpose Q. 
		vnew=dot(diag(l*Rsign), Q.T)
		
		# Calculate log of side vector determinat
		logDet=log(l).sum()
		
		return (vnew, logDet, l)
		
	# Reset
	def reset(self, x0):
		# Debug message
		if self.debug:
			print "SANM: Resetting."

		# Is x0 a point or a simplex?
		if x0.ndim==1:
			# Point
			# Set x now
			NelderMeadOptimizer.reset(self, x0)
			
			if self.debug:
				print "SANM: Generating initial simplex from initial point."
				
			sim=self.buildSimplex(x0)
			self.setSimplex(sim)
			self.delta=self.buildGrid()
			self.z=x0
		else:
			# Simplex or error (handled in setSimplex())
			self.setSimplex(x0)
			self.delta=self.buildGrid()
			self.z=x0[0,:]
			
			if self.debug:
				print "SANM: Using specified initial simplex."
				
			# Set x to first point in simplex after it was checked in setSimplex()
			Optimizer.reset(self, x0[0,:])
		
		# Calculate log of side vector determinat
		(v, l)=self.sortedSideVectors()
		self.logDet=log(abs(det(v)))
		
		# Make x tolerance an array
		self.xtol=array(self.xtol)
	
	def run(self):
		# Debug message
		if self.debug:
			print "SANM: Starting a run at i="+str(self.niter)

		# Checks
		self.check()
		
		# Reset stop flag
		self.stop=False
		
		# Evaluate initial simplex if needed
		if self.simplexf is None:
			self.simplexf=zeros(self.npts)
			for i in range(0, self.ndim+1):
				self.simplexf[i]=self.grfun(self.simplex[i,:])
				
				if self.debug:
					print "SANM: Initial simplex point i="+str(self.niter)+": f="+str(self.simplexf[i])
		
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
			fr=self.grfun(xr)
			if self.debug:
				print "SANM: Iteration i="+str(self.niter)+": reflect   : f="+str(fr)
			
			if fr<fb:
				# Try expansion
				xe=xc+(xc-xw)*self.expand
				fe=self.grfun(xe)
				if self.debug:
					print "SANM: Iteration i="+str(self.niter)+": expand    : f="+str(fe)
				
				if fe<fr:
					# Accept expansion
					self.simplex[-1,:]=xe
					self.simplexf[-1]=fe
					self.logDet+=log(abs(self.expand))
					
					if self.debug:
						print "SANM: Iteration i="+str(self.niter)+": accepted expansion"
				else:
					# Accept reflection
					self.simplex[-1,:]=xr
					self.simplexf[-1]=fr
					self.logDet+=log(abs(self.reflect))
					
					if self.debug:
						print "SANM: Iteration i="+str(self.niter)+": accepted reflection after expansion"
			elif fb<=fr and fr<fsw:
				# Accept reflection
				self.simplex[-1,:]=xr
				self.simplexf[-1]=fr
				self.logDet+=log(abs(self.reflect))
				if self.debug:
					print "SANM: Iteration i="+str(self.niter)+": accepted reflection"
			elif fsw<=fr and fr<fw:
				# Try outer contraction
				xo=xc+(xc-xw)*self.outerContract
				fo=self.grfun(xo)
				if self.debug:
					print "SANM: Iteration i="+str(self.niter)+": outer con : f="+str(fo)
				if fo<fw:
					# Accept
					self.simplex[-1,:]=xo
					self.simplexf[-1]=fo
					self.logDet+=log(abs(self.outerContract))
					if self.debug:
						print "SANM: Iteration i="+str(self.niter)+": accepted outer contraction"
				else:
					# Shrink
					shrink=True
			elif fw<=fr:
				# Try inner contraction
				xi=xc+(xc-xw)*self.innerContract
				fi=self.grfun(xi)
				if self.debug:
					print "SANM: Iteration i="+str(self.niter)+": inner con : f="+str(fi)
				if fi<fw:
					# Accept
					self.simplex[-1,:]=xi
					self.simplexf[-1]=fi
					self.logDet+=log(abs(self.innerContract))
					
					if self.debug:
						print "SANM: Iteration i="+str(self.niter)+": accepted inner contraction"
				else:
					# Shrink
					shrink=True
					
			# self.checkSimplex()
			# self.checkLogDet()
			
			# self.plotSimplex()
			
			# Reshape, pseudo-expand, and shrink loop
			if shrink:
				# Normal NM steps failed
				
				# No reshape happened yet
				x0=None
				
				# Check simplex shape
				# Simplex is already sorted
				(v, l)=self.sortedSideVectors()
				if self.logDet-log(l).sum()<log(self.c)*self.ndim:
					# print "before ", v
					
					# Shape not good, reshape
					(v, self.logDet, l)=self.reshape(v)
										
					# Origin for building the new simplex
					x0=self.simplex[0,:]
					f0=self.simplexf[0]
					
					# Build new simplex
					self.simplex[1:,:]=v+x0
					
					# Evaluate new points
					for i in range(1, self.ndim+1):
						f=self.grfun(self.simplex[i,:])
						self.simplexf[i]=f
						if self.debug:
							print "SANM: Iteration i="+str(self.niter)+": reshape   : f="+str(f)
					
					# print "after ", v
				
				# Order simplex (best point first)
				self.orderSimplex()
				
				# Centroid of the n worst points
				xcw=self.simplex[1:,:].sum(0)/self.ndim
				
				# Best point (possibly new)
				xbpe=self.simplex[0,:]
				fbpe=self.simplexf[0]
				
				# Pseudo-expand point
				xpe=xbpe+(self.expand/self.reflect-1.0)*(xbpe-xcw)
				fpe=self.grfun(xpe)
				if self.debug:
					print "SANM: Iteration i="+str(self.niter)+": pseudo exp: f="+str(fpe)
				
				# Do we have improvement over old best point?
				if min(fpe, fbpe)<fb:
					# Yes, replace new best point if psudo-expand is better
					if fpe<fbpe:
						self.simplex[0,:]=xpe
						self.simplexf[0]=fpe
						# Error in the paper - should be gammae/gammar, not gammae/gammar-1
						self.logDet+=log(abs(self.expand/self.reflect))		
						if self.debug:
							print "SANM: Iteration i="+str(self.niter)+": accepted pseudo exp"
					else: 
						if self.debug:
							print "SANM: Iteration i="+str(self.niter)+": accepted reshape"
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
						
						(v, self.logDet, l)=self.reshape(v)
						
						# Origin for building the new simplex and for shrink steps
						x0=self.simplex[0,:]
						f0=self.simplexf[0]
						
						if self.debug:
							print "SANM: Iteration i="+str(self.niter)+": reshape"
						
						# print "after ", v
						
						# This is the first shrink step
						shrink_step=0
					else:
						# This is the second shrink step 
						# (first one happened at reshape and failed to produce improvement)
						shrink_step=1
					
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
								print "SANM: Iteration i="+str(self.niter)+": shrink vectors"
							
							# Find shortest side vector
							i=argsort(l, 0, 'mergesort')
							lmin=l[i[0]]
							vmin=v[i[0],:]
							
							# Do we need a new grid?
							if lmin < self.lam*sqrt(self.ndim)*sqrt((self.delta**2).sum()):
								# New grid origin
								self.z=self.gridRestrain(x0)
								
								# Move x0 to grid origin to resolve inconsistency between 
								# the old and the new grid-restrained value of f. 
								x0=self.z
								self.simplex[0,:]=x0
								
								# New (refined) grid
								vmin_norm=sqrt((vmin**2).sum())/sqrt(self.ndim)
								abs_vmin=abs(vmin)
								self.delta=1.0/(128.0*self.lam*self.ndim)*where(abs_vmin>vmin_norm, abs_vmin, vmin_norm)
								
								if self.debug:
									print "SANM: Iteration i="+str(self.niter)+": refine grid"
								
						# Evaluate points
						self.simplex[1:,:]=x0+v
						for i in range(1, self.ndim+1):
							f=self.grfun(self.simplex[i,:])
							self.simplexf[i]=f
							if self.debug:
								print "SANM: Iteration i="+str(self.niter)+(": shrink %1d: f=" % (shrink_step % 2))+str(f)
						
						# self.checkSimplex()
						# self.checkLogDet()
						
						# self.plotSimplex()
						
						# if f0!=self.simplexf[0] or (x0!=self.simplex[0,:]).any():
						# 	raise Exception, "x0, f0 not matching."
						
						# Stopping condition
						if (self.checkFtol() and self.checkXtol()) or self.stop:
							break
						
						# Increase shrink step counter
						shrink_step+=1
				
			# Check stopping condition
			if self.checkFtol() and self.checkXtol(): 
				if self.debug:
					print "SANM: Iteration i="+str(self.niter)+": simplex x and f tolerance reached, stopping."
				break
			
		# Debug message
		if self.debug:
			print "SANM: Finished."
	
	# Simplex consistency check (for developement purposes)
	def checkSimplex(self):
		for i in range(0, self.ndim+1):
			ff=self.simplexf[i]
			f=self.grfun(self.simplex[i,:], False)
			
			if ff!=f and self.debug:
				print "SANM: Simplex consistency broken from member #", i
	
	# Log determinant consistency check (for developement purposes)
	def checkLogDet(self):
		(v,l)=self.sortedSideVectors()
		vdet=abs(det(v))
		print " logDet=", exp(self.logDet), "  vdet=", vdet
		if (1.0-exp(self.logDet)/vdet)>1e-3:
			print "Simplex determinat consistency broken. Relative error: ", 1.0-exp(self.logDet)/vdet
			raise Exception, ""
			
	def plotSimplex(self):
		p1=self.simplex[0,:2]
		p2=self.simplex[1,:2]
		p3=self.simplex[2,:2]
		
		pl.clf()
		pl.hold(True)
		pl.plot([p1[0]], [p1[1]], 'ro')
		pl.plot([p2[0]], [p2[1]], 'go')
		pl.plot([p3[0]], [p3[1]], 'bo')
		pl.plot([p1[0], p2[0]], [p1[1], p2[1]], 'b')
		pl.plot([p1[0], p3[0]], [p1[1], p3[1]], 'b')
		pl.axis('equal')
		pl.hold(False)
		pl.show()
		
		
		
		

		
if __name__=='__main__':
	from mgh import *
	from time import clock
	
	class MyReporter(OptReporter):
		def __init__(self, name, iterSpacing=1, concise=False, printImprovement=True):
			self.name=name
			self.iterSpacing=iterSpacing
			self.concise=concise
			self.printImprovement=printImprovement
			self.fbest=None
			self.lastPrintout=None
		
		def reset(self):
			fbest=None
			
		def __call__(self, f, x, iter):
			report=False
			
			if self.fbest is None:
				self.lastPrintout=iter
				self.fbest=f
				report=True
			
			if self.fbest>f and self.printImprovement:
				self.fbest=f
				report=True
			
			if iter-self.lastPrintout>=self.iterSpacing: 
				report=True
			
			if report:
				if self.concise:
					print "\b.", 
				else:
					print "%30s (%2d) iter=%-6d f=%12.4e fbest=%12.4e" % (self.name[:30], x.size, iter, f, self.fbest)
				self.lastPrintout=iter
			

	suite=[ 
		[ Rosenbrock() ],
		[ FreudensteinAndRoth() ], 
		[ PowellBadlyScaled() ], 
		[ BrownBadlyScaled() ], 
		[ Beale() ], 
		[ JennrichAndSampson() ], 
		[ McKinnon() ], 
		[ McKinnon(), array([[0.0, 0.0], [1.0, 1.0], [(1.0+sqrt(33.0))/8.0, (1.0-sqrt(33.0))/8.0]]) ], 
		[ HelicalValley() ], 
		[ Bard() ], 
		[ Gaussian() ],  
		[ Meyer() ], 
		[ GulfResearchAndDevelopement() ], 
		[ Box3D() ], 
		[ PowellSingular() ], 
		[ Wood() ], 
		[ KowalikAndOsborne() ], 
		[ BrownAndDennis() ], 
		[ Quadratic(4) ], 
		[ PenaltyI(4) ], 
		[ PenaltyII(4) ], 
		[ Osborne1() ], 
		[ BrownAlmostLinear(5) ], 
		[ BiggsEXP6() ], 
		[ ExtendedRosenbrock(6) ], 
		[ BrownAlmostLinear(7) ], 
		[ Quadratic(8) ], 
		[ ExtendedRosenbrock(8) ], 
		[ VariablyDimensioned(8) ], 
		[ ExtendedPowellSingular(8) ], 
		[ Watson() ], 
		[ ExtendedRosenbrock(10) ], 
		[ PenaltyI(10) ], 
		[ PenaltyII(10) ],
		[ Trigonometric() ], 
		[ Osborne2() ],
		[ ExtendedPowellSingular(12) ],
		[ Quadratic(16) ], 
		[ Quadratic(24) ], 
	]
	
	results=[]
	
	# mysuite=suite[7:8]	# McKinnon (alt)
	# mysuite=suite[0:8] # First 8 functions
	# mysuite=suite[1:2]	# Freudenstein and Roth
	# mysuite=[suite[3], suite[6], suite[8], suite[10], suite[16], suite[34]] # brown, mckin, helical, gaussian, kowalik, trig
	# mysuite=[suite[8]] # helical
	mysuite=suite

	for probdef in mysuite:
		prob=probdef[0]
		
		opt=SANelderMeadOptimizer(prob.f, 0)
		opt.maxiter=100000
		opt.setReporter(MyReporter(prob.name, 500))
		if len(probdef)==1:
			opt.reset(prob.initial)
		else:
			opt.reset(probdef[1])
		
		
		dt=clock()
		opt.run()
		dt=clock()-dt
		
		gini=prob.g(prob.initial)
		gend=prob.g(opt.x)
		
		result={ 
			'i': opt.niter, 
			'x': opt.x, 
			'f': opt.f, 
			'gi': sqrt((gini**2).sum()), 
			'ge': sqrt((gend**2).sum()), 
			't': dt
		}
		
		results.append(result)
	
	print
	for i in range(0, len(mysuite)):
		prob=mysuite[i][0]
		print "%2d: %30s (%2d): ni=%6d f=%16.8e gradient: %9.1e -> %9.1e : r=%9.1e" % (
			i, 
			prob.name[:30], 
			prob.initial.size, 
			results[i]['i'], 
			results[i]['f'], 
			results[i]['gi'], 
			results[i]['ge'], 
			results[i]['gi']/results[i]['ge'], 
		)
	
		
