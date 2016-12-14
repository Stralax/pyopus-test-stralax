from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from projecttree import *
from editnone import *
from editinfo import *
from editfiles import *
from editfile import *
from editheads import *
from edithead import *

from treeitems import *

itemEditorMap={
	QPTreeItemInfo: QPEditInfo, 
	QPTreeItemFiles: QPEditFiles, 
	QPTreeItemFile: QPEditFile, 
	QPTreeItemSimulators: QPEditHeads, 
	QPTreeItemSimulator: QPEditHead
}

DefaultEditorClass=QPEditNone

# TODO: 
#       sorting of table with list of children shows up in tree
#       right-click context menu
#       create new siblings and children

class QPProject(QWidget):
	def __init__(self, data, title="", parent=None, *args):
		QWidget.__init__(self, parent=parent, *args)
		self.data=data
		
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		
		self.tree=QTreeView(parent=self)
		self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
		self.treeModel=QPTreeModel(data, title, parent=self.tree)
		self.tree.setModel(self.treeModel)
		self.tree.resizeColumnToContents(0)
		self.splitter.addWidget(self.tree)
		
		self.tree.selectionModel().selectionChanged.connect(self.onSelectionChanged)
		
		self.editorScroller=QScrollArea(parent=self)
		self.editorScroller.setWidgetResizable(True)
		self.activeEditor=None
		self.splitter.addWidget(self.editorScroller)
		
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)
		self.splitter.setStretchFactor(0, 0)
		self.splitter.setStretchFactor(1, 1)
		
		hb=QHBoxLayout(self)
		hb.addWidget(self.splitter)
		
		self.setLayout(hb)
		
		# Make sure only children of the same parent can be selected
		self.tree.selectionModel().currentChanged.connect(self.onActivated)
		
		firstIndex=self.treeModel.index(0, 0, QModelIndex())
		self.tree.selectionModel().setCurrentIndex(firstIndex, QItemSelectionModel.Select)
		
		self.activeItemIndex=None
		self.activeItem=None
		
		self.tree.expandToDepth(1)
		
		self.setMinimumSize(QSize(640, 600))
		
		# Enable data and new editor updating from tree
		self.treeModel.dataChanged.connect(self.onTreeDataChanged)
		
		# Shortcuts
		QShortcut(QKeySequence("Shift+Delete"), self.tree, lambda checked=False: self.onDeleteNodes(checked), context=Qt.WidgetWithChildrenShortcut)
		
	# Signal for reporting changes
	projectChanged=pyqtSignal()
	
	# Any changes to the data made from the tree must be done here and not via handling tree model signals
	# These signals are emited every time the tree changes, even when the change is triggered by an editor. 
	# Because editors update the data themselves, handling data change via tree model signals would 
	# repeat the same action on data twice when tree update is triggered by the editor. 
	@pyqtSlot(bool)
	def onDeleteNodes(self, checked):
		# Get selection
		selectionModel=self.tree.selectionModel()
		# Get row indices, assume parent is the same for all selected items
		indexes=selectionModel.selectedIndexes()
		parentIndex=indexes[0].parent()
		parentItem=indexes[0].internalPointer()
		rows=[]
		for index in indexes:
			rows.append(index.row())
		# Delete
		deletedActive=False
		for row in reversed(sorted(rows)):
			item=parentItem.child(row)
			
			if not item.canDelete:
				continue
			
			if item is self.activeItem:
				deletedActive=True
			
			# Remove data
			del parentItem.content[row]
			
			# Remove items from tree
			self.treeModel.removeChildren(parentIndex, row, row)
			
			self.onContentChanged()
		
		if deletedActive:
			# Active item deleted
			self.tree.selectionModel().setCurrentIndex(QModelIndex(), QItemSelectionModel.NoUpdate)
	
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
		
	def disconnectEditor(self):
		if self.activeEditor is not None:
			# Disable tree updating from old editor
			self.activeEditor.dataChanged.disconnect()
			self.activeEditor.childrenAdded.disconnect()
			self.activeEditor.childrenRemoved.disconnect()
			self.activeEditor.childrenChanged.disconnect()
			self.activeEditor.childrenMoved.disconnect()
			
			# Disable content change monitoring
			self.activeEditor.contentChanged.disconnect()
		
		# Remove old editor from view
		self.editorScroller.takeWidget()
	
	def connectEditor(self):
		# Enable tree updating from new editor
		self.activeEditor.dataChanged.connect(self.onDataChanged)
		self.activeEditor.childrenAdded.connect(self.onChildrenAdded)
		self.activeEditor.childrenRemoved.connect(self.onChildrenRemoved)
		self.activeEditor.childrenChanged.connect(self.onChildrenChanged)
		self.activeEditor.childrenMoved.connect(self.onChildrenMoved)
		
		# Enable content change monitoring
		self.activeEditor.contentChanged.connect(self.onContentChanged)
	
	@pyqtSlot(QModelIndex, QModelIndex)
	def onActivated(self, itemIndex, previousItemIndex):
		self.disconnectEditor()
		
		if itemIndex.isValid():
			# Get new item
			self.activeItemIndex=itemIndex
			self.activeItem=itemIndex.internalPointer().child(itemIndex.row())
			
			# Prepare new editor
			EditorClass=itemEditorMap[type(self.activeItem)] if type(self.activeItem) in itemEditorMap else DefaultEditorClass
			self.activeEditor=EditorClass(self.activeItem.content, parent=self)
		else:
			self.activeItemIndex=None
			self.activeItem=None
		
			self.activeEditor=DefaultEditorClass(None, parent=self)
		
		self.editorScroller.setWidget(self.activeEditor)
			
		self.connectEditor()
	
	# Notifications of changes in the editor that affect the tree
	@pyqtSlot()
	def onDataChanged(self):
		# Update the corresponding item
		self.activeItem.updateValue()
		# Refresh tree view
		self.tree.update(self.activeItemIndex)
	
	@pyqtSlot(int, int)
	def onChildrenAdded(self, first, last):
		self.treeModel.newChildren(self.activeItemIndex, first, last)
		
	@pyqtSlot(int, int)
	def onChildrenRemoved(self, first, last):
		self.treeModel.removeChildren(self.activeItemIndex, first, last)
	
	@pyqtSlot(int, int)
	def onChildrenChanged(self, first, last):
		self.treeModel.updateChildren(self.activeItemIndex, first, last)
	
	@pyqtSlot(int, int, int)
	def onChildrenMoved(self, first, last, position):
		# self.treeModel.updateChildren(self.activeItemIndex, first, last)
		# TODO
		pass
	
	
	# Notifications of changes in the tree that affect the editor and data structure
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onTreeDataChanged(self, topLeftIndex, bottomRightIndex, roles=[]):
		for row in range(topLeftIndex.row(), bottomRightIndex.row()+1):
			item=topLeftIndex.internalPointer().child(row)
			# Copy from item to data
			item.updateDataValue()
			self.onContentChanged()
			if item is self.activeItem:
				# Update editor
				self.activeEditor.refreshView()
	
	@pyqtSlot()
	def onContentChanged(self):
		self.projectChanged.emit()
				
			
		
if __name__=='__main__':
	from pprint import pprint
	import sip 
	import sampledata
	sip.setdestroyonexit(True)
	
	app = QApplication([])
	
	p=QPProject(sampledata.data, "Some file")
	p.setWindowTitle("Project viewer demo")
	p.show()
	app.exec_()
	
	pprint(sampledata.data)
	