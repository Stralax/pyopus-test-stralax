"""
.. inheritance-diagram:: pyopus.optimizer.mads
    :parts: 1

**Mesh Adaptive Direct Search (PyOPUS subsystem name: MADSOPT)**

Audet C., Dennis Jr. J.E., Mesh Adaptive Direct Search Algorithms for 
Constrained Optimization. SIAM Journal on Optimization, vol. 17, pp. 188-217, 
2006. 

Abramson M.A., Audet C., Dennis Jr. J.E., Le Digabel S.,
ORTHO-MADS: A Deterministic MADS Instance with Orthogonal Directions.
SIAM Journal on Optimization, vol. 20, pp.948-966,2009.

Audet C., Dennis Jr. J.E., A Progressive Barrier for Derivative-Free Nonlinear 
Programming. SIAM Journal on Optimization, vol. 20, pp. 445-472, 2009. 
"""

from ..misc import ghalton
from ..misc.debug import DbgMsgOut, DbgMsg
from base import ConstrainedOptimizer
from numpy import max, abs, array
import numpy as np

__all__ = [ 'MADS' ] 

def floatTol(x, abstol=2.0**-1074, reltol=2.0**-52):
	xr=np.abs(x)*reltol
	return np.where(xr>abstol, xr, x*0+abstol)

class MADS(ConstrainedOptimizer):
	"""
	Mesh Adaptive Direct Search
	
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
	def __init__(self, function, xlo=None, xhi=None, 
					constraints=None, clo=None, chi=None, fc=None, 
					debug=0, fstop=None, maxiter=None, 
					scaling=1.0, meshBase=4.0, 
					stepBase=2.0, stopStep=1e-12, 
					generator=2, qraugment=0, unifmat=1, rounding=1, 
					sequenceReset=False, align=0, 
					progressiveBarrier=False, greedy=True, optimist=2, 
					factor="cholesky", beta=0.001, 
					lineSearch=1, 
					hreltol=1e-8, habstol=1e-20, 
					dblreltol=2.0**-52, dblabstol=2.0**-1000):
		ConstrainedOptimizer.__init__(
			self, function, xlo, xhi, constraints, clo, chi, fc=fc, 
			debug=debug, fstop=fstop, maxiter=maxiter, nanBarrier=True
		)
		
		if progressiveBarrier is True:
			raise Exception, DbgMsg("MADSOPT", "Progressive barrier not implemented.")
			
		self.extremeBarrierBox=True
		self.extremeBarrier=not progressiveBarrier
		self.generator=generator  # 0 = OrthoMADS, 1 = QRMADS, 2 = UniMADS 
		self.qraugment=qraugment  # 0 = uniform random from [-1,1], 1 = random from N(0,1)
		self.unifmat=unifmat      # 0 = random, 1=Halton and (n-1) random 
		self.rounding=rounding    # 0 = simple, 1 = with hypercube projection
		self.sequenceReset=sequenceReset # True = reset main generator after finest-yet mesh reached (OrthoMADS)
		self.optimist=optimist    # 0 = no, 1 = one step (OrthoMADS), 2 = many steps
		
		self.scaling=scaling
		self.meshBase=meshBase
		self.stepBase=stepBase
		
		# Stopping condition (poll step size)
		self.stopStep=stopStep

		self.greedy=greedy
		self.factor=factor
		self.lineSearch=lineSearch # 0 = no, 1 = try Newton step only, 
		                           # 2 = one step quadratic interpolation
		self.beta=beta
		
		self.dblreltol=dblreltol
		self.dblabstol=dblabstol
		
		self.hreltol=1e-8
		self.habstol=1e-20
		
		self.align=align # 0 = (do not align) OrthoMADS, 1 = align with last success
		
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception if 
		something is wrong. 
		"""
		ConstrainedOptimizer.check(self)
		
	def reset(self, x0):
		"""
		Puts the optimizer in its initial state and sets the initial point to 
		be the 1-dimensional array *x0*. The length of the array becomes the 
		dimension of the optimization problem (:attr:`ndim` member). The shape 
		of *x* must match that of *xlo* and *xhi*. 
		"""
		
		# Dimension of the problem
		self.ndim=x0.size
		
		# Create Halton sequence generators
		if self.generator>=1:
			# QRMADS, UniMADS
			self.haltonDim=int(np.ceil(self.ndim/2.0)*2)
		else:
			# OrthoMADS
			self.haltonDim=self.ndim
		
		self.halton=ghalton.Halton(self.haltonDim)
		self.haltonAlt=ghalton.Halton(self.haltonDim)
		
		# Skip first haltonDim values to avoid strongly correlated components
		self.halton.get(self.haltonDim)
		self.haltonAlt.get(self.haltonDim)		
		
		# Random number generator
		self.gen=np.random.RandomState(0)
		self.genAlt=np.random.RandomState(0)

		# Debug message
		if self.debug:
			DbgMsgOut("MADSOPT", "Resetting MADS.")
		
		# Current mesh size exponent
		self.meshExp=0
		self.newMeshStep()
		
		# Smallest mesh size exponent
		self.minMeshExp=0
				
		# Generate initial minimal mesh basis (alternative generator)
		self.minMeshSteps=self.generatePollSteps(reduction=True)
		
		# Skip one set of steps (main generator)
		self.generatePollSteps()
		
		# Initial Hessian approximation
		self.H=np.eye(self.ndim)
		#self.Hinv=np.eye(self.ndim)
		
		self.nH=0
		self.deltaHmag0=1e100
		self.deltaHmag=1e100
		
		ConstrainedOptimizer.reset(self, x0)
		
	def gridRestrain(self, x, avoidOrigin=True):
		"""
		Returns a point restrained to the current grid. 
		If *avoidOrigin* is ``True`` rounds away from the origin. 
		"""
		if avoidOrigin:
			return np.sign(x)*np.ceil(abs(x)/self.mesh)*self.mesh
		else:
			return np.round(x/self.mesh)*self.mesh
	
	def generateDirection(self, method, reduction=False):
		"""
		Generate a normalized direction that is dense in the unit sphere. 
		
		*method* .. 0 = original OrthoMADS, 1 = Box-Muller uniform
		
		If *reduction* is ``True`` use an alternative Halton generator. 
		"""
		if method==0:
			# Original OrthoMADS generator
			if reduction:
				x=np.array(self.haltonAlt.get(1)[0])
			else:
				x=np.array(self.halton.get(1)[0])
			
			# Normalized direction
			x=2*x-1.0
			xl=((x**2).sum())**0.5
			return x/xl, xl
		else:
			# Generator for QRMADS and UniMADS
			while True:
				# Box-Muller generator
				# If reduction is True, use an alternative generator
				if reduction:
					x=np.array(self.haltonAlt.get(1)[0])
				else:
					x=np.array(self.halton.get(1)[0])
				
				# Box Muller method (nn normal random numbers)
				x2k=x[::2]*2
				x2k1=x[1::2]*2
				s=-2*np.log(x2k)
				y2k=s*np.cos(2*np.pi*x2k1)
				y2k1=s*np.sin(2*np.pi*x2k1)
				
				# Join them in a vector, truncate its length to ndim
				xn=x.copy()
				xn[::2]=y2k
				xn[1::2]=y2k1
				xn=xn[:self.ndim]
				
				# Random point on a unit sphere
				r=(xn**2).sum()**0.5
				
				#if (r<1e-7).any():
				#	rskips+=1
				#else:
				#	return xn/r
				
				return xn/r, r
	
	def generateBasis(self, method=0, reduction=False):
		"""
		Generates a scaled orthogonal basis. 
		
		method can be
		  0 -- original OrthoMADS
		  1 -- QRMADS
		  2 -- UniMADS
		"""
		if method==2: 
			# Orthogonal matrix from Haar measure
			while True:
				if reduction:
					if self.unifmat==0:
						nm=self.genAlt.randn(self.ndim, self.ndim)
					elif self.unifmat==1:
						v,lv=self.generateDirection(2, reduction)
						nm=np.hstack((
							lv*v.reshape((self.ndim,1)), self.genAlt.randn(self.ndim, self.ndim-1)
						))
				else:
					if self.unifmat==0:
						nm=self.gen.randn(self.ndim, self.ndim)
					elif self.unifmat==1:
						v,lv=self.generateDirection(2, reduction)
						nm=np.hstack((
							lv*v.reshape((self.ndim,1)), self.gen.randn(self.ndim, self.ndim-1)
						))
			
				q,r=np.linalg.qr(nm)
				d=np.diag(r)
				if np.abs(d).min()<np.abs(d).max()*1e-24:
					continue
				D=np.diag(d/np.abs(d))
				break
			basis=np.dot(q,D)
			
			if self.rounding==1:
				# Project to hypercube [-1,1]^n
				linf=np.abs(basis).max(axis=0)
				basis=np.dot(
					basis, np.diag(linf**(-1))
				)
			
			# Scale
			p=basis*self.step
			
			# Grid restrain scaled basis, it may deviate slightly from being orthogonal
			for ii in range(self.ndim):
				tmp=self.gridRestrain(p[:,ii], avoidOrigin=True)
				p[:,ii]=tmp
		elif method==1:
			# QRMADS with Box-Muller generator, the basis is orthogonal
			v,dummy=self.generateDirection(1, reduction)
			v=v.reshape((self.ndim,1))
			
			# Augment with a random matrix, uniformly distributed elements from [-1,1]
			if reduction:
				useGen=self.genAlt
			else:
				useGen=self.gen
			
			# Augment
			
			Ma=useGen.rand(self.haltonDim, self.haltonDim)
			if self.qraugment==0:
				# Uniformly distributed from [-1,1]
				Ma=Ma*2-1.0
			else:
				# Normally distributed .. N(0,1)
				# Box-Muller
				Ma1=MA[::2,:]
				Ma2=MA[1::2,:]
				s=-2*np.ln(Ma1)
				Mn1=s*np.cos(2*np.pi*Ma2)
				Mn2=s*np.sin(2*np.pi*Ma2)
				Ma[::2,:]=Mn1
				Ma[::2,:]=Mn2
				
			# Truncate to nxn, normalize columns
			Ma=Ma[:self.ndim,:self.ndim]
			Ma=np.dot(
				Ma, 
				np.diag((Ma**2).sum(axis=0)**(-0.5))
			)
			
			# Augment and QR decompose
			(Q,R)=np.linalg.qr(np.hstack((v.reshape((self.ndim,1)), Ma)))
			
			if self.rounding==1:
				# Project to hypercube [-1,1]^n 
				linf=np.abs(Q).max(axis=0)
				basis=np.dot(
					Q, np.diag(linf)
				)
			
			# Scale by step
			p=basis*self.step
			
			# Grid-restrain (round)
			for ii in range(self.ndim):
				tmp=self.gridRestrain(p[:,ii], avoidOrigin=True)
				p[:,ii]=tmp
		else:
			# Original OrthoMADS generator, the basis is orthogonal
			v,dummy=self.generateDirection(0, reduction)
			v=v.reshape((self.ndim,1))
			
			# Scale with (step/mesh)**0.5
			vl=(self.step/self.mesh)**0.5
			v=v*vl
			
			# Find maximal alpha so that round(alpha*v) is not longer than vl
			alpha1=0.0
			alpha2=2*self.ndim**0.5
			ql1=(np.round(alpha1*v)**2).sum()**0.5
			ql2=(np.round(alpha2*v)**2).sum()**0.5
			
			alphaBest=0.0
			while alpha2-alpha1>1e-9:
				alpha=(alpha1+alpha2)/2
				ql=(np.round(alpha*v)**2).sum()**0.5
				if ql<=vl:
					alpha1=alpha
					if alpha>alphaBest:
						alphaBest=alpha
				if ql>vl:
					alpha2=alpha
			
			q=(np.round(alphaBest*v)).reshape((self.ndim,1))
			ql=(q**2).sum()**0.5
			
			# Basis vector length is approximately step/mesh
			basis=ql**2*np.eye(self.ndim)-2*np.dot(q, q.T)
			
			# Scale basis with mesh size to obtain poll steps
			p=basis*self.mesh
		
		return p
		
	def generatePollSteps(self, reduction=False, direction=None):
		"""
		Generates a (possibly ordered) set of poll steps as columns of a 
		matrix. If *reduction* is ``True`` an alternative Halton generator is 
		used. 
		
		If *direction* is given, orders the steps by increasing angle with 
		the given direction. 
		"""
		
		p=self.generateBasis(self.generator, reduction)

		# Order by angle from smallest to largest (use abs(cos(phi)) as measure)
		if direction is None or not self.align:
			indices=range(self.ndim)
		else:
			# Calculate angles and sign change
			dn=direction/(direction**2).sum()**0.5
			pn=np.dot(p, np.diag((p**2).sum(axis=0)**(-0.5)))
			a=np.arccos(np.dot(pn.T,dn.reshape((self.ndim,1)))).reshape(self.ndim)
			angle=np.where(a>np.pi/2, np.pi-a, a)
			signch=np.where(a>np.pi/2, -1, 1)
			
			# Order
			ii=np.argsort(angle)
			p=np.dot(p[ii], np.diag(signch[ii]))
		
		# Interleave +p, -p
		retval=np.zeros((self.ndim, self.ndim*2))
		for ii in range(self.ndim):
			retval[:,(2*ii)]=p[:,ii]
			retval[:,(2*ii+1)]=-p[:,ii]
		
		return retval
		
	def pTHp(self, f0, f1, f2, t1, t2): 
		"""
		Calculates p.T*H0*p when f(x0+p*t) is given at t=0, t1, and t2. 
		
		Assumes f(x)=1/2 x.T H0 x + g.T x + c. 
		
		Returns also the error estimate, assuming that the relative and the 
		absolute error of the function value is dblreltol and dblabstol. 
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
		"""
		Updated the Hessian approximation. 
		
		Estimates the error of the entries in the Hessian. *ptol* and 
		*pTH0ptol* are the tolerances of p and pTH0p. Assumes dblreltol 
		and dblabstol for the relative and the absolute tolerance of the 
		current Hessian approximation. 
		
		Applies the update if the error of the root means square entry of 
		current Hessian (obtained with dblreltol and dblabstol) is greater 
		than the error of all entries in the Hessian update. hreltol and 
		habstol are used in the estimation of the error from the root mean 
		square entry. 
		"""
		Hp=np.dot(self.H, p)
		Hptol=np.abs(np.dot(self.H, ptol))
		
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
		newHtol=deltaHtol
		
		deltaHmax=np.abs(deltaH).max()
		Hrms=(self.H**2).mean()**0.5
		
		Htolmax=floatTol(Hrms, reltol=self.hreltol, abstol=self.habstol)
		
		if (deltaHtol<Htolmax).all():
			# Store the magnituder of the update
			self.deltaHmag=deltaHmax
			# Store the magnitude of the first update (for reporting and debugging)
			if self.nH==0:
				self.deltaHmag0=deltaHmax
			
			self.H=newH
			self.nH+=1
			return True
		else:
			return False
	
	def updateH(self, d, f0, f1, f2, t1, t2):
		pTH0p, err = self.pTHp(f0, f1, f2, t1, t2)
		dtol=floatTol(d, reltol=self.dblreltol, abstol=self.dblabstol)
		self.update_p_H(d.reshape((self.ndim,1)), pTH0p, dtol.reshape((self.ndim,1)), err)
	
	def gradient(self, V, fp, fn):
		"""
		Returns the central difference estimate of gradient. 
		
		Columns of *V* (denoted by *v*) are directions, while *fp* and *fn* are 
		the function values at *x0* + *v* and *x0* - *v*. 
		
		Returns ``None`` if it cannot determine the gradient. 
		""" 
		try:
			return np.linalg.solve(V.T, (fp-fn/2).reshape((self.ndim,1))).reshape(self.ndim)
		except:
			return None
		
	def newDirections(self):
		"""
		Factors the Hessian estimate. If the Cholesky method is used the 
		Hessian is increased by a multiple of the identity matrix until it 
		becomes positive definite. 
		
		If egendecomposition is used, the eigenvectors and eigenvalues are 
		calculated and ordered from largest to smallest eigenvalue. 
		"""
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
		else:
			# Eigendecomposition
			(e,v)=np.linalg.eigh(A)
			
			# Order from largest to smallest eigenvalue
			ei=np.argsort(e)[-1::-1]
			
			self.eigv=e[ei]
			self.eigvec=v[:,ei]
		
	def quadraticLineSearch(self, x0, f0, dir, step, gridRestrain=False):
		x=x0
		f=f0
		
		x0i=x.copy()
		d=dir
		alpha=0.0
		dalpha=float(step)
		lalpha=[0.0]
		lf=[f]
		
		# Try + and - 
		alpha1=alpha+dalpha
		x1=x0i+d*alpha1
		f1,c1=self.funcon(x1)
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
		
		# Quick line search (Newton step only)
		if self.lineSearch==1:
			return (x,f)
		
		# Evaluate a point
		alpha1=alpha+dalpha
		x1=x0i+d*alpha1
		f1,c1=self.funcon(x1)
		lalpha.append(alpha1)
		lf.append(f1)
			
		# If better, remember it
		if f1<f:
			x=x1
			f=f1
			
		# If bad function values occur, stop
		if not np.isfinite(lf[-1]) or not np.isfinite(lf[-2]) or not np.isfinite(lf[-3]):
			return (x,f)
				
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
			# Grid-restrain step
			xl=x0i+d*alpha1
			if gridRestrain:
				x1=self.gridRestrain(xl, avoidOrigin=False)
			f1,c1=self.funcon(x1)
			if f1<f:
				x=x1
				f=f1
			
		return (x,f)
	
	def newMeshStep(self):
		if self.rounding==0:
			gamma=self.ndim*0.5
		else:
			gamma=(self.ndim**2-self.ndim)**0.5/2
				
		if self.generator==0:
			# OrthoMADS
			self.mesh=self.meshBase**self.meshExp
			if self.mesh>1.0:
				self.mesh=1.0
			self.step=self.stepBase**self.meshExp
		elif self.generator==1:
			# QRMADS
			self.mesh=self.meshBase**self.meshExp
			if self.mesh>1.0:
				self.mesh=1.0
			# Round gamma up, bound below by 1
			gamma=np.ceil(gamma)
			if gamma<1.0:
				gamma=1.0
			self.mesh/=gamma
			self.step=self.stepBase**self.meshExp
		else:
			# UniMADS
			self.mesh=self.meshBase**self.meshExp
			if self.mesh>1.0:
				self.mesh=1.0
			# Round gamma up, bound below by 1
			gamma=np.ceil(gamma)
			if gamma<1.0:
				gamma=1.0
			self.step=self.stepBase**self.meshExp
			self.mesh/=gamma

	def run(self):
		"""
		Runs the optimization algorithm. 
		"""
		# Debug message
		if self.debug:
			DbgMsgOut("MADSOPT", "Starting a MADS run at i="+str(self.niter))
		
		# Reset stop flag
		self.stop=False
		
		# Check 
		self.check()
		
		# Evaluate initial point
		if self.f is None:
			self.f,c=self.funcon(self.x)
			
		# Current point
		x=self.x.copy()
		f=self.f
		
		# Main loop
		lastOK=None
		while not self.stop:
			if self.step<self.stopStep:
				if self.debug:
					DbgMsgOut("MADSOPT", "Iteration i="+str(self.niter)+": step size small enough, stopping")
				break
			
			# Generate poll steps
			if self.meshExp==self.minMeshExp:
				# Get steps generated with alternate generator
				steps=self.minMeshSteps
				
				# This resets the main generator so that its state becomes identical to
				# that of the alternate generator whenever mesh size decreases or becomes 
				# same as the smallest observed mesh size. 
				if self.sequenceReset:
					# Skip haltonDim+(maxMeshExp-minMeshExp)+1 values
					# This makes the sequence generators behave like in OrthoMADS. 
					
					# Reset Halton
					self.halton=ghalton.Halton(self.haltonDim)
					self.halton.get(self.haltonDim+(self.maxMeshExp-self.minMeshExp)+1)
					
					# Reset random generator
					self.gen.set_state(self.genAlt.get_state())
			else:
				steps=self.generatePollSteps(direction=lastOK)
			
			# Poll
			nsteps=steps.shape[1]
			failed=True
			fvals=np.zeros(nsteps)
			forigin=f.copy()
			for ii in range(nsteps):
				xt=x+steps[:,ii]*self.scaling
				
				if (steps[:,ii]**2).sum()**0.5<self.step*1e-6:
					print steps[:,ii], self.step
					raise Exception, "zero"
				
				ft,ct=self.funcon(xt)
				
				# Store function value
				fvals[ii]=ft
				
				# Update Hessian, assume the search directions are ordered: p1, -p1, p2, -p2, ...
				if ii>0 and ii % 2 == 1 and np.isfinite(f) and np.isfinite(fvals[ii]) and np.isfinite(fvals[ii-1]):
					self.updateH(steps[:,ii-1], f, fvals[ii-1], fvals[ii], self.scaling, -self.scaling)
					
				# Check for improvement
				if ft<f:
					x=xt
					f=ft
					failed=False
					lastOK=steps[:,ii]*self.scaling
					if self.greedy:
						break
				# Exit if stopping condition satisfied
				if self.stop:
					break
			
			# Exit if stopping condition satisfied
			if self.stop:
				if self.debug:
					DbgMsgOut("MADSOPT", "Iteration i="+str(self.niter)+": stopping condition satisfied.")
				
				break
				
			if not failed:
				# Successfull poll step
				if self.debug:
					DbgMsgOut("MADSOPT", "Poll successfull, mesh=%.1e step=%.1e" % (self.mesh, self.step))
					
				# Opportunistic search in the direction of success
				scale=1
				while not self.stop and scale<=128:
					# Optimist strategy turned off
					if self.optimist==0:
						break
					
					delta=scale*steps[:,ii]*self.scaling
					xt=x+delta
					
					# Reflect if a bound is violated
					xt=x+np.where((xt<self.xlo) | (xt>self.xhi), -delta, delta)
					
					ft,ct=self.funcon(xt)
					
					# Update Hessian after the first optimist step
					if scale==1 and np.isfinite(forigin) and np.isfinite(fvals[ii]) and np.isfinite(ft):
						self.updateH(steps[:,ii], forigin, fvals[ii], ft, self.scaling, self.scaling*(1+scale))
					
					if ft<f:
						x=xt
						f=ft
						scale*=2
					else:
						break
					
					# OrthoMADS optimist strategy (one step)
					if self.optimist==1:
						break
				
				# Adjust mesh and step size
				self.meshExp+=1
				self.newMeshStep()
			else:
				# Failed poll step
				self.lastOK=None
				if self.lineSearch:
					# Line search 
					
					# Factor Hessian
					self.newDirections()
					
					# Get gradient
					g=self.gradient(steps[:,::2]*self.scaling, fvals[::2], fvals[1::2])
					
					# Skip line search if gradient evaluation failed
					if g is not None:
						# Newton direction
						if self.factor=="cholesky":
							d=np.linalg.solve(
								self.L.T, 
								np.linalg.solve(
									self.L, 
									-g.reshape((self.ndim,1))
								)
							)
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
							)
						
						d=d.reshape(self.ndim)
						
						if self.meshExp==self.minMeshExp:
							# No grid restrainment if we are about to reach the finest mesh yet
							(x,f)=self.quadraticLineSearch(self.x, self.f, d, 1.0, gridRestrain=False)
						else:
							# Line search in the grid-restrained direction
							dg=self.gridRestrain(d, avoidOrigin=True)
							# But only if the step is long enough
							if ((dg-d)**2).sum()**0.5>self.mesh:
								(x,f)=self.quadraticLineSearch(self.x, self.f, dg, 1.0, gridRestrain=True)
			
				# Adjust mesh and step size
				self.meshExp-=1
				self.newMeshStep()
				
				# Smallest mesh size update 
				if self.meshExp<self.minMeshExp:
					# New minimal mesh basis 
					self.minMeshExp=self.meshExp
					self.minMeshSteps=self.generatePollSteps(reduction=True, direction=lastOK)

				if self.debug:
					DbgMsgOut("MADSOPT", "Poll failed, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			
			# Print progress of Hessian approximation
			# print "%.1e" % ((self.hfunc(x)-self.H)**2).sum()**0.5
			
		if self.debug:
			DbgMsgOut("MADSOPT", "Search finished.")
		
		