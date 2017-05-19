from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from delegates import QPComboBox
from table import *
from editbase import *
from values import optimizers
from fstools import fileInfo, formatPassedTime

from dumptools import dumpProject, getVariables, writeFiles, QPDumpError
from tasks import taskTitle, taskDumper

import shutil, os, os.path, datetime, subprocess, sys, signal

__all__ = [ 'QPEditTask' ]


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
		self.dm.addMapping(self.nameBox, 0, "text")
		self.dm.addMapping(self.descriptionBox, 1, "plainText")
		self.dm.toFirst()
		
		self.resultsStatus=QLabel("")
		self.runStatus=QLabel("")
		
		self.checkProject()
		
		self.timer=QTimer(self)
		self.timer.timeout.connect(self.checkProject)
		self.timer.start(1000)
		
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
		layout.addWidget(self.resultsStatus)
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
		
		# Register model/view pairs
		self.registerModelView(self.model, self.dm)
		
		# Handle dataChanged() signal from the model to notify parent about name change 
		self.model.dataChanged.connect(self.onDataChanged)
	
	@pyqtSlot(bool)
	def viewLog(self, checked):
		# Generate real path of log file
		name=self.data[0].strip()
		rp=os.path.realpath(os.path.join(name, name+".log"))
		
		# Request log file window
		self.requestAction.emit("open log", [rp])
	
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in task name
		if topLeft.column()<=0 and bottomRight.column()>=0:
			self.dataChanged.emit()
		
	@pyqtSlot()
	def checkProject(self):
		name=self.data[0].strip()
		
		running=False
		results=False
		
		# Check if task folder exists
		info=fileInfo(name)
		if info['type'] == 'dir':
			# Check if task is running
			info=fileInfo(os.path.join(name, "lock"))
			if info['type']=='file':
				running=True
			
			# Check if results are available
			infor=fileInfo(os.path.join(name, "results.por"))
			if infor['type']=='file':
				results=True
				
		if running:
			self.startButton.setEnabled(False)
			self.startMpiButton.setEnabled(False)
			self.stopButton.setEnabled(True)
			self.runStatus.setText(
				"Design task running since "+
				datetime.datetime.fromtimestamp(info['mtime']).strftime('%Y-%m-%d %H:%M:%S')+
				"\n (for "+formatPassedTime(info['mtime'])+").")
		else:
			self.startButton.setEnabled(True)
			self.startMpiButton.setEnabled(True)
			self.stopButton.setEnabled(False)
			self.runStatus.setText("Design task is not running.\n ")
		
		if results:
			self.resultsStatus.setText(
				"Results are available, last update "+
				datetime.datetime.fromtimestamp(infor['mtime']).strftime('%Y-%m-%d %H:%M:%S')+
				"\n ("+
				formatPassedTime(infor['mtime'])+
				" ago)."
			)
		else:
			self.resultsStatus.setText("No results found.\n ")
			
	
	@pyqtSlot(bool)
	def startMpi(self, checked):
		pass
	
	@pyqtSlot(bool)
	def start(self, checked):
		self.startTask()
		
	def startTask(self, processors=None):
		name=self.data[0].strip()
		
		# Disable start button
		self.startButton.setEnabled(False)
		self.startMpiButton.setEnabled(False)
		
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
				writeFiles(self.rootTreePath().data(), name)
			except QPDumpError as e:
				raise QPDumpError("Error copying files/folders.\n"+e.message)
			
			# Dump common part
			try:
				txtCommon, varDict = dumpProject(self.rootTreePath().data())
			except QPDumpError as e:
				raise QPDumpError("Error dumping problem description (common part).\n"+e.message)
				
			# Dump task part
			try:
				dumper=taskDumper[self.data[1]['type']]
				txtTask = dumper(self.rootTreePath().data(), self.data, varDict)
			except QPDumpError as e:
				raise QPDumpError("Error dumping problem description (task part).\n"+e.message)
			
			# Dump startup script
			
			# Write to file
			try:
				f=open(os.path.join(name, "runme.py"), "w")
				
				# Encoding
				f.write("# -*- coding: UTF-8 -*-\n")
				f.write("from pyopus.misc.debug import DbgSetup\n")
				f.write("DbgSetup(True, 1)\n")
				f.write("\n")
				
				# MPI disabled for now
				if processors is None:
					f.write("useMPI=False\n")
				else:
					f.write("useMPI=True\n")
					
				f.write("\n")
				f.write(txtCommon)
				f.write("\n")
				f.write(txtTask)
				f.write("\n")
				f.write("if __name__=='__main__':\n")
				
				# MPI preamble
				f.write("  if useMPI:\n")
				f.write("    from pyopus.parallel.mpi import MPI\n")
				f.write("    from pyopus.parallel.cooperative import cOS\n")
				f.write("\n")
				# TODO: cOS and MPI debug settings
				f.write("    cOS.setVM(MPI(mirrorMap=projData['mirrormap']))\n")
				f.write("\n")
				
				f.write("  from pyopus.gui.tasks import taskRunner\n\n")
				
				f.write("  runner=taskRunner[taskData['type']]\n")
				f.write("  runner(projData, taskData)\n")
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
			self.startMpiButton.setEnabled(True)
			self.log(e.message, isError=True)
			shutil.rmtree(name)
			self.log("Removing folder '"+name+"'.")
		
		# Spawn, wait for process or failure to start
		if dumpOK:
			p=subprocess.Popen([sys.executable, '-m', 'pyopus.gui.launcher', name, str(processors)])
				
			self.log("Task '"+name+"' started.")
		
		# Stop button will be enabled automatically when the run starts
	
	@pyqtSlot(bool)
	def stop(self, checked):
		name=self.data[0].strip()
		
		
		try:
			# Read lock file, get PID
			f=open(os.path.join(name, "lock"), "r")
			s=f.readline()
			f.close()
			
			pid=int(s)
			
		except:
			self.log("Lock file not found for task '"+name+"'. Terminate task manually.")
			return
	
		try:
			# Kill task
			os.kill(pid, signal.SIGTERM)
			
			self.log("Task '"+name+"' terminated.")
	
		except:
			self.log("Failed to kill task '"+name+"'. Terminate task and delete lock file manually.")
			return
		