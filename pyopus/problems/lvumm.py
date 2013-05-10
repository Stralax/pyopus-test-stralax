"""
.. inheritance-diagram:: pyopus.problems.lvumm
    :parts: 1
	
** Unconstrained minimax optimization test functions by Luksan and Vlcek 
(PyOPUS subsystem name: LVUMM)**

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

The functions were published as a test suite in 

Luksan L., Vlcek J.: Test Problems for Nonsmooth Unconstrained and Linearly 
Constrained Optimization, Technical report V-798, ICS AS CR, Prague, 2000. 

This module is independent of PyOPUS, meaning that it can be taken as is 
and used as a module in some other package. It depends only on the cpi module. 
"""

import numpy as np
from cpi import CPI, MemberWrapper
try:
	from ..misc.debug import DbgMsg
except:
	def DbgMsg(x, y):
		return x+": "+y

__all__ = [ 
	'LVUMM', 
	'CB2', 
	'WF', 
	#
	'PBC1', 
	'EVD61', 
	#
	'Filter', 
	'Wong1', 
	'Wong2'
	#
	'Polak2', 
	'Polak3', 
	'Watson', 
	'Osborne2'
]

class LVUMM(CPI):
	"""
	Base class for the test functions 
	
	The initial point can be obtained from the :attr:`initial` member. The full 
	name of the problem is in the :attr:`name` member. The :attr:`n` and 
	:attr:`m` members hold the dimension of the problem and the number of 
	partial functions. The :attr:`absolute` member is ``True`` if the function 
	value is the largest absolute value of all partial functions. If it is 
	``False`` the function value is the largest value of all partial functions. 
	The best known minimum value of the function is in the :attr:`fmin` member. 
	
	Objects of this class are callable. The calling convention is 
	
	``object(x, gradients)``
	
	where *x* is the input values vector and *gradients* is a boolean flag 
	specifying whether the Jacobian should be evaluated. The values of the 
	auxiliary functions and the Jacobian are stored in the :attr:`fi` and 
	:attr:`J` members. 
	
	To create an instance of the CB2 function and evaluate the function and 
	the gradient at the initial point one should:: 
	  
	  from pyopus.optimizer.lvumm import CB2
	  cb2=CB2()
	  (f, g)=cb2.fg(cb2.initial)
	"""
	name=None
	"The name of the test function"
	
	def __init__(self, n, m):
		self.n=n
		self.m=m
		self.absolute=None
		self.initial=None
		self.fmin=None
		
		self.fi=np.zeros(m)
		self.J=np.zeros([m,n])
		
	def __call__(self, x, gradients=False):
		self.fi=None
		if gradients:
			self.J=None
	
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

class CB2(LVUMM):
	"""
	CB2 test function (n=2, m=3). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="CB2"
	
	def __init__(self):
		LVUMM.__init__(self, 2, 3)
		self.absolute=False
		self.initial=np.array([2.0,2.0])
		self.fmin=1.9522245
		
	def __call__(self, x, gradient=False):
		self.fi[0]=x[0]**2+x[1]**2
		self.fi[1]=(2.0-x[0])**2+(2.0-x[1])**2
		self.fi[2]=2*np.exp(x[1]-x[0])
		
		# One row contains derivatives wrt n dimensions (has n columns)
		# There is one row per component (m in total)
		if gradient:
			self.J[0,0]=2.0*x[0]
			self.J[0,1]=2.0*x[1]
			
			self.J[1,0]=-2.0*(2.0-x[0])
			self.J[1,1]=-2.0*(2.0-x[1])
			
			self.J[2,0]=-2.0*np.exp(x[1]-x[0])
			self.J[2,1]=2.0*np.exp(x[1]-x[0])

class WF(LVUMM):
	"""
	WF test function (n=2, m=3). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="WF"
	
	def __init__(self):
		LVUMM.__init__(self, 2, 3)
		self.absolute=False
		self.initial=np.array([3.0,1.0])
		self.fmin=0.0
		
	def __call__(self, x, gradient=False):
		self.fi[0]=0.5*(x[0]+10.0*x[0]/(x[0]+0.1)+2*x[1]**2)
		self.fi[1]=0.5*(-x[0]+10.0*x[0]/(x[0]+0.1)+2*x[1]**2)
		self.fi[2]=0.5*(x[0]-10.0*x[0]/(x[0]+0.1)+2*x[1]**2)
		
		if gradient:
			self.J[0,0]=0.5*(1.0+10.0/(x[0]+0.1)-10.0*x[0]/(x[0]+0.1)**2)
			self.J[0,1]=2.0*x[1]
			
			self.J[1,0]=0.5*(-1.0+10.0/(x[0]+0.1)-10.0*x[0]/(x[0]+0.1)**2)
			self.J[1,1]=2.0*x[1]
			
			self.J[2,0]=0.5*(1.0-10.0/(x[0]+0.1)+10.0*x[0]/(x[0]+0.1)**2)
			self.J[2,1]=2.0*x[1]

# TODO:
#   SPIRAL, EVD52, Rosen-Suzuki, Polak6, PBC3, Bard, Kowalik-Osborne, Davidon2
#   OET5, OET6, GAMMA, EXP

class PBC1(LVUMM):
	"""
	PBC1 test function (n=5, m=30). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="PBC1"
	
	def __init__(self):
		LVUMM.__init__(self, 5, 30)
		self.absolute=True
		self.initial=np.array([0.0, -1, 10, 1, 10])
		self.fmin=0.22340496e-1
		
		self.ti=-1.0+2.0*np.arange(30)/29.0
		
	def __call__(self, x, gradient=False):
		self.fi=(
			(x[0]+x[1]*self.ti+x[2]*self.ti**2)/
			(1.0+x[3]*self.ti+x[4]*self.ti**2)
		) - ((8.0*self.ti-1.0)**2+1.0)**0.5*np.arctan(8.0*self.ti)/(8.0*self.ti)
		
		if gradient:
			self.J[:,0]=1.0/(1.0+x[3]*self.ti+x[4]*self.ti**2)
			self.J[:,1]=self.ti/(1.0+x[3]*self.ti+x[4]*self.ti**2)
			self.J[:,2]=self.ti**2/(1.0+x[3]*self.ti+x[4]*self.ti**2)
			self.J[:,3]=(
				-(x[0]+x[1]*self.ti+x[2]*self.ti**2)/
				(1.0+x[3]*self.ti+x[4]*self.ti**2)**2*self.ti
			)
			self.J[:,4]=(
				-(x[0]+x[1]*self.ti+x[2]*self.ti**2)/
				(1.0+x[3]*self.ti+x[4]*self.ti**2)**2*self.ti**2
			)

class EVD61(LVUMM):
	"""
	EVD61 test function (n=6, m=51). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="EVD61"
	
	def __init__(self):
		LVUMM.__init__(self, 6, 51)
		self.absolute=True
		self.initial=np.array([2.0, 2.0, 7.0, 0.0, -2.0, 1.0])
		self.fmin=0.34904926e-1
		
		self.ti=0.1*np.arange(51)
		self.yi=(
			0.5*np.exp(-self.ti)-np.exp(-2.0*self.ti)+0.5*np.exp(-3.0*self.ti)
			+1.5*np.exp(-1.5*self.ti)*np.sin(7.0*self.ti)+np.exp(-2.5*self.ti)*np.sin(5.0*self.ti)
		)
		
	def __call__(self, x, gradient=False):
		# Just like El-Atar, except that the reduction is different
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

# TODO
#   Transformer, 

class Filter(LVUMM):
	"""
	Filter test function (n=9, m=41). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Filter"
	
	def __init__(self):
		LVUMM.__init__(self, 9, 41)
		self.absolute=True
		self.initial=np.array([0.0, 1.0, 0.0, -0.15, 0.0, -0.68, 0.0, -0.72, 0.37])
		self.fmin=0.61852848e-2
		
		ii=np.arange(1, 42)
		self.ti=0.01*(ii-1)
		self.ti=np.where(ii>=7, 0.07+0.03*(ii-7), self.ti)
		self.ti=np.where(ii==21, 0.5, self.ti)
		self.ti=np.where(ii>=22, 0.54+0.03*(ii-22), self.ti)
		self.ti=np.where(ii>=36, 0.95+0.01*(ii-36), self.ti)
		
		self.yi=np.abs(1.0-2.0*self.ti)
		self.thi=np.pi*self.ti
		
	def __call__(self, x, gradient=False):
		n1=(x[0]+(1.0+x[1])*np.cos(self.thi))**2+((1-x[1])*np.sin(self.thi))**2
		d1=(x[2]+(1.0+x[3])*np.cos(self.thi))**2+((1-x[3])*np.sin(self.thi))**2
		n2=(x[4]+(1.0+x[5])*np.cos(self.thi))**2+((1-x[5])*np.sin(self.thi))**2
		d1=(x[6]+(1.0+x[7])*np.cos(self.thi))**2+((1-x[7])*np.sin(self.thi))**2
		
		self.fi=(n1/d1)**0.5*(n2/d2)**0.5*x[8]-self.yi
			
		if gradient:
			self.J[:,0]=0.5*(n1/d1)**(-0.5)*2*(x[0]+(1.0+x[1])*np.cos(self.thi))/d1*(n2/d2)**0.5*x[9]
			self.J[:,1]=0.5*(n1/d1)**(-0.5)*(
				2*(x[0]+(1.0+x[1])*np.cos(self.thi))*np.cos(self.thi)
				+2*((1-x[1])*np.sin(self.thi))*(-np.sin(self.thi))
			)/d1*(n2/d2)**0.5*x[9]
			self.J[:,2]=0.5*(n1/d1)**(-0.5)*n1/(-d1**2)*(x[2]+(1.0+x[3])*np.cos(self.thi))*2*(n2/d2)**0.5*x[9]
			self.J[:,3]=0.5*(n1/d1)**(-0.5)*n1/(-d1**2)*(
				2*(x[2]+(1.0+x[3])*np.cos(self.thi))*np.cos(self.thi)
				+2*((1-x[3])*np.sin(self.thi))*(-np.sin(self.thi))
			)*(n2/d2)**0.5*x[9]
			
			self.J[:,4]=(n1/d1)**0.5*0.5*(n2/d2)**(-0.5)*2*(x[4]+(1.0+x[5])*np.cos(self.thi))/d2*x[9]
			self.J[:,5]=(n1/d1)**0.5*0.5*(n2/d2)**(-0.5)*(
				2*(x[4]+(1.0+x[5])*np.cos(self.thi))*np.cos(self.thi)
				+2*((1-x[5])*np.sin(self.thi))*(-np.sin(self.thi))
			)*x[9]
			self.J[:,6]=(n1/d1)**0.5*0.5*(n2/d2)**(-0.5)*n2/(-d2**2)*(x[6]+(1.0+x[7])*np.cos(self.thi))*2*x[9]
			self.J[:,7]=(n1/d1)**0.5*0.5*(n2/d2)**(-0.5)*n2/(-d2**2)*(
				2*(x[6]+(1.0+x[7])*np.cos(self.thi))*np.cos(self.thi)
				+2*((1-x[7])*np.sin(self.thi))*(-np.sin(self.thi))
			)*x[9]
			
			self.J[:,8]=(n1/d1)**0.5*(n2/d2)**0.5

class Wong1(LVUMM):
	"""
	Wong1 test function (n=7, m=5). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Wong1"
	
	def __init__(self):
		LVUMM.__init__(self, 7, 5)
		self.absolute=False
		self.initial=np.array([1.0, 2.0, 0.0, 4.0, 0.0, 1.0, 1.0])
		self.fmin=680.63006
		
	def __call__(self, x, gradient=False):
		self.fi[0]=(
			(x[0]-10.0)**2+5*(x[1]-12.0)**2+x[2]**4+3*(x[3]-11.0)**2+10.0*x[4]**6+7.0*x[5]**2
			+x[6]**4-4.0*x[5]*x[6]-10.0*x[5]-8.0*x[6]
		)
		self.fi[1]=self.fi[0]+10.0*(2.0*x[0]**2+3.0*x[1]**4+x[2]+4.0*x[3]**2+5.0*x[4]-127.0)
		self.fi[2]=self.fi[0]+10.0*(7.0*x[0]+3.0*x[1]+10.0*x[2]**2+x[3]-x[4]-282.0)
		self.fi[3]=self.fi[0]+10.0*(23.0*x[0]+x[1]**2+6.0*x[5]**2-8.0*x[6]**2-196.0)
		self.fi[4]=self.fi[0]+10.0*(4.0*x[0]**2+x[1]**2-3.0*x[0]*x[1]+2.0*x[2]**2+5.0*x[5]-11.0*x[6])
		
		if gradient:
			self.J[0,:]=np.array([
				2*(x[0]-10.0), 5.0*2*(x[1]-12.0), 4*x[2]**3, # 1-3
				3.0*2*(x[3]-11.0), 10.0*6*x[4]**5, # 4-5
				7.0*2*x[5]-4.0*x[7]-10.0, # 6
				4.0*x[6]**3-4.0*x[5]-8.0 # 7
			])
			self.J[1,:]=self.J[0,:]+10.0*np.array([
				2.0*x[0], 3.0*4*x[1]**3, 1.0, 4.0*2*x[3], 5.0, 0.0, 0.0
			])
			self.J[2,:]=self.J[0,:]+10.0*np.array([
				7.0, 3.0, 10.0*2*x[2], 1.0, -1.0, 0.0, 0.0
			])
			self.J[3,:]=self.J[0,:]+10.0*np.array([
				23.0, 2.0*x[1], 0.0, 0.0, 0.0, 6.0*2*x[5], -8.0
			])
			self.J[4,:]=self.J[0,:]+10.0*np.array([
				4.0*2*x[0]-3.0*x[1], 2.0*x[1]-3.0*x[0], 2.0*2*x[2], 0.0, 0.0, 5.0, -11.0
			])

class Wong2(LVUMM):
	"""
	Wong2 test function (n=10, m=9). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Wong2"
	
	def __init__(self):
		LVUMM.__init__(self, 10, 9)
		self.absolute=False
		self.initial=np.array([2.0, 3.0, 5.0, 5.0, 1.0, 2.0, 7.0, 3.0, 6.0, 10.0])
		self.fmin=24.306209
		
	def __call__(self, x, gradient=False):	
		self.fi[0]=(
			x[0]**2+x[1]**2+x[0]*x[1]-14.0*x[0]+16.0*x[1]+(x[2]-10.0)**2
			+4.0*(x[3]-5.0)**2+(x[4]-3.0)**2+2.0*(x[5]-1.0)**2+5.0*x[6]**2
			+7.0*(x[7]-11.0)**2+2.0*(x[8]-10.)**2+(x[9]-7.0)**2+45.0
		)
		self.fi[1]=self.fi[0]+10.0*(3.0*(x[0]-2.0)**2+4.0*(x[1]-3.0)**2+2.0*x[2]**2+7.0*x[3]-120.0)
		self.fi[2]=self.fi[0]+10.0*(5.0*x[0]**2+8.0*x[1]+(x[2]-6.0)**2-2.0*x[3]-40.0)
		self.fi[3]=self.fi[0]+10.0*(0.5*(x[0]-8.0)**2+2.0*(x[1]-4.0)**2+3.0*x[4]**2-x[5]-30.0)
		self.fi[4]=self.fi[0]+10.0*(x[0]**2+2.0*(x[1]-2.0)**2-2.0*x[0]*x[1]+14.0*x[4]-6.0*x[5])
		self.fi[5]=self.fi[0]+10.0*(4.0*x[0]+5.0*x[1]-3.0*x[6]-9.0*x[7]-105.0)
		self.fi[6]=self.fi[0]+10.0*(10.0*x[0]-8.0*x[1]-17.0*x[6]+2.0*x[7])
		self.fi[7]=self.fi[0]+10.0*(-3.0*x[0]+6.0*x[1]+12.0*(x[8]-8.0)**2-7.0*x[9])
		self.fi[8]=self.fi[0]+10.0*(-8.0*x[0]+2.0*x[1]+5.0*x[8]-2.0*x[9]-12.0)
		
		if gradient:
			self.J[0,:]=np.array([
				2*x[0]+x[1]-14.0, 2*x[1]+x[0]-16.0, 2.0*(x[2]-10.0), # 1-3
				4.0*x*(x[3]-5.0), 2.0*(x[4]-3.0), 2.0*x*(x[5]-1.0), # 4-6
				5.0*2*x[6], 7.0*2*(x[7]-11.0), 2.0*2*(x[8]-10.0), # 7-9
				2.0*(x[9]-7.0) # 10
			])
			self.J[1,:]=self.J[0,:]+10.0*np.array([
				3.0*x*(x[0]-2.0), 4.0*2*(x[1]-3.0), 2.0*x*x[2], -7.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
			])
			self.J[2,:]=self.J[0,:]+10.0*np.array([
				5.0*2*x[0], 8.0, 2.0*(x[2]-6.0), -2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
			])
			self.J[3,:]=self.J[0,:]+10.0*np.array([
				0.5*2*(x[0]-8.0), 2.0*2*(x[1]-4.0), 0.0, 0.0,  3.0*2*x[4], -1.0, 0.0, 0.0, 0.0, 0.0
			])
			self.J[4,:]=self.J[0,:]+10.0*np.array([
				2.0*x[0]-2.0*x[1], 2.0*2*(x[1]-2.0)-2.0*x[0], 0.0, 0.0, 14.0, -6.0, 0.0, 0.0, 0.0, 0.0
			])
			self.J[5,:]=self.J[0,:]+10.0*np.array([4.0, 5.0, 0.0, 0.0, 0.0, 0.0, -3.0, 9.0, 0.0, 0.0])
			self.J[6,:]=self.J[0,:]+10.0*np.array([10.0, -8.0, 0.0, 0.0, 0.0, 0.0, -17.0, 2.0, 0.0, 0.0])
			self.J[7,:]=self.J[0,:]+10.0*np.array([
				-3.0, 6.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 12.0*2*(x[8]-8.0, -7.0)
			])
			self.J[8,:]=self.J[0,:]+10.0*np.array([-8.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 5.0, -2.0])

# TODO			
#   Wong3, 

class Polak2(LVUMM):
	"""
	Polak2 test function (n=10, m=2). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Polak2"
	
	def __init__(self):
		LVUMM.__init__(self, 10, 2)
		self.absolute=False
		self.initial=np.zeros(10)+0.1
		self.initial[0]=100.0
		self.fmin=54.598150
		
		self.c=np.array([1e-8, 1, 1, 4, 1, 1, 1, 1, 1, 1])
		
	def __call__(self, x, gradient=False):
		x1=x.copy()
		x2=x.copy()
		x1[1]+=2.0
		x2[1]-=2.0
		
		self.fi[0]=np.exp((self.c*x1*x1).sum())
		self.fi[1]=np.exp((self.c*x2*x2).sum())
		
		if gradient:
			self.J[0,:]=2.0*self.c*x1*self.fi[0]
			self.J[1,:]=2.0*self.c*x2*self.fi[1]

class Polak3(LVUMM):
	"""
	Polak3 test function (n=11, m=10). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Polak3"
	
	def __init__(self):
		LVUMM.__init__(self, 11, 10)
		self.absolute=False
		self.initial=np.ones(11)
		self.fmin=261.08258
		
	def __call__(self, x, gradient=False):
		jj=np.arange(11) 
		for ii in range(11):
			self.fi[ii]=(1.0/(ii+1+jj)*np.exp((x-np.sin(ii+1-1+2*jj))**2)).sum()
		
		if gradient:
			for ii in range(11):
				self.J[ii,:]=1.0/(ii+1+jj)*np.exp((x-np.sin(ii+1-1+2*jj))**2)*2*(x-np.sin(ii+1-1+2*jj))

class Watson(LVUMM):
	"""
	Watson test function (n=20, m=31). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Watson"
	
	def __init__(self):
		LVUMM.__init__(self, 20, 31)
		self.absolute=True
		self.initial=np.zeros(20)
		self.fmin=0.14743027e-7
		
	def __call__(self, x, gradient=False):
		j1=np.arange(2, 21)
		j2=np.arange(1, 21)
		
		self.fi[0]=x[0]
		self.fi[1]=x[1]-x[0]**2-1.0
		for ii in range(3, 32):
			self.fi[ii-1]=(
				((j1-1)*x[j1-1]*((ii-2.0)/29.0)**(j1-2)).sum()
				+(x[j2-1]*((ii-2.0)/29.0)**(j2-1)).sum()**2
			)
			
		if gradient:
			self.J[:,:]=0.0
			self.J[0,0]=1.0
			self.J[1,0]=-2.0*x[0]
			self.J[1,1]=1.0
			
			for i in range(3, 32):
				self.J[ii-1,1:20]=(j1-1)*((ii-2.0)/29.0)**(j1-2)
				self.J[ii-1,0:20]-=2.0*(x[j2-1]*((ii-2.0)/29.0)**(j2-1)).sum()*x*((ii-2.0)/29.0)**(j2-1)

class Osborne2(LVUMM):
	"""
	Osborne2 test function (n=11, m=65). 
	
	See the :class:`LVUMM` class for more details. 
	"""
	name="Osborne2"
	
	y=np.array([  1.366, 1.191, 1.112, 1.013,  .991, 
				.885,  .831,  .847,  .786,  .725, 
				.746,  .679,  .608,  .655,  .616, 
				.606,  .602,  .626,  .651,  .724, 
				.649,  .649,  .694,  .644,  .624,  
				.661,  .612,  .558,  .533,  .495, 
				.500,  .423,  .395,  .375,  .372,  
				.391,  .396,  .405,  .428,  .429,  
				.523,  .562,  .607,  .653,  .672,  
				.708,  .633,  .668,  .645,  .632,  
				.591,  .559,  .597,  .625,  .739,  
				.710,  .729,  .720,  .636,  .581,  
				.428,  .292,  .162,  .098,  .054 ])
				
	def __init__(self):
		LVUMM.__init__(self, 11, 65)
		self.absolute=True
		self.initial=np.array([
			1.3, 0.65, 0.65, 0.7, 0.6, 3.0, 5.0, 7.0, 2.0, 4.5, 5.5
		])
		self.fmin=0.48027401e-1
		
	def __call__(self, x, gradient=False):
		# Same as MGH, different reduction
		ti=arange(0.0, self.m)/10.0
		self.fi=self.y-(
			x[0]*exp(-ti*x[4])+
			x[1]*exp(-(ti-x[8])**2*x[5])+
			x[2]*exp(-(ti-x[9])**2*x[6])+
			x[3]*exp(-(ti-x[10])**2*x[7])
		)
				
		if gradient:
			self.J[:,0]=-exp(-ti*x[4])
			self.J[:,1]=-exp(-(ti-x[8])**2*x[5])
			self.J[:,2]=-exp(-(ti-x[9])**2*x[6])
			self.J[:,3]=-exp(-(ti-x[10])**2*x[7])
			self.J[:,4]=x[0]*ti*exp(-ti*x[4])
			self.J[:,5]=x[1]*(ti-x[8])**2*exp(-(ti-x[8])**2*x[5])
			self.J[:,6]=x[2]*(ti-x[9])**2*exp(-(ti-x[9])**2*x[6])
			self.J[:,7]=x[3]*(ti-x[10])**2*exp(-(ti-x[10])**2*x[7])
			self.J[:,8]=-x[1]*x[5]*2.0*(ti-x[8])*exp(-(ti-x[8])**2*x[5])
			self.J[:,9]=-x[2]*x[6]*2.0*(ti-x[9])*exp(-(ti-x[9])**2*x[6])
			self.J[:,10]=-x[3]*x[7]*2.0*(ti-x[10])*exp(-(ti-x[10])**2*x[7])
			
		
LVUMMsuite=[
	CB2, 
	WF, 
	#
	PBC1, 
	EVD61, 
	#
	Filter, 
	Wong1, 
	Wong2, 
	#
	Polak2, 
	Polak3, 
	Watson, 
	Osborne2
]
"""
A list holding references to all function classes in this module. 
"""



































