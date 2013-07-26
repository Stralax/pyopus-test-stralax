"""
.. inheritance-diagram:: pyopus.problems.cpi
    :parts: 1

**Common problem interface (PyOPUS subsystem name: CPI)**

Common problem interface (CPI) is a picklable dictionary containing all the 
information that is needed to describe an optimization problem. 

The dictionary contains the following members:
	
	* setup - Setup function. If not ``None`` this function must be called 
	          just before the problem is evaluated for the first time. 
	* name  - problem name
	* n     - number of variables
	* m     - number of nonlinear constraints
	* x0    - the initial point
	* f     - returns the cost function value
	* g     - returns the cost function gradient
	* c     - returns the vector of nonlinear constraints
	* cg    - returns the Jacobian of the constraint functions, 
	          one row corresponds to one constraint, columns represent variables
	* fc    - returns the cost function value and the constraint function values 
	* xlo   - a vector of lower bounds on variables
	* xhi   - a vector of upper bounds on variables
	* clo   - a vector of lower bounds on nonlinear constraints
	* chi   - a vector of upper bounds on nonlinear constraints
	* fmin  - best known minimum function value
	* xmin  - best known minimum 
	* info  - additional problem information dictionary (suite dependent)
	
Lower and upper bounds are always defined. If some bound is not defined, it is 
set to +Inf or -Inf. If some memeber is not available it is set to None. 

If the ``setup`` member is not ``None`` the problem belongs to a suite where 
multiple problems share internal variables. For such problems the setup 
function should be called just before the first problem evaluation. If later 
the setup function of a different problem from the same suite is called the 
values of the shared internal variables change and all subsequent evaluations 
of the previous problem result in incorrect values. 

This class is inherited by optimization problems that support CPI.
The :meth:`cpi` method returns the CPI dictionary of the problem. 

This module is independent of PyOPUS, meaning that it can be taken as is 
and used as a module in some other package. 

Classes that inherit this class must reimplement the :meth:`cpi` method. 
"""

try:
	from ..misc.debug import DbgMsg
except:
	def DbgMsg(x, y):
		return x+": "+y
import numpy as np

__all__ = [ 'CPI', 'MemberWrapper' ]

			
class CPI(object):
	def __init__(self):
		pass
	
	def prepareCPI(self, n, m):
		"""
		Prepares a blank CPI dictionary for a problem with *n* variables and 
		*m* nonlinear constraints. 
		
		Sets missing members to ``None`` or 0. 
		"""
		return {
			"setup": None, 
			"name": "unknown", 
			"n": n, 
			"m": m, 
			"x0": None, 
			"f": None, 
			"g": None, 
			"c": None, 
			"cg": None, 
			"fc": None, 
			"xlo": None, 
			"xhi": None, 
			"clo": None, 
			"chi": None, 
			"fmin": None, 
			"xmin": None, 
			"info": {}, 
		}
		
	def fixBounds(self, itf):
		"""
		Set default bounds and change <-1e20 (>1e20) to -Inf(+Inf).
		Assumes n and m are already set. 
		"""
		if itf['xlo'] is None:
			itf['xlo']=np.zeros(itf['n'])
			itf['xlo'].fill(-np.Inf)
			
		if itf['xhi'] is None:
			itf['xhi']=np.zeros(itf['n'])
			itf['xhi'].fill(np.Inf)
			
		if itf['m']>0 and itf['clo'] is None:
			itf['clo']=np.zeros(itf['m'])
			itf['clo'].fill(-np.Inf)
			
		if itf['m']>0 and itf['chi'] is None:
			itf['chi']=np.zeros(itf['m'])
			itf['chi'].fill(np.Inf)
		
		itf['xlo']=np.where(itf['xlo']<=-1e20, -np.Inf, itf['xlo'])
		itf['xhi']=np.where(itf['xhi']>=1e20, np.Inf, itf['xhi'])
		
		if itf['m']>0:
			itf['clo']=np.where(itf['clo']<=-1e20, -np.Inf, itf['clo'])
			itf['chi']=np.where(itf['chi']>=1e20, np.Inf, itf['chi'])
			
		return itf
		
	def cpi(self):
		raise Exception, DbgMsg("CPI", "Common problem interface is not su[pported by this problem.")

class MemberWrapper(object):
	"""
	Wraps a member function in a callable object. 
	
	*obj* is the object and *memberName* is the name of the member to wrap. 
	"""
	
	def __init__(self, obj, memberName):
		self.obj=obj
		self.n=memberName
		self.compile()
	
	def compile(self):
		self.f=getattr(self.obj, self.n)
		
	def __call__(self, *args, **kwargs):
		return self.f(*args, **kwargs)
	
	# For pickling - copy object's dictionary and remove members 
	# with references to member functions so that the object can be pickled. 
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['f']
		
		return state
	
	# For unpickling - update object's dictionary and rebuild members with references
	# to member functions. 
	def __setstate__(self, state):
		self.__dict__.update(state)
		self.compile()
		
