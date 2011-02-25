# Master-slave parallel execution model
from ..misc.debug import DbgMsgOut, DbgMsg
from base import Msg, MsgTaskExit, MsgHostAdd, MsgHostDelete
import sys

__all__ = [ 'EventDrivenMS' ] 

# Define messages
# Sent by a slave to the master immediately after startup (before event loop).
class MsgSlaveStarted(Msg):
	def __init__(self):
		Msg.__init__(self)

# Sent by a slave or a master to itself immediately after startup (before event loop).
# Its source ID None (message is local). taskID is the id of the task that received the message. 
# If taskID is None, this is a local started message (local mode). Such a message is received 
# by the master in the beginning of the event loop. 
class MsgStartup(Msg):
	def __init__(self, taskID):
		Msg.__init__(self)
		self.taskID=taskID

# When received the event loop exits in next iteration. 
class MsgHalt(Msg):
	def __init__(self):
		Msg.__init__(self)

# These messages are generated when a task is marked idle (a chain of messages is interrupted).
# They are needed if we want an algorithm to work in both master-slave and local mode. 
# These messages are local (source is None). 
# If taskID is None, this is a local Idle message (local mode). 
class MsgIdle(Msg):
	def __init__(self, taskID):
		Msg.__init__(self)
		self.taskID=taskID

# Event-driven master-slave algorithm 
class EventDrivenMS(object):
	def __init__(self, vm=None, maxSlaves=None, minSlaves=0, loadRatio=1, debug=0, receiveTimeout=5.0, 
					slaveIdleMessages=True, localIdleMessages=False):
		# Debug events flag
		self.debugEvt=debug
		
		# Desired number of slaves. None means use all free slots in the VM.
		self.maxSlaves=maxSlaves
		
		# Minimal number of slaves. If the number falls below this value, we stop. 
		self.minSlaves=minSlaves
		
		# Oversubscription factor (number of tasks per slot)
		self.loadRatio=loadRatio
		
		# Timeout for receiving messages in an iteration of the event loop
		# After this time receive is repeated. This is nothing bad,
		# it is just a heartbeat. 
		self.receiveTimeout=receiveTimeout
		
		# Generate Idle messages for slaves (in master loop). 
		# A slave is marked as busy when a message is sent to it. 
		# Message handlers can mark a slave as idle. In such case a slaveIdle message 
		# will be generated in the beginning of the next master loop iteration. 
		self.slaveIdleMessages=slaveIdleMessages
		
		# Generate local Idle messages (in master loop when running in local mode)
		# These messages are generated in the master loop. They start the chain of messages. 
		# Handlers must produce a single message in response. If multiple messages are 
		# produced an exception is raised. When a handler produces no response messages a new
		# local Idle message is generated. 
		# This flag must be true for master loop to work in local mode. 
		self.localIdleMessages=localIdleMessages
		
		# Private members
		# Flag that signals we must exit the event loop
		self.exitLoop=False
		
		# A task becomes spawned immediately after ot is spawned. 
		# A task becomes started when SlaveStarted message is received. 
		# Idle/busy is controlled by message handlers. 
		# When a task becomes started it is markes as idle. 
		
		# Set of spawned tasks
		self.spawnedSet=set()
		# Set of started tasks
		self.startedSet=set()
		# Set of idle tasks
		self.idleSet=set()
		
		# Task storage 
		self.storage={}
		# Add None host's storage (local mode) 
		self.storage[None]={}
		
		# Slave count
		self.nSlaves=0
		
		# Virtual machine. If we have no virtual machine, set maxSlaves and minSlaves to 0. 
		self.vm=vm
		if self.vm is None:
			self.minSlaves=0
			self.maxSlaves=0
			
		# Local mode if off
		self.localMode=False
		
		# Empty response table
		self.handler={}
		
		# Add message handlers
		self.fillHandlerTable()
		
		# Are we master
		self.isMaster=False
	
	# Destructor - not allowed due to circular references
	# def __del__(self):
	# 	self.shutdownSlaves()
	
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
		
	# Add message handlers to the table
	def fillHandlerTable(self): 
		# Our messages (from started tasks)
		self.addHandler(MsgHalt, self.handleHalt)										# From any task 
		self.addHandler(MsgSlaveStarted, self.handleSlaveStarted, self.allowSpawned)	# From spawned tasks only 
		self.addHandler(MsgStartup, self.handleStartup, self.allowLocal)				# Local only 
		self.addHandler(MsgIdle, self.handleIdle, self.allowLocal)						# Local only 
		
		# VM messages (notifications)
		# We handle TaskExit and HostAdd. At host failure/deletion we get TaskExit messages for all of its tasks. 
		self.addHandler(MsgTaskExit, self.handleTaskExit, self.allowSpawned)	# From spawned tasks only 
		self.addHandler(MsgHostAdd, self.handleHostAdd)							# From any task
		self.addHandler(MsgHostDelete, self.handleHostDelete)					# From any task

	# Add an message handler
	# If an entry for an message exists, it is replaced with the new one. 
	# Handlers take 2 arguments: source id, and message
	#  They return a list of zero or more (destination, message) tuples. 
	# Filters take 1 argument: source id
	#  They return True if the message is allowed, False otherwise.
	# None filter is equivalent to allowAll
	def addHandler(self, messageType, handler, filter=None):
		self.handler[messageType]=(handler, filter)

	# Message filters
	# ----
	# Message filters return True (message can be handled) or False (message is not handled)
	# The input argument is source id.
	
	# Is the message coming from a spawned task
	def allowSpawned(self, source):
		if source in self.spawnedSet:
			return True
		else:
			return False
			
	# Is the message local or coming from a started task
	def allowStarted(self, source):
		if source is None or source in self.startedSet:
			return True
		else:
			return False
	
	# True for local messages (source is None)
	def allowLocal(self, source):
		if source is None:
			return True
		else:
			return False
	
	# Message handlers
	# ----
	# Message handlers return an empty list if no reponses are to be sent out. 
	# A response list consists of tuples of the form (destination, message). 

	# Message handler for HALT, no response sent out
	def handleHalt(self, source, message):
		if self.debugEvt:
			DbgMsgOut("EDMS", "Handling halt message from "+str(source)+".")
			
		# Set exitLoop flag
		self.exitLoop=True
		
		# No response
		return []
	
	# Message handler for SlaveStarted, no response sent out (master-only)
	def handleSlaveStarted(self, source, message):
		if self.debugEvt:
			DbgMsgOut("EDMS", "Handling SlaveStarted message from "+str(source)+".")
			
		# Mark as started and idle. 
		self.markSlaveStarted(source)
		self.markSlaveIdle(source, True)
		
		# Create task storage
		self.storage[source]={}
		
		# No response
		return []
	
	# Message handler for Startup, no response sent out
	def handleStartup(self, source, message):
		if self.debugEvt:
			DbgMsgOut("EDMS", "Handling Startup message.")
			
		return []
	
	# Message handler for Idle, no response sent out (master-only)
	def handleIdle(self, source, message):
		if self.debugEvt:
			DbgMsgOut("EDMS", "Handling Idle message.")
			
		return []
		
	# Message handler for TaskExit message received when a task is down (master-only)
	def handleTaskExit(self, source, message):
		if self.debugEvt:
			DbgMsgOut("EDMS", "Task exit detected for "+str(message.taskID)+".")
		
		# Delete task 
		found=self.removeSlave(message.taskID)
			
		# Try re-spawning
		self.spawnSlaves()
		
		# No response
		return []
		
	# Message handler for HostAdd message received when a new host joins the VM (master-only)
	def handleHostAdd(self, source, message):
		for hostID in message.hostIDs:
			if self.debugEvt:
				DbgMsgOut("EDMS", "New host "+str(hostID)+" detected.")
		
		# Try spawning
		self.spawnSlaves()
		
		# No response 
		return []
	
	# Message handler for HostAdd message received when a new host joins the VM (master-only)
	def handleHostDelete(self, source, message):
		if self.debugEvt:
			DbgMsgOut("EDMS", "Host "+str(message.hostID)+" failure detected.")
		
		# Do not spawn. We don't have more free slots :)
		
		# No response 
		return []
	
	# Task storage management (master-only)
	# ----
	# Return task storage for taskID
	def taskStorage(self, taskID):
		if taskID in self.storage:
			return self.storage[taskID]
		else:
			return None
			
	# Slaves management (master-only)
	# ----
	# Remove slave, return True if the slave was found in spawnedSet. 
	def removeSlave(self, taskID):
		# Remove from all sets
		found=False
		if taskID in self.spawnedSet:
			self.spawnedSet.remove(taskID)
			found=True
		if taskID in self.startedSet:
			self.startedSet.remove(taskID)
		if taskID in self.idleSet:
			self.idleSet.remove(taskID)
			
		# Remove task storage
		if taskID in self.storage: 
			del self.storage[taskID]
		
		if found:
			self.nSlaves-=1
			if self.debugEvt:
				DbgMsgOut("EDMS", "%d slave(s) left." % self.nSlaves)
		else:
			if self.debugEvt:
				DbgMsgOut("EDMS", "Task "+str(taskID)+" not found in spawned tasks set.")
		
		return found
	
	# Mark slave as spawned
	def markSlaveSpawned(self, taskID):
		self.spawnedSet.add(taskID)
		self.nSlaves+=1
			
	# Mark slave as started
	def markSlaveStarted(self, taskID):
		if taskID in self.spawnedSet:
			self.startedSet.add(taskID)
	
	# Mark slave as idle/busy
	def markSlaveIdle(self, taskID, idle=True):
		if taskID in self.spawnedSet:
			if idle:
				self.idleSet.add(taskID)
			else:
				self.idleSet.discard(taskID)
			
	# Stops all slaves
	def shutdownSlaves(self):
		# If VM is not available or even down, do nothing. 
		if not self.vm or not self.vm.alive():
			return
		
		# Ask the slaves politely to stop. 
		for taskID in self.spawnedSet:
			if self.debugEvt:
				DbgMsgOut("EDMS", "Sending Halt message to "+str(taskID)+".")
			self.vm.sendMessage(taskID, MsgHalt())
		
		# Wait for TaskExit messages.
		while len(self.spawnedSet)>0:
			recv=self.vm.receiveMessage(-1)
			if recv is None or recv is ():
				continue
			(taskID, message)=recv
			if type(message) is MsgTaskExit:
				if self.debugEvt:
					DbgMsgOut("EDMS", "Received TaskExit message from "+str(message.taskID)+".")
				self.removeSlave(message.taskID)
	
	# Spawn as many slaves as there are allowed
	def spawnSlaves(self):
		# If VM is available
		if self.vm.alive():
			# Get number of free slots
			freeSlots=self.vm.freeSlots()
			
			# Calculate number of slaves to spawn
			if self.maxSlaves is None:
				# Fill all free slots
				nSpawn=freeSlots*self.loadRatio
			else:
				# Have a desired number of slaves
				# Calculate the number of slaves to spawn. 
				nSpawn=self.maxSlaves-self.nSlaves
				# Limit to freeSlots*loadRatio
				if nSpawn>freeSlots*self.loadRatio:
					nSpawn=freeSlots*self.loadRatio
			
			# Do nothing if there is nothing to do :)
			if nSpawn<=0:
				return 
				
			if self.debugEvt:
				DbgMsgOut("EDMS", "Trying to spawn %d slave(s) across %d free slot(s)." % (nSpawn, freeSlots))
			
			# Spawn
			taskIDs=self.vm.spawnFunction(function=runSlave, args=[self], count=nSpawn)
			
			if self.debugEvt:
				DbgMsgOut("EDMS", "Spawned %d slaves:" % len(taskIDs))
				
			# Add TaskIDs to spawnedSet
			for taskID in taskIDs:
				self.markSlaveSpawned(taskID)
				if self.debugEvt:
					DbgMsgOut("EDMS", "  "+str(taskID))
	
	# Message handler and event loops
	# ----
	# Hadle received message
	# Return response list. A response is a tuple (destinationID, message). 
	# Empty list for return value means no reponses.
	# If return value is None, the message was not handled. 
	def handleMessage(self, source, message): 
		# Message is unhandled by default. 
		responses=None
		
		# See in the response table
		messageType=type(message)
		if messageType in self.handler:
			# Found it, get handler and filter
			(handler, filter)=self.handler[messageType]
			sys.stdout.flush()
			# Filter source. If no filter installed handle the message. 
			if filter is None or filter(source):
				# Call handler and collect responses
				if handler is not None:
					responses=handler(source, message)
				else:
					# None handler produces no responses
					responses=[]
				# Replace None with an empty list
				if responses is None:
					responses=[]
		
		return responses
	
	# Master's event loop
	def masterEventLoop(self):
		# Reset exitLoop flag
		self.exitLoop=False
		
		# We are master
		self.isMaster=True

		# Local mode at last check
		localModeOld=None
		
		# Do we have a virtual machine?
		if self.vm and self.vm.alive():
			VMup=True
			self.spawnSlaves()
		else:
			VMup=False
			
		# If VM is not up...
		if not VMup:
			# If algorithm requires more than 0 slaves. 
			if self.minSlaves>0:
				raise Exception, DbgMsg("EDMS", "VM is down and we need at least one slave. Exiting.")
			# If local Idle messages are not allowed. 
			if not self.localIdleMessages:
				raise Exception, DbgMsg("EDMS", "VM is down and we have no means for a local run. Exiting.")
		
		keyboardInterrupt=False
		try:
			# Generate a startup message and send it to self. 
			# Message contains None (we are the master). 
			# Handle it immediately. 
			responses=self.handleMessage(None, MsgStartup(None))
			
			# Was the message handled? 
			if responses is not None:
				# Send responses
				for response in responses:
					if self.vm.sendMessage(*response) is False:
						# Error, stop
						if self.debugEvt:
							DbgMsgOut("EDMS", "Failed to send response to "+str(response[0])+". Exiting.")
						return
		
			while not self.exitLoop:
				# See what mode we are in
				# If number of slaves is less than minSlaves or 0, we are in local mode. 
				self.localMode=self.nSlaves<self.minSlaves or self.nSlaves==0
				
				if localModeOld!=self.localMode: 
					if self.debugEvt:
						if self.localMode:
							DbgMsgOut("EDMS", "Entering local mode with %d slaves." % self.nSlaves)
						else:
							DbgMsgOut("EDMS", "Entering master-slave mode with %d slaves." % self.nSlaves)
				
				# Remember previous value of localMode
				localModeOld=self.localMode
				
				# Is VM up?
				if VMup:
					# VM is up
					# If we are not in local mode, Idle messages are allowed, and no messages are pending
					# we must generate Idle messages for all idle slaves. 
					if not self.localMode and self.slaveIdleMessages and not self.vm.checkForIncoming():
						responses=[]
						for taskID in self.idleSet:
							# Emulate Idle messages from None with idle task's ID. 
							response=self.handleMessage(None, MsgIdle(taskID))
							# If the message was handled
							if response is not None:
								responses+=response
							
							# Check if loop is to exit (for)
							if self.exitLoop:
								break
						
						# Send out responses
						for response in responses:
							# Unpack
							(destination, message)=response
							# Send message
							if self.vm.sendMessage(destination, message):
								# Success, mark recipient as busy
								self.markSlaveIdle(destination, idle=False)
							else:
								# Failed to send
								if self.debugEvt:
									DbgMsgOut("EDMS", "Failed to send response to "+str(destination)+". Ignoring failure.")
					
						# Check if loop is to exit
						if self.exitLoop:
							break
					
					# We do a nonblocking receive if LocalIdle messages are allowed.
					# This way we handle incoming messages while in local mode. 
					if self.localMode: 
						# Local mode, do a nonblocking receive, just in case a message is incoming
						received=self.vm.receiveMessage(0.0)
					else:
						# Blocking receive with timeout when we are in the real business. 
						# Also do this if we are in local mode and local Idle messages are not allowed 
						# (we are waiting for enough tasks to appear so we can start working). 
						received=self.vm.receiveMessage(self.receiveTimeout)
						
					# Did we receive anything? 
					if received is not None and received is not ():
						# Handle received message
						responses=self.handleMessage(*received)
						
						# Was the message handled. 
						if responses is not None:
							# Send out responses
							for response in responses:
								# Unpack 
								(destination, message)=response
								# Send message
								if self.vm.sendMessage(*response):
									# Success, mark recipient as busy
									self.markSlaveIdle(destination, idle=False)
								else:
									# Failed to send
									if self.debugEvt:
										DbgMsgOut("EDMS", "Failed to send response to "+str(destination)+". Ignoring failure.")
				
				# Are we in local mode and are local Idle messages allowed? 
				if self.localMode and self.localIdleMessages:
						# Yes, they are, we can do things locally. 
						# Generate local Idle message. 
						message=MsgIdle(None)
						
						# Until we get an empty response we follow the chain of messages
						while message is not None:
							# Handle response
							responses=self.handleMessage(None, message)
							
							# Without an Idle message handler we get None as response. 
							if responses is None or len(responses)==0:
								# Unhandled message, or no response. Throw it away and end chain
								message=None
							else:
								# If a handler produces more than one response message, the algorithm can't run locally. 
								# Multiple responses could result in a message explosion. 
								if len(responses)>1:
									raise Exception, DbgMsg("EDMS", "More than one response to '"+str(type(message))+"' in local mode. Possible message explosion.") 
								
								# Take first (and only) response. 
								(source, message)=responses[0]
								
							# Check if loop is to exit
							if self.exitLoop:
								break
								
		except KeyboardInterrupt:
			# Catch keyboard interrupt
			DbgMsgOut("EDMS", "Keyboard interrupt.")
			keyboardInterrupt=True
		
		# Shutdown slaves
		try:
			# Do we have any (spawned slaves)? 
			if len(self.spawnedSet)>0:
				self.shutdownSlaves()
			# If the algorithm stopped due to a keyboard interrupt, reraise the exception
			if keyboardInterrupt:
				raise KeyboardInterrupt
		except:
			# Catch exceptions thrown during shutdownSlaves(), reraise keyboard interrupt
			if keyboardInterrupt:
				raise KeyboardInterrupt
			DbgMsgOut("EDMS", "Failed to clean up VM.")
		
			
	# Slave's event loop
	def slaveEventLoop(self):
		# Reset exitLoop flag
		self.exitLoop=False
		
		# Update IDs in the VM manager because our vm is a copy of master's. 
		self.vm.updateWorkerInfo()
		
		# Clear spawned, started, and idle set. Clear task storage. 
		self.spawnedSet=set()
		self.startedSet=set()
		self.idleSet=set()
		self.storage={}
		
		# Send started message to master
		if self.vm.sendMessage(self.vm.parentTaskID(), MsgSlaveStarted()) is False:
			# Sending failed. Something is wrong. Stop. 
			if self.debugEvt:
				DbgMsgOut("EDMS", "Failed to send SlaveStarted message. Exiting.")
			return
		
		# Generate a startup message and send it to yourself. 
		# Message contains our taskID (slave). 
		# Handle it immediately. 
		responses=self.handleMessage(None, MsgStartup(self.vm.taskID()))
		
		# Was the message handled? 
		if responses is not None:
			# Send responses
			for response in responses:
				if self.vm.sendMessage(*response) is False:
					# Error while sending a message, stop
					if self.debugEvt:
						DbgMsgOut("EDMS", "Failed to send response to "+str(response[0])+". Exiting.")
					return
		
		# Message handling loop
		while not self.exitLoop:
			# Wait for message
			received=self.vm.receiveMessage(self.receiveTimeout)
			
			# Timeout, receive again
			if received is ():
				continue
				
			# Unpack 
			(source, message)=received
			
			# Handle message
			responses=self.handleMessage(source, message)
			
			# Was the message handled? 
			if responses is not None:
				# Send responses
				for response in responses:
					if self.vm.sendMessage(*response) is False:
						# Error, stop sending
						if self.debugEvt:
							DbgMsgOut("EDMS", "Failed to send response to "+str(response[0])+". Ignoring failure.")
	
	
# This is called on the slave. It takes a EventDrivenMS object and runs its slave event loop. 
# This can't be a bound method because bound methods can't be pickled. So we have a function
# that takes an object and calls the appropriate method. Not so bad after all. 
def runSlave(slaveObject): 
	# Run slave's event loop
	slaveObject.slaveEventLoop()
