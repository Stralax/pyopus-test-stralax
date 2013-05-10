"""
.. inheritance-diagram:: pyopus.problems.lvlcmm
    :parts: 1
	
** Linearly constrained minimax optimization test functions by Luksan and Vlcek 
(PyOPUS subsystem name: LVLCMM)**

All test functions in this module are maps from :math:`R` to :math:`R^n`. 
Every function is comprised of *m* partial functions 

.. math::
  f_1(x) ... f_m(x)
  
where *x* is a *n*-dimensional vector. 

The actual test function is then constructed as 

.. math::
  f(x) = \\max_{i=1}^m  f_i(x) 
  
or 

.. math::
  f(x) = \\max_{i=1}^m \\left| f_i(x) \\right|
  
The *nc* constraints are linear and are of the form

.. math::
  cl \\leq c(x) \\leq ch
  
Beside linear constraints a problem can also have bounds of the form

.. math::
  xl \\leq x \\leq xh
  
Values -1e20 and 1e20 in *cl*, *ch*, *xl*, and *xh* indicate infinity 

The functions were published as a test suite in 

Luksan L., Vlcek J.: Test Problems for Nonsmooth Unconstrained and Linearly 
Constrained Optimization, Technical report V-798, ICS AS CR, Prague, 2000. 

This module is independent of PyOPUS, meaning that it can be taken as is 
and used as a module in some other package. It depends only on the cpi module. 
"""

import numpy as np

try:
	from ..misc.debug import DbgMsg
except:
	def DbgMsg(x, y):
		return x+": "+y

__all__ = [ 
	'MAD1', 
	#
	'PENTAGON', 
	'MAD6', 
	#
	'HS114', 
	#
]

class LVLCMM(object):
	"""
	Base class for the test functions 
	
	The initial point can be obtained from the :attr:`initial` member. The full 
	name of the problem is in the :attr:`name` member. The :attr:`n` and 
	:attr:`m` members hold the dimension of the problem and the number of 
	partial functions. The :attr:`absolute` member is ``True`` if the function 
	value is the largest absolute value of all partial functions. If it is 
	``False`` the function value is the largest value of all partial functions. 
	:attr:`nc` is the number of linear constraints. 
	
	The best known minimum value of the function is in the :attr:`fmin` member. 
	
	Objects of this class are callable. The calling convention is 
	
	``object(x, gradients)``
	
	where *x* is the input values vector and *gradients* is a boolean flag 
	specifying whether the Jacobian should be evaluated. The values of the 
	auxiliary functions and the Jacobian are stored in the :attr:`fi` and 
	:attr:`J` members. The values of the cobnstraints and the corresponding 
	Jacobian are stored in the :attr:`ci` and :attr:`J` members. 
	
	To create an instance of the MAD1 function and evaluate the function and 
	the constraints along with the gradient and the constraint Jacobian at the 
	initial point one should:: 
	  
	  from pyopus.optimizer.lvlcmm import MAD1
	  mad1=MAD1()
	  (f, g, c, Jc)=mad1.fgcjc(mad1.initial)
	"""
	name=None
	"The name of the test function"
	
	def __init__(self, n, m, nc):
		self.n=n
		self.m=m
		self.nc=nc
		self.absolute=None
		self.initial=None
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
		if self.absolute:
			ii=np.argmax(np.abs(self.fi))
			if self.fi[ii]<0:
				return -self.fi[ii]*1.0
			else:
				return self.fi[ii]*1.0
		else:
			ii=np.argmax(self.fi)
			return self.fi[ii]*1.0
			
	def greductor(self):
		if self.absolute:
			ii=np.argmax(np.abs(self.fi))
			if self.fi[ii]<0:
				return -self.J[ii,:]*1.0
			else:
				return self.J[ii,:]*1.0
		else:
			ii=np.argmax(self.fi)
			return self.J[ii,:]*1.0
		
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
	
	
class MAD1(LVLCMM):
	"""
	MAD1 test function (n=2, m=3, nc=1). 
	
	See the :class:`LVLCMM` class for more details. 
	"""
	name="MAD1"
	
	def __init__(self):
		LVLCMM.__init__(self, 2, 3, 1)
		self.absolute=False
		self.initial=np.array([1.0,2.0])
		self.fmin=-0.38965952
		
		self.cl[0]=0.0
		self.ch[0]=1e20
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[0]**2+x[1]**2+x[0]*x[1]-1.0
		self.fi[1]=np.sin(x[0])
		self.fi[2]=-np.cos(x[1])
		
		self.ci[0]=x[0]+x[1]-0.5
		
		# One row contains derivatives wrt n dimensions (has n columns)
		# There is one row per component (m or nc in total)
		if gradient:
			self.J[0,0]=2*x[0]+x[1]
			self.J[0,1]=2*x[1]+x[0]
			
			self.J[1,0]=np.cos(x[0])
			self.J[1,1]=0.0
			
			self.J[2,0]=0.0
			self.J[2,1]=np.sin(x[1])
			
			self.Jc[0,0]=1.0
			self.Jc[0,1]=1.0

# TODO:
#   MAD2, MAD3, MAD4, MAD5

class PENTAGON(LVLCMM):
	"""
	PENTAGON test function (n=6, m=3, nc=15). 
	
	See the :class:`LVLCMM` class for more details. 
	"""
	name="MAD1"
	
	def __init__(self):
		LVLCMM.__init__(self, 6, 3, 15)
		self.absolute=False
		self.initial=np.array([-1.0, 0, 0, -1, 1, 1])
		self.fmin=-0.38965952
		
		mg=np.meshgrid(np.arange(1,6,2), np.arange(5))
		self.ii=mg[0].flatten()
		self.jj=mg[1].flatten()
		
		self.cl[:]=-1e20
		self.ch[:]=0.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=-((x[0]-x[2])**2+(x[1]-x[3])**2)**0.5
		self.fi[1]=-((x[2]-x[4])**2+(x[3]-x[5])**2)**0.5
		self.fi[2]=-((x[4]-x[0])**2+(x[5]-x[1])**2)**0.5
		
		self.ci[:]=(
			x[self.ii-1]*np.cos(2*np.pi*self.jj/5.0)
			+x[self.ii]*np.sin(2*np.pi*self.jj/5.0)-1.0
		)
			
		if gradient:
			self.J[:,:]=0.0
			
			self.J[0,0]=(x[0]-x[2])/self.fi[0]
			self.J[0,1]=(x[1]-x[3])/self.fi[0]
			self.J[0,2]=-(x[0]-x[2])/self.fi[0]
			self.J[0,3]=-(x[1]-x[3])/self.fi[0]
			
			self.J[1,2]=(x[2]-x[4])/self.fi[1]
			self.J[1,3]=(x[3]-x[5])/self.fi[1]
			self.J[1,4]=-(x[2]-x[4])/self.fi[1]
			self.J[1,5]=-(x[3]-x[5])/self.fi[1]
			
			self.J[2,0]=-(x[4]-x[0])/self.fi[2]
			self.J[2,1]=-(x[5]-x[1])/self.fi[2]
			self.J[2,4]=(x[4]-x[0])/self.fi[2]
			self.J[2,5]=(x[5]-x[1])/self.fi[2]
			
			self.Jc[:,:]=0
			
			self.Jc[:,self.ii-1]=-np.sin(2*np.pi*self.jj/5.0)
			self.Jc[:,self.ii]=np.cos(2*np.pi*self.jj/5.0)

class MAD6(LVLCMM):
	"""
	MAD6 test function (n=7, m=163, nc=9). 
	
	See the :class:`LVLCMM` class for more details. 
	"""
	name="MAD6"
	
	def __init__(self):
		LVLCMM.__init__(self, 7, 163, 9)
		self.absolute=False
		self.initial=np.array([0.5, 1, 1.5, 2, 2.5, 3, 3.5])
		self.fmin=0.10183089
		
		self.cl[:7]=0.0
		self.ch[:7]=1e20
		self.cl[7:]=0.0
		self.ch[7:]=0.0
		
	def __call__(self, x, gradient=False):
		ii=np.arange(163)
		thi=np.pi/180*(8.5+(ii+1)*0.5)
		
		self.fi[:]=1.0/15+2.0/15*np.cos(
			2*np.pi*np.dot(x.reshape((7,1)), np.sin(thi).reshape((1,163)))
		).sum(axis=0).reshape(163)
		
		self.ci[0]=x[0]-0.4
		self.ci[1]=-x[0]+x[1]-0.4
		self.ci[2]=-x[1]+x[2]-0.4
		self.ci[3]=-x[2]+x[3]-0.4
		self.ci[4]=-x[3]+x[4]-0.4
		self.ci[5]=-x[4]+x[5]-0.4
		self.ci[6]=-x[5]+x[6]-0.4
		self.ci[7]=-x[3]+x[5]-1.0
		self.ci[8]=x[8]-3.5
		
		if gradient:
			self.J[:,:]=-2.0/15*np.sin(
				2*np.pi*np.dot(np.sin(thi).reshape((163,1)), x.reshape((1,7)))
			)
			for i in ii:
				self.J[ii,:]=self.J[ii,:]*2*np.pi*np.sin(thi[i])
			
			self.Jc[:,:]=0.0
			
			self.Jc[0,0]=1.0
			
			self.Jc[1,0]=-1.0
			self.Jc[1,1]=1.0
			
			self.Jc[2,1]=-1.0
			self.Jc[2,2]=1.0
			
			self.Jc[3,2]=-1.0
			self.Jc[3,3]=1.0
			
			self.Jc[4,3]=-1.0
			self.Jc[4,4]=1.0
			
			self.Jc[5,4]=-1.0
			self.Jc[5,5]=1.0
			
			self.Jc[6,5]=-1.0
			self.Jc[6,6]=1.0
			
			self.Jc[7,3]=-1.0
			self.Jc[7,5]=1.0
			
			self.Jc[8,8]=1.0
			
# TODO:
#   EQUIL, Wong2, Wong3, MAD8, BP filter

class HS114(LVLCMM):
	"""
	HS114 test function (n=10, m=9, nc=5). 
	
	See the :class:`LVLCMM` class for more details. 
	"""
	name="HS114"
	
	def __init__(self):
		LVLCMM.__init__(self, 10, 9, 5)
		self.absolute=False
		self.initial=np.array([1745.0, 12000, 110, 3048, 1974, 89.2, 92.8, 8.0, 3.6, 145])
		self.fmin=-1768.8070
		
		self.xl=np.array([1e-5, 1e-5, 1e-5, 1e-5, 1e-5, 85, 90, 3, 1.2, 145])
		self.xh=np.array([2000.0, 16000, 120, 5000, 2000, 93, 95, 12, 4, 162])
		
		self.cl[0]=-1e20
		self.ch[0]=0.0
		
		self.cl[1:3]=0.0
		self.ch[1:3]=1e20
		
		self.cl[4]=0.0
		self.ch[4]=0.0
		
	def __call__(self, x, gradient=False):
		a=0.99
		b=0.90
		
		self.fi[0]=5.04*x[0]+0.035*x[1]+10*x[2]+3.36*x[4]-0.063*x[3]*x[6]
		self.fi[1]=self.fi[0]+500*(1.12*x[0]+0.13167*x[0]*x[7]-0.00667*x[0]*x[7]**2-1.0/a*x[3])
		self.fi[2]=self.fi[0]-500*(1.12*x[0]+0.13167*x[0]*x[7]-0.00667*x[0]*x[7]**2-a*x[3])
		self.fi[3]=self.fi[0]+500*(1.098*x[7]-0.038*x[7]**2+0.325*x[5]-1.0/a*x[6]+57.425)
		self.fi[4]=self.fi[0]-500*(1.098*x[7]-0.038*x[7]**2+0.325*x[5]-a*x[6]+57.425)
		self.fi[5]=self.fi[0]+500*(98000*x[2]/(x[3]*x[8]+1000*x[2])-x[5])
		self.fi[6]=self.fi[0]-500*(98000*x[2]/(x[3]*x[8]+1000*x[2])-x[5])
		self.fi[7]=self.fi[0]+500*((x[1]+x[4])/x[0]-x[7])
		self.fi[8]=self.fi[0]-500*((x[1]+x[4])/x[0]-x[7])
		
		self.ci[0]=0.222*x[9]+b*x[8]-35.82
		self.ci[1]=0.222*x[9]+1.0/b*x[8]-35.82
		self.ci[2]=3*x[6]-a*x[9]-133.0
		self.ci[3]=3*x[6]-1.0/a*x[9]-133.0
		self.ci[4]=1.22*x[3]-x[0]-x[4]
		
		if gradient:
			self.J[:,:]=0.0
			
			self.J[0,:]=np.array([5.04, 0.035, 10, -0.063*x[6], 3.36, 0, -0.063*x[3], 0, 0, 0])
			
			self.J[1,:]=self.J[0,:]+500.0*np.array([
				1.12+0.13167*x[7]-0.00667*x[7]**2, # 1
				0, 0, -1.0/a, 0, 0, 0, # 2-7
				0.13167*x[0]-0.00667*x[0]*x[7]*2, # 8
				0, 0 # 9-10
			])
			
			self.J[2,:]=self.J[0,:]-500.0*np.array([
				1.12+0.13167*x[7]-0.00667*x[7]**2, # 1
				0, 0, -a, 0, 0, 0, # 2-7
				0.13167*x[0]-0.00667*x[0]*x[7]*2, # 8
				0, 0 # 9-10
			])
			
			self.J[3,:]=self.J[0,:]+500.0*np.array([
				0.0, 0, 0, 0, 0, # 1-5
				0.325, -1.0/a, 1.098-0.038*x[7]*2, # 6-7
				0, 0, 0 # 8-10
			])
			
			self.J[4,:]=self.J[0,:]-500.0*np.array([
				0.0, 0, 0, 0, 0, # 1-5
				0.325, -a, 1.098-0.038*x[7]*2, # 6-7
				0, 0, 0 # 8-10
			])
			
			self.J[5,:]=self.J[0,:]+500.0*np.array([
				0.0, 0, # 1-2
				98000/(x[3]*x[8]+1000*x[2])-98000*x[2]*1000/(x[3]*x[8]-1000*x[2])**2, # 3
				-98000*x[2]*x[8]/(x[3]*x[8]-1000*x[2])**2, # 4
				0, -1, 0, 0, # 5-8
				-98000*x[2]*x[3]/(x[3]*x[8]-1000*x[2])**2, 0 # 9-10
			])
			
			self.J[6,:]=self.J[0,:]-500.0*np.array([
				0.0, 0, # 1-2
				98000/(x[3]*x[8]+1000*x[2])-98000*x[2]*1000/(x[3]*x[8]-1000*x[2])**2, # 3
				-98000*x[2]*x[8]/(x[3]*x[8]-1000*x[2])**2, # 4
				0, -1, 0, 0, # 5-8
				-98000*x[2]*x[3]/(x[3]*x[8]-1000*x[2])**2, 0 # 9-10
			])
			
			self.J[7,:]=self.J[0,:]+500.0*np.array([
				-(x[1]+x[4])/x[0]**2, 1.0/x[0], 0, 0, 1.0/x[0], # 1-5
				0, 0, -1, 0, 0 # 6-10
			])
			
			self.J[8,:]=self.J[0,:]-500.0*np.array([
				-(x[1]+x[4])/x[0]**2, 1.0/x[0], 0, 0, 1.0/x[0], # 1-5
				0, 0, -1, 0, 0 # 6-10
			])
			
			self.Jc[:,:]=0
			
			self.Jc[0,8]=b
			self.Jc[0,9]=0.222
			
			self.Jc[1,8]=1.0/b
			self.Jc[1,9]=0.222
			
			self.Jc[2,6]=3.0
			self.Jc[2,9]=-a
			
			self.Jc[3,6]=3.0
			self.Jc[3,9]=-1.0/a
			
			self.Jc[4,0]=-1.0
			self.Jc[4,3]=1.22
			self.Jc[4,4]=-1.0
			
			
# TODO
#   Dembo3, Dembo5, Dembo7
		
LVLCMMsuite=[
	MAD1, 
	#
	PENTAGON, 
	MAD6, 
	#
	HS114, 
	#
]
"""
A list holding references to all function classes in this module. 
"""



































