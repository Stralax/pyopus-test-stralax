# PVM launcher module

from ..misc.debug import DbgMsgOut, DbgMsg
from base import Msg, MsgTaskExit, MsgHostDelete, MsgHostAdd

# If importing pvm module fails, ignore it.
# alive() will catch an exception and report the VM is down. 
try:
	import pypvm
except ImportError:
	raise Exception, DbgMsg("PVM", "Failed to import pyPVM module. PVM not supported.")
	
import sys
import os
import shutil
import platform
from ..misc.env import environ

import pdb

__all__ = [ 'PVM' ] 

# At import
# Get local and mirrored storage from environment
if 'PARALLEL_LOCAL_STORAGE' in environ:
	ParallelLocalStorage=environ['PARALLEL_LOCAL_STORAGE']
	
	try:
		# Expand user home (~, ~name (unix only))
		ParallelLocalStorage=os.path.expanduser(ParallelLocalStorage)
		
		# Normalize path, get canonical path (full path, eliminate symlinks)
		ParallelLocalStorage=os.path.realpath(ParallelLocalStorage)
		
		# Create if not there yet
		if not os.path.exists(ParallelLocalStorage):
			# Not there, create it (along with all missing directories in the path)
			os.makedirs(ParallelLocalStorage)
	
	except KeyboardInterrupt:
		print "PVM: keyboard interrupt"
		raise
		
	except:
		print "PVM failed to process local storage dir", ParallelLocalStorage
		raise
else:
	ParallelLocalStorage=None

if 'PARALLEL_MIRRORED_STORAGE' in environ:
	ParallelMirroredStorage=environ['PARALLEL_MIRRORED_STORAGE']
	
	ParallelMirroredStorage=ParallelMirroredStorage.split(':')
	
	for i in range(0, len(ParallelMirroredStorage)):
		mirrored=ParallelMirroredStorage[i]
		
		try:
			# Expand user home (~, ~name (unix only))
			mirrored=os.path.expanduser(mirrored)
			
			# Normalize path, get canonical path (full path, eliminate symlinks)
			mirrored=os.path.realpath(mirrored)
		
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		
		except:
			print "PVM: failed to process mirrored storage dir", mirrored
		
		ParallelMirroredStorage[i]=mirrored
	del mirrored
else:
	ParallelMirroredStorage=[]

# Select python binary that starts in the full user's environment
# The path to this binary must be set up up in the hosts file used for starting PVM
if platform.system()=='Windows':
	PythonBinary='python.exe'
else:
	PythonBinary='python'
	
# We have two protocol levels. The higher level transports messages and is 
# embedded in the lower layer protocol. The higher level is independent of
# the transport mechanism. 

# Lower protocol level depends on the transport mechanism. In our case it
# transports pvm messages. 
		
# PVM Message tags for the lower level protocol. 

PVMMSGTAG_NCPU=1

PVMMSGTAG_TASK_EXIT=21
PVMMSGTAG_HOST_DELETE=22
PVMMSGTAG_HOST_ADD=23

PVMMSGTAG_SPAWN_FUNCTION=30
PVMMSGTAG_FUNCTION_RETURN=31

PVMMSGTAG_MESSAGE=100

# Helper functions

# Returns the number of CPUs online
def getNumberOfCPUs():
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

# Report CPU count to parent
def reportNCPU():
	mytid=pypvm.mytid()
	ptid=pypvm.parent()
	
	ncpu=getNumberOfCPUs()
	
	pypvm.initsend()
	pypvm.pk(ncpu)
	pypvm.send(ptid, PVMMSGTAG_NCPU)
	
	pypvm.exit()	
	
# Delete a tree
def delTree(path):
	for root, dirs, files in os.walk(path, topdown=False):
		for name in files:
			os.remove(os.path.join(root, name))
		for name in dirs:
			os.rmdir(os.path.join(root, name))
	os.rmdir(path)
		
# Receive a function with given arguments, run it, and possibly send back its return value
# The function must be accessible using import from the python path. 
# The results are sent back in a message tagged with PVMMSGTAG_FUNCTION_RETURN. 
def runFunctionWithArgs(): 
	mytid=pypvm.mytid()
	ptid=pypvm.parent()
	
	# Receive args
	if pypvm.recv(ptid, PVMMSGTAG_SPAWN_FUNCTION)>0:
		# Receive OK, get spawn_info
		spawn_info=pypvm.upk()
	
		# Check spawn_info
		taskStorage=None
		if type(spawn_info) is tuple and len(spawn_info)>=5:
			try:
				# spawn_info is a tuple (function, args, kwargs, send_back)
				(pvm, function, args, kwargs, sendBack)=spawn_info
				
				# Prepare local storage
				storageRoot=ParallelLocalStorage
				
				if pvm.workerMirror is not None and storageRoot is not None:
					# Update PVM information, no need for CPU count
					pvm.updateIDs()
					pvm.updateStatus()
					
					# Delete orphaned local storage
					if pvm.localStorageCleanup:
						# Traverse storageRoot entries
						entries=os.listdir(storageRoot)
						# Update status after dir list is obtained
						pvm.updateStatus()
						for entry in entries:
							sys.stdout.flush()
							# Entry must be a directory with prefix 'tid_'
							completeEntry=os.path.join(storageRoot, entry)
							if os.path.isdir(completeEntry) and entry.find('tid_')==0:
								# Extract hex tid
								tid=int(entry[4:], 16)
								# Is it one of our tasks
								if tid not in pvm.pvmStatus['tasks']:
									# It is not alive, delete it
									try:
										delTree(completeEntry)
									except KeyboardInterrupt:
										print "PVM: keyboard interrupt"
										raise
									except:
										# If we can't delete it, just ignore it. 
										pass
					
					# Build storage directory name
					taskStorage=os.path.join(storageRoot, ("tid_%x" % pvm.ID))
					
					# Create storage directory
					if pvm.debug:
						print "Creating local storage in '"+taskStorage+"'."
					
					os.makedirs(taskStorage)
					
					# Change current directory
					os.chdir(taskStorage)
					
					# Copy local storage subdirs (master must do some preparation first)
					# Worker instructions for directory copyiing are in the pvm object received from parent
					for mirrorDirective in pvm.workerMirror:
						(index, suffix, target)=mirrorDirective
						
						# Extract local mirrored dir with given index
						prefix=ParallelMirroredStorage[index]
						
						# Build full name
						source=prefix+suffix
						
						# Debug
						if pvm.debug:
							print "PVM: mirroring '"+source+"' from  ("+str(index)+") to '"+target+"' in local storage."
							sys.stdout.flush()
						
						# Enter storage dir and copy source to target
						os.chdir(taskStorage)
						if os.path.isdir(source):
							# Copying a directory
							# Copy symlinks as symlinks
							shutil.copytree(source, target, True)
						else:
							# Copying a file
							# Copy file itself, not symlink
							shutil.copyfile(source, target)
					
				# Call function
				response=function(*args, **kwargs)
				
				success=True
			except KeyboardInterrupt:
				print "PVM: keyboard interrupt"
				raise
		else:
			# Bad args
			success=False
		
		# Cleanup local storage. This happens only if the worker exits gracefully.
		# If the worker is killed we probably never reach this point. 
		try:
			if taskStorage is not None:
				delTree(taskStorage)
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			# Do nothing if cleanup failed
			pass
		
		sys.stdout.flush()
		
		# Send back response (if requested)
		if sendBack:
			if success is False:
				response=None
			
			pypvm.initsend()
			pypvm.pk((success, response))
			
			st=pypvm.send(ptid, PVMMSGTAG_FUNCTION_RETURN)
	else:
		# Receive failed, nothing to do as we don't know if we must report back
		pass
		
	pypvm.exit()

# localStorageMap : { masterDir: localSubdir }	
# convert masterDir to canonical path (with symbolic links resolved)
# remove canonical mirrored stroage part and replace it with index
# send index and remaining part to worker
#
# worker replaces index with its own mirrored storage path
# enetr the directory
# pack everything (tar)
# create and enter localSubdir
# extract tar

# Main class
class PVM(object):
	# Constructor
	def __init__(self, persistent=True, localStorageMap=None, localStorageCleanup=True, importUser=False, debug=0):
		# Are we persistent (should be True if there are multiple PVM objects in a process)
		self.persistent=persistent
		
		# Do we have to import user module when spawning remote tasks? 
		self.importUser=importUser
		
		# Debug flag
		self.debug=debug
		
		# Check if we are alive. If not, there is nothing to do. 
		if not self.alive():
			return
		
		# Store localStorageMap
		self.localStorageMap=localStorageMap
		
		# At this point workerMirror is None to indicate mirroring was not set up yet. 
		self.workerMirror=None
		
		# Process local storage map
		if localStorageMap is not None:
			self.workerMirror=[]
			for (masterDirUnprocessed, target) in localStorageMap.iteritems():
				masterDir=os.path.realpath(masterDirUnprocessed)
				found=False
				for index in range(len(ParallelMirroredStorage)):
					masterMirroredDir=ParallelMirroredStorage[index]
					if masterDir.find(masterMirroredDir)==0:
						found=True
						
						# We have a mirrored prefix, remove it and get suffix
						# Note that suffix has a leading '/'
						suffix=masterDir[len(masterMirroredDir):]
						
						# Form a index, suffix tuple and add it to the worker mirror specification
						self.workerMirror.append((index, suffix, target))
						
						if self.debug:
							print "PVM: mirroring '"+masterDir+"' from '"+masterMirroredDir+"' ("+str(index)+") to '"+target+"' in local storage."
						
						# Go to next localStorageMap entry
						break
				
				if not found:
					if self.debug:
						print "PVM: failed to mirror '"+masterDir+"' because it is not in PARALLEL_MIRRORED_STORAGE." 
					
					# In case of an error, disable mirroring but continue.
					# Will raise an exception when trying to spawn. 
					self.workerMirror=None
		else:
			# No mirroring needed
			self.workerMirror=None
		
		# Do we need to clean up orphaned local storage? 
		self.localStorageCleanup=localStorageCleanup
		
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
	
	# Destructor - not allowed due to circular references
	# def __del__(self):
	# 	if not self.persistent:
	# 		self.leave()
	
	# Leave virtual machine
	def leave(self):
		if self.debug:
			print "PVM: leaving virtual machine."
		pypvm.exit()
			
	# Format ID as string
	def ID2str(self, id):
		if id is None:
			str="None"
		else:
			str="%x" % id
		return str

	def HID2str(self, id):
		return self.ID2str(id)
	
	# Is the VM alive?
	def alive(self):
		try:
			# pypvm.config() leaks memory probably in libpvm
			# result=pypvm.config()
			result=pypvm.mytid()
			return True
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			return False
			
	# Wait for VM to come up for
	def waitForVMtoComeUp(self, timeout=None, beatsPerTimeout=1):
		if timeout==None:
			timeout=60.0
		
		slice=timeout*1.0/beatsPerTimeout
		
		count=0
		while True:
			alive=self.alive()
			
			if alive or count>=beatsPerTimeout:
				break
			
			sleep(slice)
			count+=1
			
		return alive
			
	# Update VM info
	def update(self):
		self.updateIDs()
		self.updateStatus()
		self.updateCPUcount()
		
	# Update tid and parent tid
	def updateIDs(self):
		# PVM probably down
		if not self.alive():
			if self.debug:
				print "PVM not available on this host. Maybe pvmd is not started."
			return None
		
		# Get my task ID
		try:
			self.ID=pypvm.mytid()
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			self.ID=None
		
		# Get my parent ID (None for master)
		try:
			self.parentID=pypvm.parent()
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			self.parentID=None
		
		# Get my host ID
		try:
			self.hostID=pypvm.tidtohost(self.ID)
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			self.hostID=None
			
	# Get hosts, tasks, and number of architectures
	def updateStatus(self):
		cfg=pypvm.config()
		tsk=pypvm.tasks()
		mytid=pypvm.mytid()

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
				'load': -1, 
				'responsive': False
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
		
		# Buld pvmStatus
		self.pvmStatus={
			'hosts': hosts,
			'tasks': tasks, 
			'narch': narch
		}

	# Collects CPU count from hosts (uses PVM messaging)
	def updateCPUcount(self):
		hosts=self.pvmStatus['hosts']
		tasks=self.pvmStatus['tasks']
		
		# Spawn processes that will count the CPUs and report back
		count=0
		for dtid in hosts.keys():
			hostname=hosts[dtid]['name']
			myModule=reportNCPU.__module__
			if self.importUser:
				userImportStr='import user;'
			else:
				userImportStr=''
			tids=pypvm.spawn(PythonBinary, [ '-c', userImportStr+'from '+myModule+' import reportNCPU;reportNCPU()' ], pypvm.spawnOpts['TaskHost'], hostname, 1)
			
			tid=tids[0]
			# print tid
			if tid>0:
				count+=1
				# print "Spawned at", hostname, " tid=", tid
		
		# Wait for incoming messages
		timeouts=0
		errors=0
		while count>0 and timeouts<5 and errors<5:
			result=self.receivePVMMessage(1.0, PVMMSGTAG_NCPU)
			if result is None:
				# print "Error"
				errors+=1
			elif len(result)==0:
				timeouts+=1
				# print "Timeout ", timeouts
			else:
				(tid, pvmmsgtag, bufid)=result
				dtid=pypvm.tidtohost(tid)
				ncpu=pypvm.upk()
				hosts[dtid]['ncpu']=ncpu
				hosts[dtid]['responsive']=True
				count-=1
	
	# Return CPU count for a host
	def CPUcount(self, hostID):
		if hostID in self.pvmStatus['hosts']:
			return self.pvmStatus['hosts'][hostID]['ncpu']
		else:
			return None

	# Prints the hosts and tasks in PVM			
	def printConfig(self, hideSelf=True):
		hosts=self.pvmStatus['hosts']
		tasks=self.pvmStatus['tasks']
		
		print "Architectures: ", self.pvmStatus['narch']
		for (dtid, info) in hosts.iteritems():
				if info['ncpu'] is None:
					cpuinfo="??"
				else:
					cpuinfo="%-2d" % info['ncpu']
				
				if info['responsive']:
					reach=""
				else:
					reach="not responsive"
					
				print "dtid=%-7x speed=%-7d arch=%s ncpu=%2s %s %s" % (dtid, info['speed'], info['arch'], cpuinfo, reach, info['name'])
				
				for (tid, procinfo) in tasks.iteritems():
					if tid==self.ID and hideSelf:
						continue
					if procinfo['dtid']==dtid:
						print "\ttid=%-7x flags=%-3d pid=%-7d '%s'" % (tid, procinfo['flags'], procinfo['pid'], procinfo['name'])

	# Function for sorting by load
	# A host is a tuple (load, hostID)
	def compareHostsByLoad(self, hostA, hostB):
		if hostA[1]<hostB[1]:
			return -1
		elif hostA[1]>hostB[1]:
			return 1
		else:
			return 0
		
	# Return ordered host list (hosts with fewest tasks per CPU first)
	def orderHostsByTasksPerCPU(self):
		# Get a list of hosts and their task count
		hostList=[]
		for (hostID, host) in self.pvmStatus['hosts'].iteritems():
			# Skip hosts that are not responsive
			if not host['responsive']:
				continue
			
			# Calculate host load (tasks/ncpu)
			hostList.append((hostID, host['task_count']*1.0/host['ncpu']))
		
		# Sort host list
		hostList.sort(self.compareHostsByLoad)
		
		# Return it
		return hostList
		
	# Run a python script on a host
	# Target is a number (dtid)
	# Script must be a picklable function. 
	# It is sent to the worker and evaluated with the given args and kwargs
	# sendBack=True instructs the worker to send back the returned value
	# in a PVMMSGTAG_FUNCTION_RETURN message. 
	# The return value of the script is the tid or None (on error)
	def spawnFunction(self, target, function, args=(), kwargs={}, sendBack=False):
		# Do we have to mirror storage and is mirroring working? 
		if self.localStorageMap is not None and self.workerMirror is None:
			# Something is wrong with mirroring. Raise an exception. 
			raise Exception, (
				"Mirroring needed, but environmental variables PARALLEL_MIRRORED_STORAGE and/or\n PARALLEL_LOCAL_STORAGE are incorrectly set." 
			)
		
		# Get target information
		targetHost=None
		if target in self.pvmStatus['hosts']: 
			targetHost=self.pvmStatus['hosts'][target]
		
		# Ok, let's go
		if targetHost is not None:
			# Spawn
			myModule=runFunctionWithArgs.__module__
			if self.importUser:
				userImportStr='import user;'
			else:
				userImportStr=''
			tids=pypvm.spawn(PythonBinary, [ '-c', 
					userImportStr+'from '+myModule+' import runFunctionWithArgs;runFunctionWithArgs()' 
				], pypvm.spawnOpts['TaskHost'], targetHost['name'], 1)
			tid=tids[0]
			
			if tid>0:
				# Spawn OK
				# Increase process count for a host
				targetHost['task_count']+=1
				# Send args
				# print "msglen=",len(pypvm.pk_dump((function, args, kwargs, sendBack)))
				if not self.sendPVMMessage(tid, PVMMSGTAG_SPAWN_FUNCTION, 
						(self, function, args, kwargs, sendBack)
					):
					# Send failed
					# print "send args failed"
					targetHost['responsive']=False
					return None
				else:
					# Send OK
					# print "send OK ", tid
					return tid
			else:
				# Spawn failed
				# print "spawn failed"
				targetHost['responsive']=False
				return None
		else:
			# No target found
			# print "no target"
			targetHost['responsive']=False
			return None
			
	# Stops a task
	def kill(self, tid):
		try:
			if pypvm.kill(tid)<0:
				# Error
				return False
			else:
				# OK
				return True
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			# Error
			return False
	
	# Stops all tasks (resets pvm)
	def killAll(self): 
		tasks=self.pvmStatus['tasks']
		
		for taskID in tasks.keys():
			# Don;t shoot yourself :)
			if taskID==self.ID:
				continue
			
			self.kill(taskID)
		
		self.pvmStatus['tasks']={}
		
	
	# Sets up task monitoring (TaskExit for the tid)
	def monitorID(self, IDlist):
		try:
			pypvm.notify(pypvm.notifyDict['TaskExit'], PVMMSGTAG_TASK_EXIT, IDlist)
			return True
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			return False
			
	# Sets up host monitoring (HostDelete for the dtid)
	def monitorHostID(self, hostIDlist):
		try:
			pypvm.notify(pypvm.notifyDict['HostDelete'], PVMMSGTAG_HOST_DELETE, hostIDlist)
			return True
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			return False
	
	# Sets new host monitoring (HostAdd)
	def monitorNewHost(self):
		try:
			pypvm.notify(pypvm.notifyDict['HostAdd'], PVMMSGTAG_HOST_ADD, [], -1)
			return True
		except KeyboardInterrupt:
			print "PVM: keyboard interrupt"
			raise
		except:
			return False
	
	
	# Message handling. Mostly hidden from the user. The user should use messages, not pvmmessages.
	# Messages are a higher level protocol than pvmmessages and are common to all transport mechanisms (PVM, ...). 
	
	# Send out a message, do the packing with pypvm.pk()
	def sendPVMMessage(self, tid, id, pvmMsg):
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
	def receivePVMMessage(self, timeout=-1.0, pvmMsgTag=-1):
		try:
			if timeout>0.0:
				bufid=pypvm.trecv(timeout, pvmMsgTag, -1)
			elif timeout==0.0:
				bufid=pypvm.nrecv(-1, pvmMsgTag)
				# print "no timeout", bufid
			else:
				bufid=pypvm.recv(-1, pvmMsgTag)
			# print "recv"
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
	
	# This function can also be used at a higher protocol level to check 
	# if possible messagess are in the receive buffer. 
	# Even if it returns true, the incoming pvmmessage may not be a message. 
	def checkForIncoming(self, pvmMsgTag=-1):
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
	
	# Message handling. This is a higher level protocol. It hides the transport layer (e.g. PVM). 
	
	# An incoming message is a pvmmessage witn PVMMSGTAG_MESSAGE containing tuple (source, message)
	# An outgoing message is a pvmmessage witn PVMMSGTAG_MESSAGE containing tuple (destination, message)
	
	# Unpack message from pvmmessage
	def receiveMessage(self, timeout=-1.0):
		received=self.receivePVMMessage(timeout)
		
		# None means error. No message. 
		if received is None:
			return None
		
		# Empty tuple means timeout. No message.  
		if len(received)==0:
			return None
		
		# Unpack tuple
		(source, pvmMsgTag, bufid)=received
		
		# Is it a message? 
		if pvmMsgTag==PVMMSGTAG_MESSAGE:
			# Unpack message
			message=pypvm.upk()
			return (source, message)
		elif pvmMsgTag==PVMMSGTAG_TASK_EXIT:
			# A task has exited
			tid=pypvm.upkint(1)[0]
			# source is 0x80000000
			# Behave as if the source was the tid. This will enable us to use filters in EventDrivenMS.
			return (tid, MsgTaskExit(tid))
		elif pvmMsgTag==PVMMSGTAG_HOST_DELETE:
			# A host is down
			dtid=pypvm.upkint(1)[0]
			# source is 0x80000000
			# These are not filtered usually so we do not have fo fake the source for filtering. 
			# Anyway what is the source of such a message? 
			return (source, MsgHostDelete(dtid))
		elif pvmMsgTag==PVMMSGTAG_HOST_ADD:
			# A host was added
			cnt=pypvm.upkint(1)[0]
			dtids=pypvm.upkint(cnt)
			# source is 0x80000000
			# These are not filtered usually so we do not have fo fake the source for filtering. 
			# Anyway what is the source of such a message? 
			return (source, MsgHostAdd(dtids))
		else: 
			# Unknown message. No message.  
			return None
			
	# Send message.  
	def sendMessage(self, destination, message):
		return self.sendPVMMessage(destination, PVMMSGTAG_MESSAGE, message)

	