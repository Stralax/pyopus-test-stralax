# Master-slave parallel execution model

from base import Msg, MsgTaskExit, MsgHostDelete, MsgHostAdd
from time import time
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
# If task is None, this is a local Idle message (local mode). 
class MsgIdle(Msg):
	def __init__(self, taskID):
		Msg.__init__(self)
		self.taskID=taskID

# Msg-driven master-slave
class EventDrivenMS(object):
	def __init__(self, maxSlaves=0, minSlaves=0, vm=None, debugEvt=0):
		# Debug VM flag
		self.debugEvt=debugEvt
		
		# Minimal number of slaves. If the number falls below this value, we stop. 
		self.minSlaves=minSlaves
		# Maximal number of slaves. We try to have so many slaves all the time. 
		self.maxSlaves=maxSlaves
		# Maximum number of worker tasks per CPU
		self.maxOurTasksPerCPU=1
		# Maximum number of total tasks per CPU, None means unlimited
		self.maxTotalTasksPerCPU=None
		# Consider master as one or more tasks that spends a lot of CPU time.
		# Setting this to specifies the number of tasks needed by teh master.
		# Setting this to 0 will degrade performance by about 5% because
		# master won't have a dedicated CPU. 
		# Setting it to 1 will reserve one CPU for master. 
		# If the master has an additional process (like plotting)
		# this should be set to 2. 
		self.masterCPUweight=1
		
		# If the VM is down this is the period in which we check if it came up again
		self.VMupCheckPeriod=30.0
		
		# Timeout for receiving messages in an iteration of the event loop
		# After this time receive is repeated. This is nothing bad,
		# it is just a heartbeat. 
		self.receiveTimeout=5.0
		
		# Reject messages from unknown source
		self.rejectUnknownSource=True
		
		# Generate Idle messages for slaves (in master loop)
		# A slave is marked as busy when a message is sent to it. 
		# Message handlers can mark a slave as idle. In such case a slaveIdle message 
		# will be generated in the beginning of the next master loop iteration. 
		self.slaveIdleMessages=True
		
		# Generate local Idle messages (for local loop on master)
		# These messages are generated in the local loop. They start the chain of messages. 
		# Handlers must produce a single message in response. If multiple messages are 
		# produced an exception is raised. When a handler produces no response messages a new
		# local Idle message is generated. 
		# This flag must be true for local loop to work. 
		self.localIdleMessages=False
		
		# Private members
		# Flag that signals we must exit the event loop
		self.exitLoop=False
		
		# My ID
		self.myID=None
		
		# Host list and within every host the task storage for all its tasks
		self.hosts={}
		# Add None host for master in local mode, add None task sorage
		self.hosts[None]={}
		self.hosts[None][None]={}
		
		# Task host IDs, only for real tasks. None is not in there. 
		self.taskHostID={}
		
		# A task becomes started when slaveStarted message is received. 
		# Idle/busy is controlled by message handlers. 
		# When a task becomes started it is markes as idle. 
		# Sets of started, and idle tasks
		self.startedSet=set()
		self.idleSet=set()
		
		# Slave count
		self.nSlaves=0
		
		# VM manager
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
	
	# Add message handlers to the table
	def fillHandlerTable(self): 
		# Our messages (from started tasks)
		self.addHandler(MsgHalt, self.handleHalt)										# From started tasks only (default)
		self.addHandler(MsgSlaveStarted, self.handleSlaveStarted, self.allowSpawned)	# From spawned tasks only
		self.addHandler(MsgStartup, self.handleStartup, self.allowLocal)				# Local only
		self.addHandler(MsgIdle, self.handleIdle, self.allowLocal)						# Local only
		
		# VM messages (notifications)
		self.addHandler(MsgTaskExit, self.handleTaskExit, self.allowSpawned)	# From spawned tasks only
		self.addHandler(MsgHostDelete, self.handleHostDelete)					# From all
		self.addHandler(MsgHostAdd, self.handleHostAdd)							# From all

	# Add an message handler
	# If an entry for an message exists, it is replaced with the new one. 
	# Handlers take 2 arguments: source id, and message
	#  They return a list of zero or more (destination, message) tuples. 
	# Filters take 1 argument: source id
	#  They return True if the message is allowed, False otherwise.
	# None filter is equivalent to allowAll
	def addHandler(self, message, handler, filter=None):
		self.handler[message]=(handler, filter)

	# Message filters
	# ----
	# Message filters return True (message can be handled) or False (message is not allowed)
	# The input argument is source id.
	
	# Is the message coming from a spawned task
	def allowSpawned(self, source):
		if source in self.taskHostID:
			return True
		else:
			return False
	
	# Is the message coming from a started task, None is always started
	def allowStarted(self, source):
		if source is None or source in self.startedSet:
			return True
		else:
			return False
	
	# True for all messages. 
	def allowAll(self, source):
		return True
	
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
		self.exitLoop=True
		return []
	
	# Message handler for STARTED, no response sent out (master-only)
	def handleSlaveStarted(self, source, message):
		if self.debugEvt:
			print "EvtDrvMS: SLAVE STARTED message, task id="+self.vm.ID2str(source)
			
		# Is it expected to repond
		self.markSlaveStarted(source, True)
		
		# Mark slave idle, 
		self.markSlaveIdle(source, True)
		return []
	
	# Message handler for STARTUP, no response sent out
	def handleStartup(self, source, message):
		return []
	
	# Message handler for STARTUP, no response sent out (master-only)
	def handleIdle(self, source, message):
		return []
		
	# Message handler for TaskExit message received when a task is down (master-only)
	def handleTaskExit(self, source, message):
		if self.debugEvt:
			print "EvtDrvMS: TASK EXIT message, task id="+self.vm.ID2str(message.taskID)
		
		# Delete task from list
		if message.taskID in self.taskHostID:
			self.deleteTask(message.taskID)
		
			# If slave list is not full, spawn some more
			if self.nSlaves<self.maxSlaves:
				self.updateVMinfo()
				self.spawnSlaves()
		else:
			if self.debugEvt:
				print "EvtDrvMS: task not in list, ignoring TASK EXIT message."
		
	# Message handler for HostDelete message received when a host is down (master-only)
	def handleHostDelete(self, source, message):
		if self.debugEvt:
			print "EvtDrvMS: HOST DELETE message, host id="+self.vm.HID2str(message.hostID)
		
		# Create a list of tasks running on the host
		taskList=[]
		for (taskID, hostID) in self.taskHostID.iteritems(): 
			if hostID==message.hostID:
				taskList.append(taskID)
		
		# Handle TaskExit messages for these hosts
		for task in taskList:
			self.handleTaskExit(message.hostID, MsgTaskExit(task))
		
		# Delete host from list, delete all its tasks. 
		# Subsequent TaskExit messages will be discarded as the tasks are no longer in the list. 
		self.deleteHost(message.hostID)
	
	# Message handler for HostAdd message received when a new host joins the VM (master-only)
	def handleHostAdd(self, source, message):
		if self.debugEvt:
			print "EvtDrvMS: HOST ADD message, host ids=[ ", 
			for hostID in message.hostIDs:
				print self.vm.HID2str(hostID), 
			print "]"
		
		# If slave list is not full, spawn some more
		if self.nSlaves<self.maxSlaves:
			self.updateVMinfo()
			self.spawnSlaves()
	
	
	# Task and host storage management (master-only)
	# ----
	# Add a host. 
	def addHost(self, hostID, delta):
		if hostID not in self.hosts:
			self.hosts[hostID]={}
			if self.debugEvt:
				print "EvtDrvMS: added host="+self.vm.HID2str(hostID)
			
	# Delete host, but leave its tasks
	def deleteHost(self, hostID):
		if hostID in self.hosts:
			# Delete host
			if self.debugEvt:
				print "EvtDrvMS: deleted host "+self.vm.HID2str(hostID)
			
			del self.hosts[hostID]
			
	# Add task
	def addTask(self, taskID, hostID):
		if self.debugEvt:
			print "EvtDrvMS: adding task "+self.vm.ID2str(taskID)+" on host "+self.vm.HID2str(hostID)

		# Is the host in the list
		if hostID not in self.hosts:
			self.hosts[hostID]={}
			
		# Prepare task storage and taskID-to-hostID entry
		self.hosts[hostID][taskID]={}
		self.taskHostID[taskID]=hostID
		
		# Do not mark this task as started (will be done when slaveStarted message is received)
		# Do not mark this task as idle (will be done when slaveStarted message is received)
		
		# If this is not ourself (master), increase slave count
		if taskID!=self.myID:
			self.nSlaves+=1
	
	# Return task storage for taskID
	def taskStorage(self, taskID):
		if taskID in self.taskHostID:
			hostID=self.taskHostID[taskID]
			if taskID in self.hosts[hostID]:
				return self.hosts[hostID][taskID]
			else:
				return None
		elif taskID is None:
			return self.hosts[None][None]
		else:
			return None
			
	# Delete task
	def deleteTask(self, taskID):
		# Is it one of our tasks? 
		if taskID in self.taskHostID: 
			if self.debugEvt:
				print "EvtDrvMS: deleting task "+self.vm.ID2str(taskID)
			
			# Get its hostID
			hostID=self.taskHostID[taskID]
			
			# Delete it
			del self.hosts[hostID][taskID]
			del self.taskHostID[taskID]
			self.markSlaveIdle(taskID, False)
			self.markSlaveStarted(taskID, False)
			
			# If it was not ourself (master), decrease slave count
			if taskID!=self.myID:
				self.nSlaves-=1
	
	# Slaves control (master-only)
	# ----
	# Mark slave as started
	def markSlaveStarted(self, taskID, started=True):
		if taskID!=self.myID and taskID in self.taskHostID:
			if started:
				self.startedSet.add(taskID)
			else:
				self.startedSet.discard(taskID)
	
	# Mark slave as idle/busy
	def markSlaveIdle(self, taskID, idle=True):
		if taskID!=self.myID and taskID in self.taskHostID:
			if idle:
				self.idleSet.add(taskID)
			else:
				self.idleSet.discard(taskID)
			
	# Stops all slaves
	def shutdownSlaves(self):
		for (target, slave) in self.taskHostID.iteritems():
			# Skip us
			if target==self.myID:
				continue
				
			# Terminate only remote tasks, None stands for local task (local mode)
			if target is not None:
				self.vm.kill(target)
			
				if self.debugEvt:
					print "EvtDrvMS: terminated task="+self.vm.ID2str(target)
			
		# Remove everything from tasks list (except for None which stands for master in local mode)
		self.hosts={ None: self.hosts[None] }
	
	# Spawns a slave and initializes it
	def spawnSlave(self, targetID):
		# Spawn slave
		taskID=self.vm.spawnFunction(targetID, runSlave, [self])
		if taskID is not None:
			# Add entry to task list and update host data
			self.addTask(taskID, targetID)
			
		return taskID
		
	# Spawn as many slaves as there are allowed
	def spawnSlaves(self):
		# If VM is available
		if self.vm.alive():
			# Spawn slaves
			failures=0
			needCount=self.maxSlaves-self.nSlaves
			while self.nSlaves<self.maxSlaves:
				# Find suitable target
				hostList=self.vm.orderHostsByTasksPerCPU()
				
				if self.debugEvt:
					print "EvtDrvMS: spawn cycle started at nSlaves="+str(self.nSlaves)
					
				# Go through list, try to spawn
				taskID=None
				for hostEntry in hostList:
					targetID=hostEntry[0]
					load=hostEntry[1]
					
					# Limit total tasks per CPU
					if self.maxTotalTasksPerCPU is not None and load>=self.maxTotalTasksPerCPU:
						if self.debugEvt:
							print "EvtDrvMS: total tasks per cpu limit reached for host "+self.vm.HID2str(targetID)
						continue
					
					# Get our task count
					if targetID in self.hosts:
						our_count=len(self.hosts[targetID])
					else:
						our_count=0
					
					# Add masterCPUweight-1 to the number of tasks on this machine. 
					# One task is already there (the master's task). 
					if self.taskHostID[self.myID]==targetID:
						our_count+=self.masterCPUweight-1
						if self.debugEvt:
							print "EvtDrvMS: master CPU weight="+str(self.masterCPUweight)+", task count set to "+str(our_count)+" for host="+self.vm.HID2str(targetID)
					
					# Get CPU count, assume 1 for unknown
					cpu_count=self.vm.CPUcount(targetID)
					if cpu_count is None:
						if self.debugEvt:
							print "EvtDrvMS: unknown CPU count for host "+self.vm.ID2str(targetID)+", assuming 1."
						cpu_count=1
					
					# Limit our tasks per cpu
					if our_count*1.0/cpu_count>=self.maxOurTasksPerCPU:
						continue
						
					# Try to spawn
					taskID=self.spawnSlave(targetID)
					
					# Did we manage to spawn a process
					if taskID is not None:
						# Yes
						break
				
				# No process spawned across hosts. Give up. 
				if taskID is None:
					if self.debugEvt:
						print "EvtDrvMS: spawning no more, nSlaves="+str(self.nSlaves)+" maxSlaves="+str(self.maxSlaves)
					# Give up, no more hosts to try
					break
				
			# Turn on notification for tasks
			self.vm.monitorID(self.taskHostID.keys())
		else:
			# VM is not alive. If we are using PVM and we were in the VM before
			# we are dead, because a dying pvmd takes its tasks with it. 
			
			# Were we in VM before? 
			if self.myID is not None:
				# Yes, stop VM use
				self.shutdownVM()
			
			# Now we are out. Only local run is possible. 
	
	# VM setup
	def updateVMinfo(self):
		if self.debugEvt:
			print "EvtDrvMS: updating VM info."
		
		# Turn on notification for host add
		self.vm.monitorNewHost()
			
		# Update VM information
		self.vm.update()
			
		# Turn on notification for host delete
		self.vm.monitorHostID(self.vm.pvmStatus['hosts'].keys())
			
		# Add master's entry to hosts if not already there
		if self.vm.ID not in self.taskHostID:
			if self.debugEvt:
				print "EvtDrvMS: adding master to tasks, task="+self.vm.ID2str(self.vm.ID)+" host="+self.vm.HID2str(self.vm.hostID)
			# This must be set in order for master not to be enlisted as a slave by addTask()
			self.myID=self.vm.ID
			self.addTask(self.vm.ID, self.vm.hostID)
			
	# Shutdown VM
	def shutdownVM(self):
		if self.debugEvt:
			print "EvtDrvMS: stopping VM use."
		
		# Delete all hosts except for the master in local mode
		self.hosts={ None: self.hosts[None] }
		self.nSlaves=0
		self.myID=None
		
		
	
	# Message handler and event loops
	# ----
	# Hadle received message
	def handleMessage(self, source, message): 
		# None source (local messages) are accepted always. 
		# Messages from unknown sources are rejected. 
		# We consider them handled as they are none of our business. 
		# Empty list for return value means no reponses.
		# If return value is None, the message was unhandled. 
		responses=[]
		
		# See in the response table
		messageType=type(message)
		if messageType in self.handler:
			# Found it
			(handler, filter)=self.handler[messageType]
			sys.stdout.flush()
			# Filter source
			#print messageType, 
			#if filter is not None:
			#	print filter(source)
			if filter is None or filter(source):
				# Call handler and collect responses
				if handler is not None:
					responses=handler(source, message)
				# Replace None with an empty list
				if responses is None:
					responses=[]
			else: 
				# Source not allowed by filter
				responses=None
		else:
			# No entry in the response table. The message remains unhandled. 
			responses=None
			
		return responses
	
	# Master's event loop
	def masterEventLoop(self):
		# Reset exitLoop flag
		self.exitLoop=False
		
		# We are master
		self.isMaster=True
		
		VMup=None
		VMupOld=None
		localModeOld=None
		lastCheck=None
		
		keyboardInterrupt=False
		try:
			# Generate a startup message and send it to self. Source is None (we are the master). 
			# Handle it immediately. 
			responses=self.handleMessage(None, MsgStartup(None))
			
			# Was the message handled? 
			if responses is None:
				# If not, just throw it away. 
				pass
			else:
				# Send responses
				for response in responses:
					if self.vm.sendMessage(*response) is False:
						# Error, stop
						return
		
			while not self.exitLoop:
				# See if VM is up, but only if we need it (maxSlaves>0)
				if self.maxSlaves>0:
					# VM was up, no check performed yet, or VMupCheckPeriod time expired since last check
					now=time()
					if VMup or lastCheck is None or now-lastCheck>self.VMupCheckPeriod:
						# Check VM
						if self.vm is not None:
							VMup=self.vm.alive()
						else:
							VMup=False
						lastCheck=now
					
					if self.debugEvt:
						if VMupOld!=VMup:
							if VMup:
								print "EvtDrvMS: VM is up."
							else:
								print "EvtDrvMS: VM is down."
				else:
					VMup=False
					
					if VMupOld!=VMup:
						if self.debugEvt:
							print "EvtDrvMS: VM is not needed or not specified." 
				
				if VMupOld!=VMup:
					# If the VM came up from being down, respawn
					if VMup:
						# Set up VM
						self.updateVMinfo()
					
						# Spawn slaves
						self.spawnSlaves()
					else:
						# VM is down, remove all hosts and tasks
						self.shutdownVM()
						
						# Remember when it went down
						lastCheck=time()
						
					
				
				# See what mode we are in
				self.localMode=self.nSlaves<self.minSlaves or self.nSlaves==0
								
				if localModeOld!=self.localMode: 
					if self.debugEvt:
						if self.localMode:
							print "EvtDrvMS: Entering local mode, nSlaves="+str(self.nSlaves)
						else:
							print "EvtDrvMS: Entering master-slave mode, nSlaves="+str(self.nSlaves)
				
				# Remember previous values
				localModeOld=self.localMode
				VMupOld=VMup
				
				# Is VM up?
				if VMup:
					# VM is up
					# If we are not in local mode, Idle messages are allowed, and no messages are pending
					# we must generate Idle messages. 
					if not self.localMode and self.slaveIdleMessages and not self.vm.checkForIncoming():
						responses=[]
						for taskID in self.idleSet:
							# Emulate SlaveIdle messages from source
							if taskID in self.startedSet and taskID in self.idleSet:
								response=self.handleMessage(None, MsgIdle(taskID))
								# If the message was handled
								if response is not None:
									responses+=response
								
								# Check if loop is to exit (for)
								if self.exitLoop:
									break
						
						# Send out responses
						for response in responses:
							# Send message
							if self.vm.sendMessage(*response):
								# Success, mark recipient as busy
								self.markSlaveIdle(response[0], idle=False)
					
						# Check if loop is to exit
						if self.exitLoop:
							break
					
					# We do a nonblocking receive if
					#   VM is up, local mode, local Idle messages allowed
					#   without local idle messages, local mode is just a big wait for VM to come up
					if self.localMode and self.localIdleMessages:
						# Local mode, do a nonblocking receive, just in case a message is incoming
						received=self.vm.receiveMessage(0.0)
					else:
						# Blocking receive with timeout when we are in the real business
						received=self.vm.receiveMessage(self.receiveTimeout)
						
					# Did we receive anything? 
					if received is not None:
						# Handle message
						responses=self.handleMessage(*received)
						
						# Was the message handled. 
						if responses is not None:
							# Send out responses
							for response in responses:
								# Send message
								if self.vm.sendMessage(*response):
									# Success, mark recipient as busy
									self.markSlaveIdle(response[0], idle=False)
					
				else:
					# VM is down
					# Local loop is enetered if
					#   - local Idle messages are allowed
					#   - we have a VM object
					#   - not enough workers
					if self.localIdleMessages:
						# We have local Idle messages. Do nothing, do real work later. 
						pass
					elif self.vm is not None:
						# No Local Idle messages, but we have a VM object, wait for VM to come up
						if self.debugEvt:
							print "Waiting for VM to come up."
						
						self.vm.waitForVmToComeUp(self.VMupTimeout)
					else:
						# No Local Idle messages and no vm object, give up
						if self.debugEvt:
							print "No VM and no means for a local run. Exiting."
						break
				
				# Are we in local mode?
				if self.localMode:
					# Local mode, see if Local Idle messages are allowed
					if self.localIdleMessages:
						# Yes, they are, do local things
					
						# Generate Local Idle message
						message=MsgIdle(None)
						
						# Until we get an empty response we follow the chain of messages
						while message is not None:
							# Handle response
							responses=self.handleMessage(None, message)
							
							# Without an Idle message handler we get None as response. 
							if responses is None:
								# Unhandled message, throw it away and end chain
								message=None
							elif len(responses)==0:
								# Responses are empty, end chain
								message=None
							else:
								# Discard everything except for the first response
								# If a handler produces more than one response message, the algorithm can't run locally. 
								# Multiple responses could result in a message explosion. 
								if len(responses)>1:
									raise Exception, "Local run no longer possible. '"+str(type(message))+"' message handler produced more than one response. Message explosion may occur."
									
								# Take first (and only) response. 
								message=responses[0][1]
								# responses[0][0] is the source which is None (local run)
							
							# Check if loop is to exit
							if self.exitLoop:
								break
		except KeyboardInterrupt:
			# Catch keyboard interrupt
			print "EvtDrvMS: Keyboard interrupt"
			keyboardInterrupt=True
		
		# Shutdown slaves
		try:
			if len(self.taskHostID)>0:
				self.shutdownSlaves()
			# If the algorithm stopped due to a keyboard interrupt, reraise the exception
			if keyboardInterrupt:
				raise KeyboardInterrupt
		except:
			# Catch exceptions thrown during shutdownSlaves(), reraise keyboard interrupt
			if keyboardInterrupt:
				raise KeyboardInterrupt
		
			
	# Slave's event loop
	def slaveEventLoop(self):
		# Reset exitLoop flag
		self.exitLoop=False
		
		# Update IDs in the VM manager (our copy still has master's IDs)
		self.vm.updateIDs()
		
		# Send started message to master
		if self.vm.sendMessage(self.vm.parentID, MsgSlaveStarted()) is False:
			# Sending failed. Something is wrong. Stop. 
			return None
		
		# Generate a startup message and send it to self. 
		# Handle it immediately. 
		responses=self.handleMessage(None, MsgStartup(self.vm.ID))
		
		# Was the message handled? 
		if responses is None:
			# If not, just throw it away. 
			pass
		else:
			# Send responses
			for response in responses:
				if self.vm.sendMessage(*response) is False:
					# Error, stop
					return
		
		# Message handling loop
		while not self.exitLoop:
			# Wait for message
			received=self.vm.receiveMessage(self.receiveTimeout)
			
			# Timeout, receive again
			if received is None:
				continue
				
			# Unpack
			(source, message)=received
			
			# Discard messages that are not coming from the master if the user wants so
			if self.rejectUnknownSource and source!=self.vm.parentID:
				continue
			
			# Handle message
			responses=self.handleMessage(source, message)
			
			# Was the message handled? 
			if responses is None:
				# If not, just throw it away. 
				pass
			else:
				# Send responses
				for response in responses:
					if self.vm.sendMessage(*response) is False:
						# Error, stop
						break
	
	
# This is called on the slave. It takes a EventDrivenMS object and runs its slave event loop. 
# This can't be a bound method because bound methods can't be pickled. So we have a function
# that takes an object and calls the appropriate method. Not so bad after all. 
def runSlave(slaveObject): 
	# Run slave's event loop
	slaveObject.slaveEventLoop()
