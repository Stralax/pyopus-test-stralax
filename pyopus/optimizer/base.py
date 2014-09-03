"""
.. inheritance-diagram:: pyopus.optimizer.base
    :parts: 1

**Base classes for optimization algorithms and plugins 
(PyOPUS subsystem name: OPT)**

Every optimization algorthm should be used in the following way. 

1. Create the optimizer object. 
2. Call the :meth:`reset` method of the object to set the initial point. 
3. Optionally call the :meth:`check` method to check the consistency of 
   settings. 
4. Run the algorithm by calling the :meth:`run` method. 

The same object can be reused by calling the :meth:`reset` method followed by 
an optional call to :meth:`check` and a call to :meth:`run`. 
"""

from ..misc.debug import DbgMsgOut, DbgMsg

import numpy as np
from numpy import sqrt, isinf, Inf, where, zeros, array
from numpy import random
from time import sleep

import sys

__all__ = [ 'RandomDelay', 'Plugin', 'Reporter', 'Stopper', 
			'Optimizer', 'BoxConstrainedOptimizer', 'ConstrainedOptimizer',
			'Filter', 'MemberWrapper' ]

class RandomDelay(object):
	"""
	A wrapper class for introducing a random delay into function evaluation
	
	Objects of this class are callable. On call they evaluate the callable 
	object given by *obj* with the given args. A random delay with uniform 
	distribution specified by the *delayInterval* list is generated and 
	applied before the return value from *obj* is returned. The two members of 
	*delayInterval* list specify the lower and the upper bound on the delay. 
	
	Example::
	
	  from pyopus.optimizer.mgh import RandomDelay
	  
	  def f(x):
		return 2*x
	  
	  # Delayed evaluator with a random delay between 1 and 5 seconds
	  fprime=RandomDelay(f, [1.0, 5.0])
	  
	  # Return f(10) without delay
	  print f(x)
	  
	  # Return f(10) with a random delay between 1 and 5 seconds
	  print fprime(10)
	"""
	def __init__(self, obj, delayInterval): 
		self.obj=obj
		self.delayInterval=delayInterval
		self.start=delayInterval[0]
		self.range=delayInterval[1]-delayInterval[0]
		
		# Seed our own random generator, remember its state and restore original state
		state=random.get_state()
		random.seed()
		self.state=random.get_state()
		random.set_state(state)
	
	def __call__(self, *args): 
		# Switch to our own random generator
		state=random.get_state()
		random.set_state(self.state)
		
		# Generate delay
		s=self.start+self.range*random.rand(1)[0]
		
		# Remember our state and switch back random generator
		self.state=random.get_state()
		random.set_state(state)
		
		# Sleep
		sleep(s)
		
		# Evaluate
		return self.obj(*args)

class Plugin(object):
	"""
	Base class for optimization algorithm plugins.
	
	A plugin is a callable object with the following calling convention
	
	``plugin_object(x, ft, opt, annotation)``
	
	where *x* is an array representing a point in the search space and *ft* is 
	the corresponding cost function value. If *ft* is a tuple the first member 
	is the corresponding cost function value while the second member is and 
	array of nonlinear constraint violations. A violation of 0 means that the 
	corresponding constraint is not violated. Positive (negative) values 
	indicate a violation of the upper (lower) bound. *opt* is a reference to 
	the optimization algorithm where the plugin is installed. 
	
	The plugin's job is to produce output or update some internal structures 
	with the data collected from *x*, *ft*, and *opt*. For transferring 
	auxiliary data not included in *x* or *ft* from remote workers the 
	annotations mechanism can be used. 
	
	A plugin collects this auxiliary data from local structures returns it when 
	it is called with *annotation* set to ``None``. One can say that the 
	annotation is produced. 
	
	If the *annotation* argument that is not ``None`` is passed to the plugin 
	at call time, the plugin must use this data for updating the local 
	structures. One can say that the annotation is consumed. 
	
	Usually the annotation is produced on remote workers when the cost function 
	is evaluated. It is the job of the optimization algorithm to send the value 
	of *ft* along with the corresponding annotations from worker (where the 
	evaluation took place) to the master where the annotation is consumed (by
	a call to the :meth:`newResult` method of the optimization algorithm). 
	This way the master can access all the auxiliary data which is normally 
	produced only on the machine where the evaluation of the cost function 
	takes place. 
	
	If *quiet* is ``True`` the plugin supresses its output. This is useful on 
	remote workers where the output of a plugin is often uneccessary. 
	"""
	def __init__(self, quiet=False):
		# Stop flag
		self.stop=False
		
		# Should the reporter be silent
		self.quiet=quiet
		
		pass
	
	def reset(self):
		"""
		Resets the plugin to its initial state. 
		"""
		pass
	
	def setQuiet(self, quiet):
		"""
		If *quiet* is ``True`` all further output is supressed by the plugin. 
		To reenable it, call this method with *quiet* set to ``False``. 
		"""
		self.quiet=quiet
	
	def __call__(self, x, ft, opt, annotation=None): 
		return None

class Reporter(Plugin):		
	"""
	A base class for plugins used for reporting the cost function value and its 
	details. 
	
	If *onImprovement* is ``True`` the cost function value is reported only 
	when it improves on the best-yet (lowest) cost function value. 
	
	*onIterStep* specifies the number of calls to the reporter after which the 
	cost function value is reported regardless of the *onImprovement* setting. 
	Setting *onIterStep* to 0 disables this feature. 
	
	The value of the cost function at the first call to the reporter (after the 
	last call to the :meth:`reset` method) is always reported. The mechanism 
	for detecting an improvement is simple. It compares the :attr:`niter` and 
	the :attr:`bestIter` attributes of *opt*. The latter becomes equal to the 
	former whenever a new better point is found. See the :meth:`updateBest` 
	method of the optimization algorithm for more details. 
	
	This basic reporter class produces and consumes no annotations. Advanced 
	reporters which report the details of the cost function must implement the 
	annotations mechanism in order for them to work correctly in parallel 
	computing environments. 
	
	If *ft* is a tuple, the first member is the function value, the second
	member are the values of the constraint functions, while the third 
	member are the violations of the constraint functions (0 if no constraint 
	functions are given). 
	
	The reporter prints the function value and the cumulative constraint 
	violation (h). 
	
	The iteration number is obtained from the :attr:`niter` member of the *opt* 
	object passed when  the reporter is called. The best-yet value of the cost 
	function is obtained from the :attr:`f` member of the *opt* object. This 
	member is ``None`` at the first iteration. 
	"""
	
	def __init__(self, onImprovement=True, onIterStep=1):
		Plugin.__init__(self)
		
		# onIterStep=0 turns of regular reporting
		self.onImprovement=onImprovement
		self.onIterStep=onIterStep
		
	def __call__(self, x, ft, opt, annotation=None):
		# This reporter uses no annotations
		
		# We have improvement at first iteration or whenever optimizer says there is improvement
		if opt.f is None or opt.niter==opt.bestIter:
			improved=True
		else:
			improved=False
		
		# Report
		if not self.quiet:
			if (self.onImprovement and improved) or (self.onIterStep!=0 and opt.niter%self.onIterStep==0): 
				# Is ft a tuple
				if type(ft) is tuple:
					# Nonlinear constraint violations given, print cumulative squared violation (h)
					print("iter="+str(opt.niter)+" f="+str(ft[0])+" h="+str((ft[2]**2).sum())+" fbest="+str(opt.f))
				else:
					# No nonlinear constraints, just f
					print("iter="+str(opt.niter)+" f="+str(ft)+" fbest="+str(opt.f))

		# Return annotation
		return None

class Stopper(Plugin):
	"""
	Stopper plugins are used for stopping the optimization algorithm when a 
	particular condition is satisfied. These plugins produce an annotation. 
	The annotation is usually a flag. If this flag is ``True`` the optimization 
	algorithm should be stopped. Annotations enable the stopper to stop the 
	optimization algorithm if the stopping condition is satisfied on some 
	remote worker. 
	
	The actuall stopping (consumption of the annotation) is achieved by 
	setting the :attr:`stop` member of the *opt* object to ``True``. 
	
	This base class merely propagates the stopping condition in the *opt* 
	object at the worker to the *opt* object of the master. 
	"""
	
	def __call__(self, x, ft, opt, annotation=None):
		if annotation is not None: 
			# Use annotation for setting the stop condition
			opt.stop=opt.stop or annotation
		
		# Return annotation
		return opt.stop

class Optimizer(object):
	"""
	Base class for unconstrained optimization algorithms. 
	
	*function* is the cost function (Python function or any other callable 
	object) which should be minimzied. 
	
	If *debug* is greater than 0, debug messages are printed at standard output. 
	
	*fstop* specifies the cost function value at which the algorithm is 
	stopped. If it is ``None`` the algorithm is never stopped regardless of 
	how low the cost function's value gets. 
	
	*maxiter* specifies the number of cost function evaluations after which 
	the algorithm is stopped. If it is ``None`` the number of cost function 
	evaluations is unlimited. 
	
	*nanBarrier* specifies if NaN function values should be treated as 
	infinite thus resulting in an extreme barrier. 
	
	The following members are available in every object of the 
	:class:`Optimizer` class
	
	* :attr:`ndim` - dimension of the problem. Updated when the :meth:`reset` 
	  method is called. 
	* :attr:`niter` - the consecutive number of cost function evaluation.
	* :attr:`x` - the argument to the cost function resulting in the best-yet 
	  (lowest) value.
	* :attr:`f` - the best-yet value of the cost function. 
	* :attr:`bestIter` - the iteration in which the best-yet value of the cost 
	  function was found. 
	* :attr:`bestAnnotations` - a list of annotations produced by the installed 
	  plugins for the best-yet value of the cost function.
	* :attr:`stop` - boolean flag indicating that the algorithm should stop. 
	* :attr:`annotations` - a list of annotations produced by the installed 
	  plugins for the last evaluated cost function value
	* :attr:`plugins` - a list of installed plugin objects
	
	Plugin objects are called at every cost function evaluation or whenever a 
	remotely evaluated cost function value is registered by the 
	:meth:`newResult` method. 
	
	Values of *x* and related members are arrays. 
	"""
	def __init__(self, function, debug=0, fstop=None, maxiter=None, nanBarrier=False):
		# Function subject to optimization, must be picklable for parallel optimization methods. 
		self.function=function
		
		# Debug mode flag
		self.debug=debug
		
		# Problem dimension
		self.ndim=None
		
		# Stopping conditions
		self.fstop=fstop
		self.maxiter=maxiter
		
		# NaN barrier
		self.nanBarrier=nanBarrier
		
		# Iteration counter
		self.niter=0
		
		# Best-yet point
		self.x=None
		self.f=None
		self.bestIter=None
		self.bestAnnotations=None
		
		# Plugins
		self.plugins=[]
		
		# Stop flag
		self.stop=False
		
		# Annotations produced at last cost function evaluation
		self.annotations=None
		
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception 
		if something is wrong. 
		"""
		if (self.fun is None):
			raise Exception, DbgMsg("OPT", "Cost function not defined.")
		
		if self.maxiter is not None and self.maxiter<1:
			raise Exception, DbgMsg("OPT", "Maximum number of iterations must be at least 1.")

	def installPlugin(self, plugin, index=-1):
		"""
		Installs a plugin object at *index*-th position in the plugins list. 
		The old plugin at that position is discarded. 
		
		If *index* is negative, the plugin is installed at the end of the 
		plugins list. 
		
		Returns the index of the installed plugin in the plugins list. 
		"""
		if index<0:
			self.plugins.append(plugin)
			return len(self.plugins)-1
		else:
			self.plugins[index]=plugin
			return index
	
	def fun(self, x, count=True):
		"""
		Evaluates the cost function at *x* (array). If *count* is ``True`` the 
		:meth:`newResult` method is invoked with *x*, the obtained cost 
		function value, and *annotations* argument set to ``None``. This means 
		that the result is registered (best-yet point information are updated) 
		and the plugins are called to produce annotations. 
		
		Use ``False`` for *count* if you need to evaluate the cost function 
		for debugging purposes. 
		
		Returns the value of the cost function at *x*. 
		"""
		# Evaluate
		f=self.function(x)
		
		if self.nanBarrier and np.isnan(f):
			f=np.Inf
		
		# Do the things that need to be done with a new result
		# No annotation is provided telling the newResult() method that the 
		# function evaluation actually happened in this process. 
		if count:
			self.newResult(x, f)
			
		return np.array(f)
	
	def updateBest(self, x, f):
		"""
		Updates best yet function value. 
		Returns ``True`` if an update takes place. 
		"""
		if (self.f is None) or (self.f>f):
			self.f=f
			self.x=x
			self.bestIter=self.niter
			return True
		
		return False
		
	def newResult(self, x, f, annotations=None):
		"""
		Registers the cost function value *f* obtained at point *x* with 
		annotations list given by *annotations*. 
		
		Increases the :attr:`niter` member to reflect the iteration number of 
		the point being registered and updates the :attr:`f`, :attr:`x`, and 
		:attr:`bestIter` members. 
		
		If the *annotations* argument is not given, produces annotations by 
		calling the plugin objects from the :attr:`plugins` member. The 
		plugins produce annotations that get stored in the :attr:`annotations` 
		member. If *f* improves on the best-yet value, the obtained annotations 
		are also stored in the :attr:`bestAnnotations` member. 
		
		If the *annotations* argument is given, it must be a list with as many 
		members as there are plugin objects installed in the optimizer. The 
		annotations list is stored in the :attr:`annotations` member. If *f* 
		improves the best-yet value annotations are also stored in the 
		:attr:`bestAnnotations` member.  Plugins are invoked with *annotations* 
		as their last agrument thus applying the annotations to the objects in 
		the local Python interpreter. 
		
		Finally it is checked if the best-yet value of cost function is below 
		:attr:`fstop` or the number of iterations exceeded :attr:`maxiter`. If 
		any of these two conditions is satisfied, the algorithm is stopped by 
		setting the :attr:`stop` member to ``True``. 
		"""
		# Increase evaluation counter
		self.niter+=1
	
		# Update best-yet
		updated=self.updateBest(x, f)
		
		# If no annotation are given, function evaluation happened in this process
		if annotations is None:
			# Produce a list of None annotations for plugins
			self.annotations=[]
			for plugin in self.plugins:
				self.annotations.append(None)
		else:
			# Put annotations in annotations list
			self.annotations=annotations
		
		# Update best-yet annotations
		if updated:
			self.bestAnnotations=self.annotations
		
		# Annotations are set up. Call plugins. 
		nplugins=len(self.plugins)
		for index in range(0,nplugins):
			plugin=self.plugins[index]
			if plugin is not None:
				stopBefore=self.stop
				
				self.annotations[index]=plugin(x, f, self, self.annotations[index])
				
				if self.debug and self.stop and not stopBefore: 
					DbgMsgOut("OPT", "Run stopped by plugin object.")
		
		# Force stop condition on f<=fstop
		if (self.fstop is not None) and (self.f<=self.fstop):
			self.stop=True
			
			if self.debug:
				DbgMsgOut("OPT", "Function fell below desired value. Stopping.")
		
		# Force stop condition on niter>maxiter
		if self.maxiter is not None and self.niter>=self.maxiter:
			self.stop=True
			
			if self.debug:
				DbgMsgOut("OPT", "Maximal number of iterations exceeded. Stopping.")
	
	def reset(self, x0):
		"""
		Puts the optimizer in its initial state and sets the initial point to 
		be the 1-dimensional array or list *x0*. The length of the array 
		becomes the dimension of the optimization problem 
		(:attr:`ndim` member). 
		"""
		# Debug message
		if self.debug:
			DbgMsgOut("OPT", "Resetting.")
			
		# Determine dimension of the problem from initial point
		x0=array(x0)
		self.ndim=x0.shape[0]
		
		if x0.ndim!=1:
			raise Exception, DbgMsg("OPT", "Initial point must be a vector.")
			
		# Store initial point
		self.x=x0.copy()
		self.f=None
		
		# Reset iteration counter
		self.niter=0
		
		# Reset plugins
		for plugin in self.plugins:
			if plugin is not None:
				plugin.reset()
			
	def run(self):
		"""
		Runs the optimization algorithm. 
		"""
		# Does nothing, reimplement this in a derived class. 
		pass
 

class BoxConstrainedOptimizer(Optimizer):
	"""
	Box-constrained optimizer class 
	
	*xlo* and *xhi* are 1-dimensional arrays or lists holding the lower and 
	upper bounds on the components of *x*. Some algorithms allow the 
	components of *xlo* to be :math:`- \infty` and the components of *xhi* to 
	be :math:`+ \infty`. 
	
	If *extremeBarrierBox* is set to ``True`` the :meth:`fun` method returns 
	:math:`\infty` if the supplied point violates the box constraints. 
	
	See the :class:`Optimizer` class for more information. 
	"""
	def __init__(self, function, xlo=None, xhi=None, debug=0, fstop=None, maxiter=None,
		nanBarrier=False, extremeBarrierBox=False):
		Optimizer.__init__(self, function, debug, fstop, maxiter, nanBarrier)
		
		# Constraints
		self.xlo=xlo
		self.xhi=xhi
		
		self.extremeBarrierBox=False
	
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception if 
		something is wrong. 
		"""
		# Check bounds
		if self.xlo is not None:
			if (self.xlo.ndim!=1 or self.xhi.ndim!=1): 
				raise Exception, DbgMsg("OPT", "Bounds must be one-dimensional vectors.")
		
		if self.xhi is not None:
			if (self.xlo.shape[0]!=self.xhi.shape[0]):
				raise Exception, DbgMsg("OPT", "Bounds must match in length.")
		
		if (self.xlo is not None) and (self.xhi is not None):
			if (self.xlo>=self.xhi).any():
				raise Exception, DbgMsg("OPT", "Lower bound must be below upper bound.")
		
		# Unconstraint checks
		Optimizer.check(self)
		
	def reset(self, x0):
		"""
		Puts the optimizer in its initial state and sets the initial point to 
		be the 1-dimensional array or list *x0*. The length of the array 
		becomes the dimension of the optimization problem 
		(:attr:`ndim` member). 
		The shape of *x* must match that of *xlo* and *xhi*. 
		
		Normalization origin :math:`n_o` and scaling :math:`n_s` are calculated 
		from the values of *xlo*, *xhi*, and intial point *x0*:
		
		* If a lower bound :math:`x_{lo}^i` is :math:`- \infty` 
		  
		  .. math::
		  
		    n_s^i &= 2 (x_{hi}^i - x_0^i) \\\\
		    n_o^i &= x_0^i - n_s^i / 2
		  
		* If an upper bound :math:`x_{hi}^i` is :math:`+ \infty` 
		
		  .. math::

		    n_s^i &= 2 (x_0^i - x_{lo}^i) \\\\
		    n_o^i &= x_0^i - n_s^i / 2
			
		* If both lower and upper bound are infinite
		  
		  .. math::
		  
		    n_s^i &= 2 \\\\
		    n_o^i &= x_0^i 
			
		* If bouth bounds are finite
		
		  .. math::
		    n_s^i &= x_{hi}^i - x_{lo}^i \\\\
		    n_o^i &= x_{lo}
		"""
		x0=array(x0)
		Optimizer.reset(self, x0)
		
		if self.debug:
			DbgMsgOut("BCOPT", "Resetting.")
		
		# The dimension is now known
		# Set default bounds to Inf, -Inf
		if self.xlo is None:
			self.xlo=zeros(self.ndim)
			self.xlo.fill(-Inf)
		else:
			self.xlo=array(self.xlo)
		
		if self.xhi is None:
			self.xhi=zeros(self.ndim)
			self.xhi.fill(Inf)
		else:
			self.xhi=array(self.xhi)
		
		# Check initial point against bounds
		if (x0<self.xlo).any():
			raise Exception, DbgMsg("BCOPT", "Initial point violates lower bound.")
		
		if (x0>self.xhi).any():
			raise Exception, DbgMsg("BCOPT", "Initial point violates upper bound.")
		
		# Normalization (defaults to low-high range)
		self.normScale=self.xhi-self.xlo
		self.normOrigin=self.xlo.copy()
				
		# Update normalization origin and scaling for unbound coordinates based on initial point. 
		ndx=where(isinf(self.xlo) & ~isinf(self.xhi))
		if len(ndx[0])>0:
			self.normScale[ndx]=2*(self.xhi[ndx]-x0[ndx])
			self.normOrigin[ndx]=x0[ndx]-self.normScale[ndx]/2.0
		
		ndx=where(~isinf(self.xlo) & isinf(self.xhi))
		if len(ndx[0])>0:
			self.normScale[ndx]=2*(x0[ndx]-self.xlo[ndx])
			self.normOrigin[ndx]=self.xlo[ndx]
			
		ndx=where(isinf(self.xlo) & isinf(self.xhi))
		if len(ndx[0])>0:
			self.normScale[ndx]=x0[ndx]*0.0+2.0
			self.normOrigin[ndx]=x0[ndx]
		
	def bound(self, x):
		"""
		Fixes components of *x* so that the bounds are enforced. If a component 
		is below lower bound it is set to the lower bound. If a component is 
		above upper bound it is set to the upper bound. 
		"""
		pos=where(x<self.xlo)[0]
		x[pos]=self.xlo[pos]
		
		pos=where(x>self.xhi)[0]
		x[pos]=self.xhi[pos]
	
	def normDist(self, x, y):
		"""
		Calculates normalized distance between *x* and *y*. 
		
		Normalized distance is calculated as 
		
		.. math:: \\sqrt{\\sum_{i=1}^{n} (\\frac{x^i - y^i}{n_s^i})^2}
		"""
		d=(x-y)
		return sqrt(sum((d/self.normScale)**2))
	
	def normalize(self, x):
		"""
		Returnes a normalized point *y* corresponding to *x*. 
		Components of *y* are
		
		.. math:: y^i = \\frac{x^i - n_o^i}{n_s^i}
		
		If both bounds are finite, the result is within the :math:`[0,1]` 
		interval. 
		"""
		return (x-self.normOrigin)/self.normScale
	
	def denormalize(self, y):
		"""
		Returns a denormalized point *x* corresponding to *y*. 
		Components of *x* are
		
		.. math:: x^i = y^i n_s^i + n_o^i
		"""
		return y*self.normScale+self.normOrigin
		
	def fun(self, x, count=True):
		"""
		First checks if *x* is within bounds. If bounds are violated an 
		exception is raised. 
		
		Evaluates the cost function at *x* (array). If *count* is ``True`` the 
		:meth:`newResult` method is invoked with *x*, the obtained cost 
		function value, and *annotations* argument set to ``None``. This means 
		that the result is registered (best-yet point information are updated) 
		and the plugins are called to produce annotations. 
		
		Use ``False`` for *count* if you need to evaluate the cost function 
		for debugging purposes. 
		
		Returns the value of the cost function at *x*. 
		"""
		
		# Check box constraint violations
		violatedLo=(x<self.xlo).any()
		violatedHi=(x>self.xhi).any()
		
		# Enforce box constraints if extreme barrier approach is used
		if self.extremeBarrierBox:
			if violatedLo or violatedHi:
				return Inf
		else:
			if violatedLo:
				raise Exception, DbgMsg("BCOPT", "Point violates lower bound.")
			
			if violatedHi:
				raise Exception, DbgMsg("BCOPT", "Point violates upper bound.")
		
		f=Optimizer.fun(self, x, count)
		
		if self.nanBarrier and np.isnan(f):
			f=np.Inf
			
		return np.array(f)
	
class ConstrainedOptimizer(BoxConstrainedOptimizer):
	"""
	Constrained optimizer class 
	
	*xlo* and *xhi* are 1-dimensional arrays or lists holding the lower and 
	upper bounds on the components of *x*. Some algorithms allow the 
	components of *xlo* to be :math:`- \infty` and the components of *xhi* to 
	be :math:`+ \infty`. 
	
	*constraints* is a function that returns an array holding the values of 
	the general nonlinear constraints. 
	
	*clo* and *chi* are vectors of lower and upper bounds on the constraint 
	functions in *constraints*. Nonlinear constraints are of the form 
	:math:`\leq c_{lo} \leq f(x) \leq c_{hi}`. 
	
	*fc* is a function that simultaneously evaluates the function and the 
	constraints. When it is given, *function* and *constraints* must be 
	``None``. 
	
	If *nanBarrier* is set to ``True`` the :meth:`funcon` method returns 
	:math:`\infty` if the function value is ``NaN``. 
	
	See the :class:`BoxConstrainedOptimizer` class for more information. 
	"""
	def __init__(self, function, xlo=None, xhi=None, constraints=None, 
		clo=None, chi=None, fc=None, debug=0, fstop=None, maxiter=None, nanBarrier=False, 
		extremeBarrierBox=False):
		BoxConstrainedOptimizer.__init__(self, function, xlo, xhi, debug, fstop, maxiter, nanBarrier, extremeBarrierBox)
		# Constraints
		self.constraints=constraints
		
		# Function and constraints
		self.fc=fc
		
		if fc is not None and (function is not None or constraints is not None): 
			raise Exception, DbgMsg("COPT", "When fc is given, function and constraints must be None.")
		
		# Constraint bounds
		self.clo=clo
		self.chi=chi
		
	def check(self):
		"""
		Checks the optimization algorithm's settings and raises an exception if 
		something is wrong. 
		"""
		# Unconstrained and box constrained checks
		BoxConstrainedOptimizer.check(self)
		
		# Nonlinear constraint checks
		if self.constraints is not None:
			if (self.clo.ndim!=1 or self.chi.ndim!=1): 
				raise Exception, DbgMsg("COPT", "Constraint bounds must be one-dimensional vectors.")
			
			if (self.clo.shape[0]!=self.chi.shape[0]):
				raise Exception, DbgMsg("COPT", "Constraint bounds must match in length.")
			
			if (self.clo>self.chi).any():
				raise Exception, DbgMsg("COPT", "Lower constraint bound must not be greater than upper constraint bound.")
		
	def reset(self, x0):
		"""
		Puts the optimizer in its initial state and sets the initial point to 
		be the 1-dimensional array or list *x0*. The length of the array 
		becomes the dimension of the optimization problem 
		(:attr:`ndim` member). 
		The shape of *x* must match that of *xlo* and *xhi* and *x* must 
		be within the bounds specified by *xlo* and *xhi*. 
		
		See the :meth:`reset` method of :class:`BoxConstrainedOptimizer` class 
		for more information. 
		"""
		x0=array(x0)
		BoxConstrainedOptimizer.reset(self, x0)
		
		if self.debug:
			DbgMsgOut("COPT", "Resetting.")
			
		# Default constraint bounds - don't known number of constraints, error 
		if (
			(self.constraints is not None or self.fc is not None) and 
			self.clo is None and self.chi is None
		):
			raise Exception, DbgMsg("COPT", "Cannot deduce the number of constraints")
		
		if (self.constraints is not None or self.fc is not None):
			if self.clo is None:
				self.clo=zeros(self.chi.shape[0])
				self.clo.fill(-Inf)
			else:
				self.clo=array(self.clo)
			
			if self.chi is None:
				self.chi=zeros(self.clo.shape[0])
				self.chi.fill(Inf)
			else:
				self.chi=array(self.chi)
		
			# Count nonlinear constraints
			self.nc=self.clo.shape[0]
		else:
			self.nc=0
		
		# Reset nonlinear constraint values at best point
		self.c=None
	
	def fun(self, x, count=True):
		"""
		The use of this function is not allowed in constrained optimization.
		"""
		raise DbgMsg("COPT", "fun() is not allowed. Use funcon().")
		
	def funcon(self, x, count=True):
		"""
		Evaluates the cost function and the nonlinear constraints at *x*. 
		
		If *count* is ``True`` the :meth:`newResult` method is invoked with 
		*x*, the obtained cost function value, the nonlinear constraint 
		values, and the *annotations* argument set to ``None``. 
		This means that the result is registered (best-yet point information 
		are updated) and the plugins are called to produce annotations. 
		
		Use ``False`` for *count* if you need to evaluate the cost function 
		and the constraints for debugging purposes. 
		
		Returns the value of the cost function at *x* adjusted for extreme 
		barrier (i.e. ``Inf`` when box constraints are violated or the function 
		value is ``Nan``) and a vector of constraint function values. 
		"""
		
		# Check box constraint violations
		violatedLo=(x<self.xlo).any()
		violatedHi=(x>self.xhi).any()
		
		# No function value
		# Enforce box constraints with extreme barrier approach 
		if self.extremeBarrierBox:
			if violatedLo or violatedHi:
				f=Inf
				c=np.array([])
				return f, c
		else:
			if violatedLo:
				raise Exception, DbgMsg("BCOPT", "Point violates lower bound.")
			
			if violatedHi:
				raise Exception, DbgMsg("BCOPT", "Point violates upper bound.")
		
		# Do we have fc
		if self.fc is not None: 
			# Yes
			# Evaluate f and c
			(f,c)=self.fc(x)
		else:
			# No
			# Evaluate constraints 
			if self.constraints is not None:
				c=self.constraints(x)
			else:
				c=np.array([])
		
			# Evaluate function (always)
			f=self.function(x)
			
			# Nan barrier
			if self.nanBarrier and np.isnan(f):
				f=np.Inf
		
		# Register result
		if count:
			self.newResult(x, f, c)

		return np.array(f), np.array(c)
	
	def constraintViolation(self, c):
		"""
		Returns constraint violation vector. Negative values correspond to 
		lower bound violation while positive values correspond to upper bound 
		violation. 
		
		Returns 0 if *c* is zero-length. 
		"""
		if c.size>0:
			vlo=c-self.clo
			vlo=np.where(vlo>=0.0, 0.0, vlo)
			
			vhi=c-self.chi
			vhi=np.where(vhi<=0.0, 0.0, vhi) 
			
			return vlo+vhi
		else:
			return np.array([])
	
	def aggregateConstraintViolation(self, c, useL2squared=False):
		h=self.constraintViolation(c)
		if h.size==0:
			return 0.0
		else:
			if useL2squared:
				return (h**2).sum() # L2
			else:
				return np.abs(h).sum() # L1
		
	def updateBest(self, x, f, c):
		"""
		Updates best yet function and constraint values. 
		
		Calculates cumulative squared constraint violation (h). It is 0 if 
		there are no constraints. 
		
		If h<hbest, replace best point.
		If h==hbest and f<fbest, replace best point.
		
		Returns ``True`` if an update takes place. 
		"""
		if self.f is None:
			self.f=f
			self.x=x
			self.c=c
			self.bestIter=self.niter
			return True
		else:
			h=self.aggregateConstraintViolation(c)
			hbest=self.aggregateConstraintViolation(self.c)
			
			if (h<hbest) or (h==hbest and f<self.f):
				self.f=f
				self.x=x
				self.c=c
				self.bestIter=self.niter
				return True
		
		return False
		
	def newResult(self, x, f, c, annotations=None):
		"""
		Registers the cost function value *f* and constraints values *c* 
		obtained at point *x* with annotations list given by *annotations*. 
		
		Increases the :attr:`niter` member to reflect the iteration number of 
		the point being registered and updates the :attr:`f`, :attr:`x`, 
		:attr:`c`, and :attr:`bestIter` members. 
		
		See the :meth:`newResult` method of the :class:`Optimizer` class for 
		more information. 
		"""
		# Increase evaluation counter
		self.niter+=1
	
		# Update best-yet
		updated=self.updateBest(x, f, c)
		
		# If no annotation are given, function evaluation happened in this process
		if annotations is None:
			# Produce a list of None annotations for plugins
			self.annotations=[]
			for plugin in self.plugins:
				self.annotations.append(None)
		else:
			# Put annotations in annotations list
			self.annotations=annotations
		
		# Update best-yet annotations
		if updated:
			self.bestAnnotations=self.annotations
		
		# Annotations are set up. Call plugins. 
		nplugins=len(self.plugins)
		for index in range(0,nplugins):
			plugin=self.plugins[index]
			if plugin is not None:
				stopBefore=self.stop
				self.annotations[index]=plugin(x, (f,c,self.constraintViolation(c)), self, self.annotations[index])
				
				if self.debug and self.stop and not stopBefore: 
					DbgMsgOut("OPT", "Run stopped by plugin object.")
		
		# Force stop condition on f<=fstop
		if (self.fstop is not None) and (self.f<=self.fstop):
			self.stop=True
			
			if self.debug:
				DbgMsgOut("OPT", "Function fell below desired value. Stopping.")
		
		# Force stop condition on niter>maxiter
		if self.maxiter is not None and self.niter>=self.maxiter:
			self.stop=True
			
			if self.debug:
				DbgMsgOut("OPT", "Maximal number of iterations exceeded. Stopping.")


class Filter:
	def __init__(self, hmax=0.0, debug=0):
		"""
		All points are stored in a dictionaey with keys of 
		the form (f,h). 
		
		The value stored alongside (f,h) can be anything. 
		
		A point (f,h) dominates (f0,h0) if 
		
		* h<h0 and f<=f0 or 
		* h<=h0 and f<f0 
		
		(f,h) is dominated by the filter if h>hmax.
		
		No point in the filter dominates any other point in the filter. 
		
		hmax=0 results in extreme barrier behavior. 
		"""
		self.debug=debug
		self.reset(hmax)
		
	def reset(self, hmax=None):
		"""
		Resets the filter. 
		
		Points are stored in a dictionary with h as key. 
		Dictionary values are tuples of the form (f, misc). 
		There can be only one point for every h0 value. 
		"""
		self.points={}
		if hmax is not None:
			self.hmax=hmax
			
	def updateHmax(self, hmax):
		"""
		Updates hmax and purges points with h>hmax. 
		"""
		self.hmax=hmax
		toDelete=[]
		for h0,value in self.points.iteritems():
			if h0>self.hmax:
				toDelete.append(h0)
		
		for h0 in toDelete:
			del self.points[h0]
	
	def orderedHlist(self):
		"""
		Returns h values in increasing order. 
		"""
		hlist=self.points.keys()
		hlist.sort()
		return hlist
	
	def orderedPoints(self):
		"""
		Returns the f and h values ordered by increasing h. 
		"""
		hlist=self.points.keys()
		hlist.sort()
		flist=[]
		for h in hlist:
			f,dummy=self.points[h]
			flist.append(f)
		
		return flist, hlist
	
	def bestFeasible(self):
		"""
		Returns (f,h,misc) of the feasible point. 
		
		Returns (None, None, None) if no such point exists. 
		"""
		hlist=self.orderedHlist()
		if len(hlist)==0 or hlist[0]>0.0:
			return (None, None, None)
		else:
			(f0, misc0)=self.points[hlist[0]]
			return(f0, hlist[0], misc0)
	
	def leastInfeasible(self):
		"""
		Returns (f,h,misc) of the infeasible point with lowest h. 
		
		Returns (None, None, None) if no such point exists. 
		"""
		hlist=self.orderedHlist()
		if len(hlist)==0:
			# Empty filter
			return (None, None, None)
		elif hlist[0]>0.0:
			# Filter with only infeasible points
			(f0, misc0)=self.points[hlist[0]]
			return(f0, hlist[0], misc0)
		elif len(hlist)==1:
			# Only feasible point
			return (None, None, None)
		else:
			# Feasible point and infesible points
			(f0, misc0)=self.points[hlist[1]]
			return(f0, hlist[1], misc0)
		
	def mostInfeasible(self):
		"""
		Returns (f,h,misc) of the infeasible point with highest h. 
		
		Returns (None, None, None) if no such point exists. 
		"""
		hlist=self.orderedHlist()
		if len(hlist)==0:
			# Empty filter
			return (None, None, None)
		elif hlist[-1]==0.0:
			# Filter with only feasible point
			return (None, None, None)
		else:
			(f0, misc0)=self.points[hlist[-1]]
			return(f0, hlist[-1], misc0)
		
	def position(self, f, h):
		"""
		Returns the position of h in the ordered list of h values. 
		
		0 ... feasible point
		1 ... best infeasible point
		2 ... second infeasible point 
		...
		
		Returns ``None`` if the point is not in the filter. 
		"""
		hlist=self.orderedHlist()
		try:
			ii=hlist.index(h)
		except:
			# Empty filter or not found
			return None
		
		(f0, misc0)=self.points[h]
		if f!=f0:
			# Function value does not match
			return None
		
		if hlist[0]==0.0:
			# Have feasible point
			return ii
		else:
			# No feasible point in filter
			return ii+1
		
	def accept(self, f, h, misc):
		"""
		Checks a point against the filter. 
		
		If h>hmax the point does not dominate nor is dominated. 
		Such a point is rejected. 
		
		If filter is empty, a point is accepted. Such a point is 
		considered to dominate filter. 
		
		If point dominates any filter point it is accepted. 
		Dominated filter points are deleted. 
		
		If a point is dominated by any filter point it is rejected. 
		If a point does not dominate nor is dominated it is accepted. 
		
		Returns boolean tuple (dominates, dominated, accepted). 
		"""
		
		if h>self.hmax:
			if self.debug>0:
				DbgMsgOut("FILT", "h>hmax, point rejected")
			# does not dominate, not dominated, rejected
			return (False, False, False)
		
		if len(self.points)==0:
			if self.debug>0:
				DbgMsgOut("FILT", "empty filter, point accepted")
			self.points[float(h)]=(f,misc)
			# dominates, not dominated, accepted
			return (True, False, True)
		
		# Go through all filter points, check if they are dominated by (f,h) 
		# Make a list of dominated points
		dominated=[]
		for h0, value in self.points.iteritems():
			(f0, misc0)=value
			if self.dominates(f, h, f0, h0):
				dominated.append(h0)
		
		# Purge dominated points
		for h0 in dominated:
			del self.points[h0]
		
		# If at least one filter point was dominated, accept point
		if len(dominated)>0:
			self.points[float(h)]=(f,misc)
			if self.debug>0:
				DbgMsgOut("FILT", "dominates %d points, point accepted" % len(dominated))
			# dominates, not dominated, accepted
			return (True, False, True)
		
		# Check if (f,h) is dominated by any filter point
		for h0, value in self.points.iteritems():
			(f0, misc0)=value
			if self.dominates(f0, h0, f, h):
				if self.debug>0:
					DbgMsgOut("FILT", "dominated by filter, point rejected")
				# does not dominate, dominated, rejected
				return (False, True, False)
		
		# Got to this point so (f,h) is not dominated. Accept it. 
		self.points[float(h)]=(f,misc)
		if self.debug>0:
			DbgMsgOut("FILT", "does not dominate nor dominated by filter, point accepted")
		# does not dominate, not dominated, accepted
		return (False, False, True)
	
	@staticmethod
	def dominates(f, h, f0, h0):
		"""
		Returns if (f,h) dominates (f0,h0). 
		"""
		if (h<h0 and f<=f0) or (h<=h0 and f<f0):
			return True
		else:
			return False
		
		
			
# To be removed - obsolete code
class Filter1:
	def __init__(self, hmax=0.0, debug=0):
		"""
		There is only one feasible point. 
		
		Infeasible points are stored in a dictionaey with keys of 
		the form (f,h). 
		
		The value stored alongside (f,h) can be anything. 
		
		A point (f,h) dominates (f0,h0) if 
		
		* h<h0 and f<=f0 or 
		* h<=h0 and f<f0 
		
		(f,h) is dominated by the filter if h>hmax.
		
		No point in the filter domnates any other point in the filter. 
		
		hmax=0 results in extreme barrier behavior. 
		
		"""
		self.debug=debug
		self.reset(hmax)
		
	def reset(self, hmax=None):
		"""
		Resets the filter. 
		"""
		self.filterF=None
		self.filterI={}
		if hmax is not None:
			self.hmax=hmax
	
	def accept(self, f, h, misc):
		"""
		Return s a pair (dominates, dominated, accepted) indicating if 
		the point dominates any point in the filter, if the point is 
		dominated by any point in the filter, and if the point was 
		accepted to the filter. 
		
		Filter points dominated by (f,h) are removed and (f,h) is 
		added to the filter. 
		
		If (f,h) is not dominated by any point in the filter and 
		h<=hmax, (f,h) is added to the filter. 
		"""
		if self.debug>0:
			DbgMsgOut("FILT", "hmax=%s" % (str(self.hmax)))
			if self.filterF is None:
				DbgMsgOut("FILT", "Feasible: None")
			else:
				DbgMsgOut("FILT", "Feasible:   f=%s" % (str(self.filterF[0])))
			DbgMsgOut("FILT", "Infeasible:"+str(self.filterI.keys()))
		
		# Assume point dominates no filter point
		dominates=False
		
		# Assume point is not accepted
		accepted=False
		
		# Assume point is not dominated
		dominated=False
		
		# Feasible
		if h==0.0:
			if self.filterF is None:
				# (f,h) is the first feasible point
				self.filterF=(f,misc)
				accepted=True
				dominates=True
				dominated=False
				if self.debug>0:
					DbgMsgOut("FILT", "First feasible point accepted.")
			elif f<self.filterF[0]:
				# (f,h) dominates best feasible, replace best feasible
				self.filterF=(f,misc)
				accepted=True
				dominates=True
				dominated=False
				if self.debug>0:
					DbgMsgOut("FILT", "Feasible point dominates best feasible point, accepted.")
			else:
				dominates=False
				dominated=True
				if self.debug>0:
					DbgMsgOut("FILT", "Feasible point dominated by best feasible point.")
		
		# Check if the point dominates any infeasible point
		if self.purgeDominatedI(f, h)>0:
			# (f,h) dominates at least one infesiable point, accept
			dominates=True
			if self.debug>0:
				DbgMsgOut("FILT", "Point dominates at least one infeasible filter point")
		
			# If not accepted yet, accept
			if not accepted:
				accepted=True
				self.filterI[(float(f),float(h))]=misc
				if self.debug>0:
					DbgMsgOut("FILT", "Point accepted.")
		else:
			if self.debug>0:
				DbgMsgOut("FILT", "Point dominates no infeasible filter point.")
		
		# Infeasible and not accepted because it dominates no point in filter
		if h>0.0 and not accepted:
			# Is it dominated by best feasible
			if self.filterF is not None and Filter.dominates(self.filterF[0], 0.0, f, h):
				dominated=True
				if self.debug>0:
					DbgMsgOut("FILT", "Point dominated by the best feasible point.")
		
			# Is it dominated by any infeasible point
			for key,value in self.filterI.iteritems():
				# Point dominated by filter point
				f0,h0=key 
				if Filter.dominates(f0, h0, f, h):
					if self.debug>0:
						DbgMsgOut("FILT", "Point dominated by infeasible filter point.")
					dominated=True
					break
				elif f0==f and h0==h:
					if self.debug>0:
						DbgMsgOut("FILT", "Point equal to filter point.")
					dominated=True
					break
					
			# Not dominated and h<hmax, accept it
			if not dominated and h<=self.hmax:
				accepted=True
				self.filterI[(float(f),float(h))]=misc
				if self.debug>0:
					DbgMsgOut("FILT", "Infeasible point not dominated and h<=hmax, accepted")
			else:
				if self.debug>0:
					DbgMsgOut("FILT", "Infeasible point dominated or h>hmax, rejected")
		
		# Update best infeasible point
		
		# print dominates, dominated, accepted
		
		# Return value (dominates, dominated)
		return (dominates, dominated, accepted)
	
	def updateHmax(self, hmax):
		"""
		Updates hmax and purges points (f,h) with h>hmax. 
		"""
		self.hmax=hmax
		toDelete=[]
		for key,value in self.filterI.iteritems():
			f,h = key
			if h>self.hmax:
				toDelete.append(key)
		
		for key in toDelete:
			del self.filterI[key]
				
	def purgeDominatedI(self, f, h):
		toRemove=[]
		for key,value in self.filterI.iteritems():
			f0,h0=key 
			# Point dominates filter point
			if Filter.dominates(f,h,f0,h0):
				# Remove from filter
				toRemove.append(key)
		for key in toRemove:
			del self.filterI[key]
		if len(toRemove)>0:
			if self.debug>0:
				DbgMsgOut("FILT", "%d filter points dominated, removed from filter" % (len(toRemove)))
		
		return len(toRemove)
	
	def bestInfeasible(self):
		"""
		Returns (f,h,misc) for the infeasible point with lowest f. 
		"""
		flowest=None
		hlowest=None
		bestEntry=None
		for key,misc in self.filterI.iteritems():
			f=key[0]
			h=key[1]
			if flowest is None or f<flowest:
				flowest=f
				hlowest=h
				bestEntry=misc
		
		return flowest, hlowest, bestEntry
	
	def mostInfeasible(self):
		"""
		Returns (f,h,misc) for the infeasible point with highest h. 
		"""
		hhighest=None
		fhighest=None
		bestEntry=None
		for key,misc in self.filterI.iteritems():
			f=key[0]
			h=key[1]
			if hhighest is None or h>hhighest:
				fhighest=f
				hhighest=h
				bestEntry=misc
		
		return fhighest, hhighest, bestEntry
	
	def leastInfeasible(self):
		"""
		Returns (f,h,misc) for the infeasible point with lowest h. 
		"""
		hlowest=None
		fval=None
		entry=None
		for key,misc in self.filterI.iteritems():
			f=key[0]
			h=key[1]
			if hlowest is None or h<hlowest:
				fval=f
				hlowest=h
				entry=misc
		
		return fval, hlowest, entry
		
	
	def bestFeasible(self):
		"""
		Returns (f,h,misc) for the best feasible point 
		(the one with lowest f). 
		"""
		if self.filterF is not None:
			return self.filterF[0], 0.0, self.filterF[1]
		else:
			return None, None, None
	
	def improving(self, f, h):
		"""
		Returns ``True`` if the step improves 
		"""
		pass
	
	@staticmethod
	def dominates(f, h, f0, h0):
		"""
		Returns if (f,h) dominates (f0,h0). 
		"""
		if (h<h0 and f<=f0) or (h<=h0 and f<f0):
			return True
		else:
			return False
