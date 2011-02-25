# Coordinate search optimizer

from ..misc.debug import DbgMsgOut, DbgMsg
from base import BoxConstrainedOptimizer
from numpy import max, abs

__all__ = [ 'CoordinateSearchOptimizer' ] 

# ---------	
class CoordinateSearchOptimizer(BoxConstrainedOptimizer):
	"Coordinate search optimizer class"

	# Step is a vector (can be set for every component of a vector)
	
	# This method is provably convergent to a set of points where the gradient satisfies the KKT conditions if
	#   - the function is continuously differentiable
	#   - the level set of the initial point is compact (needed if the problem is unconstrained)
	#   - the difference between the boundaries and the initial point is rational
	#   - all steps are rational (stepup and stepdn are rational)
	
	def __init__(self, function, xlo=None, xhi=None, debug=0):
		BoxConstrainedOptimizer.__init__(self, function, xlo, xhi, debug)
		
		# Initial step
		self.step0=None
		
		# Stopping condition (step size)
		self.minstep=None
		
		# Step size control
		self.stepup=1.0
		self.stepdn=0.5
	
	# Checks
	def check(self):
		BoxConstrainedOptimizer.check(self)
		
		if self.step0 is None:
			raise Exception, DbgMsg("CSOPT", "Initial step is not defined.")
		
		if self.minstep is None:
			raise Exception, DbgMsg("CSOPT", "Stopping step is not defined.")
			
		if (self.step0<=0).any():
			raise Exception, DbgMsg("CSOPT", "Initial step must be greater than 0.")
		
		if (self.stepup<1):
			raise Exception, DbgMsg("CSOPT", "Step increase must be greater or equal 1.")
			
		if (self.stepdn>=1):
			raise Exception, DbgMsg("CSOPT", "Step decrease must be less than 1.")
			
	# Reset
	def reset(self, x0):
		BoxConstrainedOptimizer.reset(self, x0)
		
		# Debug message
		if self.debug:
			DbgMsgOut("CSOPT", "Resetting coordinate search.")
		
		self.step=self.step0
	
	# Algorithm
	def run(self):
		# Debug message
		if self.debug:
			DbgMsgOut("CSOPT", "Starting a coordinate search run at i="+str(self.niter))
		
		# Reset stop flag
		self.stop=False
		
		# Check 
		self.check()
		
		# Evaluate initial point (if needed)
		self.evaluateInitial()
		
		# Retrieve best-yet point
		x=self.x.copy()
		f=self.f.copy()
		
		# Retrieve step
		step=self.step
		
		# Main loop
		while not self.stop:
			if (step<self.minstep).all():
				if self.debug:
					DbgMsgOut("CSOPT", "Iteration i="+str(self.niter)+": step small enough, stopping")
				break;
				
			# Trial steps
			i=0
			while i<self.ndim:
				if step.size==1:
					delta=step
				else:
					delta=step[i]
				xnew=x.copy()
				xnew[i]=x[i]+delta
				self.bound(xnew)
				fnew=self.fun(xnew)
				# Debug message
				if self.debug:
					DbgMsgOut("CSOPT", "Iteration i="+str(self.niter)+": f="+str(f)+" step="+str(max(abs(step))))
				if fnew<f:
					break
									
				xnew[i]=x[i]-delta
				self.bound(xnew)
				fnew=self.fun(xnew)
				# Debug message
				if self.debug:
					DbgMsgOut("CSOPT", "Iteration i="+str(self.niter)+": f="+str(f)+" step="+str(max(abs(step))))
				if fnew<f:
					break
				
				i+=1
			
			if fnew<f:
				x=xnew
				f=fnew
				if step.size==1:
					step=step*self.stepup
				else:
					step[i]=step[i]*self.stepup
			else:
				step=step*self.stepdn
		
		if self.debug:
			DbgMsgOut("CSOPT", "Coordinate search finished.")
		
		self.step=step


