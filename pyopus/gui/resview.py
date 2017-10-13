from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..misc.sqlite import *
from .restree import *
from .restext import *
from .style import styleWidget
from .fileview import *
from ..misc.sqlite import *
from .delegates import QPComboBox

import os, datetime

from .rescbdcor import *
from .rescbdpar import *
from .rescbdperf import *
from .rescbdcost import *

__all__ = [ "QPResultsViewer" ]

aspectIcons={
	"parameters": ":resources/designpar.png", 
	"performance": ":resources/measure.png", 
	"cost": ":resources/scales.png", 
	"corners": ":resources/corners.png", 
	"summary": ":resources/sum.png" 
} 
defaultAspectIcon=":resources/file.png"

# (typename,aspect) as key, class as value
viewerClasses={
	('SQLDataCorners', 'corners'): QPCBDResultsCorners, 
	('SQLDataOptIter', 'parameters'): QPCBDResultsParameters, 
	('SQLDataOptIter', 'performance'): QPCBDResultsPerformance, 
	('SQLDataOptIter', 'cost'): QPCBDResultsCost, 
}


class QPResultsViewer(QPFileViewer):
	def __init__(self, fileName, parent=None):
		QPFileViewer.__init__(self, fileName, parent)
		
		self.tree=QPResultsTree(self.realPath, self)
		
		self.resFrame=QFrame(self)
		self.resFrame.setFrameStyle(QFrame.Plain | QFrame.Box)
		
		fvlayout=QVBoxLayout(self.resFrame)
		self.resFrame.setLayout(fvlayout)
		
		fhlayout1=QHBoxLayout()
		fvlayout.addLayout(fhlayout1)
		
		self.idWidget=QPAdaptiveLineEdit(self)
		self.typeWidget=QPAdaptiveLineEdit(self)
		self.entryTimeWidget=QLineEdit(self)
		
		self.idWidget.setReadOnly(True)
		self.typeWidget.setReadOnly(True)
		self.entryTimeWidget.setReadOnly(True)
		
		self.idWidget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
		self.typeWidget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
		self.entryTimeWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
		
		fhlayout1.addWidget(QLabel("Id"))
		fhlayout1.addWidget(self.idWidget)
		fhlayout1.addWidget(QLabel("Type"))
		fhlayout1.addWidget(self.typeWidget)
		fhlayout1.addWidget(QLabel("Time"))
		fhlayout1.addWidget(self.entryTimeWidget)
		
		fhlayout2=QHBoxLayout()
		fvlayout.addLayout(fhlayout2)
		
		self.aspectBox=QPComboBox(self)
		self.subAspectBox=QPComboBox(self)
		self.textMode=QCheckBox(self)
		self.textMode.setCheckState(Qt.Unchecked)
		self.textMode.setText("Text mode")
		self.textMode.setLayoutDirection(Qt.RightToLeft)

		fhlayout2.addWidget(self.aspectBox)
		fhlayout2.addWidget(self.subAspectBox)
		fhlayout2.addWidget(self.textMode)
		
		self.viewScroller=QScrollArea(parent=self)
		self.viewScroller.setWidgetResizable(True)
		
		fvlayout.addWidget(self.viewScroller)
		
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		self.splitter.addWidget(self.tree)
		self.splitter.addWidget(self.resFrame)
		
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)
		self.splitter.setStretchFactor(0, 0)
		self.splitter.setStretchFactor(1, 1)
		
		self.vlayout.addWidget(self.splitter)
		
		self.tree.newDisplay.connect(self.showResults)
		
		# Key is record typename
		self.defaultAspect={}
		
		# Key is (record typename, aspect)
		self.defaultSubAspect={}
		
		self.activeRec=None
		
		self.textMode.stateChanged.connect(self.handleTextModeChanged)
		self.aspectBox.activated.connect(self.handleAspectActivated)
		self.subAspectBox.activated.connect(self.handleSubAspectActivated)
		
	def statFile(self):
		db=SQLiteDatabase(self.realPath)
		rec=db.get(0)
	
		uuid=rec.payload.uuid
		t0=rec.timestamp
		
		return uuid, t0, True
	
	def clearView(self):
		self.tree.clearTree()
		
	def updateView(self):
		self.tree.update()
		self.tree.expandToDepth(1)
		
	def setViewerError(self, flag):
		if flag:
			styleWidget(self.splitter, ["error"])
		else:
			styleWidget(self.splitter, [])
	
	def populateAspectBox(self, aspects):
		self.aspectBox.clear()
		for aspect in aspects:
			# visible part (text), logical part (data)
			self.aspectBox.addItem(aspect, aspect)
			ii=self.aspectBox.findText(aspect)
			icon=QIcon(
				aspectIcons[aspect] if aspect in aspectIcons else defaultAspectIcon
			)
			self.aspectBox.setItemIcon(ii, icon)
	
	def populateSubAspectBox(self, subAspects):
		self.subAspectBox.clear()
		for subAspect in subAspects:
			if subAspect is None:
				self.subAspectBox.addItem("All", subAspect)
			else:
				self.subAspectBox.addItem(subAspect, subAspect)
	
	@pyqtSlot(int)
	def handleTextModeChanged(self, state):
		if self.activeRec is not None:
			self.showResults(self.activeRec.recordId)
		
	@pyqtSlot(int)
	def handleAspectActivated(self, ii):
		if self.activeRec is not None:
			aspect=self.aspectBox.itemText(ii)
			self.defaultAspect[self.activeRec.typename]=aspect
			self.showResults(self.activeRec.recordId)
	
	@pyqtSlot(int)
	def handleSubAspectActivated(self, ii):
		if self.activeRec is not None:
			aspect=self.aspectBox.currentText()
			subAspect=self.subAspectBox.itemData(ii)
			key=(self.activeRec.typename, aspect)
			self.defaultSubAspect[key]=subAspect
			self.showResults(self.activeRec.recordId)
			
	@pyqtSlot(int)
	def showResults(self, resId):
		if resId>0:
			db=SQLiteDatabase(self.realPath)
			rec=db.get(resId)
			
			self.idWidget.setText("%d" % rec.recordId)
			self.typeWidget.setText(rec.typename[7:])
			self.entryTimeWidget.setText(
				datetime.datetime.fromtimestamp(
					rec.timestamp
				).strftime("%Y-%m-%d %H:%M:%S")
				+ ( " (T0+%.1f)" % (rec.timestamp-self.t0))
			)
				
			# Get aspects, populate combobox
			aspects=rec.textAspects()
			self.populateAspectBox(aspects)
			
			# Handle default aspect
			if rec.typename in self.defaultAspect:
				# Have default aspect
				aspect=self.defaultAspect[rec.typename]
			elif len(aspects)>0:
				# No defautl aspect, use first
				aspect=aspects[0]
			else:
				# No aspects available
				aspect=None
				
			if aspect is not None:
				ii=self.aspectBox.findText(aspect)
				if ii>=0:
					self.aspectBox.setCurrentIndex(ii)
				
			# Get subaspects, populate combobox
			subAspects=rec.textSubAspects(aspect)
			self.populateSubAspectBox(subAspects)
			
			# Handle default subaspect
			key=(rec.typename, aspect)
			if key in self.defaultSubAspect:
				subAspect=self.defaultSubAspect[key]
			else:
				# There is always at least one subaspect
				subAspect=subAspects[0]
			
			ii=self.subAspectBox.findData(subAspect)
			if ii>=0:
				self.subAspectBox.setCurrentIndex(ii)
				
			# Display result
			self.viewScroller.takeWidget()
			if self.textMode.checkState()==Qt.Checked:
				Cls=QPTextResults
			else:
				key=(rec.typename,aspect)
				Cls=viewerClasses[key] if key in viewerClasses else QPTextResults
			w=Cls(rec, aspect, subAspect, parent=self.viewScroller)
			self.viewScroller.setWidget(w)
			
			# Set active record
			self.activeRec=rec
		else:
			# Clear combobox
			
			self.viewScroller.takeWidget()
			
			self.idWidget.setText("-")
			self.typeWidget.setText("-")
			self.entryTimeWidget.setText("-")
			
			# No active record
			self.activeRec=None
			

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
	
	
