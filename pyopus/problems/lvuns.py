"""
.. inheritance-diagram:: pyopus.problems.lvuns
    :parts: 1
	
** Nonsmooth unconstrained optimization test functions by Luksan and Vlcek 
(PyOPUS subsystem name: LVUNS)**

All test functions in this module are maps from :math:`R` to :math:`R^n`. 
Gradients are valid only where the functions are smooth (continuously 
differentiable). 

This module is independent of PyOPUS, meaning that it can be taken as is 
and used as a module in some other package. It depends only on the cpi module. 

The functions were published as a test suite in 

Luksan L., Vlcek J.: Test Problems for Nonsmooth Unconstrained and Linearly 
Constrained Optimization, Technical report V-798, ICS AS CR, Prague, 2000. 
"""

import numpy as np
from cpi import CPI, MemberWrapper
try:
	from ..misc.debug import DbgMsg
except:
	def DbgMsg(x, y):
		return x+": "+y

__all__ = [ 
	'LVUNS', 
	'Rosenbrock', 
	'Crescent', 
	'CB2', 
	'CB3', 
	'DEM', 
	'QL', 
	'LQ', 
	'Mifflin1', 
	'Mifflin2', 
	'Wolfe', 
	'RosenSuzuki', 
	'Shor', 
	'Colville1', 
	'HS78', 
	'ElAttar', 
	#
	'Goffin', 
	'MXHILB', 
	'L1HILB', 
	'Shell Dual'
]

class LVUNS(CPI):
	"""
	Base class for the test functions 
	
	The initial point can be obtained from the :attr:`initial` member. The full 
	name of the problem is in the :attr:`name` member. The :attr:`n` member
	holds the dimension of the problem. The best known minimum value of 
	the function is in the :attr:`fmin` member. 
	
	To create an instance of the Rosenbrock function and evaluate the function 
	and the gradient at the initial point one should:: 
	  
	  from pyopus.optimizer.lvuns import Rosenbrock
	  rb=Rosenbrock()
	  (f, g)=rb.fg(rb.initial)
	"""
	name=None
	"The name of the test function"
	
	def __init__(self, n, m):
		self.n=n
		self.m=m
		self.initial=None
		self.fmin=None
		
		self.fi=np.zeros(m)
		self.J=np.zeros([m,n])
		# Index of the function with maximal (absolute) value
		self.findex=None
		
	def __call__(self, x, gradients=False):
		self.fi=None
		if gradients:
			self.J=None
			
	def freductor(self):
		return None
			
	def greductor(self):
		return None
		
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
	
	def cpi(self):
		"""
		Returns the common problem interface. 
		
		Gradient is not supported because it is untested at this time. 
		Anyway it is valid only where the functions are smooth. 
		
		xmin is also not available. 
		
		See the :class:`CPI` class for more information. 
		"""
		itf=self.prepareCPI(self.n, m=0)
		itf['name']=self.name
		itf['x0']=self.initial
		itf['f']=MemberWrapper(self, 'f')
		
		# Gradient is not supported
		# itf['g']=MemberWrapper(self, 'g')
		
		if 'fmin' in self.__dict__:
			itf['fmin']=self.fmin
		
		return self.fixBounds(itf)

class Rosenbrock(LVUNS):
	"""
	Rosenbrock test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Rosenbrock"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 1)
		self.initial=np.array([-1.2,1.0])
		self.fmin=0.0
		
	def __call__(self, x, gradient=False):
		raise Exception, DbgMsg("LVUNS", "This class is not callable.")
	
	def f(self, x):
		return 100.0*(x[1]-x[0]**2)**2+(1-x[0])**2
		
	def g(self, x):
		return np.array([
			100.0*(x[1]-x[0]**2)*2.0*(-2.0)*x[0]+(1-x[0])*(-2.0), 
			100.0*(x[1]-x[0]**2)*2.0
		])
	
	def fg(self, x):
		"""
		Returns a tuple of the form (*f*, *g*) where *f* is the function value 
		at *x* and *g* is the corresponding value of the function's gradient. 
		"""
		return self.f(), self.g()
		
class Crescent(LVUNS):
	"""
	Crescent test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Crescent"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 2)
		self.initial=np.array([-1.5,2.0])
		self.fmin=0.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[0]**2+(x[1]-1.0)**2+x[1]-1.0
		self.fi[1]=-x[0]**2-(x[1]-1.0)**2+x[1]+1.0
		
		if gradient:
			self.J[0,0]=2.0*x[0]
			self.J[0,1]=(x[1]-1.0)*2.0+1.0
			
			self.J[1,0]=-2.0*x[0]
			self.J[1,1]=-(x[1]-1.0)*2.0-1.0
	
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0

class CB2(LVUNS):
	"""
	CB2 test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="CB2"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 3)
		self.initial=np.array([1.0,-0.1])
		self.fmin=1.9522245
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[0]**2+x[1]**4
		self.fi[1]=(2.0-x[0])**2+(2.0-x[1])**2
		self.fi[2]=2.0*np.exp(-x[0]+x[1])
		
		if gradient:
			self.J[0,0]=2.0*x[0]
			self.J[0,1]=4.0*x[1]**3
			
			self.J[1,0]=-2.0*(2.0-x[0])
			self.J[1,1]=-2.0*(2.0-x[1])
			
			self.J[2,0]=-2.0*np.exp(-x[0]+x[1])
			self.J[2,1]=2.0*np.exp(-x[0]+x[1])
			
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0

class CB3(LVUNS):
	"""
	CB3 test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="CB3"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 3)
		self.initial=np.array([2.0, 2])
		self.fmin=2.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[0]**4+x[1]**2
		self.fi[1]=(2.0-x[0])**2+(2.0-x[1])**2
		self.fi[2]=2.0*np.exp(-x[0]+x[1])
		
		if gradient:
			self.J[0,0]=4.0*x[0]**3
			self.J[0,1]=2.0*x[1]
			
			self.J[1,0]=-2.0*(2.0-x[0])
			self.J[1,1]=-2.0*(2.0-x[1])
			
			self.J[2,0]=-2.0*np.exp(-x[0]+x[1])
			self.J[2,1]=2.0*np.exp(-x[0]+x[1])
			
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0

class DEM(LVUNS):
	"""
	DEM test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="DEM"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 3)
		self.initial=np.array([1.0, 1])
		self.fmin=-3.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=5.0*x[0]+x[1]
		self.fi[1]=-5.0*x[0]+x[1]
		self.fi[2]=x[0]**2+x[1]**2+4.0*x[1]
		
		if gradient:
			self.J[0,0]=5.0
			self.J[0,1]=1.0
			
			self.J[1,0]=-5.0
			self.J[1,1]=1.0
			
			self.J[2,0]=2.0*x[0]
			self.J[2,1]=2.0*x[1]+4.0
			
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0

class QL(LVUNS):
	"""
	QL test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="QL"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 3)
		self.initial=np.array([-1.0, 5])
		self.fmin=7.20
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[0]**2+x[1]**2
		self.fi[1]=x[0]**2+x[1]**2+10.0*(-4*x[0]-x[1]+4.0)
		self.fi[2]=x[0]**2+x[1]**2+10.0*(-x[0]-2.0*x[1]-6.0)
		
		if gradient:
			self.J[0,0]=2.0*x[0]
			self.J[0,1]=2.0*x[1]
			
			self.J[1,0]=2.0*x[0]-40.0
			self.J[1,1]=2.0*x[1]-10.0
			
			self.J[2,0]=2.0*x[0]-10.0
			self.J[2,1]=2.0*x[1]-20.0
			
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0		

class LQ(LVUNS):
	"""
	LQ test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="LQ"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 2)
		self.initial=np.array([-0.5, -0.5])
		self.fmin=-1.4142136
		
	def __call__(self, x, gradient=False):
		self.fi[0]=-x[0]-x[1]
		self.fi[1]=-x[0]-x[1]+(x[0]**2+x[1]**2-1.0)
		
		if gradient:
			self.J[0,0]=-1.0
			self.J[0,1]=-1.0
			
			self.J[1,0]=-1.0+2.0*x[0]
			self.J[1,1]=-1.0+2.0*x[1]
			
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0		

class Mifflin1(LVUNS):
	"""
	Mifflin1 test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Mifflin1"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 2)
		self.initial=np.array([0.8, 0.6])
		self.fmin=-1.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=-x[0]
		self.fi[1]=x[0]**2+x[1]**2-1.0
		
		if gradient:
			self.J[0,0]=-1.0
			self.J[0,1]=0.0
			
			self.J[1,0]=2*x[0]
			self.J[1,1]=2*x[1]
			
	def freductor(self):
		return (
			self.fi[0]
			+np.where(self.fi[1]>0, self.fi[1], 0.0)
		)
	
	def greductor(self):
		return (
			self.J[0,:]
			+np.where(self.fi[1]>0, self.J[1,:], 0.0)
		)

class Mifflin2(LVUNS):
	"""
	Mifflin2 test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Mifflin2"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 2)
		self.initial=np.array([-1.0, -1.0])
		self.fmin=-1.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=-x[0]+2.0*(x[0]**2+x[1]**2-1.0)
		self.fi[1]=1.75*(x[0]**2+x[1]**2-1.0)
		
		if gradient:
			self.J[0,0]=-1.0+2*2.0*x[0]
			self.J[0,1]=2*2.0*x[1]
			
			self.J[1,0]=1.75*2*x[0]
			self.J[1,1]=1.75*2*x[1]
			
	def freductor(self):
		return (
			self.fi[0]
			+np.where(self.fi[1]>0, self.fi[1], -self.fi[1])
		)
	
	def greductor(self):
		return (
			self.J[0,:]
			+np.where(self.fi[1]>0, self.J[1,:], -self.J[1,:])
		)

class Wolfe(LVUNS):
	"""
	Wolfe test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Wolfe"
	
	def __init__(self):
		LVUNS.__init__(self, 2, 3)
		self.initial=np.array([3.0, 2.0])
		self.fmin=-8.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=5*(9*x[0]**2+16*x[1]**2)**0.5
		self.fi[1]=9*x[0]+16*np.abs(x[1])
		self.fi[2]=9*x[0]+16*np.abs(x[1])-x[0]**9
		
		if gradient:
			self.J[0,0]=5*0.5/(9*x[0]**2+16*x[1]**2)**0.5*9.0*x[0]
			self.J[0,1]=5*0.5/(9*x[0]**2+16*x[1]**2)**0.5*16.0*x[1]
			
			self.J[1,0]=9.0
			self.J[1,1]=16.0*np.where(x[1]>=0, 1.0, -1.0)
			
			self.J[2,0]=9.0-9.0*x[0]**8
			self.J[2,1]=16.0*np.where(x[1]>=0, 1.0, -1.0)
			
	def freductor(self):
		if x[0]>=np.abs(x[1]):
			return self.fi[0]
		elif 0<x[0] and x[0]<np.abs(x[1]):
			return self.fi[1]
		else:
			return self.fi[2]
		
	def greductor(self):
		if x[0]>=np.abs(x[1]):
			return self.J[0,:]
		elif 0<x[0] and x[0]<np.abs(x[1]):
			return self.J[1,:]
		else:
			return self.J[2,:]
		
class RosenSuzuki(LVUNS):
	"""
	RosenSuzuki test function (n=2). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="RosenSuzuki"
	
	def __init__(self):
		LVUNS.__init__(self, 4, 4)
		self.initial=np.zeros(4)
		self.fmin=-44.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=-x[0]**2+x[1]**2+2.0*x[2]**2+x[3]**2-5.0*x[0]-5.0*x[1]-21.0*x[2]+7.0*x[3]
		self.fi[1]=(x**2).sum()+x[0]-x[1]+x[2]-x[3]-8.0
		self.si[2]=x[0]**2+2.0*x[1]**2+x[2]**2+2.0*x[3]**2-x[0]-x[3]-10.0
		self.si[3]=x[0]**2+x[1]**2+x[2]**2+2.0*x[3]-x[1]-x[3]-5.0
		
		if gradient:
			self.J[0,:]=np.array([
				2.0*x[0]-5.0, 2.0*x[1]-5.0, 2.0*2*x[2]-21.0, 2.0*x[3]+7.0
			])
			self.J[1,:]=np.array([
				2.0*x[0]+1.0, 2.0*x[1]-1.0, 2.0*x[2]+1.0, 2.0*x[3]-1.0
			])
			self.J[2,:]=np.array([
				2.0*x[0]-1.0, 2.0*2*x[1], 2.0*x[2], 2.0*2*x[3]-1.0
			])
			self.J[2,:]=np.array([
				2.0*x[0]+2.0, 2.0*x[1]-1.0, 2.0*x[2], -1.0
			])
			
	def freductor(self):
		ftmp=np.zeros(4)
		ftmp[0]=self.fi[0]
		ftmp[1]=self.fi[0]+10*self.fi[1]
		ftmp[2]=self.fi[0]+10*self.fi[2]
		ftmp[3]=self.fi[0]+10*self.fi[3]
		
		return ftmp.max()
	
	def greductor(self):
		ftmp=np.zeros(4)
		ftmp[0]=self.fi[0]
		ftmp[1]=self.fi[0]+10*self.fi[1]
		ftmp[2]=self.fi[0]+10*self.fi[2]
		ftmp[3]=self.fi[0]+10*self.fi[3]
		
		ii=np.argmax(ftmp)
		
		J=np.zeros((4,4))
		J[0,:]=self.J[0,:]
		J[1,:]=self.J[0,:]+10*self.J[1,:]
		J[2,:]=self.J[0,:]+10*self.J[2,:]
		J[3,:]=self.J[0,:]+10*self.J[3,:]
		
		return J[ii,:]*1.0

class Shor(LVUNS):
	"""
	Shor test function (n=5). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Shor"
	
	A=np.array([
		[0.0, 0, 0, 0, 0], 
		[2, 1, 1, 1, 3], 
		[1, 2, 1, 1, 2], 
		[1, 4, 1, 2, 2], 
		[3, 2, 1, 0, 1], 
		[0, 2, 1, 0, 1], 
		[1, 1, 1, 1, 1], 
		[1, 0, 1, 2, 1], 
		[0, 0, 2, 1, 0], 
		[1, 1, 2, 0, 0]
	])
	
	b=np.array([1.0, 5, 10, 2, 4, 3, 1.7, 2.5, 6, 3.5])
	
	def __init__(self):
		LVUNS.__init__(self, 5, 10)
		self.initial=np.array([0.0, 0, 0, 0, 1])
		self.fmin=22.600162
		
	def __call__(self, x, gradient=False):
		for ii in range(10):
			self.fi[ii]=self.b[ii]*((x-self.A[ii,:])**2).sum()
		
		if gradient:
			for ii in range(10):
				self.J[ii,:]=self.b[ii]*2*(x-self.A[ii,:])

	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0
		
class Colville1(LVUNS):
	"""
	Colville1 test function (n=5). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Colville1"
	
	A=np.array([
		[-16.0, 2, 0, 1, 0], 
		[0, -2, 0, 4, 2], 
		[-3.5, 0, 2, 0, 0], 
		[0, -2, 0, -4, -1], 
		[0, -9, -2, 1, -2.8], 
		[2, 0, -4, 0, 0], 
		[-1, -1, -1, -1, -1], 
		[-1, -2, -3, -2, -1], 
		[1, 2, 3, 4, 5], 
		[1, 1, 1, 1, 1]
	])
	
	b=np.array([-40.0, -2, -0.25, -4, -4, -1, -40, -60, 5, 1])
	
	C=np.array([
		[30.0, -20, -10, 32, -10], 
		[-20, 39, -6, -31, 32], 
		[-10, -6, 10, -6, -10], 
		[32, -31, -6, 39, -20], 
		[-10, 32, -10, -20, 30]
	])
	
	d=np.array([4.0, 8, 10, 6, 2])
	
	e=np.array([-15.0, -27, -36, -18, -12])
	
	def __init__(self):
		LVUNS.__init__(self, 5, 11)
		self.initial=np.array([0.0, 0, 0, 0, 1])
		self.fmin=-32.348679
		
	def __call__(self, x, gradient=False):
		# First 3 terms
		self.fi[0]=(
			self.d*self.x**3
			+np.dot(x.reshape((1,5)), np.dot(self.C, x.reshape((5,1))))
			+(self.e*x).sum()
		)
		# Arguments to max (inner one)
		self.fi[1:11]=self.b-np.dot(self.A, x.reshape((5,1)))
		
		if gradient:
			self.J[0,:]=self.d*3.0*x**2+np.dot(self.C, x.reshape((5,1))).reshape((5))+self.e
			self.J[1:11,:]=-self.A
			
	def freductor(self):
		ii=np.argmax(self.fi[1:11])
		ftmp=self.fi[1+ii]
		return (
			self.fi[0]
			+np.where(ftmp>0, 50.0*ftmp, 0.0)
		)
	
	def greductor(self):
		ii=np.argmax(self.fi[1:11])
		ftmp=self.fi[1+ii]
		return (
			self.J[0,:]
			+where(ftmp>0, 50.0*self.J[1+ii,:], 0.0)
		)

class HS78(LVUNS):
	"""
	HS78 test function (n=5). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="HS78"
	
	def __init__(self):
		LVUNS.__init__(self, 5, 3)
		self.initial=np.array([-2.0, 1.5, 2.0, -1.0, -1.0])
		self.fmin=-2.9197004
		
	def __call__(self, x, gradient=False):
		# First term of F(x)
		self.fi[0]=x[0]*x[1]*x[2]*x[3]*x[4]
		# fi(x) terms
		self.fi[1]=(x**2).sum()-10.0
		self.fi[2]=x[1]*x[2]-5.0*x[3]*x[4]
		self.fi[3]=x[0]**3+x[1]**3+1.0
		
		if gradient:
			self.J[:,:]=0.0
			
			self.J[0,0]=x[1]*x[2]*x[3]*x[4] 
			self.J[0,1]=x[0]*x[2]*x[3]*x[4] 
			self.J[0,2]=x[0]*x[1]*x[3]*x[4] 
			self.J[0,3]=x[0]*x[1]*x[2]*x[4] 
			self.J[0,4]=x[0]*x[1]*x[2]*x[3] 
			
			self.J[1,:]=x
			
			self.J[2,1]=x[2], 
			self.J[2,2]=x[1], 
			self.J[2,3]=-5.0*x[4], 
			self.J[2,4]=-5.0*x[3]

			self.J[3,0]=3.0*x[0]**2
			self.J[3,1]=3.0*x[1]**2
	
	def freductor(self):
		return (
			self.fi[0]
			+10.0*np.where(self.fi[1]<0, -self.fi[1], self.fi[1])
			+10.0*np.where(self.fi[2]<0, -self.fi[2], self.fi[2])
			+10.0*np.where(self.fi[3]<0, -self.fi[3], self.fi[3])
		)
	
	def greductor(self):
		return (
			self.J[0,:]
			+10.0*np.where(self.fi[1]<0, -self.J[1,:], self.J[1,:])
			+10.0*np.where(self.fi[2]<0, -self.J[2,:], self.J[2,:])
			+10.0*np.where(self.fi[3]<0, -self.J[3,:], self.J[3,:])
		)
	
class ElAttar(LVUNS):
	"""
	ElAttar test function (n=6). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="ElAttar"
	
	def __init__(self):
		LVUNS.__init__(self, 6, 51)
		self.initial=np.array([2.0, 2.0, 7.0, 0.0, -2.0, 1.0])
		self.fmin=0.5598131
		
		self.ti=0.1*np.arange(51)
		self.yi=(
			0.5*np.exp(-self.ti)-np.exp(-2.0*self.ti)+0.5*np.exp(-3.0*self.ti)
			+1.5*np.exp(-1.5*self.ti)*np.sin(7.0*self.ti)+np.exp(-2.5*self.ti)*np.sin(5.0*self.ti)
		)
		
	def __call__(self, x, gradient=False):
		self.fi=(
			x[0]*np.exp(-x[1]*self.ti)*np.cos(x[2]*self.ti+x[3])
			+x[4]*np.exp(-x[5]*self.ti)
			-self.yi
		)
		
		if gradient:
			self.J[:,0]=np.exp(-x[1]*self.ti)*np.cos(x[2]*self.ti+x[3])
			self.J[:,1]=x[0]*np.exp(-x[1]*self.ti)*(-self.ti)*np.cos(x[2]*self.ti+x[3])
			self.J[:,2]=x[0]*np.exp(-x[1]*self.ti)*(-np.sin(x[2]*self.ti+x[3]))*self.ti
			self.J[:,3]=x[0]*np.exp(-x[1]*self.ti)*(-np.sin(x[2]*self.ti+x[3]))
			self.J[:,4]=np.exp(-x[5]*self.ti)
			self.J[:,5]=x[4]*np.exp(-x[5]*self.ti)*(-self.ti)
			
	def freductor(self):
		return np.where(self.fi<0, -self.fi, self.fi).sum()*1.0
	
	def greductor(self):
		sum=np.zeros(self.n)
		for ii in range(self.m):
			if self.fi[ii]<0:
				sum+=-self.J[ii,:]
			else:
				sum+=self.J[ii,:]
		return sum

# TODO
#   Maxquad, Gill, Steiner2, Maxq, Maxl, TR48, 

class Goffin(LVUNS):
	"""
	Goffin test function (n=50). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="Goffin"
	
	def __init__(self):
		LVUNS.__init__(self, 50, 50)
		self.initial=np.arange(1,51)-25.5
		self.fmin=0.0
		
	def __call__(self, x, gradient=False):
		self.fi=50.0*x-x.sum()
		
		if gradient:
			self.J[:,:]=-1.0
			ii=range(50)
			self.J[ii,ii]+=50.0
			
	def freductor(self):
		ii=np.argmax(self.fi)
		return self.fi[ii]*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		return self.J[ii,:]*1.0
			
class MXHILB(LVUNS):
	"""
	MXHILB test function (n=50). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="MXHILB"
	
	def __init__(self):
		LVUNS.__init__(self, 50, 50)
		self.initial=np.ones(50)
		self.fmin=0.0
		
		# Hilbert matrix
		(u,v)=np.meshgrid(range(self.n),range(self.n))
		self.H=1.0/(u+v+1)
		
	def __call__(self, x, gradient=False):
		self.fi=np.dot(self.H, x)
		
		if gradient:
			self.J[:,:]=self.H
			
	def freductor(self):
		ii=np.argmax(np.abs(self.fi))
		return np.abs(self.fi[ii])*1.0
	
	def greductor(self):
		ii=np.argmax(self.fi)
		if self.fi[ii]<0:
			return -self.J[ii,:]*1.0
		else:
			return self.J[ii,:]*1.0

class L1HILB(LVUNS):
	"""
	L1HILB test function (n=50). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="L1HILB"
	
	def __init__(self):
		LVUNS.__init__(self, 50, 50)
		self.initial=np.ones(50)
		self.fmin=0.0
		
		# Hilbert matrix
		(u,v)=np.meshgrid(range(self.n),range(self.n))
		self.H=1.0/(u+v+1)
		
	def __call__(self, x, gradient=False):
		self.fi=np.dot(self.H, x.reshape((50,1)))
		
		if gradient:
			self.J[:,:]=self.H
			
	def freductor(self):
		return np.abs(self.fi).sum()
	
	def greductor(self):
		sgn=np.where(self.fi<0, -1.0, 1.0)
		return np.dot(self.J, sgn.reshape((50,1)))

class ShellDual(LVUNS):
	"""
	ShellDual test function (n=15). 
	
	See the :class:`LVUNS` class for more details. 
	"""
	name="ShellDual"
	
	A=np.array([
		[-16.0, 2, 0, 1, 0], 
		[0, -2, 0, 4, 2], 
		[-3.5, 0, 2, 0, 0], 
		[0, -2, 0, -4, -1], 
		[0, -9, -2, 1, -2.8], 
		[2, 0, -4, 0, 0], 
		[-1, -1, -1, -1, -1], 
		[-1, -2, -3, -2, -1], 
		[1, 2, 3, 4, 5], 
		[1, 1, 1, 1, 1]
	])
	
	b=np.array([-40.0, -2, -0.25, -4, -4, -1, -40, -60, 5, 1])
	
	C=np.array([
		[30.0, -20, -10, 32, -10], 
		[-20, 39, -6, -31, 32], 
		[-10, -6, 10, -6, -10], 
		[32, -31, -6, 39, -20], 
		[-10, 32, -10, -20, 30]
	])
	
	d=np.array([4.0, 8, 10, 6, 2])
	
	e=np.array([-15.0, -27, -36, -18, -12])
	
	def __init__(self):
		LVUNS.__init__(self, 15, 22)
		self.initial=np.ones(15)*1e-4
		self.initial[6]=60.0
		self.fmin=32.348679
		
	def __call__(self, x, gradient=False):
		# Term 1 of F(x)
		self.fi[0]=2.0*(self.d*x[10:]**3).sum()
		# Terms 2 and 3 of F(x)
		self.fi[1]=(
			np.dot(x[10:].reshape((1,5)), np.dot(self.C, x[10:].reshape((5,1))))
			-(self.b*x[:10]).sum()
		)
		# Pi(x) (i=1..5)
		self.fi[2:7]=(
			np.dot(self.A.T, x[:10].reshape((10,1)))
			-2.0*np.dot(self.C, x[10:].reshape((5,1)))
			-3.0*self.d*x[10:]**2-e
		)
		# Qi(x) (i=1..15)
		self.fi[7:22]=x
		
		if gradient:
			self.J[:,:]=0.0
			
			self.J[0,10:]=2.0*self.d*3.0*x[10:]**2
			
			self.J[1,10:]=np.dot(self.C, x[10:].reshape((5,1))).reshape((5))
			self.J[1,:10]=-self.b
			
			self.J[2:7,:10]=self.A.T
			self.J[2:7,10:]=-2.0*self.C-3.0*np.diag(2.0*self.d*x[10:])
			
			self.J[7:22,:]=np.eye(15)
			
	def freductor(self):
		return (
			np.abs(self.fi[0])
			+self.fi[1]
			+100.0*np.where(self.fi[2:7]>0, fi[2:7], 0.0)
			-100.0*np.where(self.fi[7:22]<0, fi[7:22], 0.0).sum()
		)
	
	def greductor(self):
		return (
			np.where(self.fi[0]<0, -self.J[0,:], self.J[0,:])
			+self.J[1,:]
			+100.0*np.where(self.fi[2:7]<0, 0.0, self.J[2:7,:])
			-100.0*np.where(self.fi[7:22]>0, 0.0, self.J[7:22,:]).sum(axis=0)
		)
		
	
LVUNSsuite=[
	Rosenbrock, 
	Crescent,
	CB2, 
	CB3, 
	DEM, 
	QL, 
	LQ, 
	Mifflin1, 
	Mifflin2, 
	Wolfe,
	RosenSuzuki, 
	Shor, 
	Colville1, 
	HS78, 
	ElAttar, 
	#
	Goffin, 
	MXHILB, 
	L1HILB, 
	ShellDual
]
"""
A list holding references to all function classes in this module. 
"""



































