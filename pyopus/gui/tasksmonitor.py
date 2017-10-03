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
		self.status={}
		self.timerId=None
		self.setProject(data)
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
	
