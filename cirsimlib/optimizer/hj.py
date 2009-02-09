# Hooke-Jeves optimizer

from coordinate import *

from numpy import where, isinf, where, abs

import pdb

__all__ = [ 'HookeJeevesOptimizer' ]

# ---------	
class HookeJeevesOptimizer(CoordinateSearchOptimizer):
	"Hooke-Jeeves optimizer class"
	
	# Step is a vector (can be set for every component of a vector)
	
	# This method is provably convergent to a set of points where the gradient satisfies the KKT conditions if
	#   - the function is continuously differentiable
	#   - the level set of the initial point is compact (needed if the problem is unconstrained)
	#   - the difference between the boundaries and the initial point is rational
	#   - all steps are rational (stepup and stepdn are rational)
	#   - the speculative step factor is integer
	
	# Constructor
	def __init__(self, function, xlo=None, xhi=None, debug=0):
		# It has all members of a coordinate search
		CoordinateSearchOptimizer.__init__(self, function, xlo, xhi, debug)
		
		# Speculative step length (factor)
		self.speculative=2.0
		
		# Speculative step flag
		self.isSpeculative=None
		
		# Trial step origin
		self.xt=None
		self.ft=None
		
		# Fallback origin
		self.xo=None
		self.fo=None
	
	# Checks
	def check(self):
		CoordinateSearchOptimizer.check(self)
		
		if (self.step0<=0).any():
			raise Exception, "Initial step must be greater than 0."
		
		if (self.stepup<1):
			raise Exception, "Step increase must be greater or equal 1."
			
		if (self.stepdn>=1):
			raise Exception, "Step decrease must be less than 1."
		
	# Reset
	def reset(self, x0):
		CoordinateSearchOptimizer.reset(self, x0)
		
		if self.step0 is None:
			# Default initial step is 1/10 of width
			self.step0=(self.xhi-self.xlo)/10.0
			inf_index=where(isinf(self.step0))
			self.step0[inf_index]=abs(x0[inf_index])/10.0
		
		if self.minstep is None:
			# Default stopping step is 1/10 of initial step
			self.minstep=self.step0/100.0
		
		# Debug message
		if self.debug:
			print "Resetting Hooke-Jeeves."
		
		self.step=self.step0
		self.isSpeculative=False
		self.xt=x0
		self.ft=None
		self.xo=x0
		self.fo=None

		# Debug message
		if self.debug:
			print "Done."
	
	# Algorithm
	def run(self):
		# Debug message
		if self.debug:
			print "Starting a Hooke-Jeeves run at i="+str(self.niter)
		
		# Reset stop flag
		self.stop=False
		
		# Check and evaluate initial point
		self.check()
				
		# Evaluate initial point (if needed)
		self.evaluateInitial()
		if self.ft is None:
			self.ft=self.f
		if self.fo is None:
			self.fo=self.f
		
		# Prepare
		x=self.x.copy()
		f=self.f.copy()
		xt=self.xt
		ft=self.ft
		xo=self.xo
		fo=self.fo
		step=self.step
		isSpeculative=self.isSpeculative
		
		# Main loop
		while not self.stop:
			# Speculative step
			if isSpeculative:
				xspec=(xt-xo)*self.speculative
				self.bound(xspec)
				xo=xt
				fo=ft
				xt=xspec
				if self.debug:
					print "Iteration i="+str(self.niter)+": speculative step"
			
			# Trial steps
			i=0
			while i<self.ndim:
				# Origin of trial steps in one dimension
				xtmp=xt.copy()
				ftmp=ft.copy()
				
				if step.size==1:
					delta=step
				else:
					delta=step[i]
				
				# +step
				xnew=xtmp.copy()
				xnew[i]=xtmp[i]+delta
				self.bound(xnew)
				fnew=self.fun(xnew)
				# Debug message
				if self.debug:
					print "Iteration i="+str(self.niter)+": f="+str(ft)+" step="+str(max(abs(step)))
				if fnew<ft:
					xt=xnew
					ft=fnew
				
				# -step	
				xnew=xtmp.copy()
				xnew[i]=xtmp[i]-delta
				self.bound(xnew)
				fnew=self.fun(xnew)
				# Debug message
				if self.debug:
					print "Iteration i="+str(self.niter)+": f="+str(ft)+" step="+str(max(abs(step)))
				if fnew<ft:
					xt=xnew
					ft=fnew
				
				#  Speculative step failed
				if isSpeculative and not (ft<fo):
					break
				
				# Next dimension
				i+=1
			
			# Check if we need to change the step
			if isSpeculative:
				# Speculative step
				if ft>=fo:
					# Failed
					# Return to previous origin, next one is ordinary
					isSpeculative=False
					xt=xo
					ft=fo
					if self.debug:
						print "Iteration i="+str(self.niter)+": speculative step FAILED"
				else:
					# OK, increase step
					step*=self.stepup
					None
			else:
				# Ordinary step
				if ft>=fo:
					# Failed, reduce step
					step*=self.stepdn
				else:
					# OK, increase step, next one is speculative
					isSpeculative=True
					step*=self.stepup
			
			# Check step size
			if (step<self.minstep).all():
				if self.debug:
					print "Iteration i="+str(self.niter)+": step small enough, stopping"
				break;
	
		if self.debug:
			print "Hooke-Jeeves run finished."
		
		self.step=step		


if __name__=='__main__':
	from optimizer.mgh import *
	from time import clock
	
	class MyReporter(OptReporter):
		def __init__(self, name, iterSpacing=1):
			self.name=name
			self.iterSpacing=iterSpacing
			self.fbest=None
			self.lastPrintout=None
		
		def reset(self):
			fbest=None
			
		def __call__(self, f, x, iter):
			report=False
			
			if self.fbest is None:
				self.lastPrintout=iter
				self.fbest=f
				report=True
			
			if self.fbest>f:
				self.fbest=f
				report=True
			
			if iter-self.lastPrintout>=self.iterSpacing: 
				report=True
			
			if report:
				print "%30s (%2d) iter=%-6d f=%12.4e fbest=%12.4e" % (self.name[:30], x.size, iter, f, self.fbest)
				self.lastPrintout=iter
			

	prob=Rosenbrock()
	
	opt=HookeJeevesOptimizer(prob.f)
	opt.step0=array(1e-1)
	opt.minstep=array(1e-4)
	opt.reset(prob.initial)
	opt.maxiter=100000
	opt.setReporter(MyReporter(prob.name, 1))
	opt.run()
	
	print opt.x, opt.f
