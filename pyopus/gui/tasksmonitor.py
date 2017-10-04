from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .fstools import *
from . import guiglobals
from .. import PyOpusError

import os, os.path, time, math, json, signal

__all__ = [ 
	'QPTasksMonitorError', 'QPTasksMonitor' 
]

# lock.request
# at beginning of dump
#   timestamp starting
# at stop request
#   timestamp stopping
#   
# lock.response
# at start
#   timestamp started pid
# at end
#   timestamp finished status

# States:
#  initial   = no tags / can start
#  starting  = starting !started !finished 
#  running   = starting started  !stopping !finished / can stop
#  stopping  = starting started stopping !finished 
#  finished  = starting started ?stopping finished / can start
# message: started @ transition starting -> running or initial -> running
#          stopped @ transition running -> finished or stopping -> finished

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
		#   state (None starting started stopping finished)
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
		
		self.poll()
		
	taskStarted=pyqtSignal(str)
	
	taskStopped=pyqtSignal(str)
	
	# Cleanup
	def destroy(self):
		setCheckPeriod(-1)
		
	def setProject(self, data):
		self.data=data
		self.status={}
	
	def setFullCheck(self, b):
		self.fullCheck=fullCheck
	
	def addToStarting(self, taskName):
		self.starting.add(taskName)
	
	def addToStopping(self, taskName):
		self.stopping.add(taskName)
	
	def canStop(self, taskName):
		return self.isRunning(taskName) and taskName not in self.stopping
	
	def canStart(self, taskName):
		return not self.isRunning(taskName) and taskName not in self.starting
	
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
			vmLayout=None
		
		return vmLayout
	
	def mergeWithTasksOnHost(self, taskName, vmLayout):
		if vmLayout is None:
			return
		
		# TODO
		
	def removeTask(self, taskName):
		if taskName in self.status:
			self.removeFromTasksOnHost(taskName)
			del self.status[taskName]
		
		self.taskCanStart.emit(taskName)
			
	def readTaskStatus(self, taskName):
		# Defaults
		state=None
		startTime=None
		pid=None
		vmLayout=None
		exitStatus=None
		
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
					tags.add(parts[1])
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
					tag=parts[1]
					if tag=="started" and len(parts)>=4:
						pid=int(parts[2])
						tags.add(tag)
						startTime=timestamp
					elif tag=="finished" and len(parts)>=3:
						exitStatus=parts[2]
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
			"finished" in in tags
		): 
			state="finished"
		
		return state, startTime, pid, exitStatus
	
	def blankTask(self):
		return {
			'state': None, 
			'startTime': None, 
			'pid': None, 
			'vmLayout': None, 
			'exitStatus': None
		}
		
	def poll1(self, taskNames=None):
		# If no tasks are explicitly given
		if taskNames is None:
			# Construct a list of all task folders
			if self.fullCheck:
				# Make a list of subfolders
				dirs, files = listDir(".")
				taskNames=dirs
			else:
				# Extract tasks from data
				taskNames=[t[0] for t in self.data['tasks']] if self.data is not None else []
		
		# Go through all candidates
		for taskName in taskNames:
			# Does subfolder exists
			info=fileInfo(taskName)
			if info['type'] is None:
				# Does not exist, remove
				self.removeTask(taskName)
				continue
			
			# New task folder detected
			if taskName not in self.status:
				self.status[taskName]=self.blankTask()
			
			# Read status
			state, startTime, pid, exitStatus = self.readTaskStatus(taskName)
			
			# Detect status change
			oldStatus=self.status[taskName]
			if oldStatus['state']!=state:
				st=self.status[taskName]
				if state=="starting":
					# Task is starting
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=None
					self.taskOnHold.emit(taskName)
				elif state=="started":
					# Task just started
					st['startTime']=startTime
					st['pid']=pid
					st['exitStatus']=None
					# Read vmLayout file
					vmLayout=self.readVmLayout(taskName)
					st['vmLayout']=vmLayout
					# Merge it with tasksOnHost
					self.mergeWithTasksOnHost(taskName, vmLayout)
					self.taskCanStop.emit(taskName)
				elif state=="stopping":
					# Task is about to be stopped
					st['startTime']=startTime
					st['pid']=pid
					st['exitStatus']=None
					self.taskOnHold.emit(taskName)
				elif state=="finished":
					# Task just finished
					# Remove task from tasksOnHost
					self.removeFromTasksOnHost(taskName)
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=exitStatus
					self.taskCanStart.emit(taskName)
				elif state is None:
					# Task in initial state
					st['startTime']=None
					st['pid']=None
					st['vmLayout']=None
					st['exitStatus']=None
					self.taskCanStart.emit(taskName)
					
				# Record new state
				st['state']=state
			
		
	def poll(self, taskNames=None):
		if taskNames is None:
			# Construct a list of all task folders
			if self.fullCheck:
				# Make a list of subfolders
				dirs, files = listDir(".")
				taskNames=dirs
			else:
				# Extract tasks from data
				taskNames=[t[0] for t in self.data['tasks']] if self.data is not None else []
		
		# Go through all tasks
		changes=set()
		self.tasksOnHost={}
		runningTasks=set()
		for taskName in taskNames:
			# Check lock.started file
			p=os.path.join(taskName, "lock.started")
			try:
				info=fileInfo(p)
				if info['type']=='file':
					# Task started, remove from starting tasks
					if taskName in self.starting:
						self.starting.remove(taskName)
						self.taskStarted.emit(taskName)
						
			except Exception:
				pass
			
			# Check lock file for pid
			# Text file with PID in decimal form
			
			# Assume no pid and no vm layout
			pid=None
			vmLayout={}
			startTime=None
			
			p=os.path.join(taskName, "lock")
				
			# Read pid from file
			try:
				info=fileInfo(p)
				if info['type']=='file':
					startTime=info['mtime']
					with open(p, "r") as f:
						strPid=f.readline()
						pid=int(strPid) if strPid is not None else None
			except Exception:
				pass
			
			if pid is not None: 
				# If pid is not None remove from starting tasks 
				if taskName in self.starting:
					self.starting.remove(taskName)
					self.taskStarted.emit(taskName)
					
				runningTasks.add(taskName)
			else:
				# If pid is None, remove from stopping tasks
				if taskName in self.stopping:
					self.stopping.remove(taskName)
				if taskName in self.lastRunningTasks:
					self.taskStopped.emit(taskName)
					
			# Check vm layout file
			if pid is not None:
				# JSON encoded dictionary with host as key and #processes as value
				vmp=os.path.join(taskName, "vmlayout")
				try:
					with open(vmp, "r") as f:
						txt=f.read()
						vmLayout=json.loads(txt)
				except Exception:
					pass
			
			# Is task in status, detect change
			if taskName in self.status:
				s=self.status[taskName]
				if pid != s['pid'] or vmLayout != s['vmLayout']:
					changes.add(taskName)
			else:
				s={}
				self.status[taskName]=s
				changes.add(taskName)
			
			# Add collected information 
			s['startTime']=startTime
			s['pid']=pid
			s['vmLayout']=vmLayout
			
			# Update tasks on host
			for host, cpus in vmLayout.items():
				if host not in self.tasksOnHost:
					h={}
					self.tasksOnHost[host]=h
				else:
					h=self.tasksOnHost[host]
				
				h[taskName]=cpus
		
		self.lastRunningTasks=runningTasks
		
		if len(changes)>0:
			self.tasksStatusChanged.emit(changes)
	
	def setCheckPeriod(self, ms):
		if ms<0 and self.timerId is not None:
			self.killTimer(self.timerId)
		elif ms>0:
			self.timerId=self.startTimer(ms, Qt.VeryCoarseTimer)
	
	def timerEvent(self, te):
		self.poll()
		
	tasksStatusChanged=pyqtSignal(set)
	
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
	
	def isRunning(self, taskName):
		return True if taskName in self.status and self.status[taskName]['pid'] is not None else False
	
	def runningSince(self, taskName):
		return self.status[taskName]['startTime'] if taskName in self.status else None
	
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
		vl=self.vmLayout(taskName)
		return sum([cpucount for hname, cpucount in vl.items()])
	
	def allocatedHostNames(self):
		return list(self.tasksOnHost.keys())
	
	def hostLayout(self, hostName):
		if hostName in self.tasksOnHost:
			return self.tasksOnHost[hostName]
		else:
			return {}
	
