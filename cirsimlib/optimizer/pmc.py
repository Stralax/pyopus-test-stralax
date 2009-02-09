# Parallel Monte-Carlo

from base import BoxConstrainedOptimizer
from ..parallel.model import EventDrivenMS, MsgSlaveStarted, MsgStartup, MsgSlaveIdle, MsgLocalIdle
from ..parallel.base import Msg

from numpy import random, isfinite
from time import sleep, time


class MsgEvaluatePoint(Msg):
	def __init__(self, x):
		Msg.__init__(self)
		self.x=x

class MsgResult(Msg):
	def __init__(self, x, f, annotations=None):
		Msg.__init__(self)
		self.x=x
		self.f=f
		self.annotations=annotations


class ParallelMonteCarlo(BoxConstrainedOptimizer, EventDrivenMS):
	def __init__(self, function, xlo, xhi, vm=None, maxSlaves=10000, minSlaves=0, debug=0):
		BoxConstrainedOptimizer.__init__(self, function, xlo, xhi, debug)
		if debug>1:
			debugEvt=1
		else:
			debugEvt=0
		EventDrivenMS.__init__(self, maxSlaves, minSlaves, vm, debugEvt)

		# VM manager
		self.vm=vm
		
		# This will emulate slaveIdle messages for idle slaves
		self.slaveIdleMessages=True
		
		# This will emulate localIdle messages (local run)
		self.localIdleMessages=True
		
		# Initialize response table
		self.fillHandlerTable()
		
		self.startedCount=0
		self.tRun=0.0
		self.runIter=0
	
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['handler']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.handler={}
		self.fillHandlerTable()
		
	# Initialize response table
	def fillHandlerTable(self):
		# Parent class' messages
		EventDrivenMS.fillHandlerTable(self)
		
		# Master's messages
		# This will replace the default handler which is the one from EventDrivenMS
		self.addHandler(MsgSlaveStarted, self.handleSlaveStarted)
		# Other messages (master)
		self.addHandler(MsgSlaveIdle, self.handleGeneratePoint)
		self.addHandler(MsgLocalIdle, self.handleGeneratePoint)
		self.addHandler(MsgResult, self.handleResult)
		
		# Slave's messages
		self.addHandler(MsgStartup, self.handleStartup)
		self.addHandler(MsgEvaluatePoint, self.handleEvaluatePoint)
	
	# Message handlers
	# ----
	# Message handler for slaveStarted (override default handler)
	# This message is received from a freshly started slave. 
	# It is generated in teh beginning of the slave event loop. 
	def handleSlaveStarted(self, source, message): 
		# Debug message
		if self.debug:
			print "PMC: started task="+self.vm.ID2str(source)+" host="+self.vm.HID2str(self.tasks[source]['hostID'])
		
		# Timing for n>0 workers
		self.startedCount+=1
		if self.startedCount==self.nSlaves:
			self.tRun=time()
			self.runIter=self.niter
		
		# Call parent's method
		return EventDrivenMS.handleSlaveStarted(self, source, message)
	
	# Message handler for startup (override default handler)
	# This message is received by a freshly started slave.
	# It is generated in the beginning of the slave event loop. 
	# Message source is the master. 
	def handleStartup(self, source, message): 
		# Debug message
		if self.debug:
			print "PMC: slave started"
		
		# Make triggers quiet - we are the worker, we only forward stuff to the master
		for trigger in self.triggers:
			trigger.setQuiet(True)
		
		# Call parent's method
		return EventDrivenMS.handleStartup(self, source, message)
	
	# Generate a new point for the source slave (NewPoint message). 
	# This is the handler for SlaveIdle and LocalIdle messages. Used by master. 
	# It is also called from started message handler by master. 
	def handleGeneratePoint(self, source, message):
		# Timing for 0 workers
		if self.niter==0:
			self.tRun=time()
			
		x=self.xlo+(self.xhi-self.xlo)*random.rand(self.ndim)
		
		if self.debug:
			print "PMC: sent to "+self.vm.ID2str(source)+" x=", x
			
		return [(source, MsgEvaluatePoint(x))]
		
	# Evaluate a point. 
	# Response to EvaluatePoint message. Used by slave. 
	# Generates a Result message and sends it back to the source (master). 
	def handleEvaluatePoint(self, source, message):
		# Evaluate
		x=message.x
		f=self.fun(x)
		return [(source, MsgResult(x, f, self.annotations))]
		
	# Handle result.
	# Response to a Result message. Used by master. 
	# No response is generated. 
	def handleResult(self, source, message): 
		x=message.x
		f=message.f
		annotations=message.annotations
			
		if self.debug:
			print "PMC: received from "+self.vm.ID2str(source)+" f=", f
			
		# If the message was sent from None (local mode) this stuff got handled in self.fun()
		if source is not None:
			# Handle new result
			self.newResult(x, f, annotations)
				
		# Exit loop if stopping condition satisfied
		if self.stop:
			self.exitLoop=True
			
		# Mark slave as idle
		self.markSlaveIdle(source, True)
		
		# No response to this message
		return []
		
	# Checks
	def check(self):
		BoxConstrainedOptimizer.check(self)
		
		# We require box constraints
		if (self.xlo is None):
			raise Exception, "Lower bound is not defined."
		
		if (self.xhi is None):
			raise Exception, "Upper bound is not defined."
		
		# Check if constraints are finite
		if (~isfinite(self.xlo)).any() or (~isfinite(self.xhi)).any():
			raise Exception, "Bounds must be finite."
	
	# Use BoxConstrainedOptimizer's reset method
	def reset(self, x):
		BoxConstrainedOptimizer.reset(self, x)
		
	# Start optimization
	def run(self):
		# Reset stop flag of the Optimizer class
		self.stop=False
		
		self.startedCount=0
		self.tRun=time()
		
		# Start master event loop
		EventDrivenMS.masterEventLoop(self)
		
		self.tRun=time()-self.tRun
		self.runIter=self.niter-self.runIter
		
		if self.debug:
			print "Iterations: ", self.runIter, " time: ", self.tRun
			print self.runIter/self.tRun, "iterations/s"

	
