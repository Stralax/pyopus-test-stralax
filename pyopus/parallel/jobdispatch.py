"""
.. inheritance-diagram:: pyopus.parallel.jobdispatch
    :parts: 1
	
**Master-slave job dispatcher (PyOPUS subsystem name: JD)**

A simple asynchronous parallel job dispatcher. If no *vm* object is supplied, 
the jobs are evaluated locally. This module is based on :mod:`pyopus.parallel.evtdrvms` 
and is therefore obsolete. It will be removed in the next release. Use 
:meth:`pyopus.parallel.cooperative.OpusOS.dispatch` method instead. 
"""
from ..misc.debug import DbgMsgOut, DbgMsg
from base import Msg
from evtdrvms import EventDrivenMS

__all__ = [ "JobDispatcher" ]

class MsgEvaluateJob(Msg):
	"""
	A message sent by a master to a slave requesting the evaluation of the 
	job given by *job*. 
	"""
	def __init__(self, job):
		Msg.__init__(self)
		self.job=job


class MsgResult(Msg):
	"""
	A message sent by a slave reporting the job result *result*. 
	"""
	def __init__(self, result):
		Msg.__init__(self)
		self.result=result
		
		
class JobDispatcher(EventDrivenMS):
	"""
	An asyncronous parallel job dispatcher. 
	
	*vm* is the virtual machine object. If it is not given the jobs are 
	evaluated locally. 
	
	*maxSlaves* and *minSlaves* specify the maxiaml and the minimal 
	number of parallel processes. 
	
	A nonzero value of *debug* turns on debug messages. 
	
	Derive from this class and reimplement the first four methods. 
	Invoke the evaluation by calling the :meth:`run` method. 
	"""
	def __init__(self, vm=None, maxSlaves=None, minSlaves=0, debug=0):
		EventDrivenMS.__init__(self, vm, maxSlaves, minSlaves, debug, slaveIdleMessages=True, localIdleMessages=True)
		self.debug=debug
		pass
	
	def reset(self):
		"""
		Resets the dispatcher. 
		Should be reimplemented by a derived class. 
		"""
		pass
	
	def nextJob(self):
		"""
		Returns the next job to dispatch. 
		
		Returns ``None`` when there are no more jobs available. 
		
		Should be reimplemented by a derived class. 
		"""
		pass
	
	def processJob(self, job):
		"""
		Runs the given job and returns the results. 
		Should be reimplemented by a derived class. 
		"""
		return None
	
	def processResult(self, job, result):
		"""
		Handles the returned result
		Should be reimplemented by a derived class. 
		"""
		pass
	
	def postProcess(self):
		"""
		Postprocesses the results after all jobs are finished. 
		Should be reimplemented by a derived class. 
		"""
		pass
	
	# Internal functions
	
	# Initialize response table
	def fillHandlerTable(self):
		"""
		Fills the handler table of the 
		:class:`~pyopus.parallel.evtdrvms.EventDrivenMS` object with the 
		handlers that take care of the parallel point evaluator's messages. 
		"""
		# Parent class' messages
		EventDrivenMS.fillHandlerTable(self)
		
		# Idle message is listed in EventDrivenMS.fillHandlerTable()
		# Here we only override its handler. 
		
		# Master's messages, allow only from started tasks
		self.addHandler(MsgResult, self.handleResult, self.allowStarted)
				
		# Slave's messages, allow from all (default)
		self.addHandler(MsgEvaluateJob, self.handleEvaluateJob)
		
	#
	# Message handlers
	#
	
	def handleSlaveStarted(self, source, message):
		"""
		Handles the MsgSlaveStarted message received by the master from a 
		freshly started slave. Does nothing special, just calls the inherited 
		handler from the :class:`EventDrivenMS` class. 
		"""
		# Timing for n>0 workers
		self.startedCount+=1
		
		# Call parent's method
		return EventDrivenMS.handleSlaveStarted(self, source, message)
	
	def handleTaskExit(self, source, message):
		"""
		Handles a notification message reporting that a slave has failed 
		(is down). 
		
		Stores the work that was performed at the time the slave failed so it 
		can later be reassigned to some other slave. 
		"""
		# Get ID
		id=message.taskID
		
		# Mark job as unfinished, remove it from the set of jobs being run
		taskStorage=self.taskStorage(id)
		job=taskStorage['job']
		self.failedJobs.append(job)
			
		self.jobsInEvaluation-=1
		
		# Debug message
		if self.debug:
			DbgMsgOut("JD", "Task "+str(id)+" down. Reassigned job")
			
		# Call parent's method that will remove the task's structures
		EventDrivenMS.handleTaskExit(self, source, message)
		
	def handleStartup(self, source, message): 
		"""
		Handles a :class:`MsgStartup` message received by master/slave when the 
		event loop is entered. 
		
		Performs some initializations on the master and prevents the plugins 
		in the slave from printing messages. 
		"""
		if not message.isMaster:
			# We are a slave
			pass
		else:
			# We are master
			
			# Reset dispatcher
			self.reset()
			
			# Empty failed jobs list
			self.failedJobs=[]
			
			# Number of jobs in evaluation is 0
			self.jobsInEvaluation=0
			
			# We still have jobs to generate
			self.noMoreJobs=False
			
		# Call parent's method
		return EventDrivenMS.handleStartup(self, source, message)
	
	def handleIdle(self, source, message):
		"""
		Handles a :class:`MsgIdle` message. 
		
		Distributes work to the slaves by sending them :class:`MsgEvaluateJob`
		messages. 
		"""
		# See if there are any failed chunks
		if len(self.failedJobs)>0:
			# Have failed jobs
			job=self.failedJobs.pop()
		elif not self.noMoreJobs: 
			# Generate new chunk
			job=self.nextJob()
			
			# Stop producing jobs? 
			if job is None:
				self.noMoreJobs=True
			
				if self.debug:
					DbgMsgOut("JD", "No more jobs to generate.") 
		else:
			# Stopped generating jobs
			job=None
		
		if job is None:
			# Set stop condition if no jobs chunks are to be generated,
			#   the set of failed jobs is empty, 
			#   and no jobs are in evaluation. 
			if self.noMoreJobs and len(self.failedJobs)==0 and self.jobsInEvaluation==0:
				self.exitLoop=True
				
				if self.debug:
					DbgMsgOut("JD", "Finished.") 
			
			# No messages to send
			self.markSlaveIdle(message.taskID, True)
			return []
		else:
			# Remember what the task is doing
			self.taskStorage(message.taskID)['job']=job
			
			# Increase the number of chunks in evaluation
			self.jobsInEvaluation+=1
			
			if self.debug:
				DbgMsgOut("JD", "Job sent to "+str(message.taskID)+", "+str(self.jobsInEvaluation)+" job(s) running")
					
			# Dispatch job
			return [(message.taskID, MsgEvaluateJob(job))]
		
	def handleEvaluateJob(self, source, message):
		"""
		Handles :class:`MsgEvaluateJob` messages received by slaves. 
		Evaluates the received job and sends back a :class:`MsgResult` 
		message. 
		"""
		
		# Evaluate
		job=message.job
		
		# Evaluate
		result=self.processJob(job)
		
		return [(source, MsgResult(result))]
		
	def handleResult(self, source, message): 
		"""
		Handles a :class:`MsgResult` message and takes care of the job 
		result. 
		
		Marks the slave that sent the message as idle so that new work can be 
		assigned to it by the :class:`MsgIdle` message handler. 
		"""
		
		taskStorage=self.taskStorage(source)
		job=taskStorage['job']
		result=message.result
		
		# Decrease the number of chunks in evaluation
		self.jobsInEvaluation-=1
		
		if self.debug:
			DbgMsgOut("JD", "Received results from "+str(source)+", "+str(self.jobsInEvaluation)+" job(s) running")
		
		# Get indices, clear local storage
		del taskStorage['job']
		
		# Process result
		self.processResult(job, result)
		
		# Mark slave as idle - end message chain
		self.markSlaveIdle(source, True)
		
		# No response to this message
		return []
	
	def run(self):
		"""
		Runs the algorithm. 
		"""
		# Reset stop flag of the Optimizer class
		self.stop=False
		
		self.startedCount=0
		
		# Start master event loop
		EventDrivenMS.masterEventLoop(self)
		
		# Postprocess
		self.postProcess()
		