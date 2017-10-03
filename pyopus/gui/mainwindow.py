# Under windows 7, copy /Python27/Lib/site-packages/PyQt5/libEGL.dll to /Windows/System32
# Without this the gui won't start

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .values import version
from .logview import *
from .resview import *
from .logger import *
from .hostseditor import *
from .treeedit import *
from .values import blankProject
from .fstools import *
from .tasksmonitor import *
from . import guiglobals
from ..misc.identify import revision

from .treeitems import QPTreeItemProjectRoot, QPTreeItemTasksRoot

from copy import deepcopy
import json, os, os.path

class QPTabWidget(QTabWidget):
	def __init__(self, parent=None):
		QTabWidget.__init__(self, parent)
	
	
class QPMainWindow(QMainWindow):
	def __init__(self, parent=None, *args):
		QMainWindow.__init__(self, parent, *args)
		self.filename=None
		self.data=None
		
		# Create task monitor
		guiglobals.tasksMonitor=QPTasksMonitor(self)
		guiglobals.tasksMonitor.setCheckPeriod(2000)
		guiglobals.tasksMonitor.taskStarted.connect(self.onTaskStarted)
		guiglobals.tasksMonitor.taskStopped.connect(self.onTaskStopped)
		
		# Create splitter 
		self.splitter=QSplitter(Qt.Vertical, parent=self)
		
		# Create logger 
		self.loggerWidget=QPLogger(self)
			
		# Create tab widget
		self.tabWidget=QTabWidget()
		self.tabWidget.setMovable(True)
		self.tabWidget.setTabsClosable(True)
		
		self.tabWidget.tabCloseRequested.connect(self.handleTabCloseRequest)
		self.tabWidget.tabBarClicked.connect(self.onTabBarClicked)
		
		# Create project widget 
		self.projectWidget=QPTreeEdit(parent=self)
		self.projectWidget.setLoggerWidget(self.loggerWidget)
		self.projectWidget.projectChanged.connect(self.handleProjectChange)
		
		self.projectWidget.requestAction.connect(self.handleRequestAction)
		
		# Create tasks widget
		self.tasksWidget=QPTreeEdit(parent=self)
		self.tasksWidget.setLoggerWidget(self.loggerWidget)
		self.tasksWidget.projectChanged.connect(self.handleProjectChange)
		
		self.tasksWidget.requestAction.connect(self.handleRequestAction)
		
		# Clear project changed flas
		self.clearProjectChanged()
		
		# Populate tabs
		projI=self.tabWidget.addTab(self.projectWidget, QIcon(":resources/project.png"), "Project")
		taskI=self.tabWidget.addTab(self.tasksWidget, QIcon(":resources/design.png"), "Design Tasks")
		
		# TODO: load window layout from ini file
		
		#  No close button for project and tasks tabs
		self.tabWidget.tabBar().setTabButton(projI, QTabBar.RightSide, None)
		self.tabWidget.tabBar().setTabButton(taskI, QTabBar.RightSide, None)
							  
		# Populate splitter
		self.splitter.addWidget(self.tabWidget)
		self.splitter.addWidget(self.loggerWidget)
		
		# Set central widget
		self.setCentralWidget(self.splitter)
		
		# Create actions
		self.createActions()
		
		# Load GUI config
		self.readGUIConfig()
		
		# self.viewHosts()
		
	def createActions(self):
		self.fileMenu=self.menuBar().addMenu("&File")
		
		newAction=QAction("&New", self)
		newAction.setShortcuts(QKeySequence.New)
		newAction.setStatusTip("Create a new project")
		newAction.triggered.connect(self.newProject)
		self.fileMenu.addAction(newAction)
		
		openAction=QAction("&Open", self)
		openAction.setShortcuts(QKeySequence.Open)
		openAction.setStatusTip("Open an existing project")
		openAction.triggered.connect(self.openFile)
		self.fileMenu.addAction(openAction)
		
		self.saveAction=QAction("&Save", self)
		self.saveAction.setShortcuts(QKeySequence.Save)
		self.saveAction.setStatusTip("Save project")
		self.saveAction.triggered.connect(self.save)
		self.fileMenu.addAction(self.saveAction)
		
		saveasAction=QAction("Save &As...", self)
		saveasAction.setStatusTip("Save project under a new name")
		saveasAction.triggered.connect(self.saveAs)
		self.fileMenu.addAction(saveasAction)
		
		self.fileMenu.addSeparator()
		
		exitAction=QAction("E&xit", self)
		exitAction.triggered.connect(self.close)
		self.fileMenu.addAction(exitAction)
		
		
		self.viewMenu=self.menuBar().addMenu("&View")
		
		viewProjectAction=QAction("Project", self)
		viewProjectAction.setStatusTip("View project")
		viewProjectAction.triggered.connect(self.viewProject)
		self.viewMenu.addAction(viewProjectAction)
		
		viewTasksAction=QAction("Design tasks", self)
		viewTasksAction.setStatusTip("View design tasks")
		viewTasksAction.triggered.connect(self.viewTasks)
		self.viewMenu.addAction(viewTasksAction)
		
		viewHostsAction=QAction("MPI hosts", self)
		viewHostsAction.setStatusTip("View MPI hosts")
		viewHostsAction.triggered.connect(self.viewHosts)
		self.viewMenu.addAction(viewHostsAction)
		
		self.viewMenu.addSeparator()
		
		clearLogAction=QAction("Clear GUI messages", self)
		clearLogAction.setStatusTip("Clear GUI messages")
		clearLogAction.triggered.connect(self.clearLog)
		self.viewMenu.addAction(clearLogAction)
		
		self.menuBar().addSeparator()
		self.helpMenu=self.menuBar().addMenu("&Help")
		
		aboutAction=QAction("About PyOPUS GUI", self)
		aboutAction.setStatusTip("Show the application's About box")
		aboutAction.triggered.connect(self.about)
		self.helpMenu.addAction(aboutAction)
	
	@pyqtSlot(str)
	def onTaskStarted(self, name):
		self.log("Task '%s' started." % name)
	
	@pyqtSlot(str)
	def onTaskStopped(self, name):
		self.log("Task '%s' stopped." % name)
		
	@pyqtSlot(int)
	def onTabBarClicked(self, ndx):
		# Force commit of current tab before a tab is switched or closed
		atNdx=self.tabWidget.currentIndex()
		if atNdx>=0:
			self.tabWidget.widget(atNdx).forceCommit()
		
	def clearProjectChanged(self):
		self.setWindowModified(False)
		# Do not disable save. If due to a bug the window modified flag is not set, Ctrl+S won't work. 
		# self.saveAction.setEnabled(False)
	
	@pyqtSlot(str, object)
	def handleRequestAction(self, action, args):
		if action=="open log":
			self.logTab(args[0])
		if action=="open results":
			self.resultsTab(args[0])
	
	def logTab(self, realPath):
		# Extract file name
		base, fileName = os.path.split(realPath)
		
		# Find tab
		tabI=self.findLogTab(realPath)
		
		if tabI<0:
			tabI=self.tabWidget.addTab(
				QPLogViewer(realPath, parent=self), QIcon(":resources/log.png"), fileName
			)
		
		# Activate tab
		self.tabWidget.setCurrentIndex(tabI)
	
	def resultsTab(self, realPath):
		# Extract file name
		base, fileName = os.path.split(realPath)
		
		# Find tab
		tabI=self.findResultsTab(realPath)
		
		if tabI<0:
			tabI=self.tabWidget.addTab(
				QPResultsViewer(realPath, parent=self), QIcon(":resources/results.png"), fileName
			)
		
		# Activate tab
		self.tabWidget.setCurrentIndex(tabI)
		
	def findLogTab(self, realPath):
		# Scan all tabs
		for ii in range(self.tabWidget.count()):
			w=self.tabWidget.widget(ii)
			if type(w) is QPLogViewer and w.realPath==realPath:
				return ii
		
		return -1
	
	def findResultsTab(self, realPath):
		# Scan all tabs
		for ii in range(self.tabWidget.count()):
			w=self.tabWidget.widget(ii)
			if type(w) is QPResultsViewer and w.realPath==realPath:
				return ii
		
		return -1
	
	def closeAllTabs(self):
		for ii in range(self.tabWidget.count()-1,-1,-1):
			w=self.tabWidget.widget(ii)
			if not type(w) is QPTreeEdit:
				self.handleTabCloseRequest(ii)
	
	def resetTabs(self):
		self.closeAllTabs()
		if self.tabWidget.widget(0) == self.tasksWidget:
			self.tabWidget.tabBar().moveTab(0, 1)
		self.tabWidget.setCurrentIndex(0)
		
	@pyqtSlot(int)
	def handleTabCloseRequest(self, ndx):
		w=self.tabWidget.widget(ndx)
		w.destroy()
		self.tabWidget.removeTab(ndx)
	
	# TODO: log close all
	
	# Save GUI config to local folder as pyopusGUI.config
	def writeGUIConfig(self):
		try:
			p=os.path.realpath("pyopusgui.config")
			with open(p, "w") as f:
				guidata={
					'version': version, 
					'hosts': guiglobals.hosts
				}
				f.write(json.dumps(guidata))
		except:
			self.log("Failed to save GUI config to %s." % p, isError=True)
	
	def readGUIConfig(self):
		try:
			p=os.path.realpath("pyopusgui.config")
			with open(p, "r") as f:
				txt=f.read()
				guidata=json.loads(txt)
				if guidata['version']!=version:
					self.log("Version mismatch in '%s'. Using defaults." % p, isError=True)
				else:
					guiglobals.hosts=guidata['hosts']
					guiglobals.tasksMonitor.poll()
					self.log("GUI config loaded from '%s'." % p)
		except:
			self.log("Failed to load '%s'. Using defaults." % p)
	
	@pyqtSlot()
	def handleProjectChange(self):
		self.setWindowModified(True)
		# Do not disable save. If due to a bug the window modified flag is not set, Ctrl+S won't work. 
		# self.saveAction.setEnabled(True)
	
	def findWidget(self, widget):
		for ii in range(self.tabWidget.count()):
			w=self.tabWidget.widget(ii)
			if w is widget:
				return ii
		return None
	
	def findWidgetByType(self, widgetType):
		for ii in range(self.tabWidget.count()):
			w=self.tabWidget.widget(ii)
			if type(w) is widgetType:
				return ii
		return None
	
	@pyqtSlot()
	def viewProject(self):
		# This one cannot be closed
		ii=self.findWidget(self.projectWidget)
		self.tabWidget.setCurrentIndex(ii)
				
	@pyqtSlot()
	def viewTasks(self):
		# This one cannot be closed
		ii=self.findWidget(self.tasksWidget)
		self.tabWidget.setCurrentIndex(ii)
		
	@pyqtSlot()
	def viewHosts(self):
		ii=self.findWidgetByType(QPHostsEditor)
		if ii is None:
			ii=self.tabWidget.addTab(
				QPHostsEditor(self),
				QIcon(":resources/hosts.png"), "MPI hosts"
			)
		self.tabWidget.setCurrentIndex(ii)
	
	# Assume data is OK, overwrite current project
	def setProject(self, data, fileName):
		self.resetTabs()
		
		self.data=data
		self.filename=fileName
		
		guiglobals.tasksMonitor.setProject(data)
		
		self.projectWidget.setRootItem(QPTreeItemProjectRoot("Project", data, data))
		self.tasksWidget.setRootItem(QPTreeItemTasksRoot(data['tasks'], data))
		
		self.updateTitle()
		
		# Project is no longer modified
		self.clearProjectChanged()
			
		# Force poll in tasks monitor
		guiglobals.tasksMonitor.poll()
	
	@pyqtSlot()
	def clearLog(self):
		self.loggerWidget.clear()
	
	@pyqtSlot()
	def newProject(self):
		if self.maybeSave():
			self.data=deepcopy(blankProject)
			self.setProject(self.data, None)
				
			self.log("Started a new blank project.")
			self.logCwd()
		
	def logCwd(self):
		self.log("Current folder is '"+os.getcwd()+"'.")
		
	@pyqtSlot()
	def save(self):
		if (self.filename is None): 
			return self.saveAs()
		else:
			return self.saveFile(self.filename)
		
	@pyqtSlot()
	def saveAs(self):
		dialog=QFileDialog(self)
		dialog.setWindowModality(Qt.WindowModal);
		dialog.setAcceptMode(QFileDialog.AcceptSave);
		dialog.setDirectory(os.getcwd())
		dialog.setNameFilters([
			"Project files (*.pog)", 
			"All files (*)"
		])
		if (dialog.exec_() != QDialog.Accepted):
			return False
		
		txt=dialog.selectedFiles()[0]
		
		# Force extension *.pog
		l=txt.split(".")
		if len(l)<2 or l[-1]!="pog":
			txt+=".pog"
		
		return self.saveFile(txt);
	
	# Save data in file 'name' regardless of the state of the project 
	def saveFile(self, name):
		# Force commit the data in the project
		self.projectWidget.forceCommit()
		
		try:
			p=os.path.expanduser(name)
			p=os.path.abspath(p)
			fpath, fname = os.path.split(p)
			
			with open(p, "w+") as f:
				f.write(json.dumps(self.data, indent=2))
			
			self.filename=fname
			self.updateTitle()
			
			self.log("Saved file '"+fname+"'.")
			
			# Set working folder
			if fpath!=os.getcwd():
				os.chdir(fpath)			
				# Display current folder message only if current folder is changed
				self.logCwd()
			
			# Project is no longer modified
			self.clearProjectChanged()
			
			# Force poll in tasks monitor
			guiglobals.tasksMonitor.poll()
			
			return True
		except:
			self.log("Failed to save file '"+name+"'.", isError=True)
			return False
	
	def maybeSave(self):
		if not self.isWindowModified():
			return True
		
		ret=QMessageBox.warning(
			self, "Save changes?", 
			"The project has been modified.\n"+
			"Do you want to save your changes?", 
			QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel
		)
		if ret==QMessageBox.Save:
			return self.save()
		elif ret==QMessageBox.Cancel:
			return False
		else:
			return True
	
	def updateTitle(self):
		displayName="Untitled" if self.filename is None else self.filename
		self.setWindowTitle(displayName+"[*] \u2014 PyOPUS GUI")
	
	@pyqtSlot()
	def openFile(self):
		if self.maybeSave():
			dialog=QFileDialog(self)
			dialog.setWindowModality(Qt.WindowModal);
			dialog.setAcceptMode(QFileDialog.AcceptOpen);
			dialog.setDirectory(os.getcwd())
			dialog.setNameFilters([
				"All PyOPUS GUI files (*.pog *.log *.sqlite)", 
				"Project files (*.pog)", 
				"Log files (*.log)", 
				"Result files (*.sqlite)", 
				"All files (*)"
			])
			if (dialog.exec_() != QDialog.Accepted):
				return
			
			name=dialog.selectedFiles()[0]
			if len(name)>0:
				if name[-4:]==".pog":
					self.loadFile(name)
				elif name[-4:]==".log":
					rp=os.path.realpath(name)
					self.logTab(rp)
				elif name[-7:]==".sqlite":
					rp=os.path.realpath(name)
					self.resultsTab(rp)
				else:
					fn=os.path.split(name)[-1]
					QMessageBox.information(self, "Cannot open file", "Don't know how to open '"+fn+"'.")
		
	# Load data from file 'name' regardless of the state of the project
	def loadFile(self, name, forceLogCWD=False):
		try:
			p=os.path.expanduser(name)
			p=os.path.abspath(p)
			fpath, fname = os.path.split(p)
			with open(p, "r") as f:
				jtxt=f.read()
			data=json.loads(jtxt)
		except:
			self.log("Failed to open file '"+name+"'.", isError=True)
			return False
		
		try:
			fv=data['info']['version']
		except:
			self.log("Bad file format. Keeping old project.", isError=True)
			return False
		
		# In future versions importing of old project files must be implemented here
		if fv!="1.0":
			self.log("Don't know how to read file format "+fv+".", isError=True)
			self.log("Newer version of the GUI is required for opening '"+fname+"'.", isError=True)
			return False
		
		# Set working folder
		if fpath!=os.getcwd() or forceLogCWD:
			os.chdir(fpath)
			
		self.setProject(data, fname)
		
		self.log("Opened file '"+fname+"'.")
		
		# Display current folder always after open
		self.logCwd()
		
		return True
		
	def closeEvent(self, e):
		if self.maybeSave():
			self.writeGUIConfig()
			self.closeAllTabs()
			self.projectWidget.destroy()
			self.tasksWidget.destroy()
			e.accept()
		else:
			e.ignore()
		
	@pyqtSlot()
	def about(self):
		QMessageBox.information(
			self, "About PyOPUS GUI",
			"<p>This is <b>PyOPUS GUI</b></p>"
			"<p>Version 1.0, revision "+str(revision)+"</p>"+
			"<p>(c)2017 EDA Lab FE Uni-LJ</p>"
		);
	
	def log(self, txt, isError=False, asHtml=True):
		self.loggerWidget.log(txt, isError, asHtml)

def diagnoseSimulators():
	from ..simulator import simulatorClass
	from .values import simulators

	txt=""
	found=False
	for name, key in simulators:
		cls=simulatorClass(key)
		simPath=cls.findSimulator()
		if simPath is not None:
			txt+="Found local simulator "+name+": "+simPath+"\n"
			found=True
	if not found:
		txt+="No local simulator found.\n"
	
	return txt

def diagnoseVM():
	from ..parallel import base
	
	txt="Local machine's VM mirrored storage:\n"
	ii=1
	for name in base.ParallelMirroredStorage:
		txt+="-- %d: %s\n" % (ii, name)
		ii+=1
	txt+="Local machine's VM local storage: "+base.ParallelLocalStorage+"\n"
	
	return txt

def main():
	import sip 
	import sys
	import platform
	from . import resources
	
	sip.setdestroyonexit(False)
	
	if platform.platform().startswith('Windows'):
		import ctypes
		myappid = 'feunilj.pyopus.gui.1' # arbitrary string
		ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
	
	app = QApplication(sys.argv)
	
	w=QPMainWindow()
	icon=QIcon()
	icon.addFile(":resources/gui.png")
	icon.addFile(":resources/gui24.png")
	icon.addFile(":resources/gui32.png")
	icon.addFile(":resources/gui48.png")
	icon.addFile(":resources/gui256.png")
	w.setWindowIcon(icon)
	
	w.log(diagnoseSimulators())
	w.log(diagnoseVM())
	w.log("Using PyOPUS GUI file format version 1.0.")
	
	# Open file / create empty project
	if len(sys.argv)>1:
		# Force output of cwd
		if not w.loadFile(sys.argv[1], True):
			# On failure start with a blank project
			w.newProject()
	else:
		# Blank project
		w.newProject()
	
	w.log("Welcome to PyOPUS GUI.")
	
	w.show()
	w.resize(QSize(800, 600))
	app.exec_()
	
	return 0

if __name__=='__main__':
	main()
	
