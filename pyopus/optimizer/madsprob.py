"""
.. inheritance-diagram:: pyopus.optimizer.madsprob
    :parts: 1
	
** Optimization test functions from papers on MADS. 
(PyOPUS subsystem name: MADSPROB)**

All test functions in this module are maps from :math:`R` to :math:`R^n`. 

The *nc* nonlinear constraints are of the form

.. math::
  cl \\leq c(x) \\leq ch
  
Beside linear constraints a problem can also have bounds of the form

.. math::
  xl \\leq x \\leq xh
  
Values -1e20 and 1e20 in *cl*, *ch*, *xl*, and *xh* indicate infinity 

This module is independent of PyOPUS, meaning that it can be taken as is 
and used as a module in some other package. 
"""

import numpy as np
import mgh

try:
	from ..misc.debug import DbgMsg
except:
	def DbgMsg(x, y):
		return x+": "+y

__all__ = [ 
	'THINDOM', 
	'CRESCENT', 
	'DISK', 
	'G2', 
	'B250', 
	'B500', 
]

class MADSPROB(object):
	"""
	Base class for the test functions 
	
	The fesible initial point can be obtained from the :attr:`initial` member. 
	The infeasible initial point is in the :attr:`initialinf` member. If any of 
	these two points is not given, it is set to ``None``. 
	
	The full name of the problem is in the :attr:`name` member. The :attr:`n` 
	member holds the dimension of the problem. :attr:`nc` is the number of 
	nonlinear constraints. 
	
	The best known minimum value of the function is in the :attr:`fmin` member. 
	If this value is unknown it is set to ``None``. 
	
	Objects of this class are callable. The calling convention is 
	
	``object(x, gradients)``
	
	where *x* is the input values vector and *gradients* is a boolean flag 
	specifying whether the gradients should be evaluated. The values of the 
	auxiliary functions and their gradients are stored in the :attr:`fi` and 
	:attr:`J` members. The values of the cobnstraints and the corresponding 
	Jacobian are stored in the :attr:`ci` and :attr:`J` members. 
	
	This creates an instance of the CRESCENT function and evaluates the 
	function and the constraints along with the gradient and the constraint 
	Jacobian at the feasible initial point:: 
	  
	  from pyopus.optimizer.madsprob import CRESCENT
	  cr=CRESCENT(n=10)
	  (f, g, c, Jc)=cr.fgcjc(cr.initial)
	"""
	name=None
	"The name of the test function"
	
	def __init__(self, n, m=1, nc=0):
		self.n=n
		self.nc=nc
		self.initial=None
		self.initialinf=None
		self.fmin=None
		
		# No bounds by default
		self.xl=ones(n)*-1e20
		self.xh=ones(n)*1e20
		
		# Equality constraint of the form =0 by default
		self.cl=zeros(n)
		self.ch=zeros(n)
		
		self.fi=zeros(m)
		self.J=zeros([m,n])
		self.ci=zeros(nc)
		self.Jc=zeros([nc,n])
		
	def __call__(self, x, gradients=False):
		self.fi=None
		self.ci=None
		if gradients:
			self.J=None
			self.Jc=None
	
	def freductor(self):
		# Return the first auxiliary function by default
		return self.fi[0]*1.0
			
	def greductor(self):
		# Return the gradient of the first auxiliary function by default
		return self.J[0,:]*1.0
		
	def f(self, x):
		"""
		Returns the value of the test function at *x*. 
		"""
		self(x)
		return self.freductor()
		
	def g(self, x):
		"""
		Returns the value of the gradient at *x*. 
		"""
		self(x, True)
		return self.greductor()
	
	def fg(self, x):
		"""
		Returns a tuple of the form (*f*, *g*) where *f* is the function value 
		at *x* and *g* is the corresponding value of the function's gradient. 
		"""
		self(x, True)
		return self.freductor(), self.greductor()

	def fc(self, x):
		"""
		Returns the value of the function and the constraints at *x*. 
		"""
		self(x)
		return self.freductor(), self.ci*1.0
		
	def fgcjc(self, x):
		"""
		Returns the value of the function, the gradient, the constraints, and 
		the constraint Jacobian at *x*. 
		"""
		self(x, True)
		return self.freductor(), self.greductor(), self.ci*1.0, self.Jc*1.0
	
	
class THINDOM(MADSPROB):
	"""
	THINDOM test function (n=2, nc=2). 
	
	Published as the first problem in section 4.1 of 
	
	Audet C., Dennis jr. J.E., A progressive barrier for derivative-free 
	nonlinear programming, SIAM Journal on Optimization, 20 (2009), 
	pp. 445-472. 
	
	See the :class:`MADSPROB` class for more details. 
	"""
	name="THINDOM"
	
	def __init__(self):
		MADSPROB.__init__(self, n=2, nc=2)
		self.initial=np.array([0.0, 0])
		
		self.initialinf=np.array([0.0, -10])
		
		self.fmin=0.08098
		
		self.cl[0]=-1e20
		self.ch[0]=0.0
		
		self.cl[0]=0
		self.ch[0]=1e20
		
	def __call__(self, x, gradient=False):
		self.fi[0]=((x[0]-20)**2+(x[1]-1)**2)**0.5
		
		self.ci[0]=np.sin(x[0])-0.1-x[1]
		self.ci[1]=np.sin(x[0])-x[1]
		
		if gradient:
			self.J[0,0]=(x[0]-20)/self.fi[0]
			self.J[0,1]=(x[1]-1)/self.fi[0]
			
			self.Jc[0,0]=np.cos(x[0])
			self.Jc[0,1]=-1.0
			
			self.Jc[1,0]=np.cos(x[0])
			self.Jc[1,1]=-1.0
	
class CRESCENT(MADSPROB):
	"""
	CRESCENT test function (n=arbitrary, nc=2). 
	
	Published as the first problem in section 4.3 of 
	
	Audet C., Dennis jr. J.E., A progressive barrier for derivative-free 
	nonlinear programming, SIAM Journal on Optimization, 20 (2009), 
	pp. 445-472. 
	
	See the :class:`MADSPROB` class for more details. 
	"""
	name="CRESCENT"
	
	def __init__(self, n=10):
		MADSPROB.__init__(self, n=n, nc=2)
		self.initial=np.zeros(n)
		self.initial[0]=n
		
		self.initialinf=np.zeros(n)
		self.initialinf[0]=n
		self.initialinf[-1]=-n
		
		self.fmin=1.0-n
		
		self.cl[0]=-1e20
		self.ch[0]=0.0
		
		self.cl[1]=0.0
		self.ch[1]=1e20
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[-1]
		
		self.ci[0]=((x-1.0)**2).sum()-self.n**2
		self.ci[1]=((x+1.0)**2).sum()-self.n**2
		
		# One row contains derivatives wrt n dimensions (has n columns)
		# There is one row per component (m or nc in total)
		if gradient:
			self.J[:,:]=0.0
			self.J[0,-1]=1.0
			
			self.Jc[0,:]=2*(x-1.0)
			self.Jc[0,1]=2*(x+1.0)

class DISK(MADSPROB):
	"""
	DISK test function (n=arbitrary, nc=1). 
	
	Published as the first problem in section 4.2 of 
	
	Audet C., Dennis jr. J.E., A progressive barrier for derivative-free 
	nonlinear programming, SIAM Journal on Optimization, 20 (2009), 
	pp. 445-472. 
	
	See the :class:`MADSPROB` class for more details. 
	"""
	name="DISK"
	
	def __init__(self, n=10):
		MADSPROB.__init__(self, n=n, nc=1)
		self.initial=np.zeros(n)
		
		self.initialinf=np.ones(n)*2
		
		self.fmin=-3**0.5*n
		
		self.cl[0]=-1e20
		self.ch[0]=0.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x.sum()
		
		self.ci[0]=(x**2).sum()-3*self.n
		
		if gradient:
			self.J[0,:]=1.0
			
			self.Jc[0,:]=2*x

class G2(MADSPROB):
	"""
	G2 test function (n=arbitrary, nc=1). 
	
	Published as problem A in section 5.2 of 
	
	Audet C., Dennis jr. J.E., Le Digabel S., Parallel space decomposition of 
	the mesh adaptive direct search algorithm, SIAM Journal on Optimization, 
	19 (2008), pp. 1150-1170. 
	
	See the :class:`MADSPROB` class for more details. 
	"""
	name="G2"
	
	def __init__(self, n=10):
		MADSPROB.__init__(self, n=n, nc=2)
		self.initial=np.ones(n)*5
		
		self.initialinf=None
		
		if n==10:
			self.fmin=-0.803619
		
		self.xl[:]=0.0
		self.xh[:]=10.0
		
		self.cl[0]=-1e20
		self.ch[0]=0.0
		
		self.cl[1]=-1e20
		self.ch[1]=0.0
		
	def __call__(self, x, gradient=False):
		ii=np.arange(self.n)
		cv=np.cos(x)
		den2=((ii+1)*x**2).sum()
		
		self.fi[0]=((cv**4).sum()-2*(cv**2).prod())/den2**0.5
		
		self.ci[0]=-x.prod()+0.75
		self.ci[1]=x.sum()-7.5*self.n
		
		if gradient:
			for i in ii:
				self.J[0,i]=(
					(
						4*np.cos(x[i])**3*(-np.sin(x[i]))
						-2*cv*cv[:i].prod()*cv[i+1:].prod()*(-np.sin(x[i]))
					)/den2**0.5
					-(
						((cv**4).sum()-2*(cv**2).prod())/den2*
						0.5/den2**0.5*(i+1)*x[i]*2
					)
				)
					
				self.Jc[0,i]=-x[:i].prod()*x[i+1:].prod()
			
			self.Jc[1,:]=1.0
			
	def freductor(self):
		if self.fi[0]<0:
			return self.fi[0]
		else:
			return -self.fi[0]
			
	def greductor(self):
		if self.fi[0]<0
			return self.J[0,:]*1.0
		else:
			return -self.J[0,:]*1.0

class B250(MADSPROB):
	"""
	B250 test function (n=60, nc=1). 
	
	Mentioned as problem B in section 5.2 of 
	
	Audet C., Dennis jr. J.E., Le Digabel S., Parallel space decomposition of 
	the mesh adaptive direct search algorithm, SIAM Journal on Optimization, 
	19 (2008), pp. 1150-1170. 
	
	Rewritten from C++ source obtained from the NOMAD test problems collection. 
	
	See the :class:`MADSPROB` class for more details. 
	"""
	name="B250"
	
	def __init__(self):
		MADSPROB.__init__(self, n=60, nc=1)
		self.initial=np.array([
			0.25,
			0.85,
			0.25,
			0.85,
			0.25,
			0.85,
			0.25,
			-0.35,
			0.85,
			0.25,
			0.85,
			0.85,
			-0.35,
			-0.35,
			0.25,
			0.825,
			0.125,
			0.825,
			0.825,
			0.125,
			0.825,
			0.825,
			0.825,
			-0.575,
			-0.575,
			0.825,
			0.125,
			0.825,
			0.125,
			0.125,
			0.125,
			0.125,
			0.125,
			0.125,
			-0.575,
			0.125,
			0.825,
			0.125,
			-0.575,
			0.825,
			-0.575,
			0.825,
			0.825,
			0.125,
			0.825,
			0.9,
			1.78,
			0.9,
			0.02,
			0.9,
			0.9,
			0.9,
			0.02,
			0.9,
			0.9,
			0.9,
			0.9,
			0.02,
			0.9,
			1.78
		])
		
		self.initialinf=None
		
		self.xl[:15]=-0.5
		self.xh[:15]=1.0
		
		self.xl[15:45]=-0.75
		self.xh[15:45]=1.0
		
		self.xl[45:]=-0.2
		self.xh[45:]=2.0
		
		self.cl=0.0
		self.ch=1e20
		
		self.func1=mgh.PenaltyII(n=15)
		self.func2=mgh.Trigonometric(n=30)
		self.func3=mgh.BrownAlmostLinear(n=15)
		
		self.func4=mgh.BroydenBanded(n=15)
		self.func5=mgh.BroydenTridiagonal(n=30)
		self.func6=mgh.DiscreteBoundaryValue(n=15)
		
	def __call__(self, x, gradient=False):
		self.func1(x[:15], gradient)
		self.func2(x[15:45], gradient)
		self.func3(x[45:], gradient)
		
		self.func4(x[:15], gradient)
		self.func5(x[15:45], gradient)
		self.func6(x[45:], gradient)
		
		self.fi[0]=(
			(self.func1.fi**2).sum()
			+(self.func2.fi**2).sum()
			+(self.func3.fi**2).sum()
			-(self.func4.fi**2).sum()
			-(self.func5.fi**2).sum()
			-(self.func6.fi**2).sum()
		)
		
		self.ci[0]=-(
			(self.func4.fi**2).sum()
			+(self.func5.fi**2).sum()
			+(self.func6.fi**2).sum()
		)+250
		
		if gradient:
			self.J[0,:15]=2*dot(self.func1.J.T, self.func1.fi)
			self.J[0,15:45]=2*dot(self.func2.J.T, self.func2.fi)
			self.J[0,45:]=2*dot(self.func3.J.T, self.func3.fi)
			
			self.Jc[0,:15]=-2*dot(self.func4.J.T, self.func4.fi)
			self.Jc[0,15:45]=-2*dot(self.func5.J.T, self.func5.fi)
			self.Jc[0,45:]=-2*dot(self.func6.J.T, self.func6.fi)
			
class B500(B250):
	"""
	B500 test function (n=60, nc=1). 
	
	Mentioned as problem B in section 5.2 of 
	
	Audet C., Dennis jr. J.E., Le Digabel S., Parallel space decomposition of 
	the mesh adaptive direct search algorithm, SIAM Journal on Optimization, 
	19 (2008), pp. 1150-1170. 
	
	Rewritten from C++ source obtained from the NOMAD test problems collection. 
	
	See the :class:`MADSPROB` class for more details. 
	"""
	name="B500"
	
	def __init__(self):
		B250.__init__(self)
		self.initial=np.array([
			0.2500000000000000000000000, 0.2500000000000000000000000,
			-0.0500000000000000000108420 -0.0500000000000000000108420,
			0.8500000000000000000216840 -0.3500000000000000000216840,
			0.8500000000000000000216840 0.5500000000000000000108420,
			1.0000000000000000000000000 -0.3500000000000000000216840,
			1.0000000000000000000000000 -0.0500000000000000000108420,
			0.8500000000000000000216840 -0.3500000000000000000216840,
			-0.0500000000000000000108420 -0.5749999999999999999891580,
			-0.2249999999999999999945790 -0.7500000000000000000000000,
			0.8249999999999999999891580 -0.5749999999999999999891580,
			0.4749999999999999999945790 -0.7500000000000000000000000,
			1.0000000000000000000000000 0.8249999999999999999891580,
			-0.2249999999999999999945790 -0.7500000000000000000000000,
			0.8249999999999999999891580 -0.2249999999999999999945790,
			0.4749999999999999999945790 -0.2249999999999999999945790,
			-0.7500000000000000000000000 0.4749999999999999999945790,
			-0.2249999999999999999945790 0.8249999999999999999891580,
			-0.2249999999999999999945790 -0.2249999999999999999945790,
			-0.2249999999999999999945790 0.4749999999999999999945790,
			0.4749999999999999999945790 0.1250000000000000000000000,
			-0.2249999999999999999945790 0.4749999999999999999945790,
			0.8249999999999999999891580 0.4749999999999999999945790,
			1.0000000000000000000000000 0.8999999999999999999783160,
			-0.2000000000000000000433681 1.7799999999999999999739791,
			0.8999999999999999999783160 -0.2000000000000000000433681,
			1.7799999999999999999739791 1.3400000000000000000303577,
			0.0199999999999999999284427 1.7799999999999999999739791,
			-0.2000000000000000000433681 1.7799999999999999999739791,
			0.4599999999999999999533793 0.8999999999999999999783160,
			1.3400000000000000000303577 0.4599999999999999999533793
		])
		
	def __call__(self, x, gradient=False):
		B250.__call__(self, x, gradient)
		self.ci[0]+=250
			
MADSPROBsuite=[
	# Nonlinearly constrained problems
	THINDOM, 
	CRESCENT, 
	DISK, 
	G2,	# nonsmooth objective 
	B250,  
	B500,  
]
"""
A list holding references to all function classes in this module. 
"""

