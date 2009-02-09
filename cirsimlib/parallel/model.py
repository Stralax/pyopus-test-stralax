# Master-slave parallel execution model

from base import Msg, MsgTaskExit, MsgHostDelete, MsgHostAdd
from time import time

# Define messages
class MsgSlaveStarted(Msg):
	def __init__(self):
		Msg.__init__(self)

class MsgStartup(Msg):
	def __init__(self):
		Msg.__init__(self)
		
class MsgHalt(Msg):
	def __init__(self):
		Msg.__init__(self)
		
class MsgSlaveIdle(Msg):
	def __init__(self):
		Msg.__init__(self)

class MsgLocalIdle(Msg):
	def __init__(self):
		Msg.__init__(self)
		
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
		# Consider master as a task that spends a lot of CPU time?
		# Setting this to False will degrade performance by about 5% because
		# master won't have a dedicated CPU. 
		self.masterCPUheavy=True
		
		# If the VM is down this is the period in which we check if it came up again
		self.VMupCheckPeriod=30.0
		
		# Timeout for receiving messages in an iteration of the event loop
		# After this time receive is repeated. This is nothing bad,
		# it is just a heartbeat. 
		self.receiveTimeout=5.0
		
		# Reject messages from unknown source
		self.rejectUnknownSource=True
		
		# Generate slaveIdle messages (for master loop)
		# A slave is marked as busy when a message is sent to it. 
		# Message handlers can mark a slave as idle. In such case a slaveIdle message 
		# will be generated in the beginning of the master loop. 
		self.slaveIdleMessages=True
		
		# Generate localIdle messages (for local loop on master)
		# These messages are generated in the local loop to start the chain of messages. 
		# Handlers must produce a single message in response. If multiple messages are 
		# produced, all reponse messages of a handler except for the first one
		# are thrown away. When a handler produces no response messages a new
		# localIdle message is generated. 
		# This flag must be true for local loop to work. 
		self.localIdleMessages=False
		
		# Private members
		# Flag that signals we must exit the event loop
		self.exitLoop=False
		
		# My ID
		self.myID=None
		
		# Host storage
		self.hosts={}
		
		# Task storage
		# Master is always in this list. It is always marked as idle and not started. 
		self.tasks={}
		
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
	
	# Destructor
	def __del__(self):
		self.shutdownSlaves()
	
	# Add message handlers to the table
	def fillHandlerTable(self): 
		# Our messages
		self.addHandler(MsgHalt, self.handleHalt)
		self.addHandler(MsgSlaveStarted, self.handleSlaveStarted)
		self.addHandler(MsgStartup, self.handleStartup)
		
		# VM messages (notifications)
		self.addHandler(MsgTaskExit, self.handleTaskExit)
		self.addHandler(MsgHostDelete, self.handleHostDelete)
		self.addHandler(MsgHostAdd, self.handleHostAdd)

	# Add an message handler
	# If an entry for an message exists, it is replaced with the new one. 
	def addHandler(self, message, handler):
		self.handler[message]=handler

	
	# Message handlers
	# ----
	# Message handlers return an empty list if no reponses are to be sent out. 
	# A response list consists of tuples of the form (destination, message). 

	# Message handler for HALT, no response sent out
	def handleHalt(self, source, message):
		self.stopLoop=True
		return []
	
	# Message handler for STARTED, no response sent out (master-only)
	def handleSlaveStarted(self, source, message):
		# Is it expected to repond
		if source in self.tasks:
			self.tasks[source]['started']=True
		
		# Mark slave idle, 
		self.markSlaveIdle(source, True)
		return []
	
	# Message handler for STARTUP, no response sent out (slave-only)
	def handleStartup(self, source, message):
		return []
		
	# Message handler for TaskExit message (master-only)
	def handleTaskExit(self, source, message):
		if self.debugEvt:
			print "EvtDrvMS: TASK EXIT message, task id="+self.vm.ID2str(message.taskID)
		
		# Delete task from list, reduce host load (if host entry is still present)
		if message.taskID in self.tasks:
			self.deleteTask(message.taskID)
		
			# If slave list is not full, spawn some more
			if self.nSlaves<self.maxSlaves:
				self.updateVMinfo()
				self.spawnSlaves()
		
	# Message handler for HostDelete message (master-only)
	def handleHostDelete(self, source, message):
		if self.debugEvt:
			print "EvtDrvMS: HOST DELETE message, host id="+self.vm.HID2str(message.hostID)
		
		# Delete host from list, delete all its tasks. 
		# Subsequent TaskExit messages will be discarded as the tasks are no longer in the list. 
		self.deleteHost(message.hostID)
	
	# Message handler for HostAdd message (master-only)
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
	# Change process count on a host. If host is not there, add it
	def updateHost(self, hostID, delta):
		if hostID not in self.hosts:
			self.hosts[hostID]={
				'tasks': 0
			}
		self.hosts[hostID]['tasks']+=delta
		if self.debugEvt:
			print "EvtDrvMS: updated host="+self.vm.HID2str(hostID)+", task count="+str(self.hosts[hostID]['tasks'])
			
	# Delete host
	def deleteHost(self, hostID):
		if hostID in self.hosts:
			# Delete tasks of this host
			# Build taskID list with matching hostID
			taskList=[]
			for (taskID, task) in self.tasks.iteritems():
				if task['hostID']==hostID:
					taskList.append(taskID)
			
			for taskID in taskList:
				self.deleteTask(taskID)
				
			
			# Delete host
			if self.debugEvt:
				print "EvtDrvMS: deleting host "+self.vm.HID2str(hostID)
			
			del self.hosts[hostID]
			
	# Add task
	def addTask(self, taskID, hostID):
		if self.debugEvt:
			print "EvtDrvMS: adding task "+self.vm.ID2str(taskID)
				
		self.tasks[taskID]={
			'hostID': hostID, 
			'idle': True, 
			'started': False
		}
		
		# Increase task count for a host
		self.updateHost(hostID, 1)
		
		# If this is not ourself (master), increase slave count
		if taskID!=self.myID:
			self.nSlaves+=1
	
	# Delete task
	def deleteTask(self, taskID):
		# Is it in the task list
		if taskID in self.tasks:
			if self.debugEvt:
				print "EvtDrvMS: deleting task "+self.vm.ID2str(taskID)
			# Get its hostID
			hostID=self.tasks[taskID]['hostID']
			
			# Delete it
			del self.tasks[taskID]
			
			# Decrease task count for a host
			self.updateHost(hostID, -1)
			
			# If it was not ourself (master), decrease slave count
			if taskID!=self.myID:
				self.nSlaves-=1
	
	# Slaves control (master-only)
	# ----
	# Mark slave as idle/busy
	def markSlaveIdle(self, taskID, idle=True):
		if taskID!=self.myID and taskID in self.tasks:
			self.tasks[taskID]['idle']=idle
			
	# Mark slave as started
	def markSlaveStarted(self, taskID, started=True):
		if taskID!=self.myID and taskID in self.task:
			self.tasks[taskID]['started']=started
		
	# Stops all slaves
	def shutdownSlaves(self):
		for (target, slave) in self.tasks.iteritems():
			# Skip us
			if target==self.myID:
				continue
				
			self.vm.kill(target)
			
			if self.debugEvt:
				print "EvtDrvMS: terminated task="+self.vm.ID2str(target)
			
		# Remove everything from tasks list (including us)
		self.tasks={}
	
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
						our_count=self.hosts[targetID]['tasks']
					else:
						our_count=0
					
					# If master is not CPU heavy, deduct it from our task count
					if not self.masterCPUheavy and self.tasks[self.myID]['hostID']==targetID:
						our_count-=1
						if self.debugEvt:
							print "EvtDrvMS: master is not CPU heavy, reducing task count for host="+self.vm.HID2str(targetID)+" from", our_count+1, "to", our_count
						
						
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
						print "EvtDrvMS: spawning no more, nSlaves="+str(self.nSlaves)
					# Give up, no more hosts to try
					break
				
			# Turn on notification for tasks
			self.vm.monitorID(self.tasks.keys())
		else:
			# VM is not alive. If we are using PVM and we were in the VM before
			# we are dead, because a dying pvmd takes its tasks with it. 
			
			# Were we added to the task list?
			if self.myID is not None:
				# Yes, remove everybody
				self.tasks={}
				self.hosts=[]
				self.nSlaves=0
				self.myID=None
			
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
		if self.vm.ID not in self.tasks:
			if self.debugEvt:
				print "EvtDrvMS: adding master to tasks, task="+self.vm.ID2str(self.vm.ID)+" host="+self.vm.HID2str(self.vm.hostID)
			# This must be set in order for master not to be enlisted as a slave by addTask()
			self.myID=self.vm.ID
			self.addTask(self.vm.ID, self.vm.hostID)
			
		
		
	# Shutdown VM
	def shutdownVM(self):
		if self.debugEvt:
			print "EvtDrvMS: stopping VM use."
		
		self.tasks={}
		self.hosts={}
		self.nSlaves=0
		self.myID=None
		
		
	
	# Message handler and event loops
	# ----
	# Hadle received message
	def handleMessage(self, source, message): 
		# None source (local messages) are accepted always. 
		# Messages from unknown sources are rejected. 
		# We consider them handled as thez are none of our business. 
		# Empty list for return value means no reponses.
		# If return value is None, the message was unhandled. 
		responses=[]
		
		# See in the response table
		messageType=type(message)
		if messageType in self.handler:
			# Found it
			handler=self.handler[messageType]
			# Call handler and collect responses
			if handler is not None:
				responses=handler(source, message)
			# Replace None with an empty list
			if responses is None:
				responses=[]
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
					# If we are not in local mode, SlaveIdle messages are allowed and no messages are pending
					# we must generate SlaveIdle messages. 
					if not self.localMode and self.slaveIdleMessages and not self.vm.checkForIncoming():
						responses=[]
						for (source, task) in self.tasks.iteritems():
							# Skip master task
							if source==self.myID:
								continue
							
							# Emulate SlaveIdle messages from source
							if task['started'] and task['idle']:
								response=self.handleMessage(source, MsgSlaveIdle())
								# If the message was handled
								if response is not None:
									responses+=response
						
						# Send out responses
						for response in responses:
							# Send message
							if self.vm.sendMessage(*response):
								# Success, mark recipient as busy
								self.markSlaveIdle(response[0], idle=False)
					
					# We do a nonblocking receive if
					#   VM is up, local mode, LocalIdle messages allowed
					if self.localMode and self.localIdleMessages:
						# Nonblocking receive
						received=self.vm.receiveMessage(0.0)
					else:
						# Blocking receive with timeout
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
					#   - LocalIdle messages are allowed
					#   - we have a VM object
					#   - not enough workers
					if self.localIdleMessages:
						pass
					elif self.vm is not None:
						# No LocalIdle messages, but we have a VM object, wait for VM to come up
						if self.debugEvt:
							print "Waiting for VM to come up."
						
						self.vm.waitForVmToComeUp(self.VMupTimeout)
					else:
						# No LocalIdle messages and no vm object, give up
						if self.debugEvt:
							print "No VM and no means for a local run. Exiting."
						break
				
				# Are we in local mode?
				if self.localMode:
					# Local mode, see if LocalIdle messages are allowed
					if self.localIdleMessages:
						# Yes, they are, do local things
					
						# Generate LocalIdle message
						message=MsgLocalIdle()
						
						# Until we get an empty response we follow the chain of messages
						while message is not None:
							# Handle response
							responses=self.handleMessage(None, message)
							
							# Without a LOCALIDLE handler we get None as response. 
							if responses is None:
								# Unhandled message, throw it away and end chain
								message=None
							elif len(responses)==0:
								# Responses are empty, end chain
								message=None
							else:
								# Discard everything except for the first response
								# If a handler produces more than one response message, the algorithm can't run locally. 
								if len(responses)>1:
									raise Exception, "Local run not possible. '"+str(type(message))+"' handler produced more than one response."
									
								# Take first response, discard the rest. 
								message=responses[0][1]
								# responses[0][0] is the source which is None (local run)
		
		except KeyboardInterrupt:
			print "EvtDrvMS: Keyboard interrupt"
			keyboardInterrupt=True
			
		# Shutdown slaves
		try:
			if len(self.tasks)>0:
				self.shutdownSlaves()
			if keyboardInterrupt:
				raise KeyboardInterrupt
		except:
			if keyboardInterrupt:
				raise KeyboardInterrupt
		
		# Re-raise KeyboardInterrupt
		
			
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
		
		# Generate and process startup message
		responses=self.handleMessage(self.vm.parentID, MsgStartup())
		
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
