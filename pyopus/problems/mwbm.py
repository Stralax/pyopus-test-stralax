"""
.. inheritance-diagram:: pyopus.problems.mwbm
    :parts: 1
	
** Derivative-free optimization test functions by More and Wild. 
(PyOPUS subsystem name: MWBM)**

All 22 test functions in this module are maps from :math:`R^n` to :math:`R`. 
All functions are unconstrained. Every function comes from the CUTEr test set 
and is specified by a tuple (mgh_name, n, m, s), where n is the dimension, 
m is the number of component functions, and s specified the initial point 
scaling, i.e.  

.. math::
  x_0 = 10^{s} x_{0, MGH}

Every problem can be smooth, piecewise-smooth, deterministically noisy or 
stochastically noisy. 

The CUTEr problems used by this suite are implemented in the _mwbm module. 
This module does not depend on CUTEr. 

This module is independent of PyOPUS, meaning that it can be taken as is 
and used as a module in some other package. It depends only on the cpi and 
the _mwbm modules. 

More, J.J., Wild S.M., Benchmarking Derivative-Free Optimization Algorithms. 
SIAM Journal on Optimization, vol. 20, pp.172-191, 2009.
"""

from cpi import CPI, MemberWrapper
import numpy as np
import _mwbm

try:
	from ..misc.debug import DbgMsg
except:
	def DbgMsg(x, y):
		return x+": "+y

__all__ = [ 
	'MWBM', 
]

class MWBM(CPI):
	"""
	Test functions from the More-Wild suite. 
	
	*num* is the problem number (0-52). 
	
	*type* is the type of the problem (0=smooth, 1=piecewise smooth, 
	2=deterministically noisy, 3=stochastically noisy). 
	
	*epsilon* is the noise level for *type* 2 and 3. 
	
	The number of the underlying function (0-21) is stored in :attr:`probNdx`. 
	The dimension, the number of component functions, and the initial point 
	scaling	are stored in the :attr:`n`, :attr:`m`, and :attr:`s` members. 
	
	The full name of the problem is in the :attr:`name` member. It is of the 
	form name_m_s. 
	
	The initial point can be obtained from the :attr:`initial` member. The 
	function value is returned by the :meth:`f` method. 
	
	The gradient and the best known minimum of the function are not available. 
	"""
	
	namelist=[
		"LinearFullRank", #0
		"LinearRank1", #1
		"LinearRank1ZCR", # "LinearRank1ZeroColumnsAndRows", #2
		"Rosenbrock", #3
		"HelicalValley", #4
		"PowellSingular", #5
		"FreudensteinAndRoth", #6
		"Bard", #7
		"KowalikAndOsborne", #8
		"Meyer", #9
		"Watson", #10
		"Box3D", #11
		"JennrichAndSampson", #12
		"BrownAndDennis", #13
		"Chebyquad", #14
		"BrownAlmostLinear", #15
		"Osborne1", #16
		"Osborne2", #17
		"Bdqrtic", #18
		"Cube", #19
		"Mancino", #20
		"Heart8" #21
	]
	
	# problem, n, m, s
	descriptors=[
			[1,		9,		45,		0], # 0
			[1,		9,		45,		1], 
			[2,		7,		35,		0], 
			[2,		7,		35,		1], # 3
			[3,		7,		35,		0], 
			[3,		7,		35,		1], 
			[4,		2,		 2,		0], 
			[4,		2,		 2,		1], 
			[5,		3,		 3,		0], 
			[5,		3,		 3,		1], 
			[6,		4,		 4,		0], 
			[6,		4,		 4,		1], 
			[7,		2,		 2,		0], 
			[7,		2,		 2,		1], 
			[8,		3,		15,		0], 
			[8,		3,		15,		1], 
			[9,		4,		11,		0], 
			[10,	3,		16,		0], 
			[11,	6,		31,		0], 
			[11,	6,		31,		1], 
			[11,	9,		31,		0], 
			[11,	9,		31,		1], 
			[11,	12,		31,		0], 
			[11,	12,		31,		1], 
			[12,	3,		10,		0], 
			[13,	2,		10,		0], 
			[14,	4,		20,		0], 
			[14,	4,		20,		1], 
			[15,	6,		6,		0], 
			[15,	7,		7,		0], 
			[15,	8,		8,		0], 
			[15,	9,		9,		0], 
			[15,	10,		10,		0], 
			[15,	11,		11,		0], 
			[16,	10,		10,		0], 
			[17,	5,		33,		0], 
			[18,	11,		65,		0], 
			[18,	11,		65,		1], 
			[19,	8,		8,		0], 
			[19,	10,		12,		0], 
			[19,	11,		14,		0], 
			[19,	12,		16,		0], 
			[20,	5,		5,		0], 
			[20,	6,		6,		0], 
			[20,	8,		8,		0], 
			[21,	5,		5,		0], 
			[21,	5,		5,		1], 
			[21,	8,		8,		0], 
			[21,	10,		10,		0], 
			[21,	12,		12,		0], 
			[21,	12,		12,		1], 
			[22,	8,		8,		0], 
			[22,	8,		8,		1],    
	]
	
	type1set=set([7,8,12,15,16,17])
	
	def __init__(self, num, type=0, epsilon=1e-3):
		self.num=num
		self.type=type
		self.epsilon=epsilon
		
		descriptor=self.descriptors[num]
		
		self.probNdx=descriptor[0]-1
		self.n=descriptor[1]
		self.m=descriptor[2]
		self.s=descriptor[3]
		
		self.name="%s_%d_%d" % (self.namelist[self.probNdx], self.m, self.s)
		
		self.initial=_mwbm.dfoxs(self.probNdx, self.n, 10.0**self.s)
		
		self.fmin=None
		
	def f(self, x):
		if self.type==1:
			# Piecewise-smooth
			if self.num in self.type1set:
				x1=np.where(x>=0, x, 0.0)
			else:
				x1=x
			return np.abs(_mwbm.dfovec(self.m, x1, self.probNdx)).sum()
		elif self.type==2:
			# Deterministically noisy
			xmax=np.abs(x).max()
			xnorm1=np.abs(x).sum()
			xnorm2=((x**2).sum())**0.5
			phi=0.9*np.sin(100*xnorm1)*np.cos(100*xmax)+0.1*np.cos(xnorm2)
			phi=phi*(4*phi**2-3)
			return (self.epsilon*phi+1.0)*((_mwbm.dfovec(self.m, x, self.probNdx)**2).sum())
		elif self.type==3:
			# Stochastically noisy
			# Here we use np.random.uniform instead of surn01.f
			return ((
				_mwbm.dfovec(self.m, x, self.probNdx)
				*(self.epsilon*np.random.uniform(-1.0, 1.0, self.m)+1.0)
			)**2).sum()
		else:
			# Smooth
			return (_mwbm.dfovec(self.m, x, self.probNdx)**2).sum()
		
	def cpi(self):
		"""
		Returns the common problem interface. 
		
		xmin, fmin, and g are not available. 
		
		The info member of the returned dictionary is itself a dictionary with 
		the following members:
		
			* m - m parameter of the MWBM problem
			* s - s parameter of the MWBM problem
		
		See the :class:`CPI` class for more information. 
		"""
		itf=self.prepareCPI(self.n, m=0)
		itf['name']=self.name
		itf['x0']=self.initial
		itf['f']=MemberWrapper(self, 'f')
		
		itf['info']={
			'm': self.m, 
			's': self.s
		}
		
		return self.fixBounds(itf)
	