from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from style import styleWidget

from logscan import QPLogIndex

import datetime

class QPPlainTextEdit(QPlainTextEdit):
	def __init__(self, parent=None):
		QPlainTextEdit.__init__(self, parent)
		
	def resizeEvent(self, e):
		# Size is the new size of the text area excluding scrollbars
		s=e.size()
		
		self.resized.emit(s.width(), s.height())
		QPlainTextEdit.resizeEvent(self, e)
	
	def visibleRows(self):
		topOffset=self.contentOffset().y()
		marg=self.contentsMargins()
		ht=self.height()-topOffset-self.horizontalScrollBar().height()-marg.top()-marg.bottom()
		h1=self.fontMetrics().lineSpacing()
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
		
		vl=QVBoxLayout(self)
		self.info=QLabel("", self)
		self.uuid=QLabel("", self)
		vl.addWidget(self.info)
		vl.addWidget(self.uuid)
		
		hlvis = QHBoxLayout()
		vl.addLayout(hlvis)
		
		hlvis.addWidget(QLabel("Show", self))
		hlvis.addSpacing(10)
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
		hlvis.addStretch(1)
		
		hl = QHBoxLayout()
		vl.addLayout(hl)
		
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
		
		hl.addWidget(self.logText)
		hl.addWidget(self.vScroll)
		
		self.setLayout(vl)
		
		self.fileName=fileName
		self.logIndex=QPLogIndex(self.fileName)
		nr, statusTxt = self.logIndex.scan()
		
		self.info.setText(
			'Started '+
			datetime.datetime.fromtimestamp(
				self.logIndex.startTime()
			).strftime("%Y-%m-%d %H:%M:%S")+
		)
		self.uuid.setText("UUID: "+self.logIndex.uuid())
		
		if nr<0: 
			nr=1
		
		self.vScroll.setMinimum(0)
		self.vScroll.setMaximum(nr-1)
		
		self.showTime.setCheckState(Qt.Checked)
		
		self.showTime.stateChanged.connect(self.reloadText)
		self.showHost.stateChanged.connect(self.reloadText)
		self.showProcess.stateChanged.connect(self.reloadText)
		self.showTask.stateChanged.connect(self.reloadText)
		self.showSubsystem.stateChanged.connect(self.reloadText)
	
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
	
	@pyqtSlot(int, int)
	def handleResize(self, w, h):
		self.vScroll.setPageStep(self.logText.visibleRows())
		self.reloadText()
	
	@pyqtSlot(int)
	def reloadText(self, state=0):
		nr=self.logText.visibleRows()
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
				flds.append("%*s" % (w[1], r[1]))
			if showProcess:
				flds.append("%*s" % (w[2], r[2]))
			if showTask:
				flds.append("%*s" % (w[3], r[3]))
			if showSubsystem:
				flds.append("%*s" % (w[4], r[4]))
			
			rt=" ".join(flds)
			
			if flag:
				rt+=": "
			
			rt+=r[-1]
			
			ftl.append(rt)
		
		txt="\n".join(ftl)
		
		hpos=self.hpos
		self.logText.setPlainText(txt)
		self.logText.horizontalScrollBar().setValue(hpos)
		
	@pyqtSlot(int)
	def handleScrollValueChanged(self, value):
		self.pos=value
		self.reloadText()
		
	
if __name__ == "__main__":
	from pprint import pprint
	import sip 
	import sampledata
	import sys
	
	sip.setdestroyonexit(True)

	app = QApplication([])
	
	# Create viewer
	lv=QPLogViewer(sys.argv[1])
	lv.setWindowTitle("Log viewer demo")
	
	
	# Show and run
	lv.show()
	app.exec_()
	
	
	

