from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..design.sqlite import *
from .restree import *
from .tree import *
from .restext import *
from .style import styleWidget
from .fileview import *
from .treeitems import QPTreeItemPostprocRoot, QPTreeItemPostprocAspect, QPTreeItemPostprocAspects
from .fixproject import *
from . import values
import os, datetime, json

from .resbase import *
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

class QPPostprocTreeModel(QPTreeModel):
	def __init__(self, rootItem, parent=None, *args):
		QPTreeModel.__init__(self, rootItem, parent, *args)
		
	def setRecord(self, rec):
		self.layoutAboutToBeChanged.emit()
		
		rootItem=self.rootPath.item
		rootItem.setRecord(rec)
		
		ndx=self.index(0, 0, QModelIndex())
		
		self.layoutChanged.emit()
		

class QPResultsViewer(QPFileViewer):
	def __init__(self, fileName, loggerWidget=None, parent=None):
		QPFileViewer.__init__(self, fileName, loggerWidget, parent)
		
		# Get postprocessing file name 
		base, sqliteFileName = os.path.split(fileName)
		ndx=sqliteFileName.rfind(".")
		if ndx>=0:
			# Have ending, replace it with .post.json
			postFileName=sqliteFileName[:ndx]+".post.json"
		else:
			# No ending, add .post.json
			postFileName=sqliteFileName+".post.json"
		self.postFileName=os.path.join(base, postFileName)
		
		# Open postprocessing file
		try:
			with open(self.postFileName, 'r') as f:
				txt=f.read()
				postprocessing=json.loads(txt)
				postprocessingFixer(postprocessing)
				if postprocessing['version']!=values.version:
					self.log("Version mismatch in '%s'. Creating blank postprocessing setup." % self.postFileName, isError=True)
					postprocessing=deepcopy(values.blankPostprocessing)
		except:
			self.log("Failed to load '%s'. Creating blank postprocessing setup." % self.postFileName)
			postprocessing=deepcopy(values.blankPostprocessing)
			
		self.postprocessing=postprocessing
		
		self.tree=QPResultsTree(self.realPath, self)
		self.postprocTree=QPTreeView(self)
		self.postprocTreeModel=None
		self.ppRootItem=None
		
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
		
		self.textMode=QCheckBox(self)
		self.textMode.setCheckState(Qt.Unchecked)
		self.textMode.setText("Text mode")
		self.textMode.setLayoutDirection(Qt.RightToLeft)

		fhlayout1.addWidget(self.textMode)
		
		self.viewScroller=QScrollArea(parent=self)
		self.viewScroller.setWidgetResizable(True)
		
		fvlayout.addWidget(self.viewScroller)
		
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		self.splitter.addWidget(self.tree)
		self.splitter.addWidget(self.postprocTree)
		self.splitter.addWidget(self.resFrame)
		
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)
		self.splitter.setCollapsible(2, False)
		self.splitter.setStretchFactor(0, 0)
		self.splitter.setStretchFactor(1, 0)
		self.splitter.setStretchFactor(2, 1)
		
		self.vlayout.addWidget(self.splitter)
		
		self.tree.newDisplay.connect(self.switchRecord)
		
		# Key is record typename
		self.defaultAspect={}
		
		# Key is (typename, aspect)
		self.resultsViewerConfig={}
		
		self.activeRec=None
		
		self.textMode.stateChanged.connect(self.handleTextModeChanged)
		
		self.postprocTree.treeCurrentItemChanged.connect(self.handlePostprocItemChanged)
	
	def save(self):
		pass
	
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
		
	def setViewerError(self, flag):
		if flag:
			styleWidget(self.splitter, ["error"])
		else:
			styleWidget(self.splitter, [])
	
	@pyqtSlot(int)
	def handleTextModeChanged(self, state):
		if self.activeRec is not None:
			self.switchRecord(self.activeRec.recordId)
		
	@pyqtSlot(QModelIndex, QModelIndex)
	def handlePostprocItemChanged(self, index, previousIndex):
		# Is it an aspect?
		tp=self.postprocTreeModel.treePath(index)
		item=tp.getItem()
		if type(item) is QPTreeItemPostprocAspect:
			# Remember default aspect for this result type
			self.defaultAspect[item.data.typename]=item.aspect
			
		# Set viewer
		self.switchEditor()
	
	@pyqtSlot(int)
	def switchRecord(self, resId):
		if resId>0:
			# Set active record
			db=SQLiteDatabase(self.realPath)
			rec=db.get(resId)
			rec.getAuxiliaryData()
			self.activeRec=rec
			
			# Prepare postprocessing tree
			if self.postprocTreeModel is None:
				# First call, create model
				self.ppRootItem=QPTreeItemPostprocRoot(
					rec, self.postprocessing
				)
				self.postprocTreeModel=QPPostprocTreeModel(
					self.ppRootItem, 
					parent=self.postprocTree
				)
				self.postprocTree.setModel(self.postprocTreeModel)
				
				self.postprocTree.resizeColumnToContents(0)
		
				# Expand up to and including items in level 0
				self.postprocTree.expandToDepth(0)
				
				# Activate first aspect (or aspects if no aspect available)
				# Find under root the aspects index
				aspectsIndex=self.postprocTreeModel.firstChildByItemType(
					QModelIndex(), QPTreeItemPostprocAspects
				)
				aspectsTp=self.postprocTreeModel.treePath(aspectsIndex)
				if aspectsTp.countChildren()>0:
					activateIndex=self.postprocTreeModel.index(0, 0, aspectsIndex)
					atAspect=True
				else:
					activateIndex=aspectsIndex
					atAspect=False
				self.postprocTree.writeCurrentIndex(activateIndex)
				self.postprocTree.writeSelection([activateIndex])	
				
				# Connect signals
				# TODO
			else:
				# Subsequent calls
				# Are we at an aspect?
				atIndex=self.postprocTree.readCurrentIndex()
				atAspect=type(self.postprocTreeModel.treePath(atIndex).getItem()) is QPTreeItemPostprocAspect
					
				# Replace aspects with new ones
				self.postprocTreeModel.setRecord(rec)
				
			# If we are looking at aspects
			if atAspect:
				# Restore active aspect for this type of record
				# Get default aspect
				aspects=rec.textAspects()
				if rec.typename in self.defaultAspect:
					aspect=self.defaultAspect[rec.typename]
				else:
					if len(aspects)>0:
						aspect=aspects[0]
					else:
						aspect=None
				
				try:
					# Get index of aspect in aspects list
					ndx=aspects.index(aspect)
					
					# Find under root the aspects index
					aspectsIndex=self.postprocTreeModel.firstChildByItemType(
						QModelIndex(), QPTreeItemPostprocAspects
					)
					aspectIndex=self.postprocTreeModel.index(ndx, 0, aspectsIndex)
					self.postprocTree.writeCurrentIndex(aspectIndex)
					self.postprocTree.writeSelection([aspectIndex])
				except ValueError:
					pass
				
		else:
			# No active record
			self.activeRec=None
		
		# Switch editor
		self.switchEditor()
		
	def switchEditor(self):
		if self.activeRec is not None:
			self.idWidget.setText("%d" % self.activeRec.recordId)
			self.typeWidget.setText(self.activeRec.typename[7:])
			self.entryTimeWidget.setText(
				datetime.datetime.fromtimestamp(
					self.activeRec.timestamp
				).strftime("%Y-%m-%d %H:%M:%S")
				+ ( " (T0+%.1f)" % (self.activeRec.timestamp-self.t0))
			)
				
		if self.activeRec is None:
			# No record
			self.viewScroller.takeWidget()
		else:
			# Have record, get item
			atIndex=self.postprocTree.readCurrentIndex()
			atTp=self.postprocTreeModel.treePath(atIndex) 
			atItem=atTp.getItem()
			if type(atItem) is QPTreeItemPostprocAspect:
				# Looking at an aspect
				aspect=atItem.aspect
				
				# Display result
				oldWidget=self.viewScroller.takeWidget()
				if issubclass(type(oldWidget), QPResultsWidget):
					# Store old config
					cfg=oldWidget.viewerConfig()
					key=(oldWidget.rec.typename, oldWidget.aspect)
					self.resultsViewerConfig[key]=cfg
					
				if self.textMode.checkState()==Qt.Checked:
					Cls=QPTextResults
				else:
					key=(self.activeRec.typename,aspect)
					Cls=viewerClasses[key] if key in viewerClasses else QPTextResults
				w=Cls(self.activeRec, aspect, parent=self.viewScroller)
				
				# Retrieve config
				key=(w.rec.typename, w.aspect)
				if key in self.resultsViewerConfig:
					w.setViewerConfig(self.resultsViewerConfig[key])
				else:
					w.setViewerConfig({})
					
				self.viewScroller.setWidget(w)
			else:
				# Not an aspect
				self.viewScroller.takeWidget()
			
			
	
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
	
	
