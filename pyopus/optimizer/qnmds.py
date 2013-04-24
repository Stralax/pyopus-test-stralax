"""
.. inheritance-diagram:: pyopus.optimizer.coordinate
    :parts: 1

**Box constrained coordinate search optimizer (PyOPUS subsystem name: CSOPT)**

The algorithm (asymptotically) converges to a point where the projection of the 
cost function gradient is normal to the active constraint (i.e. stationary 
point in the sense of constrained optimization) if the following holds

* the cost function is continuously differentiable, 
* the step size is a rational multiple of :math:`n_s` 
  (see :class:`~pyopus.optimizer.base.BoxConstrainedOptimizer`), 
* the step scaling factors *stepup* and *stepdn* are rational. 

If the above conditions hold the algorithm can be classified as a pattern 
search algorithm. For a proof see

Lewis R. M., Torczon V.: Pattern search algorithms for bound constrained 
minimization. SIAM Journal on Optimization, vol. 9, pp. 1082-1099, 1999. 
"""

from ..misc.debug import DbgMsgOut, DbgMsg
from base import Optimizer
from numpy import max, abs, array
import numpy as np

__all__ = [ 'QuasiNewtonMDS' ] 

def random_sph(N, n, r=1.0):
	# N random points on a unit sphere, first dim is point index
	s=np.random.standard_normal((N,n))
	s=s/((s*s).sum(axis=1)**0.5 ).reshape((N,1))
	return s*r
	
def floatTol(x, abstol=2.0**-1074, reltol=2.0**-52):
	xr=np.abs(x)*reltol
	return np.where(xr>abstol, xr, x*0+abstol)

class QuasiNewtonMDS(Optimizer):
	"""
	Quasi-Newton multidirectional search optimizer class
	
	*expand* is the factor by which the step size is increased after a 
	successfull step. 
	
	*contract* is the factor by which the step size is decreased after steps in 
	all directions and their corresponding reverse directions fail. 
	
	*step0* is the initial step size.
	
	*minstep* is the step size used in the stopping condition. 
	
	If *greedy* is ``True``, simplex evaluation stops as soon as a better point 
	is found. 
	
	I *randomUpdate* is ``True`` the Hessian update is applied in a random 
	direction at every main loop iteration. 
	
	*factor* is the factorization type used on the approximate Hessian. 
	Possible values: cholesky, eig
	
	If *lineSerach* is ``True`` a line search in the Newton direction is 
	performed every time the step size is decreased. Requres *adapt* to be 
	set to ``True`` in order to work. 
	
	If *adapt* is ``True``, simplex directions are replaced with conjugate 
	directions obtained from the current Hessian approximation. 
	
	*beta* is the identity matrix scaling factor used in indefinite Hessian 
	factorization. See Nocedal and Wright for details. 
	
	*minlen* and *maxlen* are bounds on conjugate direction length. 
	
	*reltol* and *xtol* are the relative and the absolute step length 
	tolerances. If a step is smaller than these tolerances, the Hessian 
	update is skipped. 
	
	See the :class:`~pyopus.optimizer.base.Optimizer` class for 
	more information. 
	"""
	def __init__(self, function, debug=0, fstop=None, maxiter=None, 
					expand=4.0, contract=0.25, step0=1.0, minstep=1e-3, 
					greedy=True, randomUpdate=True, factor="cholesky", 
					lineSearch=True, adapt=True, beta=0.001, minlen=1e-3, 
					maxlen=1e3, randrel=1e-5, randabs=1e-6, 
					hreltol=1e-8, habstol=1e-20, 
					dblreltol=2.0**-52, dblabstol=2.0**-1000):
		Optimizer.__init__(self, function, debug, fstop, maxiter)
		
		# Initial step
		self.step0=step0
		if self.step0 is not None:
			self.step0=array(self.step0)

		self.reflect=1.0
		self.expand=expand
		self.contract=contract
		
		self.greedy=greedy
		self.randomUpdate=randomUpdate
		self.lineSearch=lineSearch
		self.factor=factor
		
		self.adapt=adapt
		self.beta=beta
		self.minlen=minlen
		self.maxlen=maxlen
		
		self.randrel=randrel
		self.randabs=randabs
		
		self.dblreltol=dblreltol
		self.dblabstol=dblabstol
		
		self.hreltol=1e-8
		self.habstol=1e-20
		
		# Stopping condition (step size)
		self.minstep=minstep
		if self.minstep is not None:
			self.minstep=array(self.minstep)
		
		
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception if 
		something is wrong. 
		"""
		Optimizer.check(self)
		
		if self.step0 is not None and (self.step0<=0).any():
			raise Exception, DbgMsg("CSOPT", "Initial step must be greater than 0.")
		
		if (self.expand<1):
			raise Exception, DbgMsg("CSOPT", "Expansion must be greater or equal 1.")
			
		if (self.contract>=1) or (self.contract<=0):
			raise Exception, DbgMsg("CSOPT", "Contraction must be between 0 and 1.")
			
	def reset(self, x0, dirs0=None):
		"""
		Puts the optimizer in its initial state and sets the initial point to 
		be the 1-dimensional array *x0*. The length of the array becomes the 
		dimension of the optimization problem (:attr:`ndim` member). The shape 
		of *x* must match that of *xlo* and *xhi*. 
		"""
		
		Optimizer.reset(self, x0)
		
		# Debug message
		if self.debug:
			DbgMsgOut("CSOPT", "Resetting coordinate search.")
		
		self.step=self.step0
		
		if dirs0 is None:
			self.dirs=np.eye(self.ndim)
		else:
			self.dirs=dirs0
		
		# Construct initial simplex (n+1 points), if needed
		self.simplex=np.zeros((self.ndim+1, self.ndim))
		self.simplexf=np.zeros(self.ndim+1)
		
		# First point is the initial point
		self.simplex[0,:]=x0
		self.simplexf=None
		
		# Remaining points lie in directions given by dirs
		for ii in range(self.ndim): 
			self.simplex[ii+1,:]=x0+self.dirs[ii,:]*self.step
		self.oldsimplex=np.zeros((self.ndim+1,self.ndim))
		
		# No points evaluated yet
		self.oldsimplexf=np.zeros(self.ndim+1)
		
		# Reset old and new simplex point evaluated flags
		self.oldsimplexfe=np.zeros(self.ndim+1)
		self.simplexfe=np.zeros(self.ndim+1)
		
		# Initial Hessian approximation
		self.H=np.eye(self.ndim)
		#self.Hinv=np.eye(self.ndim)
		
		self.nH=0
		
	def pTHp(self, f0, f1, f2, t1, t2): 
		"""
		Calculates p.T*H0*p when f(x0+p*t) is given at t=0, t1, and t2. 
		
		Assumes f(x)=1/2 x.T H0 x + g.T x + c. 
		"""
		df1=2.0/(t1-t2)*(1.0/t1)
		df2=-2.0/(t1-t2)*(1.0/t2)
		df0=2.0/(t1-t2)*(-1.0/t1+1.0/t2)
		dt1=-2.0/(t1-t2)**2*((f1-f0)/t1-(f2-f0)/t2)+2.0/(t1-t2)*(-(f1-f0)/t1**2)
		dt2=2.0/(t1-t2)**2*((f1-f0)/t1-(f2-f0)/t2)+2.0/(t1-t2)*((f2-f0)/t2**2)
		
		err=(
			np.abs(df0)*floatTol(f0, reltol=self.dblreltol, abstol=self.dblabstol)
			+np.abs(df1)*floatTol(f1, reltol=self.dblreltol, abstol=self.dblabstol)
			+np.abs(df2)*floatTol(f2, reltol=self.dblreltol, abstol=self.dblabstol)
			+np.abs(dt1)*floatTol(t1, reltol=self.dblreltol, abstol=self.dblabstol)
			+np.abs(dt2)*floatTol(t2, reltol=self.dblreltol, abstol=self.dblabstol)
		)
		
		return 2.0/(t1-t2)*((f1-f0)/t1-(f2-f0)/t2), err
		
	def update_p_H(self, p, pTH0p, ptol, pTH0ptol):
		Htol=floatTol(self.H, reltol=self.dblreltol, abstol=self.dblabstol)
		
		Hp=np.dot(self.H, p)
		Hptol=np.abs(np.dot(Htol, p))+np.abs(np.dot(self.H, ptol))
		
		pHp=np.dot(p.T, Hp)
		pHptol=np.abs(np.dot(p.T, Hptol))+np.abs(np.dot(ptol.T, Hp))
		
		pp=np.dot(p.T, p)
		pptol=np.abs(2*np.dot(p.T, ptol))
		
		denom=pp**2
		denomtol=np.abs(2*pp*pptol)
		
		alpha=(pTH0p-pHp)/denom
		alphatol=(pTH0ptol+pHptol)/np.abs(denom)+np.abs((pTH0p-pHp)/denom**2)*denomtol
		
		ppT=np.dot(p, p.T)
		ppTtol=np.abs(2*np.dot(p, ptol.T))
		
		deltaH=alpha*ppT
		deltaHtol=np.abs(alphatol*ppT)+np.abs(alpha*ppTtol)
		
		newH=self.H+deltaH
		newHtol=Htol+deltaHtol
		
		deltaHmax=np.abs(deltaH).max()
		Hmax=np.abs(np.diag(self.H)).max()
		Hrms=(self.H**2).mean()**0.5
		
		Htolmax=floatTol(Hrms, reltol=self.hreltol, abstol=self.habstol)
		
		if (deltaHtol<Htolmax).all():
			self.H=newH
			return True
		else:
			return False
		
	def gradient(self, V, fp, fn):
		"""
		Returns the central difference estimate of gradient. 
		
		Columns of *V* (denoted by *v*) are directions, while *fp* and *fn* are 
		the function values at *x0* + *v* and *x0* - *v*. 
		""" 
		return np.linalg.solve(V.T, (fp-fn/2).reshape((self.ndim,1))).reshape(self.ndim)
		
	def newDirections(self):
		A=self.H
		
		if self.factor=="cholesky":
			# Cholesky factorization
			minA=A.min()
			if minA>0:
				tau=0.0
			else:
				tau=-minA+self.beta
			while True:
				try:
					if self.debug:
						DbgMsgOut("MDSOPT", ("Trying Cholesky with tau=%e.") % (tau))
					self.L=np.linalg.cholesky(A+tau*np.eye(self.ndim))
					break
				except:
					if 2*tau<self.beta:
						tau=self.beta
					else:
						tau=10*tau
		
			self.dirs=np.linalg.inv(self.L).T
		else:
			# Eigendecomposition
			(e,v)=np.linalg.eigh(A)
			
			# Order from largest to smallest eigenvalue
			ei=np.argsort(e)[-1::-1]
			
			self.eigv=e[ei]
			self.eigvec=v[:,ei]
			
			self.dirs=self.eigvec
		
		# Columns of self.dirs are directions
		
		# Directions and length
		l=((self.dirs*self.dirs).sum(axis=0))**0.5
		lnew=l.copy()
		
		# Limit length
		lnew[np.where(l>self.maxlen)[0]]=self.maxlen
		lnew[np.where(l<self.minlen)[0]]=self.minlen
		
		# Rescale columns, transpose (rows become directions)
		self.dirs=np.dot(self.dirs, np.diag(lnew/l)).T
		
	def buildSimplex(self, x0, step):
		simplex=np.zeros((self.ndim+1, self.ndim))
		
		simplex[0,:]=x0
		for ii in range(self.ndim):
			simplex[ii+1,:]=x0+step*self.dirs[ii,:]
		
		return simplex
		
	def orderSimplex(self, skip=0):
		"""
		Reorders the points and the corresponding cost function values of the 
		simplex in such way that the point with the lowest cost function value 
		is the first point in the simplex. Unevaluated points are listed last. 
		
		*skip* is the number of points left unsorted 
		(counting from the point with 0 index). 
		"""
		# Order simplex
		i=np.lexsort(( self.simplexf[skip:], -self.simplexfe[skip:]), 0)+skip
		self.simplex[:,:]=self.simplex[i,:]
		self.simplexf[:]=self.simplexf[i]
		self.simplexfe[:]=self.simplexfe[i]
		self.oldsimplex[:,:]=self.oldsimplex[i]
		self.oldsimplexf[:]=self.oldsimplexf[i]
		self.oldsimplexfe[:]=self.oldsimplexfe[i]
		
	def evaluationIndices(self, skip, evaluatedFirst=True, worstFirst=True): 
		"""
		Prepares a list of simplex point indices. Assumes simplex is sorted. 
		
		*skip* is the number of skipped points (starting from the point with 
		0 index). 
		
		If *evaluatedFirst* is ``True`` evaluated points are listed first. 
		
		If *worstFirst* is ``True`` evaluated points are listed ordered by 
		by decreasing function value. 
		"""
		# Get evaluated and unevaluated point indices
		eind=np.where(self.simplexfe[skip:]>0)[0]+skip
		ueind=np.where(self.simplexfe[skip:]==0)[0]+skip
		
		if worstFirst:
			eind=eind[::-1]
		if evaluatedFirst:
			indices=np.hstack((
				eind, ueind
			))
		else:
			indices=np.hstack((
				ueind, eind
			))
		
		return indices
	
	def ageSimplex(self):
		"""
		Make current simplex old. 
		Reset evaluated flags for new simplex for all points but the best). 
		"""
		self.oldsimplex[:,:]=self.simplex[:,:]
		self.oldsimplexf[:]=self.simplexf[:]
		self.oldsimplexfe[:]=self.simplexfe[:]
		
		# New simplex is not evaluated, except best yet point
		self.simplexfe[:]=0
		self.simplexfe[0]=1
		
	def renewSimplex(self):
		"""
		Make old simplex the current simplex. 
		"""
		self.simplex[:,:]=self.oldsimplex[:,:]
		self.simplexf[:]=self.oldsimplexf[:]
		self.simplexfe[:]=self.oldsimplexfe[:]
		
	def quadraticLineSearch(self, x0, f0, dirs, step):
		x=x0
		f=f0
		
		for ii in range(dirs.shape[0]):
			x0i=x.copy()
			d=(dirs[ii,:]).copy()
			alpha=0.0
			dalpha=float(step)
			lalpha=[0.0]
			lf=[f]
			
			# Try + and - 
			alpha1=alpha+dalpha
			x1=x0i+d*alpha1
			f1=self.fun(x1)
			lalpha.append(alpha1)
			lf.append(f1)
			if f1<f:
				# OK, continue in this direction
				x=x1
				f=f1
				alpha=alpha1
			else:
				# Not OK, reverse direction
				dalpha=-dalpha
			
			# Search in descent direction
			while len(lalpha)<3:
				# Evaluate a point
				alpha1=alpha+dalpha
				x1=x0i+d*alpha1
				f1=self.fun(x1)
				lalpha.append(alpha1)
				lf.append(f1)
				
				# If better, remember it
				if f1<f:
					x=x1
					f=f1
				
				# Move forward
				alpha=alpha1
				
				# Enough points for interpolation? 
				if len(lalpha)>=3:
					# Interpolate
					c=f0
					a=(
						 (lf[-1]-lf[-3])/(lalpha[-1]-lalpha[-3])
						-(lf[-2]-lf[-3])/(lalpha[-2]-lalpha[-3])
					)/(lalpha[-1]-lalpha[-2])
					b=(
						 (lf[-1]-lf[-3])/(lalpha[-1]-lalpha[-3])**2
						-(lf[-2]-lf[-3])/(lalpha[-2]-lalpha[-3])**2
					)/(1.0/(lalpha[-1]-lalpha[-3])-1.0/(lalpha[-2]-lalpha[-3]))
					
					# Convex? 
					if a>0:
						alpha1=-b/(2*a)
						x1=x0i+d*alpha1
						f1=self.fun(x1)
						if f1<f:
							x=x1
							f=f1
							alpha=alpha1
							
					break
			
			if self.debug:
				DbgMsgOut("MDSOPT", "Iteration i="+str(self.niter)+": line search %d, steps %d" % (ii, len(lalpha)))
				
		return (x,f)
				
			
		
	def makeBest(self, ii):
		"""
		Make ii-th point best (swap with first point)
		"""
		tmp=self.simplex[0,:].copy()
		self.simplex[0,:]=self.simplex[ii,:]
		self.simplex[ii,:]=tmp
		
		tmp=self.simplexf[0]
		self.simplexf[0]=self.simplexf[ii]
		self.simplexf[ii]=tmp
		
		tmp=self.simplexfe[0]
		self.simplexfe[0]=self.simplexfe[ii]
		self.simplexfe[ii]=tmp
		
	def run(self):
		"""
		Runs the optimization algorithm. 
		"""
		# Debug message
		if self.debug:
			DbgMsgOut("MDSOPT", "Starting a coordinate search run at i="+str(self.niter))
		
		# Reset stop flag
		self.stop=False
		
		# Check 
		self.check()
		
		# Evaluate initial simplex
		if self.simplexf is None:
			self.simplexf=np.zeros(self.ndim+1)
			for ii in range(self.ndim+1): 
				self.simplexf[ii]=self.fun(self.simplex[ii,:])
				self.simplexfe[ii]=1
		
		# Sort evaluated points
		self.orderSimplex()
		
		nls=0
		# Main loop
		while not self.stop:
			if (self.step<self.minstep).all():
				if self.debug:
					DbgMsgOut("MDSOPT", "Iteration i="+str(self.niter)+": step small enough, stopping")
				break
			
			# Sort points
			self.orderSimplex()
			
			# Make it old
			self.ageSimplex()
			
			# Mirror all worse points across best point, start with least changed and worst point
			if self.debug:
				DbgMsgOut("MDSOPT", "Trying reflection.")
			
			# Update in random direction
			if self.randomUpdate:
				x0l=(self.simplex[0,:]**2).sum()**0.5
				randlen=np.max([x0l*self.randrel, self.randabs])
			
				d=random_sph(1,self.ndim).reshape(self.ndim)*randlen
				
				x0=self.simplex[0,:]
				x1=x0+d
				x2=x0+2*d
				
				dtol=(
					floatTol(x1, reltol=self.dblreltol, abstol=self.dblabstol)
					+floatTol(x0, reltol=self.dblreltol, abstol=self.dblabstol)
				)
			
				f0=self.simplexf[0]
				f1=self.fun(x1)
				f2=self.fun(x2)
				
				a,atol=self.pTHp(f0, f1, f2, 1.0, 2.0)
				
				if self.update_p_H(d.reshape((self.ndim,1)), a, dtol.reshape((self.ndim,1)), atol): 
					self.nH+=1
					
					if self.debug:
						DbgMsgOut("MDSOPT", "Updated H (random): %d" % self.nH)
					
			(u,v)=np.meshgrid(range(self.ndim),range(self.ndim))
			Hilb=1.0/(u+v+1)
			
			A=Hilb
			print "Frob diff/el %e, i=%d f=%.2e s=%.2e nh=%d" % ((((self.H-A)**2).sum()/(self.ndim**2))**0.5, self.niter, self.f, self.step, self.nH)
			
			# Generate reflected points
			for ii in range(1,self.ndim+1):
				self.simplex[ii,:]=self.oldsimplex[0,:]+self.reflect*(self.oldsimplex[0,:]-self.oldsimplex[ii,:])
			# Evaluate reflected points
			fbest=None
			ibest=None
			# Evaluate reflections
			for ii in self.evaluationIndices(skip=1, evaluatedFirst=True, worstFirst=True): 
				self.simplexf[ii]=self.fun(self.simplex[ii,:])
				self.simplexfe[ii]=1
				if fbest is None or self.simplexf[ii]<fbest:
					ibest=ii
					fbest=self.simplexf[ii]
					
					# Update H, if possible
					p=(self.oldsimplex[0,:]-self.oldsimplex[ii,:]).reshape((self.ndim,1))
					if self.oldsimplexfe[ii]:
						a,atol=self.pTHp(
							self.simplexf[0], self.oldsimplexf[ii], self.simplexf[ii], 
							-1.0, self.reflect
						)

						# Because p is a difference of two vectors it has double tolerance
						ptol=(
							floatTol(self.oldsimplex[0,:], reltol=self.dblreltol, abstol=self.dblabstol)
							+floatTol(self.oldsimplex[ii,:], reltol=self.dblreltol, abstol=self.dblabstol)
						).reshape((self.ndim,1))
						if self.update_p_H(p, a, ptol, atol):
							self.nH+=1
					
							if self.debug:
								DbgMsgOut("MDSOPT", "Updated H: %d" % self.nH)
						
					# May break prematurely if a better point is found
					if self.greedy and fbest<self.simplexf[0]:
						break
				
			# Do we have new best
			if fbest<self.simplexf[0]:
				# Yes, try expansion (only those points that were evaluated in reflected simplex)
				if self.debug:
					DbgMsgOut("MDSOPT", "Trying expansion.")
				
				# Calculate expanded points
				expanded=self.simplex.copy()
				expandedf=self.simplexf.copy()
				
				# Generate expanded points
				for ii in range(1,self.ndim+1):
					expanded[ii]=self.oldsimplex[0,:]+self.expand*(self.oldsimplex[0,:]-self.oldsimplex[ii,:])
				
				fbeste=None
				ibeste=None
				for ii in self.evaluationIndices(skip=1, evaluatedFirst=True, worstFirst=False): 
					# Evaluate only points that were evaluated in mirroring
					if self.simplexfe[ii]:
						expandedf[ii]=self.fun(expanded[ii,:])
						if fbeste is None or expandedf[ii]<fbeste:
							fbeste=expandedf[ii]
							ibeste=ii
							
						# Update H
						p=(self.oldsimplex[0,:]-self.oldsimplex[ii,:]).reshape((self.ndim,1))
						a,atol=self.pTHp(
							self.simplexf[0], self.simplexf[ii], expandedf[ii], 
							self.reflect, self.expand
						)
						
						# Because p is a difference of two vectors it has double tolerance
						ptol=(
							floatTol(self.oldsimplex[0,:], reltol=self.dblreltol, abstol=self.dblabstol)
							+floatTol(self.oldsimplex[ii,:], reltol=self.dblreltol, abstol=self.dblabstol)
						).reshape((self.ndim,1))
						if self.update_p_H(p, a, ptol, atol):
							self.nH+=1
					
							if self.debug:
								DbgMsgOut("MDSOPT", "Updated H: %d" % self.nH)
						
				# Did expansion improve the best mirrored point 
				if fbeste<fbest:
					# Yes, accept expanded simplex
					self.simplex=expanded
					self.simplexf=expandedf
					self.step*=self.expand
					
					if self.debug:
						DbgMsgOut("MDSOPT", ("Accepted expansion, step=%e.") % (self.step))
				else:
					# No, accept reflected simplex
					self.step*=self.reflect
					
					if self.debug:
						DbgMsgOut("MDSOPT", ("Accepted reflection, step=%e.") % (self.step))
			else:
				# Complete simplex backwards (old simplex)
				if self.debug:
					DbgMsgOut("MDSOPT", "Trying backward completion.")
				
				for ii in range(1, self.ndim+1):
					if not self.oldsimplexfe[ii]:
						self.oldsimplexf[ii]=self.fun(self.oldsimplex[ii,:])
						self.oldsimplexfe[ii]=1
						
						# Update H
						p=(self.oldsimplex[0,:]-self.oldsimplex[ii,:]).reshape((self.ndim,1))
						a,atol=self.pTHp(
							self.simplexf[0], self.oldsimplexf[ii], self.simplexf[ii], 
							-1.0, self.reflect
						)
						
						# Because p is a difference of two vectors it has double tolerance
						ptol=(
							floatTol(self.oldsimplex[0,:], reltol=self.dblreltol, abstol=self.dblabstol)
							+floatTol(self.oldsimplex[ii,:], reltol=self.dblreltol, abstol=self.dblabstol)
						).reshape((self.ndim,1))
						if self.update_p_H(p, a, ptol, atol):
							self.nH+=1
					
							if self.debug:
								DbgMsgOut("MDSOPT", "Updated H: %d" % self.nH)

				# Improvement
				ibest=self.oldsimplexf.argmin()
				if self.oldsimplexf[ibest]<self.simplexf[0]:
					# Yes, accept old simplex
					self.renewSimplex()
					
					if self.debug:
						DbgMsgOut("MDSOPT", ("Accepted backward completion, step=%e.") % (self.step))
				else:
					# Calculate new directions (factor Hessian)
					if self.lineSearch or self.adapt:
						self.newDirections()
					
					# Make a copy of the simplex (in case we do not want to adapt it)
					if not self.adapt:
						contracted=self.simplex.copy()
						contractedf=self.simplexf.copy()
					
					# Line search
					if self.lineSearch:
						# Get gradient
						g=self.gradient(
							self.simplex[1:,:]-self.simplex[0,:], 
							self.simplexf[1:], self.oldsimplexf[1:]
						)
						
						# Newton direction
						if self.factor=="cholesky":
							d=np.linalg.solve(
								self.L.T, 
								np.linalg.solve(
									self.L, 
									-g.reshape((self.ndim,1))
								)
							).T
						else:
							emin=self.eigv.min()
							if emin<=0:
								tau=-emin+self.beta
							elif emin<self.beta: 
								tau=self.beta
							else:
								tau=0.0
							d=np.dot(
								self.eigvec, 
								np.dot(
									np.diag(1.0/(self.eigv+tau)), 
									np.dot(self.eigvec.T, -g.reshape((self.ndim,1)))
								)
							).T
							
						# Line search 
						n1=self.niter
						(x,f)=self.quadraticLineSearch(self.simplex[0,:], self.simplexf[0], d, 1.0)
						nls+=self.niter-n1
						self.simplex[0,:]=x
						self.simplexf[0]=f
						
						# Get minimal step length
						x0l=(self.simplex[0,:]**2).sum()**0.5
						
					# Do we want to adapt simplex shape
					if not self.adapt:
						# Contract only
						if self.debug:
							DbgMsgOut("MDSOPT", "Trying contraction.")
						
						# Made a copy just before line search
						contractedfe=np.zeros(self.ndim+1)
						contractedfe[0]=1
						
						# Generate contracted points
						for ii in range(1,self.ndim+1):
							contracted[ii,:]=self.simplex[0,:]+self.contract*(contracted[ii,:]-contracted[0,:])
						# Copy best point (possibly updated by line search)
						contracted[0,:]=self.simplex[0,:]
						contractedf[0]=self.simplexf[0]
						
						fbestc=None
						ibestc=None
						for ii in range(1, self.ndim+1):
							contractedf[ii]=self.fun(contracted[ii,:])
							contractedfe[ii]=1
							if fbestc is None or contractedf[ii]<fbestc:
								fbestc=contractedf[ii]
								ibestc=ii
								
								# Update H
								p=(self.simplex[ii,:]-self.simplex[0,:]).reshape((self.ndim,1))
								a,atol=self.pTHp(
									self.simplexf[0], self.simplexf[ii], contractedf[ii], 
									self.reflect, self.contract
								).reshape((self.ndim,1))
								
								# Because p is a difference of two vectors it has double tolerance
								ptol=(
									floatTol(self.simplex[ii,:], reltol=self.dblreltol, abstol=self.dblabstol)
									+floatTol(self.simplex[0,:], reltol=self.dblreltol, abstol=self.dblabstol)
								)
								if self.update_p_H(p, a, ptol, atol):
									self.nH+=1
							
									if self.debug:
										DbgMsgOut("MDSOPT", "Updated H: %d" % self.nH)
								
							# May break prematurely if better point is found
							if self.greedy and fbestc<contractedf[0]:
								break
							
						# Accept contracted simplex, decrease step
						self.simplex=contracted
						self.simplexf=contractedf
						self.simplexfe=contractedfe
						self.step*=self.contract
						
						if self.debug:
							DbgMsgOut("MDSOPT", ("Accepted contraction, step=%e.") % (self.step))
						
					else:
						# Decrease step
						self.step*=self.contract
						
						# Build contracted and reshaped simplex
						self.simplex=self.buildSimplex(self.simplex[0,:], self.step)
						self.simplexfe[:]=0
						self.simplexfe[0]=1
						
						# Evaluate it
						fbest=None
						ibest=None
						for ii in range(1,self.ndim+1):
							self.simplexf[ii]=self.fun(self.simplex[ii])
							self.simplexfe[ii]=1
							
							if fbest is None or self.simplexf[ii]<fbest:
								fbest=self.simplexf[ii]
								ibest=ii
								
							# May break prematurely if a better point is found
							if self.greedy and fbest<self.simplexf[0]:
								break
						
						if self.debug:
							DbgMsgOut("MDSOPT", ("Reshaped simplex, step=%e.") % (self.step))
						
				# print "Old", self.oldsimplexfe
				# print self.H
		
		if self.debug:
			DbgMsgOut("MDSOPT", "Search finished.")
		
		print "Point evaluations in line search:", nls
		