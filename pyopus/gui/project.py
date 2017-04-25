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

class QPTreeView(QTreeView):
	def __init__(self, parent):
		QTreeView.__init__(self, parent)
		
		self.deleteAction=QAction("Delete selection", self)
		self.deleteAction.setShortcut(QKeySequence("Shift+Delete"))
		self.deleteAction.setStatusTip("Delete selected items")
		self.deleteAction.triggered.connect(self.onDeleteNodes)
		self.deleteAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
	
		self.addAction(self.deleteAction)
		
	def forceCommit(self):
		ndx=self.currentIndex();
		if ndx.isValid():
			self.currentChanged(ndx, ndx)
	
	def contextMenuEvent(self, event):
		self.menu=QMenu(self)
		
		self.menu.addAction(self.deleteAction)
		
		self.menu.popup(QCursor.pos())
	
	@pyqtSlot(bool)
	def onDeleteNodes(self, checked):
		# Get selection
		selectionModel=self.selectionModel()
		# Get row indices, assume parent is the same for all selected items
		indexes=selectionModel.selectedIndexes()
		parentIndex=indexes[0].parent()
		parentPath=indexes[0].internalPointer()
		rows=[]
		for index in indexes:
			rows.append(index.row())
		# Delete
		for row in reversed(sorted(rows)):
			path=parentPath.child(row)
			
			if not path.canDelete:
				continue
			
			# Remove items from tree, do it via tree model
			self.model().removeChildren(parentIndex, row, row)
			
	

# TODO: sorting of table with list of children shows up in tree
# TODO: right-click context menu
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
		
		# Shortcuts
		# QShortcut(QKeySequence("Shift+Delete"), self.tree, lambda checked=False: self.onDeleteNodes(checked), context=Qt.WidgetWithChildrenShortcut)
		
	# Signal for reporting changes
	projectChanged=pyqtSignal()
	
	def setData(self, data):
		if self.treeModel is not None:
			self.treeModel.dataChanged.disconnect()
			self.treeModel.rowsAboutToBeRemoved.disconnect()
			self.treeModel.rowsRemoved.disconnect()
		
		if self.tree.selectionModel():
			self.tree.selectionModel().selectionChanged.disconnect()
			self.tree.selectionModel().currentChanged.disconnect()
			
		self.data=data
		
		self.treeModel=QPTreeModel(data, parent=self.tree)
		self.tree.setModel(self.treeModel)
		self.tree.resizeColumnToContents(0)
		
		# Make sure only children of the same parent can be selected
		self.tree.selectionModel().selectionChanged.connect(self.onSelectionChanged)
		
		# Switch editors
		self.tree.selectionModel().currentChanged.connect(self.onActivated)
		
		firstIndex=self.treeModel.index(0, 0, QModelIndex())
		self.tree.selectionModel().setCurrentIndex(firstIndex, QItemSelectionModel.Select)
		
		self.activeIndex=firstIndex
		self.activePath=firstIndex.internalPointer().child(firstIndex.row())
		
		# Expand upt to and including items in level 0
		self.tree.expandToDepth(0)
		
		# Enable data and new editor updating from tree
		self.treeModel.dataChanged.connect(self.onTreeDataChanged)
		self.treeModel.rowsAboutToBeRemoved.connect(self.onTreeRowsAboutToBeRemoved)
		self.treeModel.rowsRemoved.connect(self.onTreeRowsRemoved)
	
	def forceCommit(self):
		if self.activeEditor is not None:
			self.activeEditor.forceCommit()
		
		self.tree.forceCommit()
	
	# Deselect previously selected children of different parent
	@pyqtSlot(QItemSelection, QItemSelection)
	def onSelectionChanged(self, selected, deselected):
		if selected.count()==0:
			return
		
		selectionModel=self.tree.selectionModel()
		selection=selectionModel.selection()
		parent=self.tree.currentIndex().parent()
		
		bad=QItemSelection()
		
		for index in selection.indexes():
			if index.parent() != parent:
				bad.select(index, index)
		
		selectionModel.select(bad, QItemSelectionModel.Deselect)
		
		indexes=selectionModel.selection().indexes()
		if len(indexes)>1:
			selectionPath=[]
			path=parent.internalPointer().child(parent.row())
			while path.isValid():
				selectionPath.insert(0, path.name())
				path=path.parent()
			itemNames=[]
			for index in indexes:
				itemNames.append(index.internalPointer().child(index.row()).name())
			
			if type(self.activeEditor) != QPEditSelection:
				self.disconnectEditor()
				self.activeIndex=None
				self.activePath=None
				
				# Prepare new editor
				self.activeEditor=QPEditSelection(None, parent=self)
				
				self.connectEditor()
			
			self.activeEditor.updateDisplay(selectionPath, itemNames)
	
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
	
	@pyqtSlot(QModelIndex, QModelIndex)
	def onActivated(self, index, previousIndex):
		self.disconnectEditor()
		self.activeEditor=None
		
		if index.isValid():
			# Get new item
			self.activeIndex=index
			self.activePath=index.internalPointer().child(index.row())
			
			# Find root item
			rootItem=self.treeModel.rootPath.item
			
			# Prepare new editor
			EditorClass=itemEditorMap[type(self.activePath.item)] if type(self.activePath.item) in itemEditorMap else DefaultEditorClass
			self.activeEditor=EditorClass(self.activePath.data(), parent=self)
			self.activeEditor.setRootData(rootItem.data)
			self.activeEditor.setLogger(self.logger)
		else:
			self.activeIndex=None
			self.activePath=None
			self.activeEditor=DefaultEditorClass(None, parent=self)
		
		self.connectEditor()
		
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
			path=topLeftIndex.internalPointer().child(row)
			if path is self.activePath and self.activeEditor is not None:
				# Update editor
				self.activeEditor.refreshView()
				
		# Project changed
		self.onContentChanged()
	
	@pyqtSlot(QModelIndex, int, int)
	def onTreeRowsAboutToBeRemoved(self, ndx, i1, i2):
		# Get active item's parent index
		if self.activeIndex is not None:
			parentIndex=self.activeIndex.parent()
			row=ndx.row()
			if ndx==parentIndex and row>=i2 and row<=i2:
				# Deleting active item
				self.tree.selectionModel().setCurrentIndex(QModelIndex(), QItemSelectionModel.NoUpdate)
		
	@pyqtSlot(QModelIndex, int, int)
	def onTreeRowsRemoved(self, ndx, i1, i2):
		# Project changed
		self.onContentChanged()
		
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
	