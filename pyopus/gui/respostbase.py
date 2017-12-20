from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..design.sqlite import *
from . import resources
from .style import styleWidget
from .resbase import *
import datetime

from .dumptools import QPDumpError
from .postdump import *

from .posteval import *


__all__ = [ "QPPostBase" ]


class QPPostBase(QPResultsWidget):
	def __init__(self, treePath, resultsFolder, logger=None, parent=None):
		QPResultsWidget.__init__(self, treePath, logger, parent)
		
		self.resultsFolder=resultsFolder
		
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		self.splitter.addWidget(QWidget(self))
		
		vl=QVBoxLayout(self)
		
		hl=QHBoxLayout()
		vl.addLayout(hl)
		
		vl.addWidget(self.splitter)
		
		self.statusText=QLineEdit(self)
		self.refreshButton=QPushButton("Refresh", self)
		self.stopButton=QPushButton("Stop", self)
		self.autorefresh=QCheckBox("Autorefresh", self)
		
		hl.addWidget(self.statusText)
		hl.addWidget(self.stopButton)
		hl.addWidget(self.refreshButton)
		hl.addWidget(self.autorefresh)
		
		self.text=QPlainTextEdit(self.splitter)
		self.splitter.addWidget(self.text)
		
		self.setLayout(vl)
		
		self.autorefresh.stateChanged.connect(self.handleAutorefreshChanged)
		self.refreshButton.clicked.connect(self.handleRefresh)
		
		self.statusText.setReadOnly(True)
		self.text.setReadOnly(True)
		self.text.setLineWrapMode(QPlainTextEdit.NoWrap)
		
		self.statusText.setText("Idle")
		self.autorefresh.setCheckState(Qt.Checked)
		
		self.stopButton.setEnabled(False)
		
		self.refresh()
	
	def viewerConfig(self):
		return {
			'autorefresh': self.autorefresh.checkState()==Qt.Checked, 
		}
	
	def setViewerConfig(self, cfg):
		if 'autorefresh' in cfg:
			if cfg['autorefresh']:
				self.autorefresh.setCheckState(Qt.Checked)
			else:
				self.autorefresh.setCheckState(Qt.Unchecked)
	
	@pyqtSlot(int)
	def handleAutorefreshChanged(self, state):
		if self.autorefresh.checkState()==Qt.Checked:
			# Autorefresh enabled, refresh now if needed
			if self.refreshButton.isEnabled():
				self.refresh()
		
	@pyqtSlot(bool)
	def handleRefresh(self, b):
		self.refresh()
		
	def requestRefresh(self):
		if self.autorefresh.checkState()==Qt.Checked:
			self.refresh()
		else:
			self.refreshButton.setEnabled(True)
			
	def refresh(self):
		try:
			# Get postprocessig data
			rootData=self.treePath.rootData()
			
			# Verify and dump
			ppStruct=dumpPostprocessing(rootData)
			errMsg="Postprocessiong setup OK."
				
			# Get record
			rec=rootData['record']
			
			# Measure evaluation
			if rec is not None:
				files=rec.waveforms
				errMsg, ret = evaluatePostMeasures(self.resultsFolder, files, ppStruct)
				
		except QPDumpError as e:
			ppStruct=None
			errMsg=str(e)
			
		self.text.setPlainText(errMsg)
		
		self.refreshButton.setEnabled(False)
		
