# Parallel point evaluator, can be used for Monte-Carlo and sweeps

from base import Optimizer
from ..parallel.model import EventDrivenMS, MsgSlaveStarted, MsgStartup, MsgIdle
from ..parallel.base import Msg

from numpy import random, isfinite, tile, where, abs, unique, arange, zeros, concatenate
from time import sleep, time

# Generic point generator
class PointGenerator(object):
	def __init__(self):
		self.ndim=None
		self.index=0
	
	# Return (indices, chunk)
	# Return None for chunk if no more points can be generated. 
	def __call__(self, n=1):
		return (None, None)
	
	# Reset
	def reset(self):
		self.index=0


# Uniformly distributed point generator
class GenUniform(PointGenerator):
	def __init__(self, xlo, xhi):
		PointGenerator.__init__(self)
		
		self.xlo=xlo
		self.xhi=xhi
		
		if len(xlo.shape)!=1 or len(xhi.shape)!=1:
			raise Exception, "Lower/upper bound must be a vector." 
		
		if xlo.shape[0]!=xhi.shape[0]:
			raise Exception, "Lower/upper bound must have matching shape." 
			
		self.ndim=xlo.shape[0]
	
	def __call__(self, n=1): 
		xlo=tile(self.xlo, (n, 1))
		xhi=tile(self.xhi, (n, 1))
		
		indices=arange(self.index, self.index+n)
		self.index+=n
		
		return (indices, xlo+(xhi-xlo)*random.rand(n, self.ndim))
		

# Normally distributed point generator
class GenNormal(PointGenerator):
	def __init__(self, xmean, xstdev, xtruncate=None):
		PointGenerator.__init__(self)
		
		self.xmean=xmean
		self.xstdev=xstdev
		self.xtruncate=xtruncate
		
		if len(xmean.shape)!=1: 
			raise Exception, "Mean must be a vector." 
		
		if len(xstdev.shape)!=1:
			raise Exception, "Standard deviation must be a vector." 
		
		if xtruncate is not None and xtruncate<=0:
			raise Exception, "Truncation factor must be positive." 
		
		if xmean.shape[0]!=xstdev.shape[0]:
			raise Exception, "Mean/stdev must have matching shape." 
		
		self.ndim=xmean.shape[0]
	
	def __call__(self, n=1):
		xmean=tile(self.xmean, (n, 1))
		xstdev=tile(self.xstdev, (n, 1))
		
		chunk=random.standard_normal((n, self.ndim))
		
		# Perform truncation where needed
		if self.xtruncate is not None:
			while True:
				# Bad point indices
				indices=where(abs(chunk)>abs(xtruncate))[0]
				
				# Everything OK?
				if indices.size==0:
					break
				
				# Get unique indices
				indices=unique(indices)
				
				# Regenerate
				chunk[indices,:]=random.standard_normal((indices.size, self.ndim))
		
		indices=arange(self.index, self.index+n)
		self.index+=n
		
		return (indices, xmean+chunk*xstdev)
		
	
# Point generator that gets the points from a predefined set
class GenPointSet(PointGenerator):
	def __init__(self, pointSet):
		PointGenerator.__init__(self)
		
		self.pointSet=pointSet
		
		self.npts=pointSet.shape[0]
		self.ndim=pointSet.shape[1]
		
	def __call__(self, n=1):
		nTake=n
		if self.index+n>self.npts:
			nTake=self.npts-self.index
		
		if nTake<=0:
			return (None, None)
		
		indices=arange(self.index, self.index+nTake)
		self.index+=nTake
		
		return (indices, self.pointSet[indices,:])


class MsgEvaluateChunk(Msg):
	def __init__(self, indices, xchunk):
		Msg.__init__(self)
		self.indices=indices
		self.xchunk=xchunk

class MsgResult(Msg):
	def __init__(self, xchunk, fchunk, annotations=None):
		Msg.__init__(self)
		self.xchunk=xchunk
		self.fchunk=fchunk
		self.annotations=annotations


class ParallelPointEvaluator(Optimizer, EventDrivenMS):
	def __init__(self, function, generators, vm=None, maxSlaves=10000, minSlaves=0, debug=0):
		Optimizer.__init__(self, function, debug)
		
		if debug>1:
			debugEvt=1
		else:
			debugEvt=0
		
		# This one will call the fillHandlerTable() method of ParallelMonteCarlo. 
		EventDrivenMS.__init__(self, maxSlaves, minSlaves, vm, debugEvt)

		# This will emulate slaveIdle messages for idle slaves
		self.slaveIdleMessages=True
		
		# This will emulate localIdle messages (local run)
		self.localIdleMessages=True
		
		# Generators
		self.generators=generators
		
		# Get dimension
		self.ndim=0
		for gen in self.generators:
			self.ndim+=gen.ndim
		
		# Chunk size
		self.chunkSize=1
		
		# List of failed chunks
		self.failedChunks=[]
		
		# Number of chunks in evaluation
		self.chunksInEvaluation=0
		
		# All chunks generated 
		self.noMoreChunks=False
		
		# How many points were generated until now
		self.generatedCount=0
		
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
		
		# Idle message is listed in EventDrivenMS.fillHandlerTable()
		# Here we only override its handler. 
		
		# Master's messages, allow only from started tasks
		self.addHandler(MsgResult, self.handleResult, self.allowStarted)
				
		# Slave's messages, allow from all (default)
		self.addHandler(MsgEvaluateChunk, self.handleEvaluateChunk)
	
	# Generate chunk, return (indices, chunk) tuple
	def generateChunk(self, n=1):
		chunk=zeros((n, self.ndim))
		
		atdim=0
		
		ilist=[]
		clist=[]
		
		shape=None
		for gen in self.generators:
			(indices, subchunk)=gen(n)
			
			# Do we have to stop
			if subchunk is None:
				return (None, None)
			
			ilist.append(indices)
			clist.append(subchunk)
			
			# Check shape
			if shape is None:
				shape=subchunk.shape[0]
			elif shape!=subchunk.shape[0]:
				# Subchunks don't match in shape
				return (None, None)
		
		return (ilist.pop(), concatenate(clist, 1))
	
	# Message handlers
	# ----
	# Message handler for slaveStarted (override default handler)
	# This message is received by the master from a freshly started slave. 
	# It is generated and sent in the beginning of the slave event loop. 
	def handleSlaveStarted(self, source, message): 
		# Debug message
		if self.debug:
			print "PPE: started task="+self.vm.ID2str(source)+" host="+self.vm.HID2str(self.taskHostID[source])
		
		# Timing for n>0 workers
		self.startedCount+=1
		if self.startedCount==self.nSlaves:
			self.tRun=time()
			self.runIter=self.niter
		
		# Call parent's method
		return EventDrivenMS.handleSlaveStarted(self, source, message)
	
	# A slave is down. 
	# Must take care of the stuff it was working on so the work will 
	# continue at some later point. 
	def handleTaskExit(self, source, message):
		# Get ID
		id=message.taskID
		
		# Mark point as unevaluated, remove it from the set of points being evaluated
		taskStorage=self.taskStorage(id)
		if 'job' in taskStorage: 
			job=taskStorage['job']
			self.failedChunks.append(job)
			
			self.chunksInEvaluation-=1
		
			# Debug message
			if self.debug:
				indices=job[0]
				print "PPE: task="+self.vm.ID2str(id)+" down. Reassigned chunk "+str(indices.min())+".."+str(indices.max())
			
		# Call parent's method that will remove the task's structures
		EventDrivenMS.handleTaskExit(self, source, message)
		
	# Message handler for startup (override default handler)
	# This message is received by a freshly started master/slave.
	# It is generated in the beginning of the event loop. 
	# Message source is None. 
	# message.taskID is worker's ID or None if we are the master. 
	def handleStartup(self, source, message): 
		# Make triggers quiet on slaves
		if message.taskID is not None:
			# Debug message
			if self.debug:
				print "PPE: slave started"
			
			# Make triggers quiet - we are the worker, we only forward stuff to the master
			for trigger in self.triggers:
				trigger.setQuiet(True)
		else:
			# Reset master
			
			# Reset generators
			for gen in self.generators:
				gen.reset()
			
			# Empty failed chunks list
			self.failedChunks=[]
			
			# Number of chunks in evaluation is 0
			self.chunksInEvaluation=0
			
			# We still have chunks to generate
			self.noMoreChunks=False
			
			# How many points were generated
			self.generatedCount=0
			
		# Call parent's method
		return EventDrivenMS.handleStartup(self, source, message)
	
	# Generate a new point for the message.taskID slave (EvaluuateChunk message). 
	# This is the handler for Idle messages. Used by master. 
	def handleIdle(self, source, message):
		# Timing for 0 workers
		if self.niter==0:
			self.tRun=time()
		
		# See if there are any failed chunks
		if len(self.failedChunks)>0:
			# Have failed chunks
			(indices, chunk)=self.failedChunks.pop()
		elif not self.noMoreChunks: 
			# Generate new chunk
			
			# Calculate chunk size
			if self.maxiter is not None: 
				nGenerate=self.maxiter-self.generatedCount
			else:
				nGenerate=self.chunkSize
			
			# Limit chunk size
			if nGenerate>self.chunkSize:
				nGenerate=self.chunkSize
			
			# Do we have anything to generate
			if nGenerate>0:
				(indices, chunk)=self.generateChunk(nGenerate)
			else:
				(indices, chunk)=(None, None)
			
			# Stop producing points? 
			if chunk is None:
				self.noMoreChunks=True
			
				if self.debug:
					print "PPE: Stopped producing points." 
		else:
			# Stopped generating chunks
			(indices, chunk)=(None, None)
		
		if chunk is None:
			# Set stop condition if no more chunks are to be generated,
			#   the set of failed chunks is empty, 
			#   and no chunks are in evaluation. 
			if self.noMoreChunks and len(self.failedChunks)==0 and self.chunksInEvaluation==0:
				self.stop=True
				
				if self.debug:
					print "PPE: Finished." 
			
			# Exit loop on stop
			if self.stop:
				self.exitLoop=True
			
			# No messages to send
			self.markSlaveIdle(message.taskID, True)
			return []
		else:
			# Remember what the task is doing
			self.taskStorage(message.taskID)['job']=(indices, chunk)
			
			# Increase the number of chunks in evaluation
			self.chunksInEvaluation+=1
			
			# Increase the number of generated points
			self.generatedCount+=indices.size
			
			if self.debug:
				print "PPE: chunk "+str(indices.min())+".."+str(indices.max())+" sent to "+self.vm.ID2str(message.taskID)
					
			# Dispatch chunk
			return [(message.taskID, MsgEvaluateChunk(indices, chunk))]
		
	# Evaluate a chunk.  
	# Response to EvaluateChunk message. Used by slave. 
	# Generates a Result message and sends it back to the source (master). 
	def handleEvaluateChunk(self, source, message):
		# Evaluate
		indices=message.indices
		xchunk=message.xchunk
		
		# Chunk size
		npts=xchunk.shape[0]
		
		# Results
		fchunk=zeros(npts)
		annotations=[]
		
		# Evaluate
		for ndx in range(npts):
			x=xchunk[ndx,:]
			self.index=indices[ndx]
			fchunk[ndx]=self.fun(x)
			annotations.append(self.annotations)
		
		return [(source, MsgResult(xchunk, fchunk, annotations))]
		
	# Handle result.
	# Response to a Result message. Used by master. 
	# No response is generated. 
	def handleResult(self, source, message): 
		xchunk=message.xchunk
		fchunk=message.fchunk
		annotations=message.annotations	# This is a list of annotations
			
		if self.debug:
			print "PPE: received from "+self.vm.ID2str(source)
			
		# Decrease the number of chunks in evaluation
		self.chunksInEvaluation-=1
		
		# Get indices, clear local storage
		storage=self.taskStorage(source)
		indices=storage['job'][0]
		del storage['job']
		
		# If the message was sent from None (local mode) this stuff got handled in self.fun()
		if source is not None:
			# Handle new results
			npts=fchunk.shape[0]
			
			for ndx in range(npts):
				self.index=indices[ndx]
				self.newResult(xchunk[ndx,:], fchunk[ndx], annotations[ndx])
			
		# Mark slave as idle - end message chain
		self.markSlaveIdle(source, True)
		
		# No response to this message
		return []
		
	# Start run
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
