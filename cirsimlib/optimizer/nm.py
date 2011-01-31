# Nelder-Mead optimizer

from ..misc.debug import DbgMsgOut, DbgMsg

from base import Optimizer

from numpy import array, abs, argsort, zeros, where

__all__ = [ 'NelderMeadOptimizer' ]

# ---------
# Nelder-Mead optimizer class
class NelderMeadOptimizer(Optimizer):
	"Nelder-Mead optimizer class"
	
	# Constructor
	def __init__(self, function, debug=0):
		Optimizer.__init__(self, function, debug)
		
		# Coefficients
		self.reflect=1.0
		self.expand=2.0
		self.outerContract=0.5
		self.innerContract=-0.5
		self.shrink=0.5
		
		# Stopping condition
		self.reltol=1e-15
		self.ftol=1e-15
		self.xtol=1e-8
		
		# Simplex
		self.simplex=None
		
	# Checks
	def check(self):
		Optimizer.check(self)
		
		if self.expand<=1.0:
			raise Exception, DbgMsg("NMOPT", "Expansion coefficient should be gerater than 1.")
		
		if self.reflect>self.expand:
			raise Exception, DbgMsg("NMOPT", "Reflection coefficient should be smaller than expansion coefficient.")
		
		if self.reflect<=0.0:
			raise Exception, DbgMsg("NMOPT", "Reflection coefficient should be greater than 0.")
		
		if (self.outerContract<=0.0) or (self.outerContract>=1.0):
			raise Exception, DbgMsg("NMOPT", "Outer contraction factor must be from (0,1).")
			
		if (self.innerContract>=0.0) or (self.innerContract<=-1.0):
			raise Exception, DbgMsg("NMOPT", "Inner contraction factor must be from (-1,0).")

		if (self.shrink<=0.0) or (self.shrink>=1.0):
			raise Exception, DbgMsg("NMOPT", "Shrink factor must be from (0,1).")
			
		if self.reltol<0:
			raise Exception, DbgMsg("NMOPT", "Negative relative tolerance.")
		
		if self.ftol<0:
			raise Exception, DbgMsg("NMOPT", "Negative f tolerance.")
		
		if (self.xtol<0).any():
			raise Exception, DbgMsg("NMOPT", "Negative x tolerance.")

	# Set initial simplex
	def setSimplex(self, sim):
		self.npts=sim.shape[0]
		if sim.ndim!=2:
			raise Exception, DbgMsg("NMOPT", "Simplex must be a 2-dimensional array.")
		
		if sim.shape[0]!=sim.shape[1]+1:
			raise Exception, DbgMsg("NMOPT", "Simplex must have dimension+1 points.")
		
		self.simplexf=None
		self.simplex=sim
		
	# Build initial simplex
	def buildSimplex(self, x0, rel=0.05, abs=0.00025):
		ndim=x0.shape[0]
		sim=zeros([ndim+1, ndim])
		sim[0,:]=x0
		
		for i in range(1,ndim+1):
			x=x0.copy()
			c=x[i-1]
			if c==0.0:
				x[i-1]+=abs
			else:
				x[i-1]+=c*rel
			sim[i,:]=x
		
		return sim
		
	# Order simplex (best point first)
	def orderSimplex(self):
		# Order simplex
		i=argsort(self.simplexf, 0, 'mergesort')
		self.simplexf=self.simplexf[i]
		self.simplex=self.simplex[i,:]
	
	# Check f stopping condition (assumes the best point is first)
	def checkFtol(self):
		tol=max(self.ftol, self.reltol*abs(self.simplexf[0]))
		if abs(self.simplexf[1:]-self.simplexf[0]).max()<tol:
			return True
		else:
			return False
	
	# Check x stopping condition (assumes the best point is first)
	def checkXtol(self):
		tolr=self.xtol*abs(self.simplex[0,:])
		tol=where(tolr>=self.xtol, tolr, self.xtol)
		if (abs(self.simplex[1:,:]-self.simplex[0,:]).max(0)<tol).all():
			return True
		else:
			return False
			
	# Reset
	def reset(self, x0):
		# Debug message
		if self.debug:
			DbgMsgOut("NM", "Resetting.")

		# Is x0 a point or a simplex?
		if x0.ndim==1:
			# Point
			# Set x now
			Optimizer.reset(self, x0)
			
			if self.debug:
				DbgMsgOut("NM", "Generating initial simplex from initial point.")
				
			sim=self.buildSimplex(x0)
			self.setSimplex(sim)
		else:
			# Simplex or error (handled in setSimplex())
			self.setSimplex(x0)
			
			if self.debug:
				DbgMsgOut("NM", "Using specified initial simplex.")
				
			# Set x to first point in simplex after it was checked in setSimplex()
			Optimizer.reset(self, x0[0,:])
		
		# Make x tolerance an array
		self.xtol=array(self.xtol)
	
	def run(self):
		# Debug message
		if self.debug:
			DbgMsgOut("NM", "Starting a run at i="+str(self.niter))
			
		# Checks
		self.check()
		
		# Reset stop flag
		self.stop=False
		
		# Evaluate initial simplex if needed
		if self.simplexf is None:
			self.simplexf=zeros(self.npts)
			for i in range(0, self.ndim+1):
				self.simplexf[i]=self.fun(self.simplex[i,:])
				
				if self.debug:
					DbgMsgOut("NM", "Initial simplex point i="+str(self.niter)+": f="+str(self.simplexf[i]))
		
		# Loop
		while not self.stop:
			# Order simplex (best point first)
			self.orderSimplex()
			
			# Centroid
			xc=self.simplex[:-1,:].sum(0)/self.ndim
			
			# Worst point
			xw=self.simplex[-1,:]
			fw=self.simplexf[-1]
			
			# Second worst point
			xsw=self.simplex[-2,:]
			fsw=self.simplexf[-2]
			
			# Best point
			xb=self.simplex[0,:]
			fb=self.simplexf[0]
			
			# No shrink
			shrink=False
			
			# Reflect
			xr=xc+(xc-xw)*self.reflect
			fr=self.fun(xr)
			if self.debug:
				DbgMsgOut("NM", "Iteration i="+str(self.niter)+": reflect   : f="+str(fr))
			
			if fr<fb:
				# Try expansion
				xe=xc+(xc-xw)*self.expand
				fe=self.fun(xe)
				if self.debug:
					DbgMsgOut("NM", "Iteration i="+str(self.niter)+": expand    : f="+str(fe))
				
				if fe<fr:
					# Accept expansion
					self.simplex[-1,:]=xe
					self.simplexf[-1]=fe
				else:
					# Accept reflection
					self.simplex[-1,:]=xr
					self.simplexf[-1]=fr
			elif fb<=fr and fr<fsw:
				# Accept reflection
				self.simplex[-1,:]=xr
				self.simplexf[-1]=fr
			elif fsw<=fr and fr<fw:
				# Try outer contraction
				xo=xc+(xc-xw)*self.outerContract
				fo=self.fun(xo)
				if self.debug:
					DbgMsgOut("NM", "Iteration i="+str(self.niter)+": outer con : f="+str(fo))
				if fo<=fw:
					# Accept
					self.simplex[-1,:]=xo
					self.simplexf[-1]=fo
				else:
					# Shrink
					shrink=True
			elif fw<=fr:
				# Try inner contraction
				xi=xc+(xc-xw)*self.innerContract
				fi=self.fun(xi)
				if self.debug:
					DbgMsgOut("NM", "Iteration i="+str(self.niter)+": inner con : f="+str(fi))
				if fi<=fw:
					# Accept
					self.simplex[-1,:]=xi
					self.simplexf[-1]=fi
				else:
					# Shrink
					shrink=True
			
			# Shrink
			if shrink:
				for i in range(1, self.ndim+1):
					xs=xb+(self.simplex[i,:]-xb)*self.shrink
					fs=self.fun(xs)
					self.simplex[i,:]=xs
					self.simplexf[i]=fs
					if self.debug:
						DbgMsgOut("NM", "Iteration i="+str(self.niter)+": shrink    : f="+str(fs))
			
			# Check stopping condition
			if self.checkFtol() and self.checkXtol():
				if self.debug:
					DbgMsgOut("NM", "Iteration i="+str(self.niter)+": simplex x and f tolerance reached, stopping.")
				break
				
		# Debug message
		if self.debug:
			DbgMsgOut("NM", "Finished.")
