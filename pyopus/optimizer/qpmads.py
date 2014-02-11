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

from ..misc import ghalton, sobol
from ..misc.debug import DbgMsgOut, DbgMsg
from base import ConstrainedOptimizer
from numpy import max, abs, array
import numpy as np
from cvxopt import matrix, solvers

solvers.options['show_progress']=False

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
					generator=2, qraugment=0, unifmat=0, protoset=1, 
					rounding=1, sequenceReset=False, 
					boundSnap=True, roundOnFinestMeshEntry=False, align=True, 
					greedy=True, speculativeSteps=1, 
					fabstol=2**-1075, freltol=2**-53,
					xabstol=2**-1075, xreltol=2**-53, 
					# Habstol=2**-1075, Hreltol=1e-2, 
					Habstol=None, Hreltol=None, 
					model=True, rho=2.0, 
					modelOrdering=True, 
					modelSearch=True, beta=0.001, rhoNeg=np.Inf, 
					speculativeModelSearch=True
		):
		ConstrainedOptimizer.__init__(
			self, function, xlo, xhi, constraints, clo, chi, fc=fc, 
			debug=debug, fstop=fstop, maxiter=maxiter, nanBarrier=True
		)
		
		self.extremeBarrierBox=True
		self.generator=generator  # 0 = OrthoMADS, 1 = QRMADS, 2 = UniMADS 
		self.qraugment=qraugment  # UniMADS augmentation: 
								  # 0 = uniform from [-1,1], 
								  # 1 = uniform from [0,1], 
								  # 2 = normal from N(0,1)
								  # 3 = normal from N(0,1), fixed first vector 
		self.unifmat=unifmat      # QRMADS and UniMADS initial matrix columns:  
								  # 0 = n random(n), 
								  # 1 = n Sobol(n)
								  # 2 = 1 Sobol(n) and n random(n)
								  # 3 = (n+1) Sobol(n)
								  # 4 = (n+1) random(n)
								  # 5 = 1 Sobol(n(n+1))
		self.protoset=protoset    # UniMADS: 0 = minimal (n+1), 1=maximal (2n)
		self.rounding=rounding    # QRMADS and UniMADS: 0 = simple, 1 = with hypercube projection
		self.sequenceReset=sequenceReset # True = reset main generator after finest-yet mesh reached
		self.speculativeSteps=speculativeSteps    
								  # 0 = no, 1 = one step (OrthoMADS), >1 = maximal # of steps
		self.greedy=greedy        # default = True
		
		# OrthoMADS
		# generator=0, sequenceReset=True, qraugment=*, unifmat=*, protoset=*, rounding=*
		
		self.boundSnap=boundSnap # True=snap bounds violations to bounds
		self.align=align # True=align with last success direction
		self.scaling=scaling
		self.meshBase=meshBase
		self.stepBase=stepBase
		
		# Stopping condition (poll step size)
		self.stopStep=stopStep
		
		# Precision
		self.fabstol=fabstol
		self.freltol=freltol
		self.xabstol=xabstol
		self.xreltol=xreltol
		self.Habstol=Habstol
		self.Hreltol=Hreltol
		
		# Hessian modification, quadratic programming
		self.model=model
		self.rho=rho
		self.modelOrdering=modelOrdering
		self.modelSearch=modelSearch
		self.beta=beta
		self.rhoNeg=rhoNeg
		self.speculativeModelSearch=speculativeModelSearch
		
		self.roundOnFinestMeshEntry=roundOnFinestMeshEntry
		
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception if 
		something is wrong. 
		"""
		ConstrainedOptimizer.check(self)
		
	def reset(self, x0):
		"""
		Puts the optimizer in its initial state and sets the initial point to 
		the 1-dimensional array *x0*. The length of the array becomes the 
		dimension of the optimization problem (:attr:`ndim` member). The length  
		of *x* must match that of *xlo* and *xhi*. 
		"""
		
		# Dimension of the problem
		self.ndim=x0.size
		
		# Create proto set
		if self.generator==2:
			if self.protoset==0:
				# n+1
				A=-1.0*np.ones((self.ndim,self.ndim))/self.ndim
				ii=np.arange(self.ndim)
				A[ii,ii]=1.0
				V=np.linalg.cholesky(A)
				self.Vproto=np.hstack((V.T, -V.T.sum(axis=1).reshape((self.ndim,1))))
			else:
				# 2n, return only first n
				self.Vproto=np.eye(self.ndim)
			
		# Create Halton sequence generators
		if self.generator>=1:
			# QRMADS, UniMADS
			self.bmDim=int(np.ceil(self.ndim/2.0)*2)
		else:
			# OrthoMADS
			self.bmDim=self.ndim
		
		# Halton generator (only for OrthoMADS)
		if self.generator==0:
			self.halton=ghalton.Halton(self.bmDim)
			self.haltonAlt=ghalton.Halton(self.bmDim)
			# Skip first bmDim values to avoid strongly correlated components
			self.halton.get(self.bmDim)
			self.haltonAlt.get(self.bmDim)		
		
		# Sobol sequence generator (used in QRMADS and UniMADS)
		self.sobol=sobol.Sobol(self.bmDim)
		self.sobolAlt=sobol.Sobol(self.bmDim)
		# Skip first 2 values (all zeros and all 0.5)
		self.sobol.skip(2)
		self.sobolAlt.skip(2)
		
		# Big Sobol sequence generator (QRMADS and UniMADS)
		if self.unifmat>=5:
			self.bsobol=sobol.Sobol(self.bmDim*(self.ndim+1))
			self.bsobolAlt=sobol.Sobol(self.bmDim*(self.ndim+1))
			# Skip first 2 values (all zeros and all 0.5)
			self.bsobol.skip(2)
			self.bsobolAlt.skip(2)
		
		# Random number generator (used in QRMADS and UniMADS)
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
		
		# Last successfull direction
		self.pGood=None
		
		# H approximation
		self.H=np.eye(self.ndim)
		
		# Point set 
		self.pointSet={}
		
		# Maximal point set size
		self.maxPoints=2*self.ndim+1
		
		# Minimal number of points for regression
		self.minPoints=self.ndim+1
		
		# Call constructor of parent class to set nc
		ConstrainedOptimizer.reset(self, x0)
		
		# Sort bounds
		self.ndxbge=np.where(self.xlo>-np.inf)[0]
		self.ndxble=np.where(self.xhi<np.inf)[0]
		
		# Sort constraints
		if self.nc>0:
			self.ndxge=np.where((self.clo>-np.inf) & (self.clo!=self.chi))[0]
			self.ndxle=np.where((self.chi<np.inf) & (self.clo!=self.chi))[0]
			self.ndxeq=np.where(np.isfinite(self.chi) & (self.clo==self.chi))[0]
	
	def gridRestrain(self, x, avoidOrigin=False):
		"""
		Returns a point restrained to the current grid. 
		If *avoidOrigin* is ``True`` rounds away from the origin. 
		"""
		if avoidOrigin:
			return np.sign(x)*np.ceil(abs(x)/self.mesh)*self.mesh
		else:
			return np.round(x/self.mesh)*self.mesh
	
	def restoreFeasibility(self, x0, d, H=None, g=None, G=None, h=None, boundCheck=True, rounding=True):
		"""
		Restore feasibility by shrinking *d* until *x0* + *d* 
		  satisfies bounds
		  reduces the model (if *H* and *g* are given)
		  satisfies linearized constraints (if *G* and *h* are given)
		
		Applies rounding to *x0* + *d* if *rounding* is set to ``True``. 
		
		Returns (rounded) point and the used shrink factor
		"""
		# Prepare
		agood=0.0
		abad=None
		xgood=x0
		xbad=None
		while True:
			# New value for a
			if abad is not None:
				a=(agood+abad)/2
			else:
				a=1.0
				
			# Step
			if rounding:
				dr=self.gridRestrain(a*d)
			else:
				dr=a*d
				
			x=x0+dr
		
			# Assume the point is OK
			OK=True
			
			# Verify bounds
			if boundCheck and ((x-self.xlo<0).any() or (x-self.xhi>0).any()): 
				OK=False
			
			# Verify model reduction
			if H is not None:
				m=0.5*np.dot(dr.reshape((1,self.ndim)), np.dot(H, dr.reshape((self.ndim,1))))+(g*dr).sum()
				if m>=0:
					OK=False
			
			# Verify linearized constraints 
			if G is not None:
				cv=np.dot(G, d.reshape((G.shape[1],1)))>h.reshape((G.shape[0],1))
				if cv.any():
					OK=False

			if abad is None:
				# This is the first try (a=1.0)
				if OK:
					# All requirements OK, we're done
					return x, a
				else:
					# Store bad point, start bisection
					abad=a
					xbad=x
			elif OK:
				# Bisect, replace good point
				agood=a
				xgood=x
			else:
				# Bisect, replace bad point
				abad=a
				xbad=x
				
			# Are we done
			if (np.abs((agood-abad)*d)<self.mesh/2).all(): 
				return xgood, agood
		
	def boxMuller(self, v):
		"""
		Box-Muller transformation of a vector / matrix columns. 
		"""
		if len(v.shape)==1:
			v1=v.reshape((v.shape[0], 1))
		else:
			v1=v
		
		# Box Muller method (n normal random numbers)
		# Need an even number of rows 
		x2k=v1[::2,:]
		x2k1=v1[1::2,:]
		
		s=(-2*np.log(x2k))**0.5
		y2k=s*np.cos(2*np.pi*x2k1)
		y2k1=s*np.sin(2*np.pi*x2k1)
		
		v2=np.zeros(v1.shape)
		v2[::2,:]=y2k
		v2[1::2,:]=y2k1
		
		return v2.reshape(v.shape)
	
	def orderSteps(self, p, refDir, reverse=False):
		"""
		Orders the steps in ascending angle order with respect to refDir. 
		
		If *reverse* is `True`, steps are reversed when angle is greater than 
		pi/2.
		"""
		
		# Normalization factors
		rn=(refDir**2).sum()**0.5
		pn=(p**2).sum(axis=0)**0.5
		
		# Cosine
		c=np.dot(p.T, refDir.reshape((self.ndim,1))).reshape((p.shape[1]))/rn/pn
		c=np.where(c>1,1,c)
		c=np.where(c<-1,-1,c)
		
		# Select candidates
		pproc=p.copy()
		
		if reverse:
			revndx=np.where(c<0)[0]
			c[revndx]=-c[revndx]
			pproc[:,revndx]=-pproc[:,revndx]
		
		# Get angle, order from smallest to largest angle
		angle=np.arccos(c)
		ii=np.argsort(angle)
		
		psort=pproc[:,ii]		
		
		return psort
		
	def modelOrderSteps(self, p, H, g, G=None, h=None, reverse=False):
		"""
		Order steps *p* according to quadratic model given by *H* and *g*. 
		If *G* and *h* are given linearized constraints of the form Gx<=h 
		are considered as the primary criterion for ordering. 
		If *reverse* is ``True`` considers p and -p first. After that the 
		resulting points are ordered. 
		"""
		
		# Model reduction (model=t2+t1, members are values corresponding to steps)
		t2=(p*np.dot(H, p)).sum(axis=0).reshape((p.shape[1]))
		t1=np.dot(p.T, g.reshape((self.ndim, 1))).reshape((p.shape[1]))
		
		# Constraint violation
		if G is not None:
			cvp=np.dot(G, p)-h[:,None]
			#print cvp
			cvp=(np.where(cvp>0, cvp, 0)**2).sum(axis=0)
			if reverse:
				cvn=np.dot(G, -p)-h[:,None]
				#print cvn
				cvn=(np.where(cvn>0, cvn, 0)**2).sum(axis=0)
		
		# Select candiates and model delta values
		# First criterion is constraint violation (choose smaller)
		# Second criterion is model delta (choose smaller)
		tp=t2+t1
		if reverse:
			tn=t2-t1
			if G is not None:
				psel=(cvp<cvn)|((cvp==cvn)&(tp<=tn))
				pproc=np.where(psel, p, -p)
				mdelta=np.where(psel, tp, tn)
				cv=np.where(psel, cvp, cvn)
			else:
				psel=(tp<=tn)
				pproc=np.where(psel, p, -p)
				mdelta=np.where(psel, tp, tn)
		else:
			pproc=p
			mdelta=tp
			if G is not None:
				cv=cvp
		
		if G is not None:
			ii=np.lexsort((mdelta, cv))
		else:
			# Order from smallest to largest mdelta
			ii=np.argsort(mdelta)
		
		psort=pproc[:,ii]
		
		return psort
		
	
		
	def generatePollSteps(self, reduction=False):
		"""
		Generates a scaled and rounded set of poll steps. 
		
		method can be
		  0 -- original OrthoMADS
		  1 -- QRMADS
		  2 -- UniMADS
		"""
		if self.generator==1 or self.generator==2: 
			# UniMADS and QRMADS
			# Build initial matrix
			while True:
				if self.unifmat==0:
					# n random
					if reduction:
						nm=self.genAlt.rand(self.bmDim, self.ndim)
					else:
						nm=self.gen.rand(self.bmDim, self.ndim)
				elif self.unifmat==1:
					# n Sobol
					# Use Sobol n times, but change its state only once
					if reduction:
						nm=self.sobolAlt.get(1).T
						state=self.sobolAlt.get_state()
						nm=np.hstack((nm, self.sobolAlt.get(self.ndim-1+0*self.ndim).T))
						self.sobolAlt.set_state(state)
					else:
						nm=self.sobol.get(1).T
						state=self.sobol.get_state()
						nm=np.hstack((nm, self.sobol.get(self.ndim-1+0*self.ndim).T))
						self.sobol.set_state(state)
				
				elif self.unifmat==2:
					# 1 Sobol, n random
					if reduction:
						nm=np.hstack((self.sobolAlt.get(1).T, self.genAlt.rand(self.bmDim, self.ndim)))
					else:
						nm=np.hstack((self.sobol.get(1).T, self.gen.rand(self.bmDim, self.ndim)))
				elif self.unifmat==3:
					# n+1 Sobol
					# Use Sobol n+1 times, but change its state only once
					if reduction:
						nm=self.sobolAlt.get(1).T
						state=self.sobolAlt.get_state()
						nm=np.hstack((nm, self.sobolAlt.get(self.ndim+0*self.ndim).T))
						self.sobolAlt.set_state(state)
					else:
						nm=self.sobol.get(1).T
						state=self.sobol.get_state()
						nm=np.hstack((nm, self.sobol.get(self.ndim+0*self.ndim).T))
						self.sobol.set_state(state)
				if self.unifmat==4:
					# n+1 random
					if reduction:
						nm=self.genAlt.rand(self.bmDim, self.ndim+1)
					else:
						nm=self.gen.rand(self.bmDim, self.ndim+1)
				elif self.unifmat==5:
					# n(n+1) Sobol
					# Use whole-matrix Sobol 
					if reduction:
						nm=self.bsobolAlt.get(1)[0,:(self.bmDim*self.ndim)].reshape((self.bmDim, self.ndim))
					else:
						nm=self.bsobol.get(1)[0,:(self.bmDim*self.ndim)].reshape((self.bmDim, self.ndim))
				elif self.unifmat==6:
					# (n+1)(n+1) Sobol
					# Use whole-matrix Sobol 
					if reduction:
						nm=self.bsobolAlt.get(1).reshape((self.bmDim, self.ndim+1))
					else:
						nm=self.bsobol.get(1).reshape((self.bmDim, self.ndim+1))
						
				if self.generator==2: 
					# UniMADS
					nm=self.boxMuller(nm)
					# Truncate
					nm=nm[:self.ndim,:]
				else:
					# QRMADS
					# Convert column 0 to N(0,1)
					# First column will become uniformly distributed on sphere after normalization
					nm[:,0]=self.boxMuller(nm[:,0])
					
					# Handle columns 1..
					if self.qraugment==0:
						# Convert to uniform distribution from [-1,1]
						nm[:,1:]=nm[:,1:]*2-1.0
					elif self.qraugment==1:
						# Convert to uniform distribution from [0,1]
						pass
					elif self.qraugment==2:
						# Convert to N(0,1)
						nm[:,1:]=self.boxMuller(nm[:,1:])
					else:
						# Convert to N(0,1), fixed first vector
						nm[:,0]=0
						nm[0,0]=1
						nm[:,1:]=self.boxMuller(nm[:,1:])
					
					# Truncate
					nm=nm[:self.ndim,:]
					
					# QR decompose the last n columns to obtain a random orthogonal matrix
					Q,R=np.linalg.qr(nm[:,1:])
					nm[:,1:]=Q
				
				# Scale columns to unit length
				# N(0,1) columns become uniformly distributed on sphere
				nm=np.dot(
					nm, 
					np.diag((nm**2).sum(axis=0)**(-0.5))
				)
				
				# QR decompose
				Q,R=np.linalg.qr(nm)
				
				# Scale columns of Q
				if self.generator==2:
					# UniMADS
					d=np.diag(R)
					if np.abs(d).min()<np.abs(d).max()*1e-24:
						# raise Exception, "Weird"
						# print "Weird"
						pass
					#	continue
					D=np.diag(1.0-2*np.signbit(d))
					basis=np.dot(Q,D)
				else:
					# QRMADS
					basis=Q
				
				break
			
			if self.generator==2:
				# UniMADS
				# Handle proto set (generate poll directions)
				p=np.dot(basis, self.Vproto)
			else:
				# QRMADS
				p=basis
				
			# Project to hypercube [-1,1]^n
			if self.rounding==1:
				linf=np.abs(p).max(axis=0)
				p=np.dot(
					p, np.diag(linf**(-1))
				)
			
			# Scale
			p=p*self.step
			
			# Grid restrain (round)
			for ii in range(p.shape[1]):
				tmp=self.gridRestrain(p[:,ii])
				p[:,ii]=tmp
			
			# Build poll steps
			if self.generator==2 and self.protoset==0:
				# UniMADS n+1
				# No need to add new directions, protoset has n+1
				p1=p
			else:
				# UniMADS 2n, QRMADS 2n
				# Interleave p and -p
				p1=np.zeros((self.ndim, self.ndim*2))
				p1[:,0::2]=p
				p1[:,1::2]=-p
		else:
			# Original OrthoMADS generator, the basis is orthogonal
			if reduction:
				x=np.array(self.haltonAlt.get(1)[0])
			else:
				x=np.array(self.halton.get(1)[0])
			
			# Normalized direction
			x=2*x-1.0
			xl=((x**2).sum())**0.5
			v=x/xl
			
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
			
			# Generate poll directions, interleave p, -p
			p=np.zeros((self.ndim, self.ndim*2))
			p[:,0::2]=basis
			p[:,1::2]=-basis
			
			# Scale basis with mesh size to obtain poll steps
			p1=p*self.mesh
		
		return p1
		
	def newMeshStep(self):
		if self.rounding==0:
			# 2n poll steps
			# Simple
			gamma=0.5*self.ndim
		else:
			# Hypercube
			gamma=0.5*(self.ndim**2-self.ndim)**0.5
		
		if self.generator==2 and self.protoset==0:
			# n+1 poll steps
			if self.rounding==0:
				# Simple
				gamma=0.5*self.ndim**(1.5)
			else:
				# Hypercube
				gamma=0.5*self.ndim*(self.ndim-1.0)**0.5
		
		if self.generator==0:
			# OrthoMADS
			self.mesh=self.meshBase**self.meshExp
			if self.mesh>1.0:
				self.mesh=1.0
			self.step=self.stepBase**self.meshExp
		else: 
			# QRMADS, UniMADS
			# Mesh size
			self.mesh=self.meshBase**self.meshExp
			if self.mesh>1.0:
				self.mesh=1.0
			
			if self.rounding==0:
				# Increase gamma to gamma+1
				gamma=gamma+1
			else:
				# Hypercube rounding, round gamma+1 up
				gamma=np.ceil(gamma+1)
			
			# Correct mesh size
			self.mesh/=gamma
			
			# Step size
			self.step=self.stepBase**self.meshExp
			#self.step*=gamma
		
		
	# Function error	
	def f_error(self, f):
		relerror=np.abs(f*self.freltol)
		if self.fabstol>relerror:
			return self.fabstol
		else:
			return relerror
	
	# Step error
	def d_error(self, x0, d, ap=1.0, an=-1.0):
		abse=d*0+self.xabstol
		rele0=np.abs(x0*self.xreltol)
		relep=np.abs((x0+ap*d)*self.xreltol)
		# abs((x0+an*d)*self.xreltol)
		return (
			np.where(abse>rele0, abse, rele0)
			+np.where(abse>relep, abse, relep)
			# +np.where(abse>relen, abse, relen)
		)
			
		relerror=np.abs(f*self.freltol)
		if self.fabstol>relerror:
			return self.fabstol
		else:
			return relerror

	# Approximate d.T A d around x0 from f(x)=0.5 x.T A x + g.T x + c
	# Equals the second directional derivative wrt lam of f(lam d)
	def approxd2(self, f0, fp, fn, f0tol=None, fptol=None, fntol=None, ap=1.0, an=-1.0):
		d2=2*((fp-f0)/ap - (fn-f0)/an)/(ap-an)
		
		# Error
		if f0tol is None:
			f0tol=self.f_error(f0)
		if fptol is None:
			fptol=self.f_error(fp)
		if fntol is None:
			fntol=self.f_error(fn)
			
		d2error = (
			(np.abs(fptol)+np.abs(f0tol))/np.abs(ap) + (np.abs(fntol)+np.abs(f0tol))/np.abs(an)
		)*2/np.abs(ap-an)
		
		return d2, d2error
	
	# H update for given second directional derivative value
	def deltaH(self, H, d, d2):
		dTHd=np.dot(d.reshape((1,d.size)), np.dot(H, d.reshape((d.size,1))))
		dn2=(d**2).sum()
		return (d2-dTHd)*np.dot(d.reshape(d.size,1), d.reshape(1,d.size))/dn2**2
	
	# H update error
	def error_deltaH(self, d2, d2_error, H, d, d_error):
		dnorm2=(d**2).sum()
		dnorm2_error=2*(np.abs(d)*d_error).sum()
		
		n=self.ndim
		a=np.abs(d2-np.dot(d.reshape((1,n)), np.dot(H, d.reshape((n,1)))))/dnorm2**2
		b=(
			d2_error
			+2*np.dot(d_error.reshape((1,n)), np.abs(np.dot(H, d.reshape((n,1)))))
		)/dnorm2**2 + 2*a*dnorm2_error/dnorm2
		
		# F norm upper bound
		return (
			 2*a**2*((d_error**2).sum()*dnorm2+(d_error*np.abs(d)).sum()**2)
			+b**2*dnorm2**2
			+4*a*b*dnorm2*(d_error*np.abs(d)).sum()
		)**0.5
		
		# Matrix
		tmpd=np.dot(d_error.reshape((n,1)), np.abs(d).reshape((1,n)))
		return (
			a*np.dot(d.reshape((n,1)), d.reshape((1,n)))
			+b*(tmpd+tmpd.T)
		)

		dnorm2=(d**2).sum()
		dnorm=(d**2).sum()**0.5
		abserror=d*0+self.xabstol
		relerror=np.abs(x0*self.xreltol)
		dn=d/dnorm
		dn_error=np.where(abserror>relerror, abserror, relerror)/dnorm
		
		dnTH=np.dot(dn.reshape((1,dn.size)), H)
		dnTHdn=np.dot(dnTH, dn.reshape((dn.size,1)))
		dnTHepsdn=np.dot(np.abs(dnTH), np.abs(dn_error.reshape((dn.size,1))))
		dnepsdnT=np.dot(dn.reshape((dn.size,1)), dn_error.reshape((1,dn.size)))
		dndnT=np.dot(dn.reshape((dn.size,1)), dn.reshape((1,dn.size)))
		
		return (
			np.abs(dndnT)*(np.abs(d2_error)/dnorm**2+2*np.abs(dnTHepsdn))+ 
			(np.abs(dnepsdnT)+np.abs(dnepsdnT.T))*np.abs(d2/dnorm**2-dnTHdn)
		)
	
	def updateHcore(self, d, d_error, d2, d2_error):
		dH=self.deltaH(self.H, d, d2)
		if self.Habstol is None or self.Hreltol is None:
			self.H+=dH
			return True
		else:
			dHerr=self.error_deltaH(d2, d2_error, self.H, d, d_error)
			HF=(self.H**2).sum()**0.5
			dHF=(dH**2).sum()**0.5
			dHerrF=(dHerr**2).sum()**0.5
		
			if (dHerrF<=dHF*self.Hreltol+self.Habstol): 
				self.H+=dH
				return True
			else:
				return False
			
	def updateH(self, x0, d, f0, fp, fn, ap=1.0, an=-1.0):
		if np.isfinite(fp) and np.isfinite(fn) and np.isfinite(f0):
			d2, d2_error=self.approxd2(f0, fp, fn, ap=ap, an=an)
			d_error = self.d_error(x0, d, ap, an)
			
			self.updateHcore(d, d_error, d2, d2_error)
	
	def gradient(self, steps, factors, fvals, f0):
		"""
		Gradient evaluation. Assumes columns of *steps* are directions. 
		Odd directions must be negatives of even directions. 
		Actual steps from the poll center are obtained by multiplying *steps* 
		with corresponding *factors*. *f0* is the function value at the poll 
		center. 
		"""
		# Gradient evaluation
		if not (np.isfinite(fvals).all and (factors!=0).all()):
			return None
			
		if not (self.generator==2 and self.protoset==0):
			fdif=(
				-factors[1::2]*(fvals[::2]-f0)/factors[::2]
				+factors[::2]*(fvals[1::2]-f0)/factors[1::2]
			)/(-factors[1::2]-factors[::2])
			
			V=steps[:,::2]
			if np.isfinite(fdif).all():
				return np.linalg.solve(V.T, fdif)
			else:
				return None
		else:
			raise Exception, DbgMsg("MADSOPT", "Gradient evaluation supported only for 2n steps.")
	
	def lookupPoint(self, x0):
		for age, point in self.pointSet.iteritems():
			x,f,c=point
			if np.abs(x-x0).max()<self.step*1e-14:
				return x, f, c
		
		return None, None, None
	
	def appendPoint(self, x, f, c):
		if not self.model:
			return 
		
		if self.lookupPoint(x)!=(None, None, None):
			return
			
		if np.isfinite(f) and np.isfinite(c).all():
			self.pointSet[self.niter]=(x, f, c)
		
			rho=self.rho
			# Purge excessive points, distance criterion
			if len(self.pointSet)>self.maxPoints:
				# Remove all points with distance from current best point greater than rho*step 
				# Start with oldest points
				ages=self.pointSet.keys()
				ages.sort()
				for age in ages:
					entry=self.pointSet[age]
					x,f,c=entry
					if np.abs(x-self.x).max()>rho*self.step:
						del self.pointSet[age]
					
			# Purge excessive points, age criterion
			if len(self.pointSet)>self.maxPoints:
				# Remove oldest points, order with oldest last so we pop them first
				ages=self.pointSet.keys()
				ages.sort()
				ages.reverse()
				while len(self.pointSet)>self.maxPoints and len(ages)>0:
					age=ages.pop()
					# Do not delete best point
					if age!=self.bestIter:
						del self.pointSet[age]
			
	def gradientRegression(self):
		npts=len(self.pointSet)
		if npts>self.ndim:
			# Build system of equations
			xb=self.x
			fb=self.f
			cb=self.c
			nc=cb.size
			V=np.zeros((npts, self.ndim))
			FC=np.zeros((npts,nc+1))
			ii=0
			for age in self.pointSet.keys():
				# Skip best point
				if age==self.bestIter:
					continue
				x,f,c=self.pointSet[age]
				
				# Direction from xbest
				d=x-xb
				V[ii,:]=d[:]
				
				# Function difference from fbest, subtract second order term
				FC[ii,0]=f-fb-(
					0.5*(d*np.dot(self.H, d.reshape((self.ndim,1)))).sum()
				)
				
				# Constraint difference from cbest
				FC[ii,1:]=(c-cb)[:]
				
				ii+=1
			
			# Solve linear least squares
			G, residues, rank, s=np.linalg.lstsq(V,FC)
			
			if residues.size<=0:
				# If V does not have full rank, ignore the result
				return None, None
				
			# Extract gradient and Jacobian of constraints
			g=G[:,0]
			J=G[:,1:].T
			
			return g.copy(), J.copy()
		else:
			return None, None
	
	def hessianModification(self):
		# Hessian modification with Cholesky factorization
		minHdiag=np.diag(self.H).min()
		if minHdiag>0:
			tau=0.0
		else:
			tau=-minHdiag+self.beta
		H=self.H
		while True:
			try:
				L=np.linalg.cholesky(self.H+tau*np.eye(self.ndim))
				if self.debug:
					DbgMsgOut("MDSOPT", ("Cholesky OK, tau=%e.") % (tau))
				break
			except:
				if 2*tau<self.beta:
					tau=self.beta
				else:
					tau=2*tau

				if self.debug:
					DbgMsgOut("MDSOPT", ("Trying Cholesky with tau=%e.") % (tau))
				
		return L, tau
	
	def doModelSearch(self, x, f, c, g, J, rounding=True):
		# Hessian modification with Cholesky factorization
		L, tau = self.hessianModification()
		
		# Handle lower and upper bounds
		xhi=self.xhi-x
		xlo=self.xlo-x
		# Clip it to rho * step (comment out to disable trust region)
		# Turn on trust region for indefinite H
		if tau>0 and np.isfinite(self.rhoNeg):
			xhi=np.where(xhi>self.rhoNeg*self.step, self.rhoNeg*self.step, xhi)
			xlo=np.where(xlo<-self.rhoNeg*self.step, -self.rhoNeg*self.step, xlo)
		
		# Prepare CVXOPT constraints, cvxopt default is <=
		G=np.vstack((
			np.eye(self.ndim), 
			-np.eye(self.ndim)
		))
		h=np.hstack((xhi, -xlo))
		
		# Purge all bounds that are not finite
		nzi=np.where(np.isfinite(h))[0]
		G=G[nzi,:]
		h=h[nzi]
		
		# Get direction by solving the quadratic model
		if self.nc==0:
			if g is not None and L is not None:
				# Unconstrained problem
				# Solve L LT d = -g to obtain Newton step
				# d1=-np.linalg.solve(L.T, np.linalg.solve(L, g))
				
				# Solve min 0.5 x.T H x + g.T x
				try:
					sol=solvers.qp(
						# Function: 1/2 x.T L LT x + g.T x 
						matrix(np.dot(L, L.T)), 
						matrix(g), 
						# Inequality: G x <= h
						matrix(G), matrix(h), 
						# Equality: A x = b
						None, None
					)
					d=np.array(sol['x']).reshape((self.ndim))
				except KeyboardInterrupt:
					raise
				except:
					d=None
			else:
				d=None
		else:
			# QP problem
			if g is None or J is None:
				d=None
			else:
				# Problem is convex (Q = L L.T is positive definite) 
				
				# Add inequality constraints
				# Normalize rows for >= constraints
				G1=J[self.ndxge,:]
				h1=(self.clo[self.ndxge]-c[self.ndxge])
				if self.ndxge.size>0:
					G1norm=np.abs(G1).sum(axis=1)
					G1=G1/G1norm[:,None]
					h1=h1/G1norm
					G=np.vstack((
						G,
						-G1
					))
					h=np.hstack((h, -h1))
				# Normalize rows for <= constraints
				G2=J[self.ndxle,:]
				h2=(self.chi[self.ndxle]-c[self.ndxle])
				if self.ndxle.size>0:
					G2norm=np.abs(G2).sum(axis=1)
					G2=G2/G2norm[:,None]
					h2=h2/G2norm
					G=np.vstack((
						G,
						G2
					))
					h=np.hstack((h, h2))
				
				# Equality constraints
				if self.ndxeq.size==0:
					# No equality constraints
					A=None
					b=None
				else:
					# At least one equality constraint
					# Normalize rows
					A1=J[self.ndxeq,:]
					A1norm=np.abs(A1).sum(axis=1)
					A=matrix(J[self.ndxeq,:]/A1norm[:,None])
					b=matrix((self.clo[self.ndxeq]-c[self.ndxeq])/A1norm)
				
				try:
					sol=solvers.qp(
						# Function: 1/2 x.T Q x + p.T x 
						matrix(np.dot(L, L.T)), 
						matrix(g), 
						# Inequality: G x <= h
						matrix(G), matrix(h), 
						# Equality: A x = b
						A, b
					)
					d=np.array(sol['x']).reshape((self.ndim))
				except KeyboardInterrupt:
					raise
				except:
					d=None
		
		# Store G and H for later use
		self.modG=G
		self.modh=h
		
		return d
		
		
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
			self.f,self.c=self.funcon(self.x)
			c=self.c
			if (self.constraintViolation(c)!=0).any():
				raise Exception, DbgMsg("MADS", "Initial point not feasible.")
			
		# Current point
		x=self.x.copy()
		f=self.f
				
		if self.model:
			self.appendPoint(x, f, c)
		
		self.nqp=0
		self.nqpok=0
		
		# Rounding control
		mustRound=True
		
		# Last success - for aligning poll steps
		self.xbestold=self.x.copy()
		self.fbestold=self.f
		
		# Main loop
		while not self.stop:
			# No success
			iterationSuccess=False
			
			# Step was not cut
			stepCut=False
			
			if self.step<self.stopStep:
				if self.debug:
					DbgMsgOut("MADSOPT", "Iteration i="+str(self.niter)+": step size small enough, stopping")
				break
			
			
			# Remember position so we can calculate speculative search direction
			xold=x.copy()
			fold=f
			# Reset speculative search flag
			trySpeculative=False
			
			# QP search if speculative search failed
			# QP search requires a minimal number of points in the pointSet
			haveModel=False
			if (
				self.model and self.modelSearch and 
				len(self.pointSet)>=self.minPoints
			):
				# Construct a model
				self.modg, self.modJ=self.gradientRegression()
				
				# If we have a model, use it for QP
				self.nqp+=1
				if self.modg is not None and self.modJ is not None:
					# At this point we have modG, modh
					haveModel=True
					
					# Model search step
					# x1, f1, c1 = self.doModelSearch(x, f, c, self.modg, self.modJ, mustRound)
					d = self.doModelSearch(x, f, c, self.modg, self.modJ, mustRound)
					
					# Do we have a step
					if d is not None:
						# Snap to boundary
						if self.boundSnap:
							xt,a = self.restoreFeasibility(x, d, self.H, self.modg, self.modG, self.modh, True, mustRound)
						else:
							if mustRound:
								xt = x+self.gridRestrain(d)
							else:
								xt = x+d
							a = 1.0
						
						# If xt after rounding is too close to x QP search fails
						if (np.abs(xt-x)<self.mesh/2).all(): 
							pass
						else:
							# Evaluate
							ft,ct=self.funcon(xt)
			
							# Add to list if function has finite value
							if self.model and np.isfinite(ft):
								self.appendPoint(xt, ft, ct)
			
							# New better point if QP succeeded, constraints are not violated, and f is lower
							if (self.constraintViolation(ct)<=0).all() and ft<f:
								x=xt
								f=ft
								c=ct
								iterationSuccess=True
								stepCut = stepCut or (a<1.0)
								self.nqpok+=1
								
								if self.speculativeModelSearch:
									trySpeculative=True
								 
								if self.debug:
									DbgMsgOut("MADSOPT", "QP successfull, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			
			
			# Poll if search failed
			if not iterationSuccess:
				# Generate poll steps
				if self.meshExp==self.minMeshExp:
					# Get steps generated with alternate generator
					steps=self.minMeshSteps
					
					# This resets the main generator so that its state becomes identical to
					# that of the alternate generator whenever mesh size decreases or becomes 
					# same as the smallest observed mesh size. 
					if self.sequenceReset:
						# Skip bmDim+(maxMeshExp-minMeshExp)+1 values
						# This makes the sequence generators behave like in OrthoMADS. 
						
						# Reset Halton
						if self.generator==0:
							self.halton=ghalton.Halton(self.bmDim)
							self.halton.get(self.bmDim+(self.maxMeshExp-self.minMeshExp)+1)
						
						# Reset random generator
						self.gen.set_state(self.genAlt.get_state())
						
						# Reset Sobol generator
						self.sobol.set_state(self.sobolAlt.get_state())
						
						# Reset big Sobol generator
						if self.unifmat==5:
							self.bsobol.set_state(self.bsobolAlt.get_state())
				else:
					steps=self.generatePollSteps()
				
				# Order poll steps
				if self.align: 
					if self.generator==2 and self.protoset==0:
						# UniMADS n+1
						# n+1 steps can be odered as is
						if self.model and self.modelOrdering and haveModel:
							# Model ordering
							steps=self.modelOrderSteps(steps, self.H, self.modg, self.modG, self.modh, reverse=True)
						elif self.pGood is not None:
							# Last successfull direction based ordering
							steps=self.orderSteps(steps, self.pGood)
					else:
						# 2n must be first decomposed into a linear basis by taking, 
						# every other step, ordered, and then reassembled
						steps1=None
						if self.model and self.modelOrdering and haveModel:
							# Model ordering
							steps1=self.modelOrderSteps(steps[:,::2], self.H, self.modg, self.modG, self.modh, reverse=True)
						elif self.pGood is not None: 
							# Last successfull direction based ordering
							steps1=self.orderSteps(steps[:,::2], self.pGood, reverse=True)
						if steps1 is not None:
							steps=np.zeros((self.ndim, self.ndim*2))
							steps[:,0::2]=steps1
							steps[:,1::2]=-steps1
				
				# Initialize function and constraint value storage
				evaluated=np.zeros(steps.shape[1])
				fevaluated=np.zeros(steps.shape[1])
				cevaluated=np.zeros((self.nc, steps.shape[1]))
				
				# Poll
				pollSuccess=False
				for ii in range(steps.shape[1]):
					if self.boundSnap:
						xt,a = self.restoreFeasibility(x, steps[:,ii]*self.scaling, None, None, None, None, True, mustRound)
					else:
						# Steps are already rounded
						xt=x+steps[:,ii]*self.scaling
						a=1.0
					
					if (steps[:,ii]**2).sum()**0.5<self.step*1e-6:
						print steps[:,ii], self.step
						raise Exception, "zero"
					
					# Skip evaluation (step was cut to the origin)
					if np.abs(xt-x).max()<self.mesh/2:
						ft=f
						ct=c
					else:
						ft,ct=self.funcon(xt)
						
						# Check if ft is finite
						if np.isfinite(ft):
							# Append to point set
							if self.model:
								self.appendPoint(xt, ft, ct)
							
							# Do not consider cut steps in Hessian update
							if a==1.0:
								evaluated[ii]=1
								fevaluated[ii]=ft
								if self.nc>0:
									cevaluated[:,ii]=ct
						
						# Hessian update
						if (
							self.model and 
							not (self.generator==2 and self.protoset==0) and 
							(ii%2==1)
						): 
							# Second directional derivative based update
							# 2n steps, even +, odd -
							if evaluated[ii-1] and evaluated[ii]: 
								self.updateH(x0=x, d=steps[:,ii-1]*self.scaling, 
									f0=f, fp=fevaluated[ii-1], fn=fevaluated[ii], 
									ap=1.0, an=-1.0
								)
						
						# Check for constraint violation
						if (self.constraintViolation(ct)!=0).any():
							ft=np.Inf
						
					# Check for improvement
					if ft<f:
						x=xt
						f=ft
						c=ct
						pollSuccess=True
						iterationSuccess=True
						stepCut = stepCut or (a<1.0)
						trySpeculative=True
						if self.greedy:
							break
					
					# Exit if stopping condition satisfied
					if self.stop:
						break
				
				# Successfull poll step, perform speculative search
				if pollSuccess:
					if self.debug:
						DbgMsgOut("MADSOPT", "Poll successfull")
				else: 
					if self.debug:
						DbgMsgOut("MADSOPT", "Poll failed")
						
				# Exit if stopping condition satisfied
				if self.stop:
					if self.debug:
						DbgMsgOut("MADSOPT", "Iteration i="+str(self.niter)+": stopping condition satisfied.")
					break
				
			# Speculative search
			if trySpeculative and not stepCut:
				# Remember the best point at the beginning of speculative search
				x0=x.copy()
				f0=f
				
				# Speculative search in direction (x0-xold) from x0
				scale=1
				ii=0
				doptimist=(x0-xold)
				while not self.stop and ii<self.speculativeSteps:
					# Calculate step
					delta=scale*doptimist
					
					# Snap to boundary
					if self.boundSnap:
						xt,a = self.restoreFeasibility(x0, delta, None, None, None, None, True, mustRound)
					else:
						# Step is already rounded (i.e. it was a QP search or poll step)
						xt=x0+delta
						a=1.0
					
					# Was step cut back so much we do not move from x0? 
					if np.abs(xt-x0).max()<self.mesh/2:
						# Skip evaluation, stop speculative search
						break
					
					# Evaluate
					ft,ct=self.funcon(xt)
					
					# Store if function value is finite
					if np.isfinite(ft):
						if self.model:
							self.appendPoint(xt, ft, ct)
					
						# Second directional derivative based update
						# Cannot be applied if the step was cut
						# d = (x0-xold)
						#
						# n        0        p
						# x0-d     x0       x0+scale*d
						# fn=fold  f0       fp=ft
						# an=-1    0        ap=scale
						if self.model and a==1.0: 
							self.updateH(
								x0=x0, d=doptimist, 
								fn=fold, f0=f0, fp=ft, 
								an=-1.0, ap=scale
							)
					
					# Check for constraint violation
					if (self.constraintViolation(ct)!=0).any():
						# Stop immediately
						break
					
					# Improvement
					if ft<f:
						x=xt
						f=ft
						c=ct
						scale*=2
						iterationSuccess=True
						stepCut = stepCut or (a<1.0)
						if self.debug:
							DbgMsgOut("MADSOPT", "Speculative step successfull")
					else:
						# Stop on failure
						break
					
					# If the step was cut, stop speculative search
					if a<1.0:
						break
					
					# Count speculative steps
					ii+=1
			
			
			# Update last direction of success
			if f<self.fbestold: 
				self.pGood=x-self.xbestold
				self.xbestold=x.copy()
				self.fbestold=f
			
			# Update step size
			mustRound=True
			
			if iterationSuccess:
				if not stepCut:
					self.meshExp+=1
					self.newMeshStep()
					
					if self.debug:
						DbgMsgOut("MADSOPT", "Mesh coarsened, mesh=%.1e step=%.1e" % (self.mesh, self.step))
				else:
					if self.debug:
						DbgMsgOut("MADSOPT", "Mesh unchanged, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			else:
				# Adjust mesh and step size
				self.meshExp-=1
				self.newMeshStep()
				
				# Smallest mesh size update 
				if self.meshExp<self.minMeshExp:
					# New minimal mesh basis 
					self.minMeshExp=self.meshExp
					self.minMeshSteps=self.generatePollSteps(reduction=True)
					mustRound=self.roundOnFinestMeshEntry
					
					if self.debug:
						DbgMsgOut("MADSOPT", "Finest mesh yet, mesh=%.1e step=%.1e" % (self.mesh, self.step))
				else:
					if self.debug:
						DbgMsgOut("MADSOPT", "Mesh refined, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			
			# Print progress of Hessian approximation
			# print "%.1e" % ((self.hfunc(x)-self.H)**2).sum()**0.5
			
		if self.debug:
			DbgMsgOut("MADSOPT", "Search finished.")
		
		# print "qp", self.nqpok, "/", self.nqp, 