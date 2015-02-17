"""
.. inheritance-diagram:: pyopus.parallel.pvm
    :parts: 1
	
**A virtual machine based on the PVM library (PyOPUS subsystem name: PVM)**

Attempts to import :mod:`pyopus.parallel.pypvm`. If import fails the PVM 
library is not available on the platform and an arror is raised. 

If PVM is not up import fails. 
"""

# PVM launcher module

from ..misc.debug import DbgMsgOut, DbgMsg
import base
from base import VirtualMachine, HostID, TaskID, MsgTaskExit, MsgHostDelete, MsgHostAdd, MsgTaskResult, getNumberOfCores

# Try importing pvm support. If it fails, raise our own exception. 
try:
	import pypvm
except ImportError:
	raise Exception, DbgMsg("PVM", "Failed to import pyPVM module. PVM not supported.")

if base.firstVM is not None:
	raise Exception, DbgMsg("PVM", "PVM does not coexist with other VM types.")

import sys, os, shutil, socket, platform
from time import time
from ..misc.env import environ

__all__ = [ 'PVMHostID', 'PVMTaskID', 'PVM' ] 


class PVMHostID(HostID):
	"""
	A PVM host ID class based on the :class:`~pyopus.parallel.base.HostID` 
	class. 
	
	In the PVM library host IDs are integers. Valid host IDs are nonnegative. 
	
	The actual host ID can be accessed as the :attr:`dtid` member. 
	
	The host name is stored in the :attr:`name` member provided that it is 
	successfully obtained from the :attr:`vmStatus` static member of the 
	:class:`PVM` class. If this fails *name* is used or ``Unknown`` if *name* 
	is ``None``. 
	
	See the :class:`~pyopus.parallel.base.HostID` class for more information. 
	"""
	@staticmethod
	def bad():
		"""
		A static member function. Called with ``PVMHostID.bad()``. Returns an 
		invalid host ID. 
		"""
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
		if name is None and PVM.vmStatus is not None:
			if dtid in PVM.vmStatus['hosts']:
				self.name=PVM.vmStatus['hosts'][dtid]['name']
	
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
		"""
		Returns ``True`` if this :class:`PVMHostID` object is valid. 
		"""
		if self.dtid<=0:
			return False
		else:
			return True


class PVMTaskID(TaskID):
	"""
	A PVM task ID class based on the :class:`~pyopus.parallel.base.TaskID` 
	class. 
	
	In the PVM library task IDs are integers. Valid task IDs are nonnegative. 
	
	The actual task ID can be accessed as the :attr:`tid` member. 
	
	See the :class:`~pyopus.parallel.base.TaskID` class for more information. 
	"""
	@staticmethod
	def bad():
		"""
		A static member function. Called with ``PVMTaskID.bad()``. Returns an 
		invalid task ID. 
		"""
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
		"""
		Returns ``True`` if this :class:`PVMTaskID` object is valid. 
		"""
		if self.tid<=0:
			return False
		else:
			return True
		
		
class PVM(VirtualMachine): 
	"""
	A virtual machine class based on the PVM library. 
	
	One task is the spawner and does all the spawning. Others are just spawned 
	workers. SPawner is the task that has no parent (the one that was not 
	spawned by some other task). 
	
	Assumes homogeneous clusters in terms of operating system. This means that 
	LINUX32 and LINUX64 are homogeneous while LINUX32 and WINDOWS32 are not. 
	
	See the :class:`~pyopus.parallel.base.VirtualMachine` class for more 
	information on the constructor. 
	"""
	
	# Static members - only once per every process that uses PVM. 
	
	# For spawners and workers
	tid=None
	"""
	Static member that appears once per every Python process using the PVM 
	library. 
	
	Represents the PVM task ID (integer). Can be obtained as ``PVM.tid``. 
	"""
	
	ptid=None
	"""
	Static member that appears once per every Python process using the PVM 
	library. 
	
	Represents the PVM parent task ID (integer) of the task that spawned this 
	task. Can be obtained as ``PVM.ptid``. 
	"""
	
	dtid=None
	"""
	Static member that appears once per every Python process using the PVM 
	library. 
	
	Represents the PVM host ID (integer) of the task that spawned this task. 
	Can be obtained as ``PVM.dtid``. 
	"""
	
	blockRecvCycle=1.0
	"""
	Blocking receives consist of a sequence of nonblocking receives with 
	timeout specified by this static member. This way blocking receives can be 
	interrupted by a keyboard interrupt. 
	"""
	
	# For spawners
	vmStatus=None
	"""
	Static member that appears once per every Python process using the PVM 
	library. 
	
	Represents the status of the PVM virtual machine. 
	"""
	
	ovf=1
	"""
	Default oversubscription factor (e.g. 2 means 2 tasks per CPU core.)
	"""
	
	def __init__(self, debug=0, startupDir=None, translateStartupDir=True, mirrorMap=None):
		VirtualMachine.__init__(self, debug, startupDir=startupDir, translateStartupDir=translateStartupDir, mirrorMap=mirrorMap)
	
	@staticmethod
	def slots():
		"""
		Returns the number of slots for tasks in a virtual machine.

		The information on the slots is gathered by the 
		:meth:`updateSpawnerInfo` method. 
		"""
		if PVM.vmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
		
		nslots=0
		for (dtid, host) in PVM.vmStatus['hosts'].iteritems():
			nslots+=host['ncpu']*host['ovf']
		
		return nslots
	
	@staticmethod
	def freeSlots():
		"""
		Returns the number of free slots for tasks in the virtual machine. 
		
		The information on the slots is gathered by the 
		:meth:`updateSpawnerInfo` method. 
		"""
		if PVM.vmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
		
		nslots=0
		for (dtid, host) in PVM.vmStatus['hosts'].iteritems():
			nf=host['ovf']*host['ncpu']-len(host['tasks'])
			if nf>0:
				nslots+=nf
		
		return nslots
		
	@staticmethod
	def hosts():
		"""
		Returns the list of :class:`PVMHostID` objects representing the nosts 
		in the virtual machine. The information on the hosts is gathered by the 
		:meth:`updateSpawnerInfo` method. 
		
		Works only for hosts that are spawners. 
		"""
		if PVM.vmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
		
		hostList=[]
		for (dtid, host) in PVM.vmStatus['hosts'].iteritems():
			hostList.append(PVMHostID(dtid, host['name']))

		return hostList
	
	@staticmethod
	def taskID():
		"""
		Returns the :class:`PVMTaskID` object corresponding to the calling task. 
		"""
		return PVMTaskID(PVM.tid)
	
	@staticmethod
	def hostID():
		"""
		Returns the :class:`PVMHostID` object corresponding to the host on 
		which the caller task runs. 
		"""
		return PVMHostID(PVM.dtid, socket.gethostname())
	
	@staticmethod
	def parentTaskID():
		"""
		Returns the :class:`PVMTaskID` object corresponding to the task that 
		spawned the caller task. 
		"""
		return PVMTaskID(PVM.ptid)
	
	@staticmethod
	def formatSpawnerConfig():
		"""
		Formats the configuration information gathered by a spawner task as a 
		string. Works only if called by a spawner task.  
		"""
		if PVM.vmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
		
		hosts=PVM.vmStatus['hosts']
		tasks=PVM.vmStatus['tasks']
		
		txt=""
		for (dtid, info) in hosts.iteritems():
				nt=len(info['tasks'])
				nf=info['ovf']*info['ncpu']-nt
				if nf<0:
					nf=0
				txt+="%-20s ncpu=%d oversubs=%d free=%d\n" % (str(PVMHostID(dtid)), info['ncpu'], info['ovf'], nf)
				
				for tid in info['tasks']:
					txt+="    %s parent=%s\n" % (str(PVMTaskID(tid)), str(PVMTaskID(tasks[tid]['parent'])))
			
		return txt
		
	def spawnFunction(self, function, args=(), kwargs={}, count=None, targetList=None, sendBack=True):
		"""
		Spawns *count* instances of a Python *function* on remote hosts and 
		passes *args* and *kwargs* to the function. Spawning a function 
		actually means to start a Python interpreter, import the function, and 
		call it with *args* and *kwargs*. 
		
		*targetList* specifies the host IDs of hosts on which the tasks are 
		to be started. 
		
		If *sendBack* is ``True`` the status and the return value of the 
		spawned function are sent back to the spawner with a 
		:class:`pyopus.parallel.base.MsgTaskResult` message when the spawned 
		function returns. 
		
		Invokes the :func:`runFunctionWithArgs` function on the remote host for 
		starting the spawned function. 
		
		If spawning succeeds, updates the :attr:`vmStatus` attribute. 
		
		Makes sure the spawned tasks are spread uniformaly across the hosts. 
		When all slots are full, no further spawning takes place. 
		
		Returns a list of :class:`PVMTaskID` objects representing the spawned 
		tasks. 
		
		See the :meth:`~pyopus.parallel.base.spawnFunction` method of the 
		:class:`~pyopus.parallel.base.VirtualMachine` class for more 
		information. 
		"""
		if PVM.vmStatus is None:
			raise Exception, DbgMsg("PVM", "Task not configured as spawner.")
		
		# Get hosts if not specified
		if targetList is None:
			hostList=self.hosts()
		else:
			hostList=targetList
		
		# Make a list of hosts with free slots and a list containing 
		# the number of free slots
		hostIDs=[]
		spSlots=[]
		for host in hostList:
			dtid=host.dtid
			hostInfo=PVM.vmStatus['hosts'][dtid]
			nf=hostInfo['ovf']*hostInfo['ncpu']-len(hostInfo['tasks'])
			if nf>0:
				hostIDs.append(host)
				spSlots.append(nf)
		
		# No tasks spawned for now
		taskIDlist=[]
		
		# Get module where runFunctionWithArgs resides
		myModule=runFunctionWithArgs.__module__
		
		# Do we have any hosts to spawn on? 
		if len(hostIDs)>0:
			# Ok, start
			atHostIndex=0
			# Loop until not enough task are spawned
			while count is None or len(taskIDlist)<count:
				# Cycle through ordered hosts, fill every one of them with tasks. 
				# Add tasks to host until it is fully loaded with tasks. 
				
				# Get host name and dtid
				dtid=hostIDs[atHostIndex].dtid
				
				# Get target host information
				targetHost=PVM.vmStatus['hosts'][dtid]
				
				# Spawn and get tids
				tids=pypvm.spawn(getPythonBinary(), [ '-c', 
					'from '+myModule+' import runFunctionWithArgs;runFunctionWithArgs()'
				], pypvm.spawnOpts['TaskHost'], targetHost['name'], 1)
				
				if tids[0]>0:
					# Turn on failure monitoring for successfull spawn
					tid=tids[0]
					self._monitorTaskFailure([tid])
					
					# Update internal pvm status data
					PVM.vmStatus['tasks'][tid]={
						'parent': PVM.tid, 
						'host': dtid
					}
					PVM.vmStatus['hosts'][dtid]['tasks'].add(tid)
				
					# Spawn OK, add to taskID list
					taskIDlist.append(PVMTaskID(tid))
					
					# Decrease free slots count
					spSlots[atHostIndex]-=1
					
					# Send init info (PVM object)
					if not sendPVMMessage(tid, PVMMSGTAG_INIT_WORKER, self):
						# Send init info failed
						# print "send init info failed"
						pass
						
					# Send args
					if not sendPVMMessage(tid, PVMMSGTAG_SPAWN_FUNCTION, 
							(self.func2desc(function), args, kwargs, sendBack)
						):
						# Send spawn function failed
						# print "send spawn function failed"
						pass
				
				# If no more free slots at this host, move to next one
				if spSlots[atHostIndex]<1:
					atHostIndex+=1
					
					# Are we out of hosts
					if atHostIndex>=len(hostIDs):
						# Yes, that's it. 
						break
				
				# Did we spawn enough tasks
				if count is not None and len(taskIDlist)>=count:
					break

		return taskIDlist
	
	def checkForIncoming(self):
		"""
		Returns ``True`` if there is a message waiting to be received. 
		"""
		return checkForIncoming()
	
	def receiveMessage(self, timeout=-1.0):
		"""
		Receives a *message* (a Python object) and returns a tuple 
		(*senderTaskId*, *message*)
		
		The sender of the *message* can be identified through the 
		*senderTaskId* object of class :class:`PVMTaskID`. 
		
		If *timeout* (seconds) is negative the function waits (blocks) until 
		some message arrives. If *timeout*>0 seconds pass without receiving a 
		message, an empty tuple is returned. Zero *timeout* performs a 
		nonblocking receive which returns an empty tuple if no message is 
		received. 
		
		In case of an error the return value is ``None``. 
		
		Handles transparently all 
		
		* new hosts notification messages
		* failed host notification messages
		* task exit notification messages
		* spawned function return value messages
		
		Discards all other low-level PVM messages that were not sent with the 
		:meth:`sendMessage` method. 
		"""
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
			if PVM.vmStatus is not None:
				if tid in PVM.vmStatus['tasks']:
					dtid=PVM.vmStatus['tasks'][tid]['host']
					del PVM.vmStatus['tasks'][tid]
					if dtid in PVM.vmStatus['hosts']:
						PVM.vmStatus['hosts'][dtid]['tasks'].discard(tid)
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
			if PVM.vmStatus is not None:
				if dtid in PVM.vmStatus['hosts']:
					del PVM.vmStatus['hosts'][dtid]
				# Delete all its tasks (don't have to because we will get TASK_EXIT messages for them). 
			# source is 0x80000000
			# These are not filtered usually so we do not have fo fake the message source task for filtering. 
			# Anyway what is the source of such a message? 
			return (PVMTaskID(-1), MsgHostDelete(PVMHostID(dtid)))
		elif pvmMsgTag==PVMMSGTAG_HOST_ADD:
			# A host was added
			cnt=pypvm.upkint(1)[0]
			dtids=pypvm.upkint(cnt)
			self._monitorHostFailure(dtids)
			if self.debug:
				DbgMsgOut("PVM", "New hosts detected.")
			# This one has a catch. The easiest thing to do is to call updateSpawnerInfo(). 
			# Unfortunately pypvm.config() leaks memory so it should not be called too often. 
			if PVM.vmStatus is not None:
				# Add hosts
				cfg=pypvm.config()
				for dtid in dtids:
					PVM.vmStatus['hosts'][dtid]={
						'name': cfg[2][dtid]['hostname'], 
						'ncpu': None, 
						'ovf': PVM.ovf, 
						'tasks': set()
					}
					
				# Update CPU count, timeou 5s per host
				updateCoreCount(dtids, 5.0*len(dtids))
				
				# If CPU count not updated, delete the host
				for dtid in dtids:
					if PVM.vmStatus['hosts'][dtid]['ncpu'] is None:
						del PVM.vmStatus['hosts'][dtid]
				
			
			# Build list of hostIDs
			hostIDs=[]
			for dtid in dtids:
				if dtid in PVM.vmStatus['hosts']:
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
	
	def sendMessage(self, destination, message):
		"""
		Sends *message* (a Python object) to a task with :class:`PVMTaskID` 
		*destination*. Returns ``True`` on success. 
		"""
		
		return sendPVMMessage(destination.tid, PVMMSGTAG_MESSAGE, message)
	
	@staticmethod
	def finalize():
		"""
		Kills all spawned workers. 
		
		See :meth:`VirtualMachine.finalize` for more information.
		"""
		PVM.killAll()
		
	# 
	# Private methods
	#
	
	@staticmethod
	def _monitorTaskFailure(tidlist):
		"""
		Enables task exit notification messages sent back to the calling task. 
		The list of `tid numbers (integers) of process whose exit results in a 
		notification message is given by *tidlist*. 
		"""
		try:
			pypvm.notify(pypvm.notifyDict['TaskExit'], PVMMSGTAG_TASK_EXIT, tidlist)
			return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			return False
	
	@staticmethod
	def _monitorHostFailure(dtidlist):
		"""
		Enables host failure notification messages sent back to the calling 
		task. The list of `dtid` numbers (integers) of hosts whose failure 
		results in a notification message is given by *dtidlist*. 
		"""
		# Convert to PVM dtid list
		try:
			pypvm.notify(pypvm.notifyDict['HostDelete'], PVMMSGTAG_HOST_DELETE, dtidlist)
			return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			return False
	
	@staticmethod
	def _monitorNewHost():
		"""
		Enables new host notification messages sent to the calling task. 
		"""
		try:
			pypvm.notify(pypvm.notifyDict['HostAdd'], PVMMSGTAG_HOST_ADD, [], -1)
			return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			return False
	
	
	#
	# PVM specific methods
	# 
	
	@staticmethod
	def setCatchout(state=True):
		"""
		If *state* is ``True`` stdout forwarding from spawned workers is 
		turned on. By default it is off. 
		"""
		try:
			if state:
				pypvm.catchout(sys.stdout)
			else:
				pypvm.catchout(None)
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			pass
			
	@staticmethod
	def setBlockingReceiveCycle(cycle=1.0):
		"""
		Sets the timeout cycle length for blocking receive. Must not be 0. 
		A timeout cycle greater than 0 makes it possible for a keyboard 
		interrupt to break out of a blocking receive. 
		"""
		if cycle==0:
			raise Exception, DbgMsg("PVM", "Timeout must not be 0.")
		
		PVM.blockRecvCycle=cycle
			
	@staticmethod
	def oversubscribe(ovf=1, hostList=None, setDefault=True):
		"""
		Set oversubscription factor to *ovf*. If *setDefaut* is ``True`` the 
		default oversubscription factor that is applied to new hosts is also set. 
		
		*hostList* specifies the list of :class:`PVMHostID` objects corresponding 
		to the hosts for which we want to change the oversubscription factor. 
		
		If *hostlist* is not given the oversubscription of all hosts is set. 
		"""
		if setDefault:
			PVM.ovf=ovf
		
		if hostList is None:
			hostList=PVM.hosts()
		
		for host in hostList:
			dtid=host.dtid
			PVM.vmStatus['hosts'][dtid]['ovf']=ovf
	
	@staticmethod
	def kill(taskID):
		"""
		Kills a task represented by the *taskID* :class:`PVMTaskID` object and 
		updates the :attr:`vmStatus` static member. 
		"""
		
		tid=taskID.tid
		try:
			if pypvm.kill(tid)<0:
				# Error
				return False
			else:
				# OK
				# Reduce number of tasks on a host
				if tid in PVM.vmStatus['tasks']:
					dtid=PVM.vmStatus['tasks'][tid]['host']
					if dtid in PVM.vmStatus['hosts']:
						PVM.vmStatus['hosts'][dtid]["tasks"].discard(tid)
					del PVM.vmStatus['tasks'][tid]
				return True
		except KeyboardInterrupt:
			DbgMsgOut("PVM", "Keyboard interrupt.")
			raise
		except:
			# Error
			return False
	
	@staticmethod
	def killAll(): 
		"""
		Kills all tasks listed in the :attr:`vmStatus` static member and 
		updates the :attr:`vmStatus` static member. Does not kill the calling 
		task. 
		
		Works only on spawner. 
		"""
		tasks=PVM.vmStatus['tasks']
		
		for tid in tasks.keys():
			# Don't shoot yourself :)
			if tid==PVM.tid:
				continue
			
			PVM.kill(PVMTaskID(tid))
	

#
# Message handling at PVM level. 
#
	
def sendPVMMessage(tid, id, pvmMsg):
	"""
	Sends a message (binary string *pvmMsg*) to the task with pvm *tid* 
	(integer). The message is tagged with an integer *id*. 
	
	Should never be called by the user if the communication methods of 
	:class:`PVM` are used. 
	"""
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
			
def receivePVMMessage(timeout=-1.0, pvmMsgTag=-1, tid=-1):
	"""
	Receives a message (binary string) with tag *pvmMsgTag* (integer) from a 
	task with given *tid* (integer). If *tid* is negative messages from all 
	tasks are accepted. If *pvmMsgTag* is negative messages with all tids are 
	accepted. 
	
	If the message is not received within *timout* seconds, returns an empty 
	tuple. Negative values of *timeout* stands for infinite timeout. 
	
	If a message is received a tuple (*tid*, *msgTag*, *bufID*) is returned 
	where *tid* is the integer task identifier of the sender, *msgTag* is the 
	integer tag of the message, and *bufID* is the number of the buffer where 
	the message is stored (integer). 
	
	The user can unpack the message from the buffer by calling the 
	:func:`~pyopus.parallel.pypvm.upk` function from the 
	:mod:`pyopus.parallel.pypvm` module. 
	
	Returns ``None`` if an error occurs. 
	
	Should never be called by the user if the communication methods of 
	:class:`PVM` are used. 
	"""
	try:
		if timeout>0.0:
			bufID=pypvm.trecv(timeout, pvmMsgTag, tid)
		elif timeout==0.0:
			bufID=pypvm.nrecv(tid, pvmMsgTag)
		else:
			# bufID=pypvm.recv(tid, pvmMsgTag)
			
			# Blocking receive is in fact a sequence of nonblocking receives
			# with timeout set to PVM.blockRecvCycle. This way a blocking
			# receive can be interrupted by a keyboard interrupt. 
			while True:
				bufID=pypvm.trecv(PVM.blockRecvCycle, pvmMsgTag, tid)
				if bufID!=0:
					break
	except KeyboardInterrupt:
		raise KeyboardInterrupt
	except:
		return None
	
	if bufID>0: 
		(bytes, msgTag, tid)=pypvm.bufinfo(bufID)
		return (tid, msgTag, bufID)
	elif timeout>=0.0 and bufID==0:
		# Timeout, return empty tuple
		return ()
	else:	
		# Error, return None
		return None

def checkForIncoming(pvmMsgTag=-1):
	"""
	Returns ``True`` if a message with tag *pvmMsgTag* is waiting to be 
	received. Negative values of *pvmMsgTag* match a message with an arbitrary 
	tag. 
	"""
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


#
# Spawn support functions
#

def getPythonBinary():
	"""
	Returns the Python interpreter's executable name. 
	"""
	if platform.system()=='Windows':
		return "python.exe"
	else:
		return "python"
	
def runFunctionWithArgs(): 
	"""
	Receives a pvm message with the object of the :class:`PVM` class 
	sent by the spawner (:meth:`PVM.spawnFunction` method). Using the received 
	object it creates local storage, performs mirroring of filesystem objects, 
	and sets up the working directory. 
	
	Next it receives a pvm message with the function, its arguments, 
	and the *sendBack* flag sent by the :meth:`PVM.spawnFunction` method. It 
	calls the functionm with the received arguments and catches any exception 
	in the function. 
	
	If the *sendBack* flag in ``True`` the status (whether there was no 
	exception) and the return value of the function are sent back to the 
	spawner in a pvm message
	
	In the end this function exits the Python interpreter. 
	"""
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
		updateWorkerInfo()
				
		# Create local storage, mirror, and set work directory
		taskStorage=pvm.prepareEnvironment()
		
	# Receive args (block until received)
	response=receivePVMMessage(-1, PVMMSGTAG_SPAWN_FUNCTION, ptid)
	if response is not None and len(response)!=0: 
		(tid, tag, bufid)=response
		
		# Receive OK, get spawn_info
		spawn_info=pypvm.upk()
		
		# spawn_info is a tuple (function, args, kwargs, send_back)
		(functionDesc, args, kwargs, sendBack)=spawn_info
		
		# Prepare function
		function=VirtualMachine.desc2func(functionDesc)
		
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

PVMMSGTAG_NCPU=1
"""
The message tag for pvm messages reporting the number of CPU cores. 
"""

PVMMSGTAG_TASK_EXIT=21
"""
The message tag for pvm notification messages reporting that a task exited. 
"""

PVMMSGTAG_HOST_DELETE=22
"""
The message tag for pvm notification messages reporting a host failed. 
"""

PVMMSGTAG_HOST_ADD=23
"""
The message tag for pvm notification messages reporting a new host was added 
to the virtual machine. 
"""

PVMMSGTAG_INIT_WORKER=30
"""
The message tag for pvm messages carrying the :class:`PVM` class 
object to the host where a Python function will be spawned. 
"""

PVMMSGTAG_SPAWN_FUNCTION=31
"""
The message tag for pvm messages carrying the function, its arguments and the 
*sendBack* flag to the host where a Python function will be spawned. 
"""

PVMMSGTAG_FUNCTION_RETURN=32
"""
The message tag for pvm messages carrying the status and the return value of 
the spawned Python function.
"""

PVMMSGTAG_MESSAGE=100
"""
The message tag for pvm messages carrying Python objects sent by the 
:meth:`PVM.sendMessage` method. 
"""


#
# These functions are used only at module import
#

def reportHostInfo():
	"""
	Reports the number of available CPU cores to the parent task.
	
	This function should never be called by the user. 
	"""
	mytid=pypvm.mytid()
	ptid=pypvm.parent()
	
	ncpu=getNumberOfCores()
	
	sendPVMMessage(ptid, PVMMSGTAG_NCPU, ncpu)
	
	sys.stdout.flush()
	
	# Exit from PVM cleanly. 
	pypvm.exit()	

def updateCoreCount(hostList, timeout=-1.0):
	"""
	Updates the CPU core count in the :attr:`vmStatus` static member. 
	
	The update is performed by spawning the :func:`reportHostInfo` function 
	on all hosts listed in the :attr:`vmStatus` static member. The 
	function detects the number of CPU cores and sends back a message with 
	the result. Communication (send back) is performed on the lowest level 
	so :meth:`receiveMessage` knows nothing of it. The response messages 
	are collected with a given *timeout* in seconds. Negative timeout means 
	infinite timeout. 
	
	If some hosts do not respond within *timeout* seconds, they are marked 
	as ``unresponsive``. 
	"""
	hosts=PVM.vmStatus['hosts']
	tasks=PVM.vmStatus['tasks']
	
	# Spawn tasks that will count the CPUs and report back. 
	spawnedtids=[]
	for dtid in hostList:
		# Get host info
		targetHost=hosts[dtid]
		
		# Get module where reportCoreCount function is defined (this module)
		myModule=reportHostInfo.__module__
		
		# Spawn Python on host where pvmd with given dtid resides, import reportCoreCount() from module, call it
		tids=pypvm.spawn(getPythonBinary(), [ '-c', 'from '+myModule+' import reportHostInfo;reportHostInfo()' ], pypvm.spawnOpts['TaskHost'], PVM.vmStatus['hosts'][dtid]['name'], 1)
		
		# Only one task spawned, tids is a list with one member
		tid=tids[0]
		
		# If spawning failed (tid<0) remove host from host list
		if tid<=0:
			del PVM.vmStatus['hosts'][dtid]
		else:
			# Add tid to list of spawned tids
			spawnedtids.append(tid)
	
	# Wait for incoming messages
	if len(spawnedtids)>0:
		if timeout>0:
			timeoutPerTask=timeout*1.0/len(spawnedtids)
		else:
			timeoutPerTask=-1.0
			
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
				PVM.vmStatus['hosts'][dtid]['ncpu']=ncpu
				# Remove from set
				spawnedtids.remove(tid)
			
			# Check for timeout
			if timeout>0 and time()-mark>timeout:
				break
	
	# Remove all hosts that did not respond from host list 
	for tid in spawnedtids:
		# Get dtid (host)
		dtid=pypvm.tidtohost(tid)
		del PVM.vmStatus['hosts'][dtid]

def updateWorkerInfo():
	"""
	Updates the internal information used by a worker task 
	(static members :attr:`PVM.tid`, :attr:`PVM.ptid`, and :attr:`PVM.dtid`). 
	"""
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
		PVM.dtid=pypvm.tidtohost(PVM.tid)
	except KeyboardInterrupt:
		DbgMsgOut("PVM", "Keyboard interrupt.")
		raise
	except:
		PVM.dtid=None
	
	# Clear vmStatus (we are not a spawner)
	PVM.vmStatus=None
	
def updateSpawnerInfo(timeout=-1.0):
	"""
	Updates the internal information used by a spawner task (static member 
	:attr:`PVM.vmStatus`). Applies *timeout* in seconds where needed. If 
	*timeout* is negative blocks until all data is collected. 
	
	:attr:`vmStatus` is a dictionary with three members:
	
	* ``hosts`` - information about the hosts in the virtual machine
	* ``tasks`` - information about the tasks in the virtual machine
	
	``hosts`` is a dictionary with ``dtid`` (integer host ID) for key and 
	members which are dictionaries with the following members: 
	
	* ``name``  - the name of the host (string)
	* ``ncpu``  - the number of CPU cores in the host
	* ``ovf``   - oversubscription factor (1 by default)
	* ``tasks`` - a set of tids belonging to tasks running on this host
	
	``tasks`` is a dictionary with ``tid`` (integer task ID) for key and 
	members which are dictionaries with the following members:
	
	* ``parent`` - the ``tid`` (integer task ID) of the parent task
	* ``host`` - the ``dtid`` (integer host ID) on which the task is running
	
	``hosts`` are obtained with the PVM library functions :func:`config` and
	:func:`tasks`. Because :func:`config` leaks memory (PVM library bug), 
	this method is called only once. The lists are later updated with 
	notification messages. 
	
	The ``ncpu`` dictionary member of the ``hosts`` dictionary is obtained 
	using the :func:`updateCoreCount` function. 
	"""
	
	# Get hosts and tasks
	try:
		cfg=pypvm.config()
		tsk=pypvm.tasks()
	except KeyboardInterrupt:
		DbgMsgOut("PVM", "Keyboard interrupt.")
		raise
	except:
		PVM.vmStatus=None
		return False
		
	# Host list
	hosts={}
	for host in cfg[2]:
		# Add host description
		hosts[host['dtid']]={
			'name': host['hostname'], 
			'ncpu': None, 
			'ovf': PVM.ovf, 
			'tasks': set()
		}
	
	# Add this task to hosts
	hosts[PVM.dtid]['tasks'].add(PVM.tid)
	
	# Task list (only spawner present at this time)
	tasks={
		PVM.tid: {
			'parent': PVM.ptid, 
			'host': PVM.dtid
		}
	}
	
	# Build vmStatus - host and task IDs are not PVMHostID nor PVMTaskID objects!
	# This is an internal structure. 
	PVM.vmStatus={
		'hosts': hosts,
		'tasks': tasks, 
	}
	
	# Update core count
	updateCoreCount(hosts.keys(), timeout)
	
	return True


#
# Test if PVM is alive
#
try:
	# mytid() fails of PVM is not alive. 
	result=pypvm.mytid()
except:
	raise Exception, "pvmd is not running on this machine."


#
# Mark that we are the first imported VM
#
if base.firstVM is None:
	base.firstVM=PVM

	
#
# Spawner and worker update their structures, but do nothing special. 
# This happens at first import of PVM. 
#

updateWorkerInfo()
	
# Are we the spawner
if PVM.ptid<0:
	# Yes
	updateSpawnerInfo()
	
	# Set up host failure monitoring 
	PVM._monitorHostFailure(PVM.vmStatus['hosts'].keys())
	
	# Set up new host notification
	PVM._monitorNewHost()
