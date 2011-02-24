# PVM launcher module

from ..misc.debug import DbgMsgOut, DbgMsg
from base import VirtualMachine, HostID, TaskID, MsgTaskExit, MsgHostDelete, MsgHostAdd, MsgTaskResult

# Try importing pvm support. If it fails, raise our own exception. 
try:
	import pypvm
except ImportError:
	raise Exception, DbgMsg("PVM", "Failed to import pyPVM module. PVM not supported.")
	
import sys, os, shutil, socket
from time import time
from ..misc.env import environ

import pdb

__all__ = [ 'PVMHostID', 'PVMTaskID', 'PVM' ] 

# PVM host identifier
class PVMHostID(HostID):
	def bad():
		return PVMHostID(-1)

	def __init__(self, dtid, name=None):
		if dtid is None or dtid<0:
			dtid=-1
		self.dtid=dtid
		if name is None:
			self.name="Unknown"
		else: 
			self.name=name
		# Try to resolve dtid to host name. 
		if name is None and PVM.pvmStatus is not None:
			if dtid in PVM.pvmStatus['hosts']:
				self.name=PVM.pvmStatus['hosts'][dtid]['name']
	
	def __cmp__(self, other):
		if self.dtid==other.dtid:
			return 0
		elif self.dtid<other.dtid:
			return -1
		else:
			return 1

	def __hash__(self):
		return self.dtid
		
	def __str__(self):
		if self.valid():
			return "%s(%x)" % (self.name, self.dtid)
		else: 
			return "PVM_NOHOST"
	
	def valid(self):
		if self.dtid<=0:
			return False
		else:
			return True

# PVM task identifier
class PVMTaskID(TaskID):
	def bad():
		return PVMTaskID(-1)
		
	def __init__(self, tid):
		if tid is None or tid<0:
			tid=-1
		self.tid=tid
		
	def __cmp__(self, other):
		if self.tid==other.tid:
			return 0
		elif self.tid<other.tid:
			return -1
		else:
			return 1

	def __hash__(self):
		return self.tid
		
	def __str__(self):
		if self.valid():
			return "%x" % self.tid
		else: 
			return "PVM_NOTASK"
			
	def valid(self):
		if self.tid<=0:
			return False
		else:
			return True
		
# PVM virtual machine. One host is the master and does all the spawning. 
# Others are just spawned workers and never require PVM config information. 
# Assumes homogeneous cluster in terms of OS 
# (LINUX32 and LINUX64 are homogeneous, LINUX32 and WINDOWS32 are not)
class PVM(VirtualMachine): 
	# Static members - only once per every process that uses PVM. 
	# For spawners and workers
	tid=None
	ptid=None
	dtid=None
	# For spawners
	pvmStatus=None
	
	# Constructor
	def __init__(self, debug=0, importUser=False):
		VirtualMachine.__init__(self, debug, importUser)
		
		# Turn on catchout() in debug mode
		try:
			if self.debug>1:
				pypvm.catchout(sys.stdout)
			else:
				pypvm.catchout(None)
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			pass
	
	# Is PVM alive?
	# This check registers the caller in PVM as a task. 
	def alive(self):
		try:
			# pypvm.config() leaks memory probably in libpvm
			# result=pypvm.config()
			
			# mytid() fails of PVM is not alive. 
			result=pypvm.mytid()
			return True
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			return False
			
	# Wait for PVM to become alive for given timeout seconds. Default timeout is 60s. 
	# Check if PVM is alive every timeout/beatsPerTimeout seconds (default 30). 
	def waitForVM(self, timeout=60.0, beatsPerTimeout=30):
		slice=timeout*1.0/beatsPerTimeout
		
		count=0
		while True:
			alive=self.alive()
			
			if alive or count>=beatsPerTimeout:
				break
			
			sleep(slice)
			count+=1
		
		return alive
	
	# Get number of process slots in VM (sum of all processors across all hosts)
	def slots(self):
		if PVM.pvmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
			
		hosts=PVM.pvmStatus['hosts']
		n=0
		for dtid, host in hosts.iteritems():
			n+=host['ncpu']
		
		return n
		
	# Get number of free process slots in VM 
	def freeSlots(self):
		if PVM.pvmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
			
		hosts=PVM.pvmStatus['hosts']
		nfree=0
		for dtid, host in hosts.iteritems():
			n=host['ncpu']-host['task_count']
			if n>0:
				nfree+=n
		
		return nfree
	
	# Return PVMTaskID
	def taskID(self):
		return PVMTaskID(PVM.tid)
	
	# Return PVMHostID
	def hostID(self):
		return PVMHostID(PVM.dtid, socket.gethostname())
	
	# Return PVMTaskID of parent
	def parentTaskID(self):
		return PVMTaskID(PVM.ptid)
		
	# Return hosts in the VM. Works only for spawners. 
	def hosts(self):
		hostList=[]
		if PVM.pvmStatus is not None:
			for (dtid, host) in PVM.pvmStatus['hosts'].iteritems():
				if host['responsive']:
					hostList.append(PVMHostID(dtid, host['name']))
		return hostList
	
	# Update worker info (tid, ptid, and dtid)
	def updateWorkerInfo(self):
		# Get my task ID
		try:
			PVM.tid=pypvm.mytid()
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			PVM.tid=None
		
		# Get my parent ID (None for master)
		try:
			PVM.ptid=pypvm.parent()
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			PVM.ptid=None
		
		# Get my host ID
		try:
			PVM.dtid=pypvm.tidtohost(self.tid)
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			PVM.dtid=None
			
		# Clear pvmStatus (we are not a spawner)
		PVM.pvmStatus=None
	
	# Update spawner info (hosts, tasks). 
	# Timeout for update can be given. Negative timeout (default) 
	# blocks until all data is collected. 
	def updateSpawnerInfo(self, timeout=-1):
		# Update worker info
		self.updateWorkerInfo()
		
		# Get hosts and tasks
		cfg=pypvm.config()
		tsk=pypvm.tasks()
		
		# Number of architectures
		narch=cfg[1]
		
		# Host list
		hosts={}
		for host in cfg[2]:
			# Add host description
			hosts[host['dtid']]={
				'speed': host['speed'], 
				'arch': host['arch'], 
				'name': host['hostname'], 
				'task_count': 0, 
				'ncpu': None, 
				'responsive': False #
			}
		
		# Task list
		tasks={}
		for task in tsk:
			tid=task[0]
			dtid=task[2]
			
			# Add task description		
			tasks[tid]={
				'parent': task[1], 
				'dtid': task[2], 
				'flags': task[3], 
				'name': task[4], 
				'pid': task[5]
			}
			
			# Increase task count for a host
			hosts[dtid]['task_count']+=1
		
		# Build pvmStatus - host and task IDs are not PVMHostID nor PVMTaskID objects!
		# This is an internal structure. 
		PVM.pvmStatus={
			'hosts': hosts,
			'tasks': tasks, 
			'narch': narch
		}
		
		# Update core count
		self.updateCoreCount(timeout)

	# Format spawner's VM configuration as string 
	def formatSpawnerConfig(self):
		if PVM.pvmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
			
		hosts=PVM.pvmStatus['hosts']
		tasks=PVM.pvmStatus['tasks']
		
		txt=""
		txt+="Architectures: "+str(self.pvmStatus['narch'])+"\n\n"
		txt+="Hosts and tasks:\n"
		for (dtid, info) in hosts.iteritems():
				if info['ncpu'] is None:
					cpuinfo="??"
				else:
					cpuinfo="%-2d" % info['ncpu']
				
				if info['responsive']:
					reach=""
				else:
					reach="not responsive"
					
				txt+="dtid=%-7x speed=%-7d arch=%s ncpu=%2s %s %s\n" % (dtid, info['speed'], info['arch'], cpuinfo, reach, info['name'])
				
				for (tid, procinfo) in tasks.iteritems():
					if procinfo['dtid']==dtid:
						txt+="\ttid=%-7x flags=%-3d pid=%-7d '%s'\n" % (tid, procinfo['flags'], procinfo['pid'], procinfo['name'])
			
		return txt
		
	# Does nothing, except for making the calling task the spawner. 
	# All hosts that do not respond within timeout to core count requests
	# are marked as unresponsive and do not participate in spawning. 
	def spawnerBarrier(self, timeout=-1):
		# Receive notification messages about new hosts. 
		self.monitorNewHost()
		# Update spawner information (hosts, tasks). 
		self.updateSpawnerInfo(timeout)
		# Receive notification messages about failed hosts. 
		self.monitorHostFailure(PVM.pvmStatus['hosts'].keys())
		
	# Run nTasks instances of a Python function (task). If nTasks is None, all empty slots in the 
	# virtual machine are filled with tasks. 
	# target is a list of PVMHostID objects that specify the hosts  considered for spawning. 
	# If target is None all available hosts are considered. 
	# Returns PVMTaskIDList of spawned tasks. 
	# If sendBack is True, the spawned tasks return a PVMMSGTAG_FUNCTION_RETURN message. 
	# Message contains the status and the return value of the function. 
	# Function that will be spawned must be picklable. The function is called with args and kwargs. 
	# Assumes this task is a spawner. 
	def spawnFunction(self, function, args=(), kwargs={}, count=None, targetList=None, sendBack=False):
		# Get hosts if not specified
		if targetList is None:
			hostList=self.hosts()
		else:
			hostList=targetList
		
		# Order hosts
		hostIDs=self.orderHosts(hostList)

		# No tasks spawned for now
		taskIDlist=[]
		
		# Get module where runFunctionWithArgs resides
		myModule=runFunctionWithArgs.__module__
		
		# Import user module in spawned task, if required. 
		userImportStr=''
		if self.importUser:
			userImportStr='import user;'
		
		# Do we have any hosts to spawn on? 
		if len(hostIDs)>0:
			# Ok, start
			atHostIndex=0
			spawnedCount=0
			# Loop until not enough task are spawned
			while count is None or len(taskIDlist)<count:
				# Cycle through ordered hosts, fill every one of them with tasks. 
				# Add tasks to host until it is fully loaded with tasks. 
				# Then add one task per every host, until the desired number of tasks is reached. 
				
				# Get host name and dtid
				dtid=hostIDs[atHostIndex].dtid
				
				# Get target host information
				targetHost=PVM.pvmStatus['hosts'][dtid]
				
				# Get free slots of a host
				freeSlots=targetHost['ncpu']-targetHost['task_count']
				
				# If count was not specified, stop as soon as we find a host that has no free slots.
				if count is None and freeSlots<=0:
					break
				
				# Spawn and get tid
				tids=pypvm.spawn(getPythonBinary(targetHost['arch']), [ '-c', 
					userImportStr+'from '+myModule+' import runFunctionWithArgs;runFunctionWithArgs()'
				], pypvm.spawnOpts['TaskHost'], targetHost['name'], 1)
				tid=tids[0]
				# Increase spawned task count. 
				spawnedCount+=1 
				
				# Check if pvm level spawn succeeded 
				if tid>0:
					# Turn on task failure monitoring.
					self.monitorTaskFailure(tids)
					
					# Update internal pvm status data
					PVM.pvmStatus['tasks'][tid]={
						'parent': PVM.tid, 
						'dtid': pypvm.tidtohost(tid), 
						'flags': 0, # Unknown
						'name': "", # Unknown
						'pid': -1	# Unknown
					}
				
					# Spawn OK, add to taskID list
					taskIDlist.append(PVMTaskID(tid))
					
					# Increase process count for a host
					targetHost['task_count']+=1
					
					# Send init info (PVM object)
					if not sendPVMMessage(tid, PVMMSGTAG_INIT_WORKER, self):
						# Send init info failed
						# print "send init info failed"
						pass
						
					# Send args
					if not sendPVMMessage(tid, PVMMSGTAG_SPAWN_FUNCTION, 
							(function, args, kwargs, sendBack)
						):
						# Send spawn function failed
						# print "send spawn function failed"
						pass
				else:
					# Spawn failed
					# print "spawn failed"
					pass
				
				# If free slots was <=1 before this spawn, advance to next host
				if freeSlots<=1:
					atHostIndex+=1
					if atHostIndex>=len(hostIDs):
						atHostIndex=0
				
				# Stop if count is specified and we have spawned the desired number of tasks. 
				if count is not None and spawnedCount>=count:
					break

		return taskIDlist
	
	# Check if there is a message waiting to be received
	def checkForIncoming(self):
		return checkForIncoming()
		
	# Receive a message. Handle internal pvm level mesages transparently. 
	# Returns tuple (source, message), None on error, empty tuple on timeout. 
	def receiveMessage(self, timeout=-1.0):
		# receive any message from any source
		received=receivePVMMessage(timeout)
		
		# None means error. No message. 
		if received is None:
			return None
		
		# Empty tuple means timeout. No message.  
		if len(received)==0:
			return ()
		
		# Unpack tuple
		(source, pvmMsgTag, bufid)=received
		
		# Is it a message? 
		if pvmMsgTag==PVMMSGTAG_MESSAGE:
			# Unpack message
			message=pypvm.upk()
			return (PVMTaskID(source), message)
		elif pvmMsgTag==PVMMSGTAG_FUNCTION_RETURN:
			# Unpack success flag and response
			message=pypvm.upk()
			(success, response)=message
			return (PVMTaskID(source), MsgTaskResult(success, response))
		elif pvmMsgTag==PVMMSGTAG_TASK_EXIT:
			# A task has exited
			tid=pypvm.upkint(1)[0]
			taskID=PVMTaskID(tid)
			if self.debug:
				DbgMsgOut("PVM", "Task "+str(taskID)+" exit detected.")
			# Remove task from task list, update host. 
			if PVM.pvmStatus is not None:
				if tid in PVM.pvmStatus['tasks']:
					dtid=PVM.pvmStatus['tasks'][tid]['dtid']
					del PVM.pvmStatus['tasks'][tid]
					if dtid in PVM.pvmStatus['hosts']:
						PVM.pvmStatus['hosts'][dtid]['task_count']-=1
			# source is 0x80000000
			# Behave as if the source is the task that exited. This will enable us to use filters in EventDrivenMS.
			return (taskID, MsgTaskExit(taskID))
		elif pvmMsgTag==PVMMSGTAG_HOST_DELETE:
			# A host is down
			dtid=pypvm.upkint(1)[0]
			hostID=PVMHostID(dtid)
			if self.debug:
				DbgMsgOut("PVM", "Host "+str(hostID)+" failure detected.")
			# Remove host. 
			if PVM.pvmStatus is not None:
				if dtid in PVM.pvmStatus['hosts']:
					del PVM.pvmStatus['hosts'][dtid]
				# Delete all its tasks (don't have to because we will get TASK_EXIT messages for them). 
				#for tid in PVM.pvmStatus['tasks'].keys():
				#	if PVM.pvmStatus['tasks'][tid][dtid]:
				#		del PVM.pvmStatus['tasks'][tid]
			# source is 0x80000000
			# These are not filtered usually so we do not have fo fake the message source task for filtering. 
			# Anyway what is the source of such a message? 
			return (PVMTaskID(-1), MsgHostDelete(PVMHostID(dtid)))
		elif pvmMsgTag==PVMMSGTAG_HOST_ADD:
			# A host was added
			cnt=pypvm.upkint(1)[0]
			dtids=pypvm.upkint(cnt)
			self.monitorHostFailure(dtids)
			# This one has a catch. The easiest thing to do is to call updateSpawnerInfo(). 
			# Unfortunately pypvm.config() leaks memory so it should be called too often. 
			if PVM.pvmStatus is not None:
				if self.debug:
					DbgMsgOut("PVM", "Updating host and task info.")
				self.updateSpawnerInfo(-1)
			
			# Build list of hostIDs
			hostIDs=[]
			for dtid in dtids:
				hostID=PVMHostID(dtid)
				hostIDs.append(hostID)
				if self.debug:
					DbgMsgOut("PVM", "New host "+str(hostID)+" detected.")
			
			# source is 0x80000000
			# These are not filtered usually so we do not have fo fake the message source task for filtering. 
			# Anyway what is the source of such a message? 
			return (PVMTaskID(-1), MsgHostAdd(hostIDs))
		else: 
			# Unknown message. No message.  
			return None
			
	# Send message tagged with PVMMSGTAG_MESSAGE. Destination is a PVMHostID object. 
	def sendMessage(self, destination, message):
		return sendPVMMessage(destination.tid, PVMMSGTAG_MESSAGE, message)

		
	# 
	# Private methods
	#
	
	# Sets up task monitoring so this task receives a message when any of the listed tasks fails. 
	# taskIDlist is a list of PVMTaskID objects. 
	def monitorTaskFailure(self, tidlist):
		try:
			pypvm.notify(pypvm.notifyDict['TaskExit'], PVMMSGTAG_TASK_EXIT, tidlist)
			return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			return False
			
	# Sets up host monitoring so this task receives a message when any of the listed hosts fails. 
	# hostIDlist is a list of PVMHostID objects. 
	def monitorHostFailure(self, dtidlist):
		# Convert to PVM dtid list
		try:
			pypvm.notify(pypvm.notifyDict['HostDelete'], PVMMSGTAG_HOST_DELETE, dtidlist)
			return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			return False
	
	# Sets up new host monitoring so this task receives a message when a new host is added to the VM. 
	def monitorNewHost(self):
		try:
			pypvm.notify(pypvm.notifyDict['HostAdd'], PVMMSGTAG_HOST_ADD, [], -1)
			return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			return False
	
	
	# PVM specific methods
	
	# Return hosts ordered by free slots (most free slots first, lower dtid first).
	# A list of PVMHostIDs is returned.  
	def orderHosts(self, hostList):
		hostStatus=PVM.pvmStatus['hosts']
		# Build (free slots, dtid) list
		ltmp=[]
		for host in hostList:
			dtid=host.dtid
			
			# Skip hosts thar are not present
			if dtid not in hostStatus:
				continue
			hostInfo=hostStatus[dtid]
			
			# Skip unresponsive hosts
			if not hostInfo['responsive']:
				continue
			
			# Calculate free slots
			freeSlots=hostInfo['ncpu']-hostInfo['task_count']
			ltmp.append((freeSlots, dtid))
		
		# Least free slots first
		ltmp.sort()
		
		# Build return values
		ids=[]
		for entry in ltmp:
			(slots, dtid)=entry
			ids.append(PVMHostID(dtid))
		
		ids.reverse()
		return ids
	
	# Kill a task with given PVMTaskID. 
	def kill(self, taskID):
		tid=taskID.tid
		try:
			if pypvm.kill(tid)<0:
				# Error
				return False
			else:
				# OK
				# Reduce number of tasks on a host
				dtid=PVM.pvmStatus['tasks'][tid]['dtid']
				if dtid in PVM.pvmStatus['hosts']:
					PVM.pvmStatus['hosts'][dtid]["task_count"]-=1
				return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			# Error
			return False
	
	# Kill all tasks that were spawned by this spawner (resets pvm). 
	def killAll(self): 
		tasks=PVM.pvmStatus['tasks']
		
		for tid in tasks.keys():
			# Don't shoot yourself :)
			if tid==PVM.tid:
				continue
			
			self.kill(PVMTaskID(tid))
	
	# Private methods
	
	# Collects CPU core count for hosts (uses PVM messaging). 
	# Do this for given timeout. If timeout is negative, block until all task respond (default). 
	def updateCoreCount(self, timeout=-1.0):
		hosts=PVM.pvmStatus['hosts']
		tasks=PVM.pvmStatus['tasks']
		
		# Spawn tasks that will count the CPUs and report back. 
		spawnedtids=[]
		for dtid in hosts.keys():
			# Get host info
			targetHost=hosts[dtid]
			
			# Get module where reportCoreCount function is defined (this module)
			myModule=reportHostInfo.__module__
			
			# Import user module if required
			if self.importUser:
				userImportStr='import user;'
			else:
				userImportStr=''
			
			# Spawn Python on host where pvmd with given dtid resides, import reportCoreCount() from module, call it
			tids=pypvm.spawn(getPythonBinary(targetHost['arch']), [ '-c', userImportStr+'from '+myModule+' import reportHostInfo;reportHostInfo()' ], pypvm.spawnOpts['TaskHost'], targetHost['name'], 1)
			
			# Only one task spawned, tids is a list with one member
			tid=tids[0]
			
			# If spawning failed (tid<0) mark host as unresponsive
			if tid<=0:
				hosts[dtid]["responsive"]=False
			else:
				hosts[dtid]["responsive"]=True
			
			# Add tid to list of spawned tids
			spawnedtids.append(tid)
		
		# Wait for incoming messages
		timeoutPerTask=timeout*1.0/len(spawnedtids)
		spawnedtids=set(spawnedtids)
		errors=0
		mark=time()
		# Until all reposnes received and no more than 5 errors
		while len(spawnedtids)>0 and errors<=5: 
			# Receive message
			result=receivePVMMessage(timeoutPerTask, PVMMSGTAG_NCPU)
			
			# Process result
			if result is None:
				# Error
				errors+=1
			elif len(result)==0:
				# Timeout, do nothing
				pass
			else:
				# Received a message
				(tid, pvmmsgtag, bufid)=result
				# Get dtid (host)
				dtid=pypvm.tidtohost(tid)
				# Get number of cores
				ncpu=pypvm.upk()
				# Store number of cores
				hosts[dtid]['ncpu']=ncpu
				# Remove from set
				spawnedtids.remove(tid)
			
			# Check for timeout
			if timeout>0 and time()-mark>timeout:
				break
		
		# Mark all hosts that did not respond as unresponsive. 
		for tid in spawnedtids:
			# Get dtid (host)
			dtid=pypvm.tidtohost(tid)
			hosts[dtid]["responsive"]=False
		
	
# Helper functions for reporting the number of CPU cores

# Returns the number of CPUs online
def getNumberOfCores():
	# Taken from Parallel Python. Thanks. 
	# For Linux, Unix and MacOS
	if hasattr(os, "sysconf"):
		if "SC_NPROCESSORS_ONLN" in os.sysconf_names:
			# Linux and Unix
			ncpus = os.sysconf("SC_NPROCESSORS_ONLN")
			if isinstance(ncpus, int) and ncpus > 0:
				return ncpus
		else:
			# MacOS X
			return int(os.popen2("sysctl -n hw.ncpu")[1].read())
	# For Windows
	if "NUMBER_OF_PROCESSORS" in environ:
		ncpus = int(environ["NUMBER_OF_PROCESSORS"])
		if ncpus > 0:
			return ncpus
	
	# Default
	return 1

# Report CPU count, architecture, to parent
def reportHostInfo():
	mytid=pypvm.mytid()
	ptid=pypvm.parent()
	
	ncpu=getNumberOfCores()
	
	sendPVMMessage(ptid, PVMMSGTAG_NCPU, ncpu)
	
	sys.stdout.flush()
	
	# Exit from PVM cleanly. 
	pypvm.exit()	

# Message handling at PVM level. 
	
# Send out a message, do the packing with pypvm.pk()
def sendPVMMessage(tid, id, pvmMsg):
	try:
		pypvm.initsend()
		pypvm.pk(pvmMsg)
		pypvm.send(tid, id)
		return True
	except KeyboardInterrupt:
		print "PVM: keyboard interrupt"
		raise
	except:
		return False
			
# Receive a message (timeout==0 means nonblocking, timeout<0 means blocking). 
# Returns bufid if OK or None otherwise
def receivePVMMessage(timeout=-1.0, pvmMsgTag=-1, tid=-1):
	try:
		if timeout>0.0:
			bufid=pypvm.trecv(timeout, pvmMsgTag, tid)
		elif timeout==0.0:
			bufid=pypvm.nrecv(tid, pvmMsgTag)
		else:
			bufid=pypvm.recv(tid, pvmMsgTag)
	except KeyboardInterrupt:
		raise KeyboardInterrupt
	except:
		return None
	
	if bufid>0: 
		(bytes, pvmMsgTag, tid)=pypvm.bufinfo(bufid)
		return (tid, pvmMsgTag, bufid)
	elif timeout>0.0 and bufid==0:
		# Timeout, return empty tuple
		return ()
	else:	
		# Error, return None
		return None

# Check if there is a message with pvmMsgTag in the incoming queue. 
# If pvmMsgTag is not given, checks if there is any message in the queue. 
def checkForIncoming(pvmMsgTag=-1):
	try:
		if pypvm.probe(-1, pvmMsgTag)>0:
			return True
		else:
			return False
	except KeyboardInterrupt:
		print "PVM: keyboard interrupt"
		raise
	except:
		return False

# Get python binary name for given PVM architecture
def getPythonBinary(pvmArch):
	if pvmArch.find("LINUX")==0:
		return "python"
	else:
		return "python.exe"
	
# Receive a function with given arguments, run it, and possibly send back its return value
# The function must be accessible using import from the python path. 
# The results are sent back in a message tagged with PVMMSGTAG_FUNCTION_RETURN. 
def runFunctionWithArgs(): 
	mytid=pypvm.mytid()
	ptid=pypvm.parent()
	
	# print "Python path:", os.environ["PYTHONPATH"]
	# print "Directory  :", os.getcwd()
	
	# Receive args (block until received)
	response=receivePVMMessage(-1, PVMMSGTAG_INIT_WORKER, ptid)
	if response is not None and len(response)!=0: 
		(tid, tag, bufid)=response
		
		# Receive OK, get init info
		pvm=pypvm.upk()
		
		# Update worker info
		pvm.updateWorkerInfo()
				
		# Create local storage, mirror, and set work directory
		taskStorage=pvm.prepareEnvironment()
		
	# Receive args (block until received)
	response=receivePVMMessage(-1, PVMMSGTAG_SPAWN_FUNCTION, ptid)
	if response is not None and len(response)!=0: 
		(tid, tag, bufid)=response
		
		# Receive OK, get spawn_info
		spawn_info=pypvm.upk()
		
		# spawn_info is a tuple (function, args, kwargs, send_back)
		(function, args, kwargs, sendBack)=spawn_info
				
		# Assume spawn failed
		succes=False
		response=None
		
		# Call function
		try:
			response=function(*args, **kwargs)
			success=True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		
		# Flush stdout so parent will receive it. 
		sys.stdout.flush()
		
		# Send back response (if requested)
		if sendBack:
			sendPVMMessage(PVM.ptid, PVMMSGTAG_FUNCTION_RETURN, (success, response))
	else:
		# Receive failed, nothing to do as we don't know if we must report back
		pass
	
	# Exit from PVM cleanly. 
	pypvm.exit()
	

# PVM Message tags for PVM messages
# Collect information
PVMMSGTAG_NCPU=1
# Task and host failure detection, new host detection
PVMMSGTAG_TASK_EXIT=21
PVMMSGTAG_HOST_DELETE=22
PVMMSGTAG_HOST_ADD=23
# Function spawning
PVMMSGTAG_INIT_WORKER=30
PVMMSGTAG_SPAWN_FUNCTION=31
PVMMSGTAG_FUNCTION_RETURN=32
# Other messages
PVMMSGTAG_MESSAGE=100

			

	
	
	
	