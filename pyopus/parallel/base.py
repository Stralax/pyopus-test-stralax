from ..misc.debug import DbgMsg, DbgMsgOut
from ..misc.env import environ

from glob import iglob
import os, sys, shutil, time

# Nothing is imported on import *
__all__ = [  ] 

# All derivative classes must be picklable

# Message on virtual machine level of abstraction
class Msg(object):
	pass

# Define some common messages
# A task failed
class MsgTaskExit(Msg):
	def __init__(self, taskID):
		Msg.__init__(self)
		self.taskID=taskID
		
# A host failed
class MsgHostDelete(Msg):
	def __init__(self, hostID):
		Msg.__init__(self)
		self.hostID=hostID

# New hosts are available
class MsgHostAdd(Msg):
	def __init__(self, hostIDs):
		Msg.__init__(self)
		self.hostIDs=hostIDs
		
# Spawned function return value
class MsgTaskResult(Msg):
	def __init__(self, success, returnValue):
		Msg.__init__(self)
		self.success=success
		self.returnValue=returnValue

# Task identifier definition
class TaskID(object):
	def bad():
		return HostID()
		
	def __init__(self):
		pass
	
	def __cmp__(self, other):
		if type(self)==type(other):
			return 0
		elif type(self)<type(other):
			return -1
		else:
			return 1
	
	def __hash__(self):
		return 0
		
	def __str__(self):
		return "NOTASK"
	
	def valid(self):
		return False 

# Host identifier definition
class HostID(object):
	def bad():
		return TaskID()
		
	def __init__(self):
		pass
	
	def __cmp__(self, other):
		if type(self)==type(other):
			return 0
		elif type(self)<type(other):
			return -1
		else:
			return 1
	
	def __hash__(self):
		return 0
		
	def __str__(self):
		return "NOHOST"
		
	def valid(self):
		return False

# Virtual machine
class VirtualMachine(object):
	def __init__(self, debug=0, importUser=False):
		# Debug level
		self.debug=debug
		
		# Do we have to import user module when spawning remote tasks? 
		self.importUser=importUser
		
		# Startup dir 
		self.startupDir=None
		
		# Local storage map
		self.mirrorList=None
	
	# Is the VM alive? 
	def alive(self):
		return False
		
	# Wait for VM to come up for given timeout. Check every timeout/beatsPerTimeout second. 
	def waitForVM(self, timeout=None, beatsPerTimeout=1):
		return False
	
	# Return number of core slots in the VM. 
	def slots(self):
		return 0
		
	# Return teh number of free core slots in the VM. 
	def freeSlots(self):
		return 0
		
	# Return the list of HostID objects corersponding to the hosts in the VM. 
	# Works only for spawners. 
	def hosts(self):
		return []
		
	# Return the TaskID corresponding to this task. 
	def taskID(self):
		return None
	
	# Return the HostID corresponding to this task. 
	def hostID(self):
		return None
	
	# Return the TaskID of the spawner who spawned this task. 
	def parentTaskID(self):
		return None

	# Update information needed by a worker task. 
	def updateWorkerInfo(self):
		pass
		
	# Update information needed by a spawner task. 
	def updateSpawnerInfo(self, timeout=-1):
		pass

	# Print spawner task's information. 
	def formatSpawnerConfig(self):
		return ""
	
	# Needed in systems where tasks are spawned by an external utility before Python starts
	# to run scripts (e.g. MPI). After a call to this function one task becomes the spawner
	# (rank 0) while all others start executing a loop in which they handle spawnFunction
	# requests from the spawner. 
	def spawnerBarrier(self, timeout=-1):
		pass
	
	# Path translation from spawner to task
	# PARALLEL_MIRRORED_STORAGE environmental variable is a colon separated list of directories.
	# If PARALLEL_MIRRORED_STORAGE is set to
	#	/foo:/bar		(for host1)
	# 	/d1:/d2			(for host2)
	# then /foo on host1 is teh same mounted directory as /d1 on host2. Similarly /bar on host1
	# is the same mounted directory as /d2 on host2. 
	# Usually /home is common to all hosts and is nfs mounted from a server. Therefore all hosts
	# set PARALLEL_MIRRORED_STORAGE to /home. 
	# Translation example: /foo/a and /bar/b on host1 are translated to /d1/a and /d2/b on host2. 
	#
	# Mirroring
	# Mirroring is performed if spawner has PARALLEL_MIRRORED_STORAGE environmental variable
	# and mirrorMap is set. Mirror map is a dictionary with keys specifying files and directories
	# in the spawner. Values specify corresponding relative paths on the spawned task's host. 
	# Keys can use UNIX style globbing. Renaming is not possible. Destination is always a 
	# directory. 
	# Values are paths relative to the local storage directory created at spawning on the task's 
	# host. The directory where these local storage directories are created is specified by the
	# PARALLEL_LOCAL_STORAGE environmental variable set on the host. If this variable is not set
	# mirroring fails. A failure to create a local storage directory results in a spawn failure. 
	# PARALLEL_LOCAL_STORAGE is usually set to /localstorage/USERNAME. Directory /localstorage
	# should be world writeable so the VM can create subdirectories as it needs. 
	# Mirroing is performed by copying files on the spaned task's host. If a key specifies a 
	# directory or a file in the spawner which is not in the PARALLEL_MIRRORED_STORAGE path then 
	# spawning fails. It also fails if PARALLEL_MIRRORED_STORAGE is not specified on the spawned 
	# task's host, insufficient entries are specified in PARALLEL_MIRRORED_STORAGE, or translated 
	# files/directories do not exist on the spaned task's host. 
	#
	# Work directory of spawned tasks
	# a) No mirroring set up on spawner
	#    1. startupDir not set
	#       The work directory is determined by the underlying virtual machine library (pvm, mpi, ...)
	#    2. startupDir is set
	#       startupDir is used literally for setting the work directory of a spawned process
	# b) Mirroring set up on spawner
	#       startupDir specifies a path relative to the local storage directory created during the 
	#       mirroring process. Thsi path is used as the work directory. 
	# After spawning the task starts in a directory specified by the underlying library (e.g. pvm). 
	# If startupDir is not given and 
	# If startupDir is given and PARALLEL_MIRRORED_STORAGE environmental variable is not set
	# then the startupDir is used literally to set the working directory for the spawned task. 
	# Failure to perform the translation or set the work direcotry results in spawn failure. 
		
	def setSpawn(self, startupDir=None, mirrorMap=None):
		# Process startupDir
		self.startupDir=startupDir
		
		# Process local storage map
		if mirrorMap is None:
			self.mirrorList=None
		else:
			# Build mirror list
			# Start with empty list
			self.mirrorList=[]
			# Go through all entries in mirrorMap 
			for (masterObject, target) in mirrorMap.iteritems():
				(index, suffix)=self.translateToAbstractPath(masterObject)
				
				# Append to self.mirrorList
				self.mirrorList.append((index, suffix, target))
				
				if self.debug:
					DbgMsgOut("VM", "Mirroring '"+masterObject+"' from '"+suffix+"' in ("+str(index)+") to '"+target+"' in local storage.")
	
	# This must be overriden by every derived class. 
	def spawnFunction(self, function, args=(), kwargs={}, count=-1, targetList=None, sendBack=False):
		raise Exception, DbgMsg("VM", "Spawning not implemented.")
	
	# Check if there is a message waiting to be received
	def checkForIncoming():
		raise Exception, DbgMsg("VM", "Message check not implemented.")
		
	# Send a message (python object)
	# Negative timeout blocks, timeout=0 results in nonblocking receive. 
	# In case of timeout returns empty tuple (). 
	# In case of error returns None. 
	def receiveMessage(self, timeout=-1.0):
		raise Exception, DbgMsg("VM", "Reception of messages not implemented.")
		
	# Receive a message (python object)
	def sendMessage(self, destination, message):
		raise Exception, DbgMsg("VM", "Sending of messages not implemented.")
	
	# This function spawns tasks that clean up the local storage on all hosts. 
	# Call this only if there are no tasks in the virtual machine. 
	# Called only by the spawner. 
	def clearLocalStorage(self, timeout=-1):
		# Get hosts
		hostIDs=self.hosts()
		
		# Spawn a cleaner on every host
		taskIDs=[]
		for hostID in hostIDs:
			taskID=self.spawnFunction(localStorageCleaner, kwargs={'vm': self}, count=1, targetList=[hostID])
			taskIDs.extend(taskID)
		
		# Collect return values and task exit messages from all hosts confirming that cleanup is finished. 
		taskIDs=set(taskIDs)
		mark=time.time()
		while len(taskIDs)>0:
			remains=timeout
			if timeout>0:
				remains=timeout-(time.time()-mark)
				if remains<=0:
					break
			
			(sourceID, msg)=self.receiveMessage(remains)
			if  type(msg) is MsgTaskExit:
				# Remove taskID from set of spawned task IDs. 
				if sourceID in taskIDs:
					taskIDs.remove(sourceID)
			else:
				# Throw away other messages. 
				pass
	
	
	#
	# Private methods
	#
	
	# Translates master path to tuple (index, suffix) where index denotes the index of entry 
	# in PARALLEL_MIRRORED_STORAGE and suffix is the path relative to that entry. Note that
	# suffix is a relative path, even if it starts with /. 
	def translateToAbstractPath(self, path):
		# Make path canonical
		canonical=os.path.realpath(path)
		# Mark it as not found in PARALLEL_MIRRORED_STORAGE
		for index in range(len(ParallelMirroredStorage)):
			masterMirroredDir=ParallelMirroredStorage[index]
			if canonical.find(masterMirroredDir)==0:
				found=True
				
				# We have a mirrored direcotry prefix, get relative path. 
				suffix=os.path.relpath(canonical, masterMirroredDir)
				
				return (index, suffix)
		
		# Failed to translate
		raise Exception, DbgMsg("VM", "'"+path+"' not in PARALLEL_MIRRORED_STORAGE.")
		
	# Translates tuple (index, relativePath) to path
	def translateToActualPath(self, index, relPath):
		if index>0 or index>=len(ParallelMirroredStorage):
			raise Exception, DbgMsg("VM", "PARALLEL_MIRRORED_STORAGE should have at least "+str(index+1)+"members.")
		
		return os.path.join(ParallelMirroredStorage[index], relPath) 
	
	# Creates local storage directory as PARALLEL_LOCAL_STORAGE/subpath. 
	# Return the full path to the created directory. 
	# Return None on failure.
	def createLocalStorage(self, subpath):
		if ParallelLocalStorage is None:
			raise Exception, DbgMsg("VM", "PARALLEL_LOCAL_STORAGE is not set.")
		
		# Build storage directory name
		taskStorage=os.path.join(ParallelLocalStorage, subpath)
				
		# Change name if it already exists, add numeric suffix (hex). 
		counter=1
		while os.path.lexists(taskStorage): 
			# Directory exists, try another one (add numeric suffix)
			taskStorage=os.path.join(ParallelLocalStorage, subpath+("_%x" % counter))
			counter+=1
			
		try:	
			os.makedirs(taskStorage)
		except:
			raise Exception, DbgMsg("VM", "Failed to create local storage in '"+taskStorage+"'")
			
		return taskStorage
	
	# Create local storage, mirror, and set work directory.
	# Return local storage path. If no mirroring was performed, return None. 
	def prepareEnvironment(self):
		if self.mirrorList is None: 
			# No mirroring. Change work directory and return. 
			if self.startupDir is not None:
				if self.debug:
					DbgMsgOut("VM", "Changing work directory to '"+self.startupDir+"'.")
				os.chdir(self.startupDir)
			return None
		
		# Have mirroring. 
		# Create local storage directory
		if self.debug:
			DbgMsgOut("VM", "Creating local storage.")
			
		taskStorage=self.createLocalStorage("%x" % os.getpid())
		
		if self.debug:
			DbgMsgOut("VM", "Local storage created in '"+taskStorage+"'.")
		
		# Change work directory to local storage
		os.chdir(taskStorage)
		
		# Copy local storage subdirs (master must do some preparation first)
		# Worker instructions for directory copyiing are in the vm object received from parent
		for mirrorDirective in self.mirrorList:
			(index, suffix, target)=mirrorDirective
			
			# Translate
			sourcePath=self.translateToActualPath(index, suffix)
			
			# Debug
			if self.debug:
				DbgMsgOut("VM", "Mirroring '"+sourcePath+"' to '"+target+"'.")
				sys.stdout.flush()
			
			# Do the globbing
			for source in iglob(sourcePath):
				if os.path.isdir(source):
					# Copying a directory. Destination is the directory where the copy of the tree will be created. 
					# Renaming is not possible. Copy symlinks as symlinks. 
					# Get the name of the copied object (copytree wants a destination object name). 
					(srcPath, srcName)=os.path.split(source)
					# Copy tree, create destination directory if it does not exist.
					shutil.copytree(source, os.path.join(target, srcName), symlinks=True)
				else:
					# Copying a file. Destination is the directory where the copy of the file will be created. 
					# Renaming is not possible. Copy file itself, not symlink
					# Get the name of the copied object. 
					(srcPath, srcName)=os.path.split(source)
					# Create destination directory if it does not exist.
					if not os.path.exists(target): 
						os.makedirs(target)
					if not os.path.isdir(target):
						raise Exceptin, DbgMsg("VM", "Mirroring destination exists, but is not a directory.") 
					# Copy file. 
					shutil.copy(source, target)
		
		# See if workDir is given
		if self.startupDir is not None:
			# startupDir is relative to local storage directory. 
			tmpDir=os.path.join(taskStorage, self.startupDir)
			if self.debug:
				DbgMsgOut("VM", "Changing work directory to '"+tmpDir+"'.")
			os.chdir(tmpDir)
			
		return taskStorage
		
		
		
# Helper functions

# Clear contents of a directory.
def localStorageCleaner(vm=None):
	# Traverse storageRoot entries. 
	entries=os.listdir(ParallelLocalStorage)
	# Go to ParallelLocalStorage so we are not in our own way. 
	os.chdir(ParallelLocalStorage)
	# Go through entries. 
	for entry in entries:
		completeEntry=os.path.join(ParallelLocalStorage, entry)
		# Ignore errors (delete everythiong we can delete). 
		try:
			if os.path.isdir(completeEntry):
				shutil.rmtree(completeEntry, True)
			else:
				os.remove(completeEntry)
			if vm.debug:
				DbgMsgOut("VM", "Removing '"+completeEntry+"'.")
		except:
			if vm.debug:
				DbgMsgOut("VM", "Failed to remove '"+completeEntry+"'.")
	
# Get local storage from environment - this is the directory residing on a phisically 
# local medium where runs local to the host are performed. The user who owns the
# Python process must have read/write permission to this directory. 
# If it does not exist yet, we try to create it. 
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
		DbgMsgOut("VM", "Keyboard interrupt.")
		raise
		
	except:
		DbgMsgOut("VM", "Failed to process local storage dir"+ParallelLocalStorage+".")
		raise
else:
	ParallelLocalStorage=None

	
# Get mirrored storage from environment - a directory which is common to all hosts
# in the virtual machine. This is a directory that is mounted from a common
# location (nfs exported by a server). Usually this is the /home directory. 
# This is where you start your parallel runs and keep your python scripts. 
# Can be a colon separated list of directories. If one host specifies a
# colon separated list, all must specify a list of same length with
# directories in the same order as they appear across hosts. 
if 'PARALLEL_MIRRORED_STORAGE' in environ:
	ParallelMirroredStorage=environ['PARALLEL_MIRRORED_STORAGE']
		
	# Split list in directories
	ParallelMirroredStorage=ParallelMirroredStorage.split(':')
	
	# Process list
	for i in range(0, len(ParallelMirroredStorage)):
		mirrored=ParallelMirroredStorage[i]
		
		try:
			# Expand user home (~, ~name (unix only))
			mirrored=os.path.expanduser(mirrored)
			
			# Normalize path, get canonical path (full path, eliminate symlinks)
			mirrored=os.path.realpath(mirrored)
		
		except KeyboardInterrupt:
			print "VM: keyboard interrupt"
			raise
		
		except:
			print "VM: failed to process mirrored storage dir", mirrored
		
		ParallelMirroredStorage[i]=mirrored
	del mirrored
else:
	ParallelMirroredStorage=[]
	