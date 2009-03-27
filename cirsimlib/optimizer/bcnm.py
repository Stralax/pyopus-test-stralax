# Nelder-Mead optimizer

from base import BoxConstraints, Optimizer
from sanm import SANelderMeadOptimizer

from numpy import abs, argsort, zeros, where, tile, array

__all__ = [ 'BCSANelderMeadOptimizer' ]

# ---------
# Nelder-Mead optimizer class
class BCSANelderMeadOptimizer(SANelderMeadOptimizer, BoxConstraints):
	"Bound constrained successive approximation Nelder-Mead optimizer class"
	
	# Constructor
	def __init__(self, function, xlo=None, xhi=None, debug=0):
		SANelderMeadOptimizer.__init__(self, function, debug)
		BoxConstraints.__init__(self, xlo, xhi)
		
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
	def buildSimplex(self, x0):
		npts=x0.size+1
		# Check if point is inside constraints
		if ((x0<tile(self.xlo, (npts, 1))) | (x0>tile(self.xhi, (npts, 1)))).any():
			raise Exception, "Initial point violates constraints."
		
		return SANelderMeadOptimizer.buildSimplex(self, x0)

	def buildGrid(self, density=10):
		if self.debug:
			print "BCNM: Building initial grid for initial simplex."
			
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
		return self.grfun(self.snapOnBoundary(x), count)
	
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
	def reshape(self, mask, signature):
		# Active and inactive constraint indices
		activeIndices=where(mask)[0]
		inactiveIndices=where(~mask)[0]
		
		# Active constraint count
		nActive=activeIndices.size
		nInactive=self.ndim-nActive
		
		# Get constraint normals (pointing into the acceptable region) as rows
		activeNormals=diag(-signature)[activeIndices]
		
		# Get inactive normals
		inactiveNormals=diag(ones(self.ndim))[nInactive,:]
		
		# Get side vectors
		(sv, l)=self.sortedSideVectors()
		
		# Remove active constraint normals from side vectors
		for normal in activeNormals:
			projections=dot(sv, normal)
			projectedComponents=dot(projections.reshape((self.npts-1,1)),nomal)
			sv-=projectedComponents
		
		# Projected side vectors lie in linear space. 
		# Sort them, longest first. 
		l=sqrt((sv*sv).sum(1))
		indices=(l.argsort(0)[-1::-1]
		sv=sv[indices,:]
		
		# Build nInactive vectors in linear space
		if nInactive>0:
			# Transform projected side vectors to a basis defined by inactive constraint normals
			# Result's n rows are transformed side vectors with nInactive components (columns)
			vectors=dot(sv, inactiveNormals.T)
			
			# QR reshape transformed vectors
			# Need to transpose so that columns become our transformed side vectors
			(q,r)=qr(vectors.T)
			
			# Get scaling factors, first nInactive of them
			scale=diag(r)[0:nInactive]
			
			# Get signs of scaling factors, fix zero sign to +1
			signs=sign(scale)
			signs[where(signs==0)[0]]=1
			
			# Absolute scale factors
			scale=abs(scale)
			
			# Bound scaling factors from above
			scale=where(scale>self.Lam, self.Lam, scale)
			
			# Bound scaling factors from below
			lower=array([self.lam, scale.mean()/10])).max()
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
			vecLin=array([])
		
		# Build cone generated by active normals
		
		
		
		
		
		
		
		
	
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
			
			# Shrink
			if shrink:
				print "SHRINK"
				
				# Check shape
				
				for i in range(1, self.ndim+1):
					xs=xb+(self.simplex[i,:]-xb)*self.shrink
					fs=self.bsgrfun(xs)
					self.simplex[i,:]=xs
					self.simplexf[i]=fs
					self.logDet+=self.ndim*log(abs(self.shrink))
					
					if self.debug:
						print "BCNM: Iteration i="+str(self.niter)+": shrink    : f="+str(fs)
			
			# Check stopping condition
			if self.checkFtol() and self.checkXtol():
				if self.debug:
					print "BCNM: Iteration i="+str(self.niter)+": simplex x and f tolerance reached, stopping."
				break
				
		# Debug message
		if self.debug:
			print "BCNM: Finished."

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
		gout[where(x<=xlo+xtol)[0]]=0.0
		
		# Check if x is at a lower bound
		gout[where(x>=xhi-xtol)[0]]=0.0
		
		return gout
	
	suite=[ 
		[ Rosenbrock() ],
	]
	
	t1=clock()
	
	results=[]

	i=0
	for probdef in suite:
		prob=probdef[0]
		
		print "\nProcessing", i, ": ", prob.name, " (", prob.n, ") ", 
		
		opt=BCSANelderMeadOptimizer(prob.f, prob.xl, prob.xh, debug=1)
		# opt.installTrigger(OptReporter())
		opt.maxiter=100000
		if len(probdef)==1:
			print prob.initial, prob.xl, prob.xh
			opt.reset(prob.initial)
			opt.delta=opt.buildGrid(1e9)
		else:
			opt.reset(probdef[1])
		
		dt=clock()
		opt.run()
		dt=clock()-dt
		
		gini=reduceGradient(prob.initial, prob.g(prob.initial), prob.xl, prob.xh)
		gend=reduceGradient(opt.x, prob.g(opt.x), prob.xl, prob.xh)
		
		result={ 
			'i': opt.niter, 
			'x': opt.x, 
			'f': opt.f, 
			'gi': sqrt((gini**2).sum()), 
			'ge': sqrt((gend**2).sum()), 
			't': dt
		}
		
		results.append(result)
		
		i+=1
	
	print "\n"
	for i in range(0, len(suite)):
		prob=suite[i][0]
		print "%30s (%2d) : ni=%6d f=%16.8e gi=%11.3e ge=%11.3e  %11.1f iter/s" % (
			prob.name[:30], 
			prob.initial.size, 
			results[i]['i'], 
			results[i]['f'], 
			results[i]['gi'], 
			results[i]['ge'], 
			results[i]['i']/results[i]['t']
		)
	
	t2=clock()
	
	print "time=", t2-t1
	