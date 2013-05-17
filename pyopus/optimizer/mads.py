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

def random_sph(N, n, r=1.0):
	# N random points on a unit sphere, first dim is point index
	s=np.random.standard_normal((N,n))
	s=s/((s*s).sum(axis=1)**0.5 ).reshape((N,1))
	return s*r
	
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
	def __init__(self, function, xlo=None, xhi=None, constraints=None, clo=None, chi=None, fc=None, 
					debug=0, fstop=None, maxiter=None, 
					scaling=1.0, mesh0=1.0, maxmesh=1.0, meshBase=4.0, 
					step0=1.0, stepExp=0.5, stopStep=1e-12, 
					expandExp=1, contractExp=-1, 
					progressiveBarrier=False, 
					greedy=True, lineSearch=True, beta=0.001, 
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
		
		self.scaling=scaling
		self.meshBase=meshBase
		self.maxmesh=maxmesh
		self.step0=step0
		self.stepExp=stepExp
		
		# Stopping condition (poll step size)
		self.stopStep=stopStep

		self.expandExp=int(expandExp)
		self.contractExp=int(contractExp)
		
		self.greedy=greedy
		self.lineSearch=lineSearch
		self.beta=beta
		
		self.dblreltol=dblreltol
		self.dblabstol=dblabstol
		
		self.hreltol=1e-8
		self.habstol=1e-20
		
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception if 
		something is wrong. 
		"""
		ConstrainedOptimizer.check(self)
		
		# TODO scaling
		
		if (self.expandExp<0):
			raise Exception, DbgMsg("MADSOPT", "Expansion exponent must be greater or equal to 0.")
			
		if (self.contractExp>=0):
			raise Exception, DbgMsg("MADSOPT", "Contraction exponent must be below 0.")
			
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
		# Length should be even (for generating normally distributed numbers)
		n=int(np.ceil(self.ndim/2.0)*2)
		
		self.halton=ghalton.Halton(n)
		self.haltonAlt=ghalton.Halton(n)
		
		self.halton.get(n)
		self.haltonAlt.get(n)
		
		# Generate initial minimal mesh basis
		self.minMeshBasis=self.generateBasis(reduction=True)
		
		# Debug message
		if self.debug:
			DbgMsgOut("MADSOPT", "Resetting MADS.")
		
		# Initial mesh and step
		self.mesh=1.0
		self.step=self.step0
		
		# Initial Hessian approximation
		self.H=np.eye(self.ndim)
		#self.Hinv=np.eye(self.ndim)
		
		self.nH=0
		
		ConstrainedOptimizer.reset(self, x0)
		
	def gridRestrain(self, x):
		"""
		Returns a point restrained to the current grid. 
		"""
		return np.round(x/self.mesh)*self.mesh
	
	def generateDirection(self, reduction=False):
		"""
		Generate a normalized direction that is dense in the unit sphere.
		
		If *reduction* is ``True`` use an alternative Halton generator. 
		"""
		while True:
			# If reduction is True, use an alternative generator
			if reduction:
				x=np.array(self.haltonAlt.get(1)[0])
			else:
				x=np.array(self.haltonAlt.get(1)[0])
			
			# Box Mueller method (nn normal random numbers)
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
			if (r<1e-7).any():
				rskips+=1
			else:
				return xn/r
		
	def generateBasis(self, reduction=False):
		"""
		Generate an orthonormal basis. 
		
		If *reduction* is ``True`` use an alternative Halton generator. 
		"""
		v=self.generateDirection(reduction).reshape((self.ndim,1))
		
		return np.eye(self.ndim)-2*np.dot(v, v.T)
		
	def pollSteps(self, basis, length):
		"""
		Returns a (possibly ordered) set of poll steps as columns of a matrix. 
		"""
		p=length*basis
		
		# Grid restrain scaled basis
		for ii in range(self.ndim):
			tmp=self.gridRestrain(p[:,ii])
			#print ((p[:,ii]-tmp)**2).sum()**0.5, self.mesh, self.meshExp
			p[:,ii]=tmp
		
		return np.hstack((p, -p))
		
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
			
			# Search in descent direction
			while len(lalpha)<3:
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
						f1,c1=self.funcon(x1)
						if f1<f:
							x=x1
							f=f1
							alpha=alpha1
							
					break
			
			if self.debug:
				DbgMsgOut("MDSOPT", "Iteration i="+str(self.niter)+": line search %d, steps %d" % (ii, len(lalpha)))
				
		return (x,f)
				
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
		
		# Smallest mesh size exponent
		self.minMeshExp=0
		
		# Current mesh size exponent
		self.meshExp=0
		
		# Evaluate initial point
		if self.f is None:
			self.f,c=self.funcon(self.x)
		
		# Current point
		x=self.x.copy()
		f=self.f
		
		# Main loop
		while not self.stop:
			if self.step<self.stopStep:
				if self.debug:
					DbgMsgOut("MADSOPT", "Iteration i="+str(self.niter)+": step size small enough, stopping")
				break
			
			# Generate basis
			if self.meshExp==self.minMeshExp:
				# Get basis generated with alternate generator
				self.basis=self.minMeshBasis
			else:
				self.basis=self.generateBasis()
			
			# Generate poll steps
			steps=self.pollSteps(self.basis, self.step)
			
			# Poll
			nsteps=steps.shape[1]
			failed=True
			for ii in range(nsteps):
				xt=x+steps[:,ii]*self.scaling
				ft,ct=self.funcon(xt)
				if ft<f:
					x=xt
					f=ft
					failed=False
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
				
			# Check success
			if not failed:	
				# Successfull poll step
				self.meshExp+=1
				
				# New mesh and step size
				self.mesh=self.meshBase**self.meshExp
				self.step=self.step0*self.meshBase**(self.stepExp*self.meshExp)
				if self.mesh>self.maxmesh:
					self.mesh=self.maxmesh
				
				if self.debug:
					DbgMsgOut("MADSOPT", "Poll successfull, mesh=%.1e step=%.1e" % (self.mesh, self.step))
					
				# Opportunistic search in the direction of success
				scale=1
				while not self.stop:
					delta=scale*steps[:,ii]*self.scaling
					xt=x+delta
					
					# Reflect if a bound is violated
					xt=x+np.where((xt<self.xlo) | (xt>self.xhi), -delta, delta)
					
					ft,ct=self.funcon(xt)
					if ft<f:
						x=xt
						f=ft
						scale*=4
					else:
						break
					# break
			else:
				# Failed poll step, adjust mesh and step size
				self.meshExp-=1
				if self.meshExp<self.minMeshExp:
					# New minimal mesh basis 
					self.minMeshExp=self.meshExp
					self.minMeshBasis=self.generateBasis(reduction=True)

				# New mesh and step size
				self.mesh=self.meshBase**self.meshExp
				self.step=self.step0*self.meshBase**(self.stepExp*self.meshExp)
				if self.mesh>self.maxmesh:
					self.mesh=self.maxmesh
				
				if self.debug:
					DbgMsgOut("MADSOPT", "Poll failed, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			
		if self.debug:
			DbgMsgOut("MADSOPT", "Search finished.")
		
		