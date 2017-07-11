from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..misc.sqlite import *
from .restree import *
from .restext import *
from .style import styleWidget

import os, platform, datetime

__all__ = [ "QPResultsViewer" ]


# TODO: unify with logview (common part - file monitoring, filename and time display)

class QPResultsViewer(QWidget):
	def __init__(self, fileName, parent=None):
		QWidget.__init__(self, parent)
		
		self.fileName=fileName
		self.realPath=os.path.realpath(fileName)
		self.db=SQLiteDatabase(self.realPath)
		self.uuid=None
		self.t0=None
		
		self.waitingMode=True
		
		if platform.platform().startswith('Windows'):
			# Under Windows use polling because QFileSystemWatcher does not work
			self.pollWatcher=True
		else:
			self.pollWatcher=False
		
		self.timer=QTimer(self)
		self.timer.timeout.connect(self.checkFileTimeout)
		
		self.fw=QFileSystemWatcher(self)
		self.fw.fileChanged.connect(self.checkFile)
		
		self.fileWidget=QLineEdit(self)
		self.fileWidget.setReadOnly(True)
		self.fileWidget.setText(self.realPath)
		
		self.timeWidget=QPAdaptiveLineEdit(self)
		self.timeWidget.setReadOnly(True)
		self.timeWidget.setText("-")
		
		self.fileWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
		self.timeWidget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Maximum)
		
		self.tree=QPResultsTree(self.realPath, self)
		
		self.viewScroller=QScrollArea(parent=self)
		self.viewScroller.setWidgetResizable(True)
		# self.viewScroller.setFrameStyle(QFrame.Box)
				
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		self.splitter.addWidget(self.tree)
		self.splitter.addWidget(self.viewScroller)
		
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)
		self.splitter.setStretchFactor(0, 0)
		self.splitter.setStretchFactor(1, 1)
		
		
		h1=QHBoxLayout()
		h1.addWidget(QLabel("File", self))
		h1.addWidget(self.fileWidget)
		h1.addWidget(self.timeWidget)
		
		h=QHBoxLayout()
		h.setSpacing(0)
		h.addWidget(self.splitter)
		
		v=QVBoxLayout(self)
		v.addLayout(h1)
		v.addLayout(h)
		
		self.setLayout(v)
		
		self.tree.newDisplay.connect(self.showResults)
		
		self.checkFile()
		
		if self.pollWatcher:
			self.waitingModeEnable(True)
			
	# Cleanup
	def destroy(self):
		if self.waitingMode:
			self.timer.stop()
		else:
			self.fw.removePath(self.realPath)
			
	# Force commit
	def forceCommit(self):
		pass
		
	def waitingModeEnable(self, flag):
		if flag:
			st=self.fw.removePath(self.realPath)
			self.waitingMode=True
			self.timer.start(1000)
		else:
			self.timer.stop()
			self.waitingMode=False
			st=self.fw.addPath(self.realPath)
			
	
	@pyqtSlot(int, str)
	def showResults(self, resId, aspect):
		self.viewScroller.takeWidget()
		if resId>=0:
			w=QPTextResults(self.realPath, resId, aspect, self.t0, self.viewScroller)
			self.viewScroller.setWidget(w)
			# styleWidget(self.tree, ["error"])
			
	@pyqtSlot()
	def checkFileTimeout(self):
		self.checkFile()
	
	@pyqtSlot(str)
	def checkFile(self, dummyPath=None):
		try:
			# Get uuid from record 0 (root)
			rec=self.db.get(0)
			uuid=rec.payload.uuid
			self.t0=rec.timestamp
			if uuid!=self.uuid:
				# Rebuild
				self.tree.clearTree()
				self.uuid=uuid
				self.tree.update()
				self.tree.expandToDepth(1)
			else:
				# Update
				self.tree.update()
				self.tree.expandToDepth(1)
			
			styleWidget(self.tree, [])
			
			self.timeWidget.setText(
				datetime.datetime.fromtimestamp(
					rec.timestamp
				).strftime("%Y-%m-%d %H:%M:%S")
			)
			
			if self.waitingMode:
				if not self.pollWatcher:
					self.waitingModeEnable(False)
		except:
			# Failed to get uuid, color red
			styleWidget(self.tree, ["error"])
			
			self.timeWidget.setText("-")
			
			self.waitingModeEnable(True)
		
		
		

if __name__=="__main__":
	from pprint import pprint
	import sip 
	import sys
	
	sip.setdestroyonexit(True)
	
	app = QApplication(sys.argv)
	
	w=QPResultsViewer(sys.argv[1])
	
	w.resize(QSize(800, 600))
	w.show()
	app.exec_()
	
	
