from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

from .fstools import *
from .liveness import processAlive, heartbeatAge, lostThreshold
from . import guiglobals
from .. import PyOpusError

import os, os.path, time, math, json, signal

__all__ = [
	'QPTasksMonitorError', 'QPTasksMonitor', 'readTaskStatus', 'readTaskInfo'
]

# lock.request
# at beginning of dump
#   timestamp starting
# at stop request
#   timestamp stopping
#
# lock.response
# at launcher start
#   timestamp launcher pid createtime host namespace
# at engine start
#   timestamp started pid (0xpid) createtime
# at end
#   timestamp finished status
#
# heartbeat file in the task folder, touched by the launcher every 10 s

# States:
#  ready     = no tags / can start
#  starting  = starting !started !finished
#  running   = starting started  !stopping !finished / can stop
#  stopping  = starting started stopping !finished
#  finished  = starting started ?stopping finished / can start
#  lost      = starting, running, or stopping, but the launcher is gone
#              (dead process on this host, heartbeat older than 60 s, or
#              no heartbeat 60 s after starting) / can unlock
#  error     = undefined (error reading state)
# message: started @ transition starting -> running or initial -> running
#          stopped @ transition running -> finished or stopping -> finished

def _parseFloat(s):
	# None if s is not a float (e.g. "None" written when the create time
	# could not be obtained)
	try:
		return float(s.strip())
	except Exception:
		return None

class QPTasksMonitorError(PyOpusError):
	def __init__(self, message, *args):
		super(QPTasksMonitorError, self).__init__(message, *args)

class QPTasksMonitor(QObject):
	def __init__(self, data=None, fullCheck=True, parent=None):
		QObject.__init__(self, parent)
		self.fullCheck=True
		
		# Dictionary of dictionaries, first indes is task name, second index in aspect
		# Holds all aspects of a task's status
		self.status={}
		
		# Available task status aspects
		#   state (None=not polled yet, ready starting running stopping finished error)
		#   startTime (timestamp)
		#   pid (int)
		#   vmLayout (dictionary, host name for key, CPU count for value)
		#   exitStatus (int)
		
		self.timerId=None
		self.setProject(data)
		
		# Dictionary of dictionaries, first index is host name, second index is task name
		# Holds number of assigned CPUs on a host for a task
		self.tasksOnHost={}
		
		self.starting=set()
		self.stopping=set()
		self.lastRunningTasks=set()
		
		# Initially we don't want to send out status changed signals
		# which trigger messages in the log window
		self.poll(sendStatusChanged=False)
		
	tasksOnHostChanged=Signal()
	taskStatusChanged=Signal(str)
	
	hostsListChanged=Signal()
	
	def emitHostsListChanged(self):
		self.hostsListChanged.emit()
		
	# Cleanup
	def destroy(self):
		self.setCheckPeriod(-1)
		
	def setProject(self, data):
		self.data=data
		self.status={}
	
	def setFullCheck(self, b):
		self.fullCheck=b
	
	def removeFromTasksOnHost(self, taskName):
		if taskName in self.status:
			vmLayout=self.status[taskName]['vmLayout']
			changedVm=False
			if vmLayout is not None:
				for host, cpus in vmLayout.items():
					if host not in self.tasksOnHost:
						h={}
						self.tasksOnHost[host]=h
					else:
						h=self.tasksOnHost[host]
					
					if taskName in h:
						del h[taskName]
						changedVm=True
			
			if changedVm:
				self.tasksOnHostChanged.emit()
	
	def readVmLayout(self, taskName):
		p=os.path.join(taskName, "vmlayout")
		try:
			with open(p, "r") as f:
				txt=f.read()
				vmLayout=json.loads(txt)
		except Exception:
			# No vmlayout - default to one process on localhost
			vmLayout={ guiglobals.hostname: 1 }
		
		return vmLayout
	
	def mergeWithTasksOnHost(self, taskName, vmLayout):
		if vmLayout is None:
			return
		
		changedVm=False
		for host, ncpu in vmLayout.items():
			if host not in self.tasksOnHost:
				self.tasksOnHost[host]={}
			hostDict=self.tasksOnHost[host]
			
			if taskName not in hostDict:
				# Task name not in host dictionary (task just appeared)
				# Add it to host dictionary
				hostDict[taskName]=ncpu
				changedVm=True
			elif ncpu!=hostDict[taskName]:
				# Task is in host dict, but the number of CPUs has changed
				# Record change
				hostDict[taskName]=ncpu
				changedVm=True
	
		if changedVm:
			self.tasksOnHostChanged.emit()
	
	def removeTask(self, taskName, sendStatusChanged=True):
		# Signal only if the task was known (its folder disappeared).
		# Tasks whose folder never existed do not change their status.
		if taskName in self.status:
			self.removeFromTasksOnHost(taskName)
			del self.status[taskName]

			# Signal we can start it
			if sendStatusChanged:
				self.taskStatusChanged.emit(taskName)
			
	# Reads only the lock files, does not need a QPTasksMonitor object
	@staticmethod
	def readTaskStatus(taskName):
		info=QPTasksMonitor.readTaskInfo(taskName)
		return info['state'], info['startTime'], info['pid'], info['exitStatus']

	@staticmethod
	def readTaskInfo(taskName):
		# Defaults
		state=None
		startTime=None
		pid=None
		vmLayout=None
		exitStatus=None
		startingTime=None
		launcher=None
		engineCtime=None

		# Tag set
		tags=set([])
		
		# Open lock.request
		p=os.path.join(taskName, "lock.request")
		try:
			with open(p, "r") as f:
				# Read lines
				while True:
					s=f.readline()
					
					if len(s)==0:
						# EOF
						break
					
					# Split at spaces
					parts=s.split(" ")
					
					# Ignore anything without at least two parts
					if len(parts)<2:
						continue
					
					# Extract
					timestamp=float(parts[0])
					tag=parts[1].strip()
					tags.add(tag)
					if tag=="starting":
						startingTime=timestamp
		except Exception:
			pass
		
		# Open lock.response
		p=os.path.join(taskName, "lock.response")
		try:
			with open(p, "r") as f:
				# Read lines
				while True:
					s=f.readline()
					
					if len(s)==0:
						# EOF
						break
					
					# Split at spaces
					parts=s.split(" ")
					
					# Ignore anything without at least two parts
					if len(parts)<2:
						continue
					
					# Extract
					timestamp=float(parts[0])
					tag=parts[1].strip()
					if tag=="started" and len(parts)>=4:
						pid=int(parts[2].strip())
						tags.add(tag)
						startTime=timestamp
						if len(parts)>=5:
							engineCtime=_parseFloat(parts[4])
					elif tag=="launcher" and len(parts)>=6:
						# pid, create time, host, namespace
						launcher=(
							parts[4].strip(), parts[5].strip(),
							int(parts[2].strip()), _parseFloat(parts[3])
						)
					elif tag=="finished" and len(parts)>=3:
						exitStatus=int(parts[2].strip())
						tags.add(tag)
		except Exception:
			pass
		
		# Get state
		if (
			"starting" in tags and 
			"started" not in tags and 
			"stopping" not in tags and
			"finished" not in tags
		): 
			state="starting"
		elif (
			"starting" in tags and 
			"started" in tags and 
			"stopping" not in tags and
			"finished" not in tags
		): 
			state="running"
		elif (
			"starting" in tags and 
			"started" in tags and 
			"stopping" in tags and
			"finished" not in tags
		): 
			state="stopping"
		elif (
			"starting" in tags and 
			"started" in tags and 
			"finished" in tags
		): 
			state="finished"
		elif (
			"starting" not in tags and 
			"started" not in tags and 
			"stopping" not in tags and
			"finished" not in tags
		):
			state="ready"
		else:
			state="error"

		# Lost task detection
		engineAlive=None
		if state in [ "starting", "running", "stopping" ]:
			lost=False
			alive=None if launcher is None else processAlive(*launcher)
			if alive is False:
				lost=True
			elif alive is None:
				age=heartbeatAge(taskName)
				if age is not None:
					lost=age>lostThreshold
				elif state=="starting" and startingTime is not None:
					# Launcher never started (it writes the first heartbeat at once)
					lost=time.time()-startingTime>lostThreshold
				# Otherwise lock files from an older version, behave as before

			if lost:
				state="lost"
				if launcher is not None and pid is not None:
					engineAlive=processAlive(launcher[0], launcher[1], pid, engineCtime)

		return {
			'state': state,
			'startTime': startTime,
			'pid': pid,
			'exitStatus': exitStatus,
			'engineAlive': engineAlive,
		}

	def blankTask(self):
		return {
			# Not polled yet, differs from all states returned by readTaskStatus()
			'state': None,
			'startTime': None, 
			'pid': None, 
			'vmLayout': None,
			'exitStatus': None,
			'engineAlive': None
		}
		
	def poll(self, taskNames=None, sendStatusChanged=True):
		# If no tasks are explicitly given
		if taskNames is None:
			# Tasks in project
			taskNames=[t[0] for t in self.data['tasks']] if self.data is not None else []
			
			# Construct a list of all task folders
			if self.fullCheck:
				# Make a list of subfolders
				dirs, files = listDir(".")
				taskNames.extend(dirs)
			
		# Go through all candidates
		for taskName in taskNames:
			# Does subfolder exists
			info=fileInfo(taskName)
			if info['type'] is None:
				# Does not exist, remove
				self.removeTask(taskName, sendStatusChanged)

				continue
			
			# New task folder detected
			if taskName not in self.status:
				self.status[taskName]=self.blankTask()
			
			# Read status
			info=self.readTaskInfo(taskName)
			state=info['state']
			startTime=info['startTime']
			pid=info['pid']
			exitStatus=info['exitStatus']
			engineAlive=info['engineAlive']

			# Detect status change
			oldStatus=self.status[taskName]
			if oldStatus['state']!=state or oldStatus['engineAlive']!=engineAlive:
				st=self.status[taskName]
				st['engineAlive']=engineAlive

				# Write status information
				if state=="lost":
					# Launcher is gone, CPUs are in use only if the engine still runs
					if engineAlive:
						vmLayout=self.readVmLayout(taskName)
						st['vmLayout']=vmLayout
						self.mergeWithTasksOnHost(taskName, vmLayout)
					else:
						self.removeFromTasksOnHost(taskName)
						st['vmLayout']=None
					st['startTime']=startTime
					st['pid']=pid
					st['exitStatus']=None
				elif state=="error":
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=None
				elif state=="starting":
					# Task is starting
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=None
				elif state=="running":
					# Task just started
					# Read vmLayout file
					vmLayout=self.readVmLayout(taskName)
					st['vmLayout']=vmLayout
					# Merge it with tasksOnHost
					self.mergeWithTasksOnHost(taskName, vmLayout)
					st['startTime']=startTime
					st['pid']=pid
					st['exitStatus']=None
				elif state=="stopping":
					# Task is about to be stopped
					st['startTime']=startTime
					st['pid']=pid
					st['exitStatus']=None
				elif state=="finished":
					# Task just finished
					# Remove task from tasksOnHost
					self.removeFromTasksOnHost(taskName)
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=exitStatus
				elif state=="ready":
					# Task in initial state
					self.removeFromTasksOnHost(taskName)
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=None
					
				# Record new state
				st['state']=state
				
				# print("task", taskName, "new status", state)
				if sendStatusChanged:
					self.taskStatusChanged.emit(taskName)
				
	def setCheckPeriod(self, ms):
		if ms<0 and self.timerId is not None:
			self.killTimer(self.timerId)
		elif ms>0:
			self.timerId=self.startTimer(ms, Qt.TimerType.VeryCoarseTimer)
	
	def timerEvent(self, te):
		self.poll()
	
	def usedCPUCount(self, hosts=None):
		if hosts is None:
			# hosts are not validated, must remove duplicates
			hosts=list(set([h[0].strip() for h in guiglobals.hosts]))
			
		usedSlots=0
		for host in hosts:
			# hostLayout() returns {} if no such host is found
			for taskName, ncpu in guiglobals.tasksMonitor.hostLayout(host).items():
				usedSlots+=ncpu
		return usedSlots
	
	def state(self, taskName):
		return self.status[taskName]['state'] if taskName in self.status else None
	
	def exitStatus(self, taskName):
		# Assumes task is in finished state
		return self.status[taskName]['exitStatus']

	def engineAlive(self, taskName):
		# For lost tasks, True/False/None (unknown)
		return self.status[taskName]['engineAlive'] if taskName in self.status else None

	def pid(self, taskName):
		return self.status[taskName]['pid'] if taskName in self.status else None
	
	def isRunning(self, taskName):
		return True if taskName in self.status and self.status[taskName]['state']=="running" else False
	
	def runningSince(self, taskName):
		# Assumes task is in started state so that startTime is availabke
		return self.status[taskName]['startTime']
	
	def killTask(self, taskName):
		if taskName in self.status:
			pid=self.status[taskName]['pid']
			if pid is not None:
				try:
					os.kill(pid, signal.SIGTERM)
				except:
					raise QPTasksMonitorError("Failed to kill task.")
	
	def vmLayout(self, taskName):
		if taskName in self.status:
			return self.status[taskName]['vmLayout']
		else:
			return {}
	
	def taskCPUCount(self, taskName):
		if taskName in self.status and self.status[taskName]['vmLayout'] is not None:
			vl=self.status[taskName]['vmLayout']
			return sum([ncpu for hname, ncpu in vl.items()]+[0])
	
	def allocatedHostNames(self):
		return list(self.tasksOnHost.keys())
	
	def hostLayout(self, hostName):
		if hostName in self.tasksOnHost:
			return self.tasksOnHost[hostName]
		else:
			return {}

def readTaskStatus(taskName):
	"""
	Returns (state, startTime, pid, exitStatus) of task *taskName*
	from the lock files in the task's folder.
	"""
	return QPTasksMonitor.readTaskStatus(taskName)

def readTaskInfo(taskName):
	"""
	Returns a dictionary with members state, startTime, pid, exitStatus,
	and engineAlive of task *taskName*. *engineAlive* is set for lost
	tasks only (``True``, ``False``, or ``None`` if unknown).
	"""
	return QPTasksMonitor.readTaskInfo(taskName)
	
