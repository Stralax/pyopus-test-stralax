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
					align=False, 
					progressiveBarrier=False, greedy=True, optimist=2, 
		):
		ConstrainedOptimizer.__init__(
			self, function, xlo, xhi, constraints, clo, chi, fc=fc, 
			debug=debug, fstop=fstop, maxiter=maxiter, nanBarrier=True
		)
		
		if progressiveBarrier is True:
			raise Exception, DbgMsg("MADSOPT", "Progressive barrier not implemented.")
			
		self.extremeBarrierBox=True
		self.extremeBarrier=not progressiveBarrier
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
		self.optimist=optimist    # 0 = no, 1 = one step (OrthoMADS), 2 = many steps
		self.greedy=greedy        # default = True
		
		# OrthoMADS
		# generator=0, sequenceReset=True, qraugment=*, unifmat=*, protoset=*, rounding=*
		
		self.align=align # True=align with last success direction
		self.scaling=scaling
		self.meshBase=meshBase
		self.stepBase=stepBase
		
		# Stopping condition (poll step size)
		self.stopStep=stopStep
		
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
		
		self.pGood=None
		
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
	
	def orderSteps(self, p, refDir):
		"""
		Orders the steps in ascending angle order with respect to refDir. 
		"""
		rn=(refDir**2).sum()**0.5
		pn=(p**2).sum(axis=0)**0.5
		c=np.dot(p.T, refDir.reshape((self.ndim,1))).reshape((p.shape[1]))/rn/pn
		c=np.where(c>1,1,c)
		c=np.where(c<-1,-1,c)
		angle=np.arccos(c)
		ii=np.argsort(angle)
		psort=p[:,ii]
		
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
				tmp=self.gridRestrain(p[:,ii], avoidOrigin=True)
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
			self.mesh=self.meshBase**self.meshExp
			if self.mesh>1.0:
				self.mesh=1.0
			# Round gamma up, bound below by 1
			gamma=np.ceil(gamma)
			if gamma<1.0:
				gamma=1.0
			gamma=gamma+1
			self.mesh/=gamma
			self.step=self.stepBase**self.meshExp
			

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
			if self.extremeBarrier and (self.constraintViolation(c)!=0).any():
				raise Exception, DbgMsg("MADS", "Initial point not feasible.")
			
		# Current point
		x=self.x.copy()
		f=self.f
		
		# Main loop
		while not self.stop:
			pGood=np.zeros(self.ndim)
			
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
					# Skip bmDim+(maxMeshExp-minMeshExp)+1 values
					# This makes the sequence generators behave like in OrthoMADS. 
					
					# Reset Halton
					if self.generator==0:
						self.halton=ghalton.Halton(self.bmDim)
						# self.halton.get(self.bmDim+(self.maxMeshExp-self.minMeshExp)+1)
						self.halton.get(self.bmDim+(0-self.minMeshExp)+1)
					# Reset random generator
					self.gen.set_state(self.genAlt.get_state())
					
					# Reset Sobol generator
					self.sobol.set_state(self.sobolAlt.get_state())
					
					# Reset big Sobol generator
					if self.unifmat==5:
						self.bsobol.set_state(self.bsobolAlt.get_state())
			else:
				steps=self.generatePollSteps()
			
			# Poll
			failed=True
			forigin=f.copy()
			
			if self.pGood is not None and self.align:
				steps=self.orderSteps(steps, self.pGood)
			
			for ii in range(steps.shape[1]):
				xt=x+steps[:,ii]*self.scaling
				
				if (steps[:,ii]**2).sum()**0.5<self.step*1e-6:
					print steps[:,ii], self.step
					raise Exception, "zero"
				
				ft,ct=self.funcon(xt)
				if self.extremeBarrier and (self.constraintViolation(ct)!=0).any():
					ft=np.Inf
				
				# Check for improvement
				if ft<f:
					x=xt
					f=ft
					failed=False
					pGood+=steps[:,ii]*self.scaling
					self.pGood=pGood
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
					if self.extremeBarrier and (self.constraintViolation(ct)!=0).any():
						ft=np.Inf
					
					if ft<f:
						x=xt
						f=ft
						scale*=2
						pGood+=delta
						self.pGood=pGood
					else:
						break
					
					# OrthoMADS optimist strategy (one step)
					if self.optimist==1:
						break
				
				# Adjust mesh and step size
				self.meshExp+=1
				self.newMeshStep()
				
				if self.debug:
					DbgMsgOut("MADSOPT", "Poll successfull, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			else:
				# Failed poll step
				# Adjust mesh and step size
				self.meshExp-=1
				self.newMeshStep()
				
				# Smallest mesh size update 
				if self.meshExp<self.minMeshExp:
					# New minimal mesh basis 
					self.minMeshExp=self.meshExp
					self.minMeshSteps=self.generatePollSteps(reduction=True)

				if self.debug:
					DbgMsgOut("MADSOPT", "Poll failed, mesh=%.1e step=%.1e" % (self.mesh, self.step))
			
			# Print progress of Hessian approximation
			# print "%.1e" % ((self.hfunc(x)-self.H)**2).sum()**0.5
			
		if self.debug:
			DbgMsgOut("MADSOPT", "Search finished.")
		
		