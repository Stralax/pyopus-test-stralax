from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from logger import *
from projecttree import *
from treeitems import *

from editnone import *
from editselection import *
from editinfo import *
from editfiles import *
from editfile import *
from editheads import *
from edithead import *
from editvars import *
from editvar import *
from editanalyses import *
from editanalysis import *
from editmeasures import *
from editmeasure import *
from editdesignpar import *
from editoppar import *
from editstatpar import *

from edittasks import *
from edittask import *

from editcbdreq import *
from editcbddesignpar import *
from editcbdcorner import *
from editcbdcorners import *
from editcbdsettings import *
from editcbdoutput import *

__all__ = [ 'QPProject' ]


itemEditorMap={
	QPTreeItemInfo: QPEditInfo, 
	QPTreeItemFiles: QPEditFiles, 
	QPTreeItemFile: QPEditFile, 
	QPTreeItemSimulators: QPEditHeads,
	QPTreeItemSimulator: QPEditHead,
	QPTreeItemVariables: QPEditVariables,
	QPTreeItemVariable: QPEditVariable,
	QPTreeItemAnalyses: QPEditAnalyses,
	QPTreeItemAnalysis: QPEditAnalysis,
	QPTreeItemMeasures: QPEditMeasures,
	QPTreeItemMeasure: QPEditMeasure,
	QPTreeItemDesignPar: QPEditDesignPar,
	QPTreeItemOpPar: QPEditOpPar, 
	QPTreeItemStatPar: QPEditStatPar, 
	
	QPTreeItemTasks: QPEditTasks,
	
	QPTreeItemTaskCBD: QPEditTask,
	QPTreeItemCBDRequirements: QPEditCBDRequirements,
	QPTreeItemCBDDesignPar: QPEditCBDDesignPar,
	QPTreeItemCBDCorner: QPEditCBDCorner,
	QPTreeItemCBDCorners: QPEditCBDCorners,
	QPTreeItemCBDSettings: QPEditCBDSettings,
	QPTreeItemCBDOutput: QPEditCBDOutput, 
}

DefaultEditorClass=QPEditNone

# TODO: sorting of table with list of children shows up in tree
# TODO: create new siblings and children

class QPProject(QWidget):
	def __init__(self, parent=None, *args):
		QWidget.__init__(self, parent=parent, *args)
		self.data=None
		self.treeModel=None
		self.activeIndex=None
		self.activePath=None
		self.activeEditor=None
		
		self.tree=QPTreeView(parent=self)
		self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
		self.tree.header().hide()
		
		self.editorScroller=QScrollArea(parent=self)
		self.editorScroller.setWidgetResizable(True)
		
		self.logger=QPLogger(self)
		
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		self.splitter.addWidget(self.tree)
		
		self.vsplitter=QSplitter(Qt.Vertical, parent=self.splitter)
		self.vsplitter.addWidget(self.editorScroller)
		self.vsplitter.addWidget(self.logger)
		self.vsplitter.setCollapsible(0, False)
		
		self.splitter.addWidget(self.vsplitter)
		
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)
		self.splitter.setStretchFactor(0, 0)
		self.splitter.setStretchFactor(1, 1)
		
		hb=QHBoxLayout(self)
		hb.addWidget(self.splitter)
		
		self.setLayout(hb)
		
		self.setMinimumSize(QSize(640, 600))
		
		# Handle tree selection change
		self.tree.treeSelectionChanged.connect(self.onSelectionChanged)
		
	# Signal for reporting changes
	projectChanged=pyqtSignal()
	
	# Set new data structure to display
	def setData(self, data):
		# Disconnect signals from old model
		if self.treeModel is not None:
			self.treeModel.dataChanged.disconnect()
			self.treeModel.rowsAboutToBeRemoved.disconnect()
			self.treeModel.rowsRemoved.disconnect()
			self.treeModel.rowsAboutToBeMoved.disconnect()
			self.treeModel.rowsMoved.disconnect()
			self.treeModel.rowsAboutToBeInserted.disconnect()
			self.treeModel.rowsInserted.disconnect()
		
		# Set data and model
		self.data=data
		
		# Release old model (purge path cache entries)
		if self.treeModel is not None:
			self.treeModel.destroy()
		
		self.treeModel=QPTreeModel(data, parent=self.tree)
		self.tree.setModel(self.treeModel)
		self.tree.resizeColumnToContents(0)
		
		# Activate default item
		self.tree.activateItem()
		
		# Expand up to and including items in level 0
		self.tree.expandToDepth(0)
		
		# Connect signals from new model
		self.treeModel.dataChanged.connect(self.onTreeDataChanged)
		self.treeModel.rowsAboutToBeRemoved.connect(self.onTreeRowsAboutToBeRemoved)
		self.treeModel.rowsRemoved.connect(self.onTreeRowsRemoved)
		self.treeModel.rowsAboutToBeMoved.connect(self.onTreeRowsAboutToBeMoved)
		self.treeModel.rowsMoved.connect(self.onTreeRowsMoved)
		self.treeModel.rowsAboutToBeInserted.connect(self.onTreeRowsAboutToBeInserted)
		self.treeModel.rowsInserted.connect(self.onTreeRowsInserted)
	
	# Force commit of uncommited changes
	def forceCommit(self):
		if self.activeEditor is not None:
			self.activeEditor.forceCommit()
		
		self.tree.forceCommit()
	
	# Handle selection change signal from tree
	@pyqtSlot(list)
	def onSelectionChanged(self, selected):
		if len(selected)>1:
			# Multiple items selected, show selection editor
			self.setSelectionEditor(selected)
		elif len(selected)==1:
			# Single item selected, show editor
			self.setEditor(selected[0])
		else:
			# Nothing selected, show blank editor
			self.setBlankEditor()
			
	def disconnectEditor(self):
		if self.activeEditor is not None:
			# Disable tree updating from old editor
			self.activeEditor.dataChanged.disconnect()
			self.activeEditor.childrenChanged.disconnect()
			self.activeEditor.structureAboutToBeChanged.disconnect()
			self.activeEditor.structureChanged.disconnect()
			
			# Disable content change monitoring
			self.activeEditor.contentChanged.disconnect()
		
			# Remove old editor from view
			self.editorScroller.takeWidget()
	
	def connectEditor(self):
		# Put on display
		self.editorScroller.setWidget(self.activeEditor)
		
		# Enable editor notifications for the tree
		self.activeEditor.dataChanged.connect(self.onDataChanged)
		self.activeEditor.childrenChanged.connect(self.onChildrenChanged)
		self.activeEditor.structureAboutToBeChanged.connect(self.onStructureAboutToBeChanged)
		self.activeEditor.structureChanged.connect(self.onStructureChanged)
		
		# Enable content change monitoring
		self.activeEditor.contentChanged.connect(self.onContentChanged)
	
	# Display blank editor
	def setBlankEditor(self):
		self.disconnectEditor()
		self.activeIndex=None
		self.activePath=None
		self.activeEditor=DefaultEditorClass(None, parent=self)
		self.connectEditor()
		
	# Display item editor 
	def setEditor(self, index):
		if index is not None and index.isValid():
			self.disconnectEditor()
			self.activeEditor=None
		
			# Get new item
			self.activeIndex=index
			self.activePath=self.treeModel.treePath(index)
			
			# Find root item
			rootItem=self.treeModel.rootPath.item
			
			# Prepare new editor
			EditorClass=itemEditorMap[type(self.activePath.item)] if type(self.activePath.item) in itemEditorMap else DefaultEditorClass
			self.activeEditor=EditorClass(self.activePath.data(), parent=self)
			self.activeEditor.setRootData(rootItem.data)
			self.activeEditor.setLogger(self.logger)
		
			self.connectEditor()
	
	# Display selection editor
	def setSelectionEditor(self, indices):
		# Prepare path to selection
		selectionPath=[]
		parent=indices[0].parent()
		path=self.treeModel.treePath(parent)
		while path.isValid():
			selectionPath.insert(0, path.name())
			path=path.parent()
		
		# Prepare list of item names
		itemNames=[]
		for index in indices:
			itemNames.append(self.treeModel.treePath(index).name())
			
		# Prepare selection editor 
		if type(self.activeEditor) != QPEditSelection:
			self.disconnectEditor()
			self.activeIndex=None
			self.activePath=None
			self.activeEditor=QPEditSelection(None, parent=self)
			self.connectEditor()
		
		# Display selection
		self.activeEditor.updateDisplay(selectionPath, itemNames)
		
	# Notifications of changes in the editor that affect the tree
	# Data edited by current editor has changed (usually the name of the item)
	# No structural changes
	@pyqtSlot()
	def onDataChanged(self):
		# Refresh tree view
		if self.activeIndex is not None:
			self.tree.update(self.activeIndex)
	
	@pyqtSlot(int, int)
	# Children of the item edited by current editor have changed (usually the names of the items)
	# No structural change
	def onChildrenChanged(self, first, last):
		if self.activeIndex is not None:
			for ndx in range(first,last+1):
				self.tree.update(self.treeModel.index(ndx, 0, self.activeIndex))
	
	# Notifications that changes in the editor are about to affect the tree structure
	@pyqtSlot()
	def onStructureAboutToBeChanged(self):
		if self.activeIndex is not None:
			self.treeModel.beginLayoutChange(self.activeIndex)
		
	# Notifications that changes in the editor took place affecting the tree structure
	@pyqtSlot()
	def onStructureChanged(self):
		if self.activeIndex is not None:
			self.treeModel.endLayoutChange(self.activeIndex)
		
	# Notifications of changes in the tree that affect the editor and data structure
	# Usually this is due to renaming of a node in the tree that has to be reflected by the editor
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onTreeDataChanged(self, topLeftIndex, bottomRightIndex, roles=[]):
		for row in range(topLeftIndex.row(), bottomRightIndex.row()+1):
			path=self.treeModel.treePath(topLeftIndex)
			if path is self.activePath and self.activeEditor is not None:
				# Update editor
				self.activeEditor.refreshView()
				
		# Project changed
		self.onContentChanged()
	
	# Notification that rows are about to be deleted from the tree
	@pyqtSlot(QModelIndex, int, int)
	def onTreeRowsAboutToBeRemoved(self, ndx, i1, i2):
		# Get active item's parent index
		if self.activeIndex is not None:
			parentIndex=self.activeIndex.parent()
			row=ndx.row()
			if ndx==parentIndex and row>=i2 and row<=i2:
				# Deleting active item
				self.tree.selectionModel().setCurrentIndex(QModelIndex(), QItemSelectionModel.NoUpdate)
	
	# Notification that rows were deleted from the tree
	@pyqtSlot(QModelIndex, int, int)
	def onTreeRowsRemoved(self, ndx, i1, i2):
		# Parent index is ndx
		parentPath=self.treeModel.treePath(ndx)
		if parentPath is self.activePath and self.activeEditor is not None: 
			# Update editor if it is showing the parent
			self.activeEditor.refreshView()
		
		# Project changed
		self.onContentChanged()
	
	# Notification that rows are about to be moved in the tree
	@pyqtSlot(QModelIndex, int, int, QModelIndex, int)
	def onTreeRowsAboutToBeMoved(self, ndx, i1, i2, ndxDest, idest):
		pass
	
	# Notification that rows were moved in the tree
	@pyqtSlot(QModelIndex, int, int, QModelIndex, int)
	def onTreeRowsMoved(self, ndx, i1, i2, ndxDest, idest):
		# Parent index ndx or ndxDest
		srcPath=self.treeModel.treePath(ndx)
		dstPath=self.treeModel.treePath(ndxDest)
		if (
			(srcPath is self.activePath or dstPath is self.activePath) and 
			self.activeEditor is not None
		): 
			# Update editor if it is showing the parent where the change took place
			self.activeEditor.refreshView()
		
		# Project changed
		self.onContentChanged()
	
	# Notification that rows are about to be inserted in the tree
	@pyqtSlot(QModelIndex, int, int)
	def onTreeRowsAboutToBeInserted(self, ndx, i1, i2):
		pass
	
	# Notification that rows were inbserted in the tree
	@pyqtSlot(QModelIndex, int, int)
	def onTreeRowsInserted(self, ndx, i1, i2):
		# Parent index is ndx
		parentPath=self.treeModel.treePath(ndx)
		if parentPath is self.activePath and self.activeEditor is not None: 
			# Update editor if it is showing the parent
			self.activeEditor.refreshView()
		
		# Project changed
		self.onContentChanged()
	
	# Handle content change in tree and editor
	@pyqtSlot()
	def onContentChanged(self):
		self.projectChanged.emit()
	
	
if __name__=='__main__':
	from pprint import pprint
	import sip 
	import sys
	import sampledata
	import resources
	
	sip.setdestroyonexit(True)
	
	app = QApplication(sys.argv[1:])
	
	p=QPProject()
	p.setData(sampledata.data)
	p.setWindowTitle("Project viewer demo")
	p.show()
	p.resize(QSize(800, 600))
	app.exec_()
	
	pprint(sampledata.data)
	