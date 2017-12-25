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

from .treeitems import QPTreeItemMeasure


__all__ = [ "QPPostMeasures" ]


class QPPostMeasures(QPPostBase):
	def __init__(self, treePath, resultsFolder, logger=None, parent=None):
		QPPostBase.__init__(self, treePath, resultsFolder, logger, parent)
		
		self.resFrame=QFrame(self)
		self.resFrame.setFrameStyle(QFrame.Plain | QFrame.Box)
		
		self.splitter.insertWidget(0, self.resFrame)
		
		self.fvlayout=QVBoxLayout(self.resFrame)
		self.resFrame.setLayout(self.fvlayout)
		
		fhlayout=QHBoxLayout()
		self.fvlayout.addLayout(fhlayout)
		
		self.perfList=QPComboBox(self)
		self.cornerList=QPComboBox(self)
		
		self.failedOnly=QCheckBox(self)
		self.failedOnly.setCheckState(Qt.Unchecked)
		self.failedOnly.setText("Failures only")
		self.failedOnly.setLayoutDirection(Qt.RightToLeft)
		
		fhlayout.addWidget(self.perfList)
		fhlayout.addWidget(self.cornerList)
		fhlayout.addWidget(self.failedOnly)
		
		self.ppStruct=None
		self.results=None
		
	def recompute(self):
		self.ppStruct=None
		self.results=None
		try:
			# Get postprocessig data
			rootData=self.treePath.rootData()
			item=self.treePath.getItem()
			
			# Is it a measure 
			if type(item) is QPTreeItemMeasure:
				# One measure, get name
				activeMeasures=[item.name()]
			else:
				# All measures
				activeMeasures=None
				
			# Verify and dump
			self.ppStruct=dumpPostprocessing(rootData)
			self.errMsg="Postprocessiong setup OK."
				
			# Get record
			rec=rootData['record']
			
			# No record
			if rec is None:
				return
			
			# Measure evaluation
			files=rec.waveforms
			
			DbgSetup(prefix=False)
			mmp=MemoryMessagePrinter()
			DbgSetDefaultPrinter(mmp)
			
			pe=PostEvaluator(
				resultsFolder=self.resultsFolder, files=files,
				measures=self.ppStruct['measures']
			)
			pe.evaluateMeasures(activeMeasures)
			
			self.results=pe.results
			self.errMsg=mmp.messages()
		
		except PyOpusError as e:
			self.errMsg=str(e)
			self.results=None
				
		except QPDumpError as e:
			self.errMsg=str(e)
			self.results=None
		
		# Build requirements
		if self.ppStruct is not None and self.results is not None:
			self.nameList=list(self.results.keys())	
			if 'task' in self.rec.auxData and 'cornerNames' in self.rec.auxData['task']:
				# Get corner names (optiter record)
				self.cornerNames=self.rec.auxData['task']['cornerNames']
			else:
				# Build list of corner names
				cNames=set()
				for mName, vals in self.results.items():
					cNames.update(list(vals.keys()))
				self.cornerNames=sorted(list(cNames))
			
			# TODO: extract contraints and norm
			self.constraints={}
			for name in self.nameList:
				self.ppStruct['measures'][name]
				
			
			self.compNames={}
			# TODO: build component names
			
			self.isVector={ 
				mName:self.ppStruct['measures'][mName]['vector'] for mName in self.nameList 
			}
			
			ndx=self.perfList.currentIndex()
			if ndx<0:
				ndx=0
			if ndx==0:
				perfNameList=self.nameList
			else:
				perfNameList=[self.nameList[ndx-1]]
			
			ndx=self.cornerList.currentIndex()
			if ndx<0:
				ndx=0
			if ndx==0:
				cornerNames=self.cornerNames
			else:
				cornerNames=[self.cornerNames[ndx-1]]
			
			reqFailed=self.failedOnly.checkState()==Qt.Checked
			
