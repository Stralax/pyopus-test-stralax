# Optimizer package

# Conventions
#   1 an object from the class of a method is created
#   2 method properties are set by writing to object attributes
#   3 if any property was changed, call the check() method
#   4 call reset(x0) to set up the method and the initial point
#   5 call run() method
#   6 after a run is finished you can run the sequence
#     2, 3, 5
#     2, 3, 4, 5
#     4, 5
#
#   check() only checks, it doesn't store anything
#   reset() can do some intializations
#   check() is automatically called when run() starts
#   reset() and check() do not evaluate the points
#   the initial point is evaluated in run()

from ..misc.debug import DbgMsgOut, DbgMsg

from numpy import sqrt, isinf, Inf, where, zeros

import sys

__all__ = [ 'Plugin', 'Reporter', 'Stopper', 'Optimizer', 'BoxConstrainedOptimizer' ]

# ---------
# Basic plugin class
class Plugin(object):
	"Basic plugin class"
	
	def __init__(self, quiet=False):
		# Stop flag
		self.stop=False
		
		# Should the reporter be silent
		self.quiet=quiet
		
		pass
	
	def reset(self):
		pass
	
	def setQuiet(self, quiet):
		self.quiet=quiet
	
	# opt is the reference to the optimizer. 
	# Be careful what you change in there. 
	def __call__(self, x, f, opt, annotation=None): 
		return None

# Basic reporter class
# Uses only iter, x, f
# No annotations are needed
class Reporter(Plugin):		
	"Sample reporter class"
	
	def __init__(self, onImprovement=True, onIterStep=1):
		Plugin.__init__(self)
		
		# onIterStep=0 turns of regular reporting
		self.onImprovement=onImprovement
		self.onIterStep=onIterStep
		
	# This function does the reporting. 
	# It should return True if the report includes anything else but iter, x, or f. 
	def __call__(self, x, f, opt, annotation=None):
		# This reporter uses no annotations
		
		# We have improvement at first iteration or whenever optimizer says there is improvement
		if opt.f is None or opt.niter==opt.bestIter:
			improved=True
		else:
			improved=False
		
		# Report
		if not self.quiet:
			if (self.onImprovement and improved) or (self.onIterStep!=0 and opt.niter%self.onIterStep==0): 
				print("iter="+str(opt.niter)+" f="+str(f)+" fbest="+str(opt.f))
		
		# Return annotation
		return None

# ---------
# Basic stopper class
class Stopper(Plugin):
	"Sample stopper class"
	
	# This function sets the stop attribute of the plugin if the algorithm should stop. 
	# Details needed by the master to evaluate the stop condition must be returned as
	# the annotation of this plugin. 
	def __call__(self, x, f, opt, annotation=None):
		if annotation is not None: 
			# Use annotation for getting the stop condition
			opt.stop=opt.stop or annotation
		
		# Return annotation
		return opt.stop

# ---------
# Basic optimzer class
class Optimizer(object):
	"General optimizer class"
	
	# Constructor
	def __init__(self, function, debug=0):
		# Function subject to optimization, must be picklable for parallel optimization methods. 
		self.function=function
		
		# Debug mode flag
		self.debug=debug
		
		# Problem dimension
		self.ndim=None
		
		# Stopping conditions
		self.fstop=None
		self.maxiter=None
		
		# Iteration counter
		self.niter=0
		
		# Best-yet point
		self.x=None
		self.f=None
		self.bestIter=None
		self.bestAnnotations=None
		
		# Plugins
		self.plugins=[]
		
		# Annotations
		self.annotations=None
		
		# Stop flag
		self.stop=False
			
	# Checks and initial point evaluation
	def check(self):
		if (self.fun is None):
			raise Exception, DbgMsg("OPT", "Cost function not defined.")
		
		if self.maxiter is not None and self.maxiter<1:
			raise Exception, DbgMsg("OPT", "Maximum number of iterations must be at least 1.")

	# Evaluate initial point
	def evaluateInitial(self):
		# Evaluate initial point if needed
		if self.f is None:
			self.f=self.fun(self.x)
			
			# Debug message
			if self.debug:
				DbgMsgOut("OPT", "Initial point f="+str(self.f))
	
	# Install plugin object
	def installPlugin(self, plugin, index=-1):
		if index<0:
			self.plugins.append(plugin)
			return len(self.plugins)-1
		else:
			self.plugins[index]=plugin
			return index
	
	# Evaluate function, handle new result if count is True
	def fun(self, x, count=True):
		# Evaluate
		f=self.function(x)
		
		# Do the things that need to be done with a new result
		# No annotation is provided telling the newResult() method that the 
		# function evaluation actually happened in this process. 
		if count:
			self.newResult(x, f)
			
		return f
	
	# Handle new result
	# Calls plugins, and checks the fstop and maxiter stopping conditions. 
	# Called automatically by fun() with annotations=None
	#   and generates None annotations for all plugins
	# If annotations is not None
	#   stores given annotations in the annotations attribute. 
	# Plugins are given their respective annotations from the annotations attribute. 
	# Should be called manually on master side if the evaluation happened on a remote process 
	# and the result (x, f) was received from a remote process. Annotations must be sent 
	# along with the result from remote the process in order for plugins to work correctly. 
	def newResult(self, x, f, annotations=None):
		# Increase evaluation counter
		self.niter+=1
	
		# Update best-yet
		if (self.f is None) or (self.f>f):
			self.f=f
			self.x=x
			self.bestIter=self.niter
			updated=True
		else:
			updated=False
		
		# If no annotation is given, function evaluation happened in this process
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
	
	# Reset opptimizer, set initial point
	def reset(self, x0):
		# Debug message
		if self.debug:
			DbgMsgOut("OPT", "Resetting.")
			
		# Determine dimension of the problem from initial point
		self.ndim=x0.shape[0]
		
		if x0.ndim!=1:
			raise Exception, DbgMsg("OPT", "Initial point must be a vector.")
			
		if x0.shape[0] != self.ndim:
			raise Exception, DbgMsg("OPT", "Initial point must be of same dimensionality as the bounds.")

		# Store initial point
		self.x=x0
		self.f=None
		
		# Reset iteration counter
		self.niter=0
		
		# Reset plugins
		for plugin in self.plugins:
			if plugin is not None:
				plugin.reset()
			
	# Run optimizer
	def run(self):
		# This only resets the stop flag
		self.stop=False

# ---------
# Constraints
class Constraints(object):
	"General constraints class"
		
# ---------
# Box constraints class
class BoxConstraints(Constraints):
	"Box constraints class"
	
	# Constructor
	def __init__(self, xlo=None, xhi=None):
		# Constraints
		self.xlo=xlo
		self.xhi=xhi
		
		# Warning - normalization and denormalization will work only after normScaling and normOrigin are set. 
		
	# Checks
	def check(self):
		if self.xlo is not None:
			if (self.xlo.ndim!=1 or self.xhi.ndim!=1): 
				raise Exception, DbgMsg("OPT", "Bounds must be one-dimensional vectors.")
		
		if self.xhi is not None:
			if (self.xlo.shape[0]!=self.xhi.shape[0]):
				raise Exception, DbgMsg("OPT", "Bounds must match in length.")
		
		if (self.xlo is not None) and (self.xhi is not None):
			if (self.xlo>=self.xhi).any():
				raise Exception, DbgMsg("OPT", "Lower bound must be below upper bound.")
	
	# Put a point inside bounds
	def bound(self, xx):
		pos=where(xx<self.xlo)[0]
		xx[pos]=self.xlo[pos]
		
		pos=where(xx>self.xhi)[0]
		xx[pos]=self.xhi[pos]
	
	# Calculate normalized distance
	# Use normalization settings 
	def normDist(self, x, y):
		d=(x-y)
		return sqrt(sum((d/self.normScale)**2))
	
	# Normalize to [0,1] using normScale and normOrigin 
	def normalize(self, x):
		return (x-self.normOrigin)/self.normScale
	
	# Denormalize from [0,1] using normScale and normOrigin 
	def denormalize(self, xn):
		return xn*self.normScale+self.normOrigin
		
# ---------
# Box-constrained optimizer class
class BoxConstrainedOptimizer(Optimizer, BoxConstraints):
	"Box-constrained optimizer class"
	
	# Constructor
	def __init__(self, function, xlo=None, xhi=None, debug=0):
		Optimizer.__init__(self, function, debug)
		BoxConstraints.__init__(self, xlo, xhi)
	
	# Checks
	def check(self):
		BoxConstraints.check(self)
		Optimizer.check(self)
		
		if self.x is not None:
			if self.xlo is not None:
				if (self.x<self.xlo).any():
					raise Exception, DbgMsg("OPT", "Current point violates lower bound.")
			if self.xhi is not None:
				if (self.x>self.xhi).any():
					raise Exception, DbgMsg("OPT", "Current point violates upper bound.")
		
	# Reset opptimizer, set initial point
	def reset(self, x0):
		Optimizer.reset(self, x0)
		
		if self.debug:
			DbgMsgOut("BCOPT", "Resetting.")
		
		# The dimension is now known
		# Set default bounds to Inf, -Inf
		if self.xlo is None:
			self.xlo=zeros(self.ndim)
			self.xlo.fill(-Inf)
		
		if self.xhi is None:
			self.xhi=zeros(self.ndim)
			self.xhi.fill(Inf)
		
		if (x0<self.xlo).any():
			raise Exception, DbgMsg("OPT", "Initial point violates lower bound.")
		
		if (x0>self.xhi).any():
			raise Exception, DbgMsg("OPT", "Initial point violates upper bound.")
		
		# Normalization (defaults to low-high range)
		self.normScale=self.xhi-self.xlo
		self.normOrigin=self.xlo
				
		# Update normalization origin and scaling for unbound coordinates based on initial point. 
		# If we have no lower bound
		#   scaling is 2*(upper_bound-xi)
		#   origin is xi-scaling/2
		# If we have no upper bound
		#   scaling is 2*(xi-lower_bound)
		#   origin is lower_bound
		# If we have no bounds at all
		#   scaling is 2.0
		#   origin is xi
		ndx=where(isinf(self.xlo) & ~isinf(self.xhi))
		if len(ndx[0])>0:
			self.normScale[ndx]=2*(self.xhi[ndx]-x0[ndx])
			self.normOrigin[ndx]=x0[ndx]-self.normScale[ndx]/2.0
		
		ndx=where(~isinf(self.xlo) & isinf(self.xhi))
		if len(ndx[0])>0:
			self.normScale[ndx]=2*(x0[ndx]-self.xlo[ndx])
			
		ndx=where(isinf(self.xlo) & isinf(self.xhi))
		if len(ndx[0])>0:
			self.normScale[ndx]=x0[ndx]*0.0+2.0
			self.normOrigin[ndx]=x0[ndx]
		
	# Run optimizer
	def run(self):
		Optimizer.run(self)
