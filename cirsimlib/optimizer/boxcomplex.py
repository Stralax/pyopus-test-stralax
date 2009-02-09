# Box's constrained simplex optimizer

from base import BoxConstrainedOptimizer

from numpy import sqrt, isinf, Inf, abs, floor, array, where, zeros, ones, argsort
from numpy import random

__all__ = [ 'BoxComplexOptimizer' ]

# ---------	
class BoxComplexOptimizer(BoxConstrainedOptimizer):
	"Box's constrained simplex search optimizer class"
	
	# Constructor
	def __init__(self, function, xlo, xhi, debug=0):
		BoxConstrainedOptimizer.__init__(self, function, xlo, xhi, debug)
		
		# The size of the population relative to the dimension of the problem
		self.population_factor=2.0
		
		# Relative size of the box from which the initial complex is chosen
		self.initial_box=1.0
		
		# Reflection  and contraction factors
		self.reflect=1.3
		self.contract=0.5
		
		# Relative distance that is considered as close enough
		self.gamma=0.00001
		
		# Stopping condition (relative simplex size)
		self.gamma_stop=0.00001
		
		# Array with the complex's points
		self.csimplex=None
		
		# Number of points in the complex
		self.npts=None
	
	# Checks
	def check(self):
		BoxConstrainedOptimizer.check(self)
		
		# We require box constraints
		if (self.xlo is None):
			raise Exception, "Lower bound is not defined."
		
		if (self.xhi is None):
			raise Exception, "Upper bound is not defined."
		
		if ((self.initial_box>1) or (self.initial_box<=0)):
			raise Exception, "Initial box must be from (0,1]."
		
		if (self.population_factor<=1):
			raise Exception, "Population factor must be greater than 1."
		
		if (self.reflect<=1):
			raise Exception, "Reflection factor must be greater than 1."
		
		if ((self.contract<=0) or (self.contract>=1)):
			raise Exception, "Contraction factor must be from (0,1)."
			
		if (self.gamma<=0):
			raise Exception, "Minimal normalized distance for contraction must be positive."
		
		if (self.gamma_stop<=0):
			raise Exception, "Normalized simplex size for stopping must be positive."

	# Set initial complex
	def setComplex(self, csim):
		self.npts=csim.shape[0]
		if csim.ndim!=2:
			raise Exception, "Complex must be a 2-dimensional array."
		
		if csim.shape[1]!=self.ndim:
			raise Exception, "Complex points must be of same dimension as bounds."
		
		if csim.shape[0]<self.ndim+1:
			raise Exception, "Complex must have at least dimension+1 points."
		
		# Complex rows are points
		for p in csim:
			if (p<self.xlo).any():
				raise Exception, "One of the complex points violates lower bound."
			if (p>self.xhi).any():
				raise Exception, "One of the complex points violates upper bound."
		
		self.csimplexf=None
		self.csimplex=csim
		
	# Build initial complex
	def buildComplex(self, x0):
		# Calculate number of points
		self.npts=int(floor(self.ndim*self.population_factor))
		if (self.npts<self.ndim+1):
			raise Exception, "Population factor times dimension must be at least dimension+1."
			
		# Set up box for complex
		boxw=(self.xhi-self.xlo)*self.initial_box
		boxlo=x0-boxw/2
		boxhi=x0+boxw/2
		
		# Adjust lower complex box bound
		i=where(boxlo<self.xlo)
		boxlo[i]=self.xlo[i]
		boxhi[i]=self.xlo[i]+boxw[i]
		
		# Adjust upper complex box bound
		i=where(boxhi>self.xhi)
		boxhi[i]=self.xhi[i]
		boxlo[i]=self.xhi[i]-boxw[i]
		
		# Create complex
		csim=zeros([self.npts, self.ndim])
		csim[0,:]=x0
		for i in range(1,self.npts):
			csim[i,:]=boxlo+random.rand(self.ndim)*boxw
		
		return csim
		
	# Reset
	def reset(self, x0):
		# Debug message
		if self.debug:
			print "Resetting complex optimizer."
		
		# Is x0 a point or a complex?
		if x0.ndim==1:
			# Point
			# Set x now
			BoxConstrainedOptimizer.reset(self, x0)
			
			if self.debug:
				print "Generating initial complex from initial point and random samples."
				
			csim=self.buildComplex(x0)
			self.setComplex(csim)
		else:
			# Optimizer's reset method is not called yet, but we need self.ndim. Set it now. 
			self.ndim=self.xlo.shape[0]
			
			# Complex or error (handled in setComplex())
			self.setComplex(x0)
			
			if self.debug:
				print "Using specified initial complex."
				
			# Set x to first point in complex after it was checked in setComplex()
			BoxConstrainedOptimizer.reset(self, x0[0,:])

	def run(self):
		# Debug message
		if self.debug:
			print "Starting a complex run at i="+str(self.niter)
		
		# Reset stop flag
		self.stop=False
		
		# Evaluate initial complex if needed
		if self.csimplexf is None:
			self.csimplexf=zeros(self.npts)
			for i in range(0, self.npts):
				self.csimplexf[i]=self.fun(self.csimplex[i,:])
				
				if self.debug:
					print "Initial complex point i="+str(self.niter)+": f="+str(self.csimplexf[i])
		
		# Checks
		self.check()

		# Loop
		while not self.stop:
			# Order complex
			i=argsort(self.csimplexf, 0, 'mergesort')
			self.csimplexf=self.csimplexf[i]
			self.csimplex=self.csimplex[i,:]
			
			# Centroid
			xc=self.csimplex[:-1,:].sum(0)/(self.npts-1)
			
			# Check simplex size
			ssize=0
			for i in range(0, self.npts):
				ssize+=self.normDist(xc, self.csimplex[i,:])
			ssize=ssize/self.npts
			if ssize<self.gamma_stop:
				if self.debug:
					print "Iteration i="+str(self.niter)+": complex small enough, stopping"
				break
			
			# Worst point
			xw=self.csimplex[-1,:]
			fw=self.csimplexf[-1]
			
			# Best point
			xb=self.csimplex[0,:]
			fb=self.csimplexf[0]
			
			# Reflect
			xr=xc-(xw-xc)*self.reflect
			
			# Force within bounds
			self.bound(xr)
			
			# Evaluate
			fr=self.fun(xr)
			if self.debug:
				print "Iteration i="+str(self.niter)+": reflect   : f="+str(fr)
			
			if fr<fw:
				# Accept
				self.csimplex[-1,:]=xr
				self.csimplexf[-1]=fr
			else:
				# Not accepted, try to contract xr to centroid
				xx=xr
				fx=fr
				while ((self.normDist(xx, xc) > self.gamma) and (fx>=fw)):
					xx=xc+(xx-xc)*self.contract
					fx=self.fun(xx)
					
					if self.debug:
						print "Iteration i="+str(self.niter)+": contract c: f="+str(fx)
				
				if fx<fw:
					# Accept
					self.csimplex[-1,:]=xx
					self.csimplexf[-1]=fx
				else:
					# Not accepted, try to contract xr to centroid
					xx=xr
					fx=fr
					while ((self.normDist(xx, xb) > self.gamma) and (fx>=fw)):
						xx=xb+(xx-xb)*self.contract
						fx=self.fun(xx)
						
						if self.debug:
							print "Iteration i="+str(self.niter)+": contract b: f="+str(fx)
					
					if fx<fw:
						# Accept
						self.csimplex[-1,:]=xx
						self.csimplexf[-1]=fx
					else:
						# Not accepted, copy best
						self.csimplex[-1,:]=xb
						self.csimplexf[-1]=fb
						
						if self.debug:
							print "Iteration i="+str(self.niter)+": copy     b: f="+str(fb)
			
		# Debug message
		if self.debug:
			print "ComplexSearch finished."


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
	
	opt=BoxComplexOptimizer(prob.f, array([-10,-10]), array([10,10]))
	opt.maxiter=100000
	opt.reset(prob.initial)
	opt.setReporter(MyReporter(prob.name, 1))
	opt.run()
	
	print opt.x, opt.f
			


