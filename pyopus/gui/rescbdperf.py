from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .table import *
from .widgets import *
from ..design.sqlite import *
from . import resources
from .style import styleWidget
from .delegates import QPComboBox
from .resbase import *
import datetime
import numpy as np

from ..evaluator.aggregate import *

from .indicators import *

__all__ = [ "QPCBDResultsPerformance" ]


class QPCBDResultsPerformance(QPResultsWidget):
	def __init__(self, treePath, logger=None, parent=None):
		QPResultsWidget.__init__(self, treePath, logger, parent)
		
		self.project=self.rec.auxData['project']
		self.task=self.rec.auxData['task']
		self.cornerNames=self.task['cornerNames']
		self.aggregatorSetup=self.rec.auxData['aggregatorSetup']
		self.ev=self.rec.payload.evaluatorData
		
		# Collect aggregator setup data
		self.constraints={}
		for ii in range(len(self.aggregatorSetup)):
			setup=self.aggregatorSetup[ii]
			name=setup['measure']
			norm=setup['norm']
			typeChar=">" if type(norm)is Nabove else "<"
			constr="above" if typeChar==">" else "below"
			goal=norm.goal
			normValue=norm.norm
			
			if name not in self.constraints:
				self.constraints[name]={
					"lo": None, 
					"hi": None
				}
			
			if constr=="above":
				self.constraints[name]["lo"]=goal
			else:
				self.constraints[name]["hi"]=goal
			self.constraints[name]["norm"]=normValue
		
		# List only those measures that are in the aggregator setup
		self.nameList=[]
		for name in self.task['requirementNames']:
			if name in self.constraints:
				self.nameList.append(name)
		
		# Layout
		self.layout=QVBoxLayout(self)
		self.layout.setSpacing(4)
		# self.layout.setContentsMargins(0, 0, 0, 0)
		
		h=QHBoxLayout()
		self.layout.addLayout(h)
		
		# Control
		self.perfList=QPComboBox(self)
		self.perfList.addItem("All measures", None)
		for name in self.nameList:
			self.perfList.addItem(name, name)
		
		self.failedOnly=QCheckBox(self)
		self.failedOnly.setCheckState(Qt.Unchecked)
		self.failedOnly.setText("Failures only")
		self.failedOnly.setLayoutDirection(Qt.RightToLeft)

		h.addWidget(self.perfList)
		h.addWidget(self.failedOnly)
		
		self.perfList.currentIndexChanged.connect(self.handlePerfChange)
		self.failedOnly.stateChanged.connect(self.handleFailedOnlyChange)
		
		# Dummy table
		self.table=QWidget(None)
		self.layout.addWidget(self.table)
		
		# Stretch
		self.layout.addStretch(1)
		
		self.setLayout(self.layout)
		
	@pyqtSlot(int)
	def handlePerfChange(self, state):
		self.createTable()
	
	@pyqtSlot(int)
	def handleFailedOnlyChange(self, state):
		self.createTable()
	
	def viewerConfig(self):
		ndx=self.perfList.currentIndex()
		if ndx==0: 
			perf=None
		else:
			perf=self.nameList[ndx-1]
			
		return {
			'failedOnly': self.failedOnly.checkState()==Qt.Checked, 
			'perf': perf
		}
	
	def setViewerConfig(self, cfg):
		if 'failedOnly' in cfg:
			if cfg['failedOnly']:
				self.failedOnly.setCheckState(Qt.Checked)
			else:
				self.failedOnly.setCheckState(Qt.Unchecked)
		if 'perf' in cfg:
			if cfg['perf'] is None:
				self.perfList.setCurrentIndex(0)
			else:
				try:
					ndx=self.nameList.index(cfg['perf'])
					self.perfList.setCurrentIndex(ndx+1)
				except ValueError:
					pass
		self.createTable()
		
	def createTable(self):
		# Build table (it is static so why complicate things with a model)
		relval=[]
		tab=[]
		
		reqFailed=self.failedOnly.checkState()==Qt.Checked
		
		ndx=self.perfList.currentIndex()
		if ndx==0:
			nameList=self.nameList
		else:
			nameList=[self.nameList[ndx-1]]
		
		widgets=[]
		for mName in nameList:
			if mName not in self.ev:
				continue
			
			evMeas=self.ev[mName]
			if mName in self.constraints:
				con=self.constraints[mName]
				conLo=con["lo"]
				conHi=con["hi"]
				conNorm=con["norm"]
			else:
				conLo=None
				conHi=None
				conNorm=None
				
			normGiven=True if mName in self.task["requirements"]["norm"] else False
			
			for cName in self.cornerNames:
				if cName not in evMeas:
					continue
				
				measVal=evMeas[cName]
				
				if self.project['measures'][mName]['vector']:
					# Handle possible vector
					if type(measVal) is np.ndarray:
						# Vector
						for ii in range(len(self.ev)):
							lst=self.project['componentNames'][mName]
							if lst is not None and len(lst)>ii:
								compName=lst[ii]
							else:
								compName="%d" % (ii)
							
							val=measVal[ii]
							
							w=self.createWidget(val, conLo, conHi, conNorm, normGiven)
							if reqFailed and w.failed is False:
								continue
							widgets.append(w)
							tab.append([
								mName, cName, compName, ("%e" % (val)), ""
							])
					else:
						# Scalar posing as a vector
						# Also failed vector measurement
						lst=self.project['componentNames'][mName]
						if lst is not None and len(lst)>0:
							compName=lst[0]
						else:
							compName="%d" % (0)
							
						val=measVal
						if val is None:
							valTxt="Failed"
						else:
							valTxt="%e" % (val)
						
						w=self.createWidget(val, conLo, conHi, conNorm, normGiven)
						if reqFailed and w.failed is False:
							continue
						widgets.append(w)
						tab.append([
							mName, cName, compName, valTxt, ""
						])
				else:
					# Handle scalar
					val=measVal
					if val is None:
						valTxt="Failed"
					else:
						valTxt="%e" % (val)
					
					w=self.createWidget(val, conLo, conHi, conNorm, normGiven)
					if reqFailed and w.failed is False:
						continue
					tab.append([
						mName, cName, "", valTxt, ""
					])
					widgets.append(w)
				
		model=QPTableModel(
			tab, 
			header=['Name', 'Corner', 'Component', 'Value', 'Value wrt. requirements'], parent=self
		)
		model.setReadOnly(True)
		table=QPTable(model, canDelete=False, canCreate=False, canMove=False, canPaste=False, parent=self)
		
		for ii in range(len(widgets)):
			w = widgets[ii]
			if w is not None:
				table.setIndexWidget(ii, 4, w)
		
		self.table.hide()
		self.layout.replaceWidget(self.table, table)
		self.table=table
		
	def createWidget(self, value, lo, hi, norm, normGiven):
		if lo is not None and hi is None:
			relval=(value-lo)/norm if value is not None else None
			return QPPerformanceConstraint(relval, "above")
		elif lo is None and hi is not None:
			relval=(value-hi)/norm if value is not None else None
			return QPPerformanceConstraint(relval, "below")
		elif lo is not None and hi is not None:
			return QPPerformanceRange(value, lo, hi, norm, "inside")
		else:
			return None
		
