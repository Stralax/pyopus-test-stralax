from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .delegates import QPComboBox
from .table import *
from .editbase import *
from .values import optimizers
from .fstools import *
from .tasksmonitor import *
from .dumptools import dumpProject, getVariables, writeFiles, QPDumpError
from .tasks import taskTitle, taskDumper
from .mpidump import *
from . import guiglobals 

import shutil, os, os.path, datetime, subprocess, sys, signal, json, platform, time

__all__ = [ 'QPEditTask' ]

from pprint import pprint

# Model of the head structure excluding data in tables
class QPTaskModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 2
	
	def rowCount(self, parent):
		return 1
	
	columnNames=[
		'name', 'description'
	]
	
	def headerData(self, ii, orientation, role):
		if orientation == Qt.Horizontal and role == Qt.DisplayRole:
			return self.columnNames[ii]
		elif orientation == Qt.Vertical and role == Qt.DisplayRole:
			return ii+1
		return None
	
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			col=index.column()
			if col==0:
				return self.data[0]
			elif col==1:
				return self.data[1]['description']
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col==0 and self.data[0]!=value:
			self.data[0]=value
		elif col==1 and self.data[1]['description']!=value:
			self.data[1]['description']=value
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable


class QPEditTask(QPEditBase):
	def __init__(self, treePath=None, logger=None, parent=None, *args):
		QPEditBase.__init__(self, treePath, logger, parent=parent, *args)
		
		self.nameBox=QLineEdit(self)
		self.descriptionBox=QPlainTextEdit(self)
		
		self.startButton=QPushButton("Start", self)
		self.startMpiButton=QPushButton("Start (MPI)", self)
		self.stopButton=QPushButton("Stop", self)
		self.logButton=QPushButton("View log", self)
		self.resultsButton=QPushButton("View results", self)
		
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPTaskModel(self.data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.nameBox, 0, b"text")
		self.dm.addMapping(self.descriptionBox, 1, b"plainText")
		self.dm.toFirst()
		
		self.runStatus=QLabel("")
		
		self.checkProject()
		
		self.timer=QTimer(self)
		self.timer.timeout.connect(self.checkProject)
		self.timer.start(500)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		layout.addWidget(QLabel(taskTitle[self.data[1]['type']], self))
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Task name", self))
		layout.addWidget(self.nameBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Description", self))
		layout.addWidget(self.descriptionBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(self.runStatus)
		layout.addSpacing(2*layout.spacing())
		hl=QHBoxLayout()
		hl.addWidget(self.startButton)
		hl.addWidget(self.startMpiButton)
		hl.addWidget(self.stopButton)
		hl.addWidget(self.logButton)
		hl.addWidget(self.resultsButton)
		hl.addStretch(1)
		layout.addLayout(hl)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		# layout.addStretch(1)
		self.setLayout(layout)
		
		self.startButton.clicked.connect(self.start)
		self.startMpiButton.clicked.connect(self.startMpi)
		self.stopButton.clicked.connect(self.stop)
		self.logButton.clicked.connect(self.viewLog)
		self.resultsButton.clicked.connect(self.viewResults)
		
		# Register model/view pairs
		self.registerModelView(self.model, self.dm)
		
		# Handle dataChanged() signal from the model to notify parent about name change 
		self.model.dataChanged.connect(self.onDataChanged)
		
		# Connect to tasks monitor 
		guiglobals.tasksMonitor.taskStatusChanged.connect(self.handleTaskStatusChanged)
		
		self.enableButtons()
		
	# Cleanup 
	def destroy(self):
		self.timer.stop()
		guiglobals.tasksMonitor.taskStatusChanged.disconnect(self.handleTaskStatusChanged)
	
	def enableButtons(self):
		state=guiglobals.tasksMonitor.state(self.data[0].strip())
		if state in ["error", "starting", "stopping"]:
			# Task on hold
			self.startButton.setEnabled(False)
			self.startMpiButton.setEnabled(False)
			self.stopButton.setEnabled(False)
		elif state in ["running"]:
			# Task can be stopped
			self.startButton.setEnabled(False)
			self.startMpiButton.setEnabled(False)
			self.stopButton.setEnabled(True)
		elif state in ["finished", "initial"]:
			# Task can be started
			self.startButton.setEnabled(True)
			self.startMpiButton.setEnabled(True)
			self.stopButton.setEnabled(False)
		else:
			# In other states task can start
			self.startButton.setEnabled(True)
			self.startMpiButton.setEnabled(True)
			self.stopButton.setEnabled(False)
			
	@pyqtSlot(str)
	def handleTaskOnHold(self, t):
		name=self.data[0].strip()
		if t==name:
			# Disable buttons
			self.startButton.setEnabled(False)
			self.startMpiButton.setEnabled(False)
			self.stopButton.setEnabled(False)
	
	@pyqtSlot(str)
	def handleTaskCanStart(self, t):
		name=self.data[0].strip()
		if t==name:
			# Enable start, disable stop
			self.startButton.setEnabled(True)
			self.startMpiButton.setEnabled(True)
			self.stopButton.setEnabled(False)
	
	@pyqtSlot(str)
	def handleTaskCanStop(self, t):
		name=self.data[0].strip()
		if t==name:
			# Enable stop, disable start
			self.startButton.setEnabled(False)
			self.startMpiButton.setEnabled(False)
			self.stopButton.setEnabled(True)
	
	@pyqtSlot(str)
	def handleTaskStatusChanged(self, t):
		name=self.data[0].strip()
		if t==name:
			# Update task status display 
			self.checkProject()
			
			# Write to log window
			state=guiglobals.tasksMonitor.state(name)
			if state=="running":
				self.log("Task '"+name+"' started.")
			elif state=="finished":
				if guiglobals.tasksMonitor.exitStatus(name)==0:
					self.log("Task '"+name+"' finished.")
				else:
					self.log("Task '"+name+"' was interrupted.")
					
			self.enableButtons()
		
	@pyqtSlot(bool)
	def viewLog(self, checked):
		# Generate real path of log file
		name=self.data[0].strip()
		rp=os.path.realpath(os.path.join(name, name+".log"))
		
		# Request log file window
		self.requestAction.emit("open log", [rp])
	
	@pyqtSlot(bool)
	def viewResults(self, checked):
		# Generate real path of log file
		name=self.data[0].strip()
		rp=os.path.realpath(os.path.join(name, name+".sqlite"))
		
		# Request log file window
		self.requestAction.emit("open results", [rp])
	
	# @pyqtSlot(QModelIndex, QModelIndex, list) # Requires QVector instead of list. Just do not specify types. 
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in task name
		if topLeft.column()<=0 and bottomRight.column()>=0:
			self.dataChanged.emit()
		
	@pyqtSlot()
	def checkProject(self):
		name=self.data[0].strip()
		
		# Status text
		state=guiglobals.tasksMonitor.state(name)
		if state is None:
			self.runStatus.setText("Design task is not running.\n")
		elif state=='running':
			runningSince=guiglobals.tasksMonitor.runningSince(name)
			ncpu=guiglobals.tasksMonitor.taskCPUCount(name)
			if ncpu>1:
				txt="Design task running with %d parallel processes\n" % ncpu
			else:
				txt="Design task running with one process\n"
			self.runStatus.setText(
				txt+"since "+
				datetime.datetime.fromtimestamp(runningSince).strftime('%Y-%m-%d %H:%M:%S')+
				", runtime "+formatPassedTime(runningSince)+".")
		elif state=='stopping':
			self.runStatus.setText("Design task is being stopped.\n")
		elif state=='starting':
			self.runStatus.setText("Design task is starting.\n")
		elif state=='finished':
			if guiglobals.tasksMonitor.exitStatus(name)==0:
				self.runStatus.setText("Design task finished.\n")
			else:
				self.runStatus.setText("Design task was interrupted.\n")
		else:
			self.runStatus.setText(
				"Error reading task status.\n"+
				"Kill task manually and delete "+os.path.join(name, "lock.*")+" files.")
			
	@pyqtSlot(bool)
	def startMpi(self, checked):
		self.startTask(True)
	
	@pyqtSlot(bool)
	def start(self, checked):
		self.startTask()
		
	def startTask(self, mpi=False):
		name=self.data[0].strip()
		dumpOK=False
		
		try:
			# Check if subfolder exists
			info=fileInfo(name)
			
			if info['type'] is not None:
				# Exists
				confirmed=False
				if info['type']=='dir':
					# Folder
					if (
						QMessageBox.question(
							None, 
							"Folder exists, confirm delete", 
							"Folder '"+name+"' exists. By proceeding you will delete it along with all the results it contains. \nAre you sure?", 
							QMessageBox.Yes|QMessageBox.No
						) == QMessageBox.Yes
					):
						confirmed=True
				else:
					# File
					if (
						QMessageBox.question(
							None, 
							"File exists, confirm delete", 
							"File '"+name+"' exists. By proceeding you will delete it. \nAre you sure?", 
							QMessageBox.Yes|QMessageBox.No
						) == QMessageBox.Yes
					):
						confirmed=True
				
				if not confirmed:
					self.startButton.setEnabled(True)
					self.startMpiButton.setEnabled(guiglobals.mpiSupported)
					return
				
				self.log("\nPreparing folder and files for running task '"+name+"'.")
				
				# Remove it
				try:
					self.log("Removing folder/file '"+name+"'.")
			
					if info['type']=='dir':
						shutil.rmtree(name)
					else:
						os.remove(name)
				except Exception:
					raise QPDumpError("Failed to remove file/folder '"+name+"'.")
			
			self.log("Dumping data.")
			
			# Create folder 
			try:
				os.makedirs(name)
			except Exception:
				raise QPDumpError("Failed to create folder '"+name+"'.")
				
			# Copy files
			try:
				writeFiles(self.rootData, name)
			except QPDumpError as e:
				raise QPDumpError("Error copying files/folders.\n"+str(e))
			
			# Dump common part
			try:
				txtCommon, varDict = dumpProject(self.rootData)
			except QPDumpError as e:
				raise QPDumpError("Error dumping problem description (common part).\n"+str(e))
				
			# Dump task part
			try:
				dumper=taskDumper[self.data[1]['type']]
				txtTask = dumper(self.rootData, self.data, varDict)
			except QPDumpError as e:
				raise QPDumpError("Error dumping problem description (task part).\n"+str(e))
			
			# Prepare MPI part
			if mpi:
				# MPI settings from task
				try:
					txtMPI = dumpMPI(self.rootData, self.data, varDict)
				except QPDumpError as e:
					raise QPDumpError("Error dumping MPI setup (task part).\n"+str(e))
			
				# Prepare VM layout
				try:
					vmLayout=generateVMLayout(self.data)
				except QPDumpError as e:
					raise QPDumpError("Error generating tasks layout.\n"+str(e))
				
				# Prepare hosts file
				try:
					hostsFileTxt=dumpHostsFile(vmLayout)
				except QPDumpError as e:
					raise QPDumpError("Failed to generate hosts file.\n"+str(e))
				
			# Write to files
			if mpi:
				try:
					with open(os.path.join(name, "vmlayout"), "w") as f:
						f.write(json.dumps(vmLayout))
				except Exception:
					raise
					raise QPDumpError("Failed to write vmlayout file for task '"+name+"'.")
				
				try:
					with open(os.path.join(name, "hosts"), "w") as f:
						f.write(hostsFileTxt)
				except Exception:
					raise QPDumpError("Failed to write hosts file for task '"+name+"'.")
			
			try:
				with open(os.path.join(name, "runme.py"), "w") as f:
					# Encoding
					f.write("# -*- coding: UTF-8 -*-\n")
					f.write("import sys, traceback\n")
					f.write("from pyopus.misc.debug import DbgSetup, DbgMsgOut\n")
					f.write("DbgSetup(True, 1)\n")
					f.write("\n")
					
					# MPI disabled for now
					if not mpi:
						f.write("useMPI=False\n")
					else:
						f.write("useMPI=True\n")
						f.write(txtMPI+"\n")
						
					f.write("\n")
					f.write(txtCommon)
					f.write("\n")
					f.write(txtTask)
					f.write("\n")
					f.write("if __name__=='__main__':\n")
					
					# Random seed 0 for default random generator
					f.write("  import numpy as np\n")
					f.write("  np.random.seed(0)\n")
					f.write("\n")
					
					# MPI preamble
					f.write("  if useMPI:\n")
					f.write("    from pyopus.parallel.mpi import MPI\n")
					f.write("    from pyopus.parallel.cooperative import cOS\n")
					f.write("\n")
					f.write("    cOS.setDebug(mpiData['cosdebug'])\n")
					f.write("    if mpiData['mirror']:\n")
					f.write("      vm=MPI(mirrorMap=projData['mirrormap'], persistentStorage=mpiData['persistent'], debug=mpiData['vmdebug'])\n")
					f.write("    else:\n")
					f.write("      vm=MPI(debug=mpiData['vmdebug'])\n")
					f.write("    cOS.setVM(vm)\n")
					f.write("\n")
					f.write("    DbgMsgOut('VM', 'Process IDs:')\n")
					f.write("    hosts=MPI.vmStatus['hosts']\n")
					f.write("    slots=MPI.vmStatus['slots']\n")
					f.write("    for host in hosts.keys():\n")
					f.write("      DbgMsgOut('VM', '  '+host)\n")
					f.write("      for slot in hosts[host]['slots']:\n")
					f.write("        DbgMsgOut('VM', '    slot %d: pid=0x%x (%d)' % (slot, slots[slot]['pid'], slots[slot]['pid']))\n")
					f.write("\n")
					
					# SQLite database
					f.write("  from pyopus.misc.sqlite import SQLiteDatabase\n")
					f.write("  sqld=SQLiteDatabase(taskData['name']+'.sqlite')\n")
					f.write("\n")
					
					# Start task
					f.write("  from pyopus.gui.tasks import taskRunner\n\n")
					f.write("  try:\n")
					f.write("    runner=taskRunner[taskData['type']]\n")
					f.write("    runner(projData, taskData, sqld)\n")
					f.write("  except Exception as e:\n")
					f.write("    DbgMsgOut('TASK', 'Task terminated due to exception.')\n")
					f.write("    DbgMsgOut('TASK', traceback.format_exc())\n")
					f.write("    sys.exit(1)\n")
					f.write("\n")
					
					# MPI finalize
					f.write("  if useMPI:\n")
					f.write("    cOS.finalize()\n")
					
					f.close()
				
				dumpOK=True
				
			except Exception:
				raise QPDumpError("Failed to write startup script for task '"+name+"'.")
			
		except QPDumpError as e:
			# Enable start button again (we failed)
			self.startButton.setEnabled(True)
			self.startMpiButton.setEnabled(guiglobals.mpiSupported)
			self.log(str(e), isError=True)
			shutil.rmtree(name)
			self.log("Removing folder '"+name+"'.")
		
		# Spawn, wait for process or failure to start
		if dumpOK:
			# Dump OK, write to lock.request to indicate start of launch process
			with open(os.path.join(name, "lock.request"), "w") as fl:
				fl.write("%.1f starting\n" % (time.time()))
			
			guiglobals.tasksMonitor.poll([name])
			
			# Start pyopus.gui.launcher module with task name and optional number of processors
			argList=[sys.executable, '-m', 'pyopus.gui.launcher', name]
			if mpi:
				nprocStr=str(self.data[1]['mpi']['processors']).strip()
				argList+=[nprocStr]
			
				self.log("Task '"+name+"' starting in MPI mode with %s processes." % nprocStr)
			else:
				self.log("Task '"+name+"' starting in single process mode.")
		
			daemonLaunch(argList)
		
		# Stop button will be enabled automatically when the run starts
	
	@pyqtSlot(bool)
	def stop(self, checked):
		name=self.data[0].strip()
		
		# Disable stop button
		self.stopButton.setEnabled(False)
		
		# Write to lock.request to indicate that task is being stopped
		with open(os.path.join(name, "lock.request"), "a") as fl:
			fl.write("%.1f stopping\n" % (time.time()))
		
		self.log("Stopping task '"+name+"'.")
		
		guiglobals.tasksMonitor.poll([name])
		
		try:
			guiglobals.tasksMonitor.killTask(name)
		except QPTasksMonitorError as e:
			self.stopButton.setEnabled(True)
			self.log("Failed to terminate task '"+name+"'. Terminate and delete lock.* files manually.", isError=True)
		
		
