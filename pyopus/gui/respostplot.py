from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..design.sqlite import *
from . import resources
from .style import styleWidget
from .resbase import *
import datetime

from .delegates import QPComboBox

from .. import PyOpusError
from .dumptools import QPDumpError
from .postdump import *

from .respostbase import *

from ..evaluator.posteval import *
from ..misc.debug import DbgSetDefaultPrinter, DbgSetup
from ..misc.dbgprint import MemoryMessagePrinter

from .treeitems import QPTreeItemPostprocPlot, QPTreeItemPostprocAxes, QPTreeItemPostprocTrace

from .rescbdperf import generateTable

from .style import *

import numpy as np

from pprint import pprint

__all__ = [ "QPPostPlots" ]


class QPPostPlots(QPPostBase):
	def __init__(self, treePath, resultsFolder, logger=None, parent=None):
		QPPostBase.__init__(self, treePath, resultsFolder, logger, parent)
		
		# Scroller for results
		self.resScroller=QScrollArea(self)
		self.resScroller.setFrameStyle(QFrame.Plain | QFrame.Box)
		# self.resFrame.setFrameStyle(QFrame.NoFrame)
		self.resScroller.setWidgetResizable(True)
		
		# Blank widget holding all others, put it into scroller
		self.resWidget=QWidget(self)
		self.resScroller.setWidget(self.resWidget)
		
		# Insert scroller into vertical splitter as first widget
		self.splitter.insertWidget(0, self.resScroller)
		
		# Vertical layout for the scroller
		self.fvlayout=QVBoxLayout(self.resWidget)
		# self.fvlayout.setContentsMargins(0,0,0,0)
		self.resWidget.setLayout(self.fvlayout)
		
		# Horizontal layout for controls on top of the frame
		fhlayout=QHBoxLayout()
		self.fvlayout.addLayout(fhlayout)
		
		# Controls
		self.perfList=QPComboBox(self.resWidget)
		self.cornerList=QPComboBox(self.resWidget)
		
		self.failedOnly=QCheckBox(self.resWidget)
		self.failedOnly.setCheckState(Qt.Unchecked)
		self.failedOnly.setText("Failures only")
		self.failedOnly.setLayoutDirection(Qt.RightToLeft)
		
		fhlayout.addWidget(self.perfList)
		fhlayout.addWidget(self.cornerList)
		fhlayout.addWidget(self.failedOnly)
		
		# Blank widget for table
		self.table=QWidget(self.resWidget)
		self.fvlayout.addWidget(self.table)
		
		self.fvlayout.addStretch(1)
		
		self.ppStruct=None
		self.trcVec=None
		self.sclVec=None
		
		self.perfList.currentIndexChanged.connect(self.handlePerfChange)
		self.cornerList.currentIndexChanged.connect(self.handleCornerChange)
		self.failedOnly.stateChanged.connect(self.handleFailedOnlyChange)
		
		self.preferredMeasure=None
		self.preferredCorner=None
		
	def viewerConfig(self):
		cfg=QPPostBase.viewerConfig(self)
		cfg['measure']=self.preferredMeasure
		cfg['corner']=self.preferredCorner
		cfg['failedOnly']=(self.failedOnly.checkState()==Qt.Checked)
		return cfg
	
	def setViewerConfig(self, cfg):
		QPPostBase.setViewerConfig(self, cfg)
		if 'measure' in cfg:
			self.preferredMeasure=cfg['measure']
		if 'corner' in cfg:
			self.preferredCorner=cfg['corner']
		if 'failedOnly' in cfg:
			if cfg['failedOnly']:
				self.failedOnly.setCheckState(Qt.Checked)
			else:
				self.failedOnly.setCheckState(Qt.Unchecked)
	
	@pyqtSlot(int)
	def handlePerfChange(self, state):
		ndxp=self.perfList.currentIndex()
		self.preferredMeasure=self.perfList.itemText(ndxp) if ndxp>0 else None
		
		self.table.hide()
		self.buildTable()
	
	@pyqtSlot(int)
	def handleCornerChange(self, state):
		ndxc=self.cornerList.currentIndex()
		self.preferredCorner=self.cornerList.itemText(ndxc) if ndxc>0 else None
			
		self.table.hide()
		self.buildTable()
	
	@pyqtSlot(int)
	def handleFailedOnlyChange(self, state):
		self.table.hide()
		self.buildTable()
	
	def recompute(self):
		self.ppStruct=None
		self.trcVecs=None
		self.sclVecs=None
		
		self.table.hide()
		
		self.statusText.setText("Evaluating traces.")
		try:
			# Get postprocessig data
			rootData=self.treePath.rootData()
			item=self.treePath.getItem()
			
			# Is it a measure 
			#if type(item) is QPTreeItemMeasure:
			#	# One measure, get name
			#	activeMeasures=[item.name()]
			#else:
			#	# All measures
			#	activeMeasures=None
				
			# Verify and dump
			self.ppStruct=dumpPostprocessingPlots(rootData)
			self.errMsg="Plot setup OK."
			self.statusText.setText("Plot configuration dumped.")
			styleWidget(self.statusText, [])
			
			# Get record
			rec=rootData['record']
			
			# No record
			if rec is None:
				return
			
			# What kind of item are we looking at, build trace dict
			traceDict={}
			if type(item) is QPTreeItemPostprocPlot:
				# A plot, get its name
				plotName=item.name()
				plotData=self.ppStruct['plots'][plotName]
				
				# Generate traces
				for axesName, axesData in plotData['axes'].items():
					for traceName, traceData in axesData['traces'].items():
						traceKey=(plotName, axesName, traceName)
						traceDict[traceKey]=traceData
			elif type(item) is QPTreeItemPostprocAxes:
				# Axes, get plot and axes name
				axesName=item.name()
				plotName=item.parent().name()
				plotData=self.ppStruct['plots'][plotName]
				axesData=plotData['axes'][axesName]
				
				# Generate traces
				for traceName, traceData in axesData['traces'].items():
					traceKey=(plotName, axesName, traceName)
					traceDict[traceKey]=traceData
			else:
				# Trace
				traceName=item.name()
				axesName=item.parent().name()
				plotName=item.parent().parent().name()
				plotData=self.ppStruct['plots'][plotName]
				axesData=plotData['axes'][axesName]
				traceData=axesData['traces'][traceName]
				
				# Generate traces
				traceKey=(plotName, axesName, traceName)
				traceDict[traceKey]=traceData
			
			# Trace evaluation
			files=rec.waveforms
			
			DbgSetup(prefix=False)
			mmp=MemoryMessagePrinter()
			DbgSetDefaultPrinter(mmp)
			
			pe=PostEvaluator(
				resultsFolder=self.resultsFolder, files=files,
				traces=traceDict
			)
			pe.evaluateTraces()
			self.statusText.setText("Traces evaluated.")
			styleWidget(self.statusText, [])
			
			self.trcVecs=pe.trcVecs
			self.sclVecs=pe.sclVecs
			self.errMsg=mmp.messages()
		
		except PyOpusError as e:
			self.errMsg=str(e)
			self.trcVec=None
			self.sclVec=None
			self.statusText.setText("Failed to evaluate traces.")
			styleWidget(self.statusText, ["error"])
				
		except QPDumpError as e:
			self.errMsg=str(e)
			self.trcVec=None
			self.sclVec=None
			self.statusText.setText("Failed to dump plot configuration.")
			styleWidget(self.statusText, ["error"])
		
		except Exception as e:
			raise
			self.errMsg=str(e)
			self.trcVec=None
			self.sclVec=None
			self.statusText.setText("Internal error in trace evaluation.")
			styleWidget(self.statusText, ["error"])
		
		# Build requirements
		if self.ppStruct is not None and self.trcVec is not None:
			# Measure names
			pass
	
	def buildTable(self):
		if self.ppStruct is not None and self.trcVec is not None:
			pass
			
			
		
