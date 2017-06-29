# -*- coding: UTF-8 -*-

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .style import styleWidget
from .logscan import QPLogIndex, QPLogIndexError

import datetime, os, platform

__all__ = [ 'QPLogViewer' ]


class QPPlainTextEdit(QPlainTextEdit):
	def __init__(self, parent=None):
		QPlainTextEdit.__init__(self, parent)
		self.setFrameStyle(QFrame.NoFrame)
		
	def resizeEvent(self, e):
		# Size is the new size of the text area excluding scrollbars
		s=e.size()
		
		self.resized.emit(s.width(), s.height())
		QPlainTextEdit.resizeEvent(self, e)
	
	def visibleRows(self):
		topOffset=self.contentOffset().y()
		marg=self.contentsMargins()
		# print topOffset, marg.top(), marg.bottom()
		
		# Compute row-to-row spacing
		fm=self.fontMetrics()
		
		# Line height, method 1
		#h1=fm.lineSpacing()+1 # +1 pixel extra line spacing
		#print "h1:", h1
		
		# Line height, method 2
		h1=fm.height() 
		#print "h1:", h1
		
		# Line height, method 3
		#i1=fm.size(0, u"Atfgjpqy12345\nAtfgjpqy12345").height()
		#i2=fm.size(0, u"Atfgjpqy12345\nAtfgjpqy12345\nAtfgjpqy12345").height()
		#h1=i2-i1
		#print "h1:", i1, i2, h1
		
		#print self.height(), "-", topOffset, self.horizontalScrollBar().height(), marg.top(), marg.bottom()
		ht=self.height()-topOffset-self.horizontalScrollBar().height()-marg.top()-marg.bottom()
		
		return int(ht/h1)
		
	def wheelEvent(self, we):
		# 8 ticks / deg
		# Speed = 1 row / 5 deg
		chars=-we.angleDelta()/8/5
		
		self.scrollRequest.emit(chars)
	
	def keyPressEvent(self, ke):
		k=ke.key()
		m=ke.modifiers()
		
		if k==Qt.Key_PageUp and m==Qt.NoModifier:
			self.scrollRequest.emit(QPoint(0, -self.visibleRows()))
		elif k==Qt.Key_PageDown and m==Qt.NoModifier:
			self.scrollRequest.emit(QPoint(0, self.visibleRows()))
		elif k==Qt.Key_Home and (m&Qt.ControlModifier):
			self.topBottomRequest.emit(-1)
		elif k==Qt.Key_End and (m&Qt.ControlModifier):
			self.topBottomRequest.emit(1)
		elif k==Qt.Key_Home and m==Qt.NoModifier:
			self.leftRightRequest.emit(-1)
		elif k==Qt.Key_End and m==Qt.NoModifier:
			self.leftRightRequest.emit(1)
		else:
			QPlainTextEdit.keyPressEvent(self, ke)
		
	resized=pyqtSignal(int, int)
	
	scrollRequest=pyqtSignal(QPoint)
	topBottomRequest=pyqtSignal(int)
	leftRightRequest=pyqtSignal(int)


class QPLogViewer(QWidget):
	def __init__(self, fileName, parent=None, *args):
		QWidget.__init__(self, parent, *args)
		
		self.fileName=fileName
		self.realPath=os.path.realpath(fileName)
		self.logIndex=QPLogIndex(self.realPath)
		
		self.waitingMode=True
		
		if platform.platform().startswith('Windows'):
			# Under Windows use polling because QFileSystemWatcher does not work
			self.pollWatcher=True
		else:
			self.pollWatcher=False
		
		# Set this to True if you want to disable file change notification and use polling exclusively
		# self.pollWatcher=False
		
		vl=QVBoxLayout(self)
		
		self.logFileWidget=QLineEdit(self)
		self.logFileWidget.setReadOnly(True)
		self.logStartWidget=QLineEdit(self)
		self.logStartWidget.setReadOnly(True)
		self.logUUIDWidget=QLineEdit(self)
		self.logUUIDWidget.setReadOnly(True)
		
		gl=QGridLayout()
		vl.addLayout(gl)
		gl.addWidget(QLabel("File"), 0, 0)
		gl.addWidget(QLabel("Started"), 1, 0)
		gl.addWidget(QLabel("UUID"), 2, 0)
		gl.addWidget(QLabel("Show"), 3, 0)
		gl.addWidget(self.logFileWidget, 0, 1)
		gl.addWidget(self.logStartWidget, 1, 1)
		gl.addWidget(self.logUUIDWidget, 2, 1)
		
		
		hlvis = QHBoxLayout()
		gl.addLayout(hlvis, 3, 1)
		
		self.showTime=QCheckBox("Time", self)
		hlvis.addWidget(self.showTime)
		self.showHost=QCheckBox("Host", self)
		hlvis.addWidget(self.showHost)
		self.showProcess=QCheckBox("Process", self)
		hlvis.addWidget(self.showProcess)
		self.showTask=QCheckBox("Task", self)
		hlvis.addWidget(self.showTask)
		self.showSubsystem=QCheckBox("Subsystem", self)
		hlvis.addWidget(self.showSubsystem)
		self.showTail=QCheckBox("Tail", self)
		hlvis.addWidget(self.showTail)
		self.showTail.stateChanged.connect(self.tailClicked)
		
		hlvis.addStretch(1)
		
		self.logText=QPPlainTextEdit(self)
		styleWidget(self.logText, ['monospace'])
		self.logText.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
		self.logText.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.logText.setLineWrapMode(QPlainTextEdit.NoWrap)
		self.logText.setReadOnly(1); 
		self.topOffset=self.logText.contentOffset().y()
		self.logText.resized.connect(self.handleResize)
		self.logText.scrollRequest.connect(self.handleScrollRequest)
		self.logText.topBottomRequest.connect(self.handleTopBottomRequest)
		self.logText.leftRightRequest.connect(self.handleLeftRightRequest)
		self.logText.horizontalScrollBar().sliderMoved.connect(self.memorizeHPos)
		self.pos=0
		self.hpos=0
		self.vScroll=QScrollBar(Qt.Vertical, self)
		self.vScroll.valueChanged.connect(self.handleScrollValueChanged)
		self.vScroll.setSingleStep(1)
		
		self.frm=QFrame(self)
		vl.addWidget(self.frm)
		self.frm.setFrameStyle(QFrame.StyledPanel|QFrame.Sunken)
		
		# Frame layout
		hl = QHBoxLayout(self.frm)
		hl.setContentsMargins(0,0,0,0)
		hl.setSpacing(0)
		hl.addWidget(self.logText)
		
		# Vertical scrollbar and bottom spacing
		vls=QVBoxLayout()
		vls.setSpacing(1)
		vls.addWidget(self.vScroll)
		# print self.vScroll.width()
		# vls.addSpacing(self.logText.horizontalScrollBar().height())
		hl.addLayout(vls)
		
		self.setLayout(vl)
		
		# Waiting mode timer
		self.timer=QTimer(self)
		self.timer.timeout.connect(self.checkFileTimeout)
		
		# Filesystem watcher
		self.fw=QFileSystemWatcher(self)
		self.fw.fileChanged.connect(self.checkFile)
		self.showTime.setCheckState(Qt.Checked)
		self.showTail.setCheckState(Qt.Checked)
		
		self.showTime.stateChanged.connect(self.reloadText)
		self.showHost.stateChanged.connect(self.reloadText)
		self.showProcess.stateChanged.connect(self.reloadText)
		self.showTask.stateChanged.connect(self.reloadText)
		self.showSubsystem.stateChanged.connect(self.reloadText)
		
		styleWidget(self.logText, ['monospace']);
		
		self.checkFile()
		
		if self.pollWatcher:
			self.waitingModeEnable(True)
		
		self.logFileWidget.setText(self.realPath)
	
	# Cleanup
	def destroy(self):
		if self.waitingMode:
			self.timer.stop()
		else:
			self.fw.removePath(self.realPath)
			# print "destroy, stop watching", self.realPath
	
	# Force commit
	def forceCommit(self):
		pass
	
	def waitingModeEnable(self, flag):
		if flag:
			st=self.fw.removePath(self.realPath)
			# print "stop watching", st, self.realPath, self.fw.files()
			self.waitingMode=True
			self.timer.start(1000)
		else:
			self.timer.stop()
			self.waitingMode=False
			st=self.fw.addPath(self.realPath)
			# print "start watching", st, self.realPath, self.fw.files()
			
	@pyqtSlot(int)
	def tailClicked(self, state):
		if state==Qt.Checked:
			# Move to end 
			self.vScroll.setValue(self.vScroll.maximum())
			
	@pyqtSlot(int)
	def memorizeHPos(self, pos):
		self.hpos=pos
	
	@pyqtSlot(QPoint)
	def handleScrollRequest(self, chars):
		pos=self.pos+chars.y()
		
		if pos<0:
			pos=0
		pos=min(pos, self.logIndex.nRows()-1)
		
		self.vScroll.setValue(pos)
		
		# Text will be reloaded when the scrollbar emits the scrollValueChanged signal
	
	@pyqtSlot(int)
	def handleTopBottomRequest(self, direction):
		if direction==1:
			self.vScroll.setValue(self.logIndex.nRows()-1)
		else:
			self.vScroll.setValue(0)
	
	@pyqtSlot(int)
	def handleLeftRightRequest(self, direction):
		hs=self.logText.horizontalScrollBar()
		if direction==1:
			hs.setValue(hs.maximum())
			self.hpos=hs.value()
		else:
			hs.setValue(0)
			self.hpos=0
	
	def scaleSlider(self):
		nr=self.logIndex.nRows()
		if nr<0: 
			nr=1
		
		vr=self.logText.visibleRows()
		sMax=nr-vr
		if sMax<0:
			sMax=1
		self.vScroll.setMinimum(0)
		self.vScroll.setMaximum(sMax)
		
		if self.showTail.checkState() == Qt.Checked:
			# Move to tail
			moveTo=self.logIndex.nRows()-vr
			if moveTo<0:
				moveTo=0
			self.vScroll.setValue(moveTo)
	
	@pyqtSlot(int, int)
	def handleResize(self, w, h):
		self.vScroll.setPageStep(self.logText.visibleRows())
		self.reloadText()
		self.scaleSlider()
	
	@pyqtSlot()
	def checkFileTimeout(self):
		self.checkFile()
	
	@pyqtSlot(str)
	def checkFile(self, dummyPath=None):
		# print "check"
		# Triggers an index update 
		try:
			nr, statusTxt = self.logIndex.scan()
			
			if self.waitingMode:
				self.logStartWidget.setText(
					datetime.datetime.fromtimestamp(
						self.logIndex.startTime()
					).strftime("%Y-%m-%d %H:%M:%S")
				)
				
				self.logUUIDWidget.setText(self.logIndex.uuid())
				
				# When using QFileSystemWatcher waiting mode is disabled on first successfull file scanning
				if not self.pollWatcher:
					self.waitingModeEnable(False)
			
		except QPLogIndexError as e:
			nr=0
			
			self.waitingModeEnable(True)
			
			self.logText.setPlainText("Error occurred while indexing log file.\n"+str(e))
			styleWidget(self.logText, ['error'])
			
			self.logStartWidget.setText("")
			self.logUUIDWidget.setText("")
		
		if nr>0:
			self.reloadText()
			self.scaleSlider()
			
	@pyqtSlot(int)
	def reloadText(self, state=0):
		# Do not reload in waiting mode if we are using QFileSystemWatcher
		if self.waitingMode and not self.pollWatcher:
			return
		
		nr=self.logText.visibleRows()
		
		try:
			rl=self.logIndex.rows(self.pos, self.pos+nr-1)
			
			w=self.logIndex.widths()
		
			showTime=self.showTime.checkState() == Qt.Checked
			showHost=self.showHost.checkState() == Qt.Checked
			showProcess=self.showProcess.checkState() == Qt.Checked
			showTask=self.showTask.checkState() == Qt.Checked
			showSubsystem=self.showSubsystem.checkState() == Qt.Checked
			
			flag=showTime or showHost or showProcess or showTask or showSubsystem
			
			ftl=[]
			for r in rl:
				rt=""
				
				flds=[]
				if showTime:
					flds.append("%*.1f" % (w[0]+2, r[0]))
				if showHost:
					flds.append("%-*s" % (w[1], r[1]))
				if showProcess:
					flds.append("0x%-*s" % (w[2], r[2]))
				if showTask:
					flds.append("0x%-*s" % (w[3], r[3]))
				if showSubsystem:
					flds.append("%-*s" % (w[4], r[4]))
				
				rt=" ".join(flds)
				
				if flag:
					rt+=": "
				
				rt+=r[-1]
				
				ftl.append(rt)
			
			txt="\n".join(ftl)
			
			hpos=self.hpos
			self.logText.setPlainText(txt)
			self.logText.horizontalScrollBar().setValue(hpos)
			styleWidget(self.logText, ['monospace'])
			
		except QPLogIndexError as e:
			self.waitingModeEnable(True)
			
			self.logText.setPlainText("Error occurred while reading log file.\n"+str(e))
			styleWidget(self.logText, ['error'])
			
			self.logStartWidget.setText("")
			self.logUUIDWidget.setText("")
			
		
		
	@pyqtSlot(int)
	def handleScrollValueChanged(self, value):
		self.pos=value
		self.reloadText()
		
	
if __name__ == "__main__":
	from pprint import pprint
	import sip 
	import sys
	import sampledata
	import sys
	
	sip.setdestroyonexit(True)

	app = QApplication(sys.argv)
	
	# Create viewer
	lv=QPLogViewer(sys.argv[1])
	lv.setWindowTitle("Log viewer demo")
	
	
	# Show and run
	lv.show()
	app.exec_()
	
	
	

