from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from treeitems import QPTreeItemRoot

__all__ = [ "QPTreeModel", "QPTreeView" ]
		
# Cached selector class
#   Path=() .. root
#   Path = None .. not valid
class QPTreePath(object):
	cache={}
	
	def __new__(cls, cacheBin, path=None):
		# h=path.__hash__()
		if (cacheBin, path) in QPTreePath.cache:
			return QPTreePath.cache[(cacheBin, path)]
		else:
			obj=object.__new__(cls)
			obj.path=path
			obj.cacheBin=cacheBin
			obj.item=None
			QPTreePath.cache[(cacheBin, path)]=obj
			return obj
	
	@classmethod
	def purgeCache(cls, cacheBin):
		cacheKeys=cls.cache.keys()
		for b, path in cacheKeys:
			 if b==cacheBin:
				 del cls.cache[(b, path)]
	
	@classmethod
	def dumpCache(cls):
		for b, path in cls.cache.keys():
			print(b, path)
		
	def __str__(self):
		return "QPTreePath<"+str(self.cacheBin)+":"+str(self.path)+",item="+str(self.item)+">"
	
	def isValid(self):
		return self.path is not None
	
	def name(self):
		return "unnamed" if self.item is None else self.item.name()
	
	# Every time the parent is accessed its item is updated with the latest data
	# Parent of invalid is invalid
	# Parent of root is invalid
	def parent(self):
		if self.path is None:
			# Invalid
			return QPTreePath(self.cacheBin, None)
		elif len(self.path)>0:
			# Valid, but not root
			p=QPTreePath(self.cacheBin, self.path[:-1])
			p.item=self.item.parent()
			return p
		else:
			# Root
			return QPTreePath(self.cacheBin, None)
	
	def countChildren(self):
		return 0 if self.path is None or self.item is None else self.item.countChildren()
		
	# Every time a child is accessed its item is updated with the latest data
	# Child of invalid is root
	def child(self, ndx):
		if self.path is None:
			# Child of invalid path is root
			# Root item, must be created manually somewhere else
			return QPTreePath(self.cacheBin, ())
		else:
			# Valid path
			p=QPTreePath(self.cacheBin, self.path+(ndx,))
			p.item=self.item.childItem(ndx)
			return p
	
	def data(self):
		return None if self.path is None or self.item is None else self.item.data
		
	# Return the index inside parent
	def index(self):
		return self.path[-1] if len(self.path)>0 else -1
		
	# Return the icon
	def icon(self):
		return None if self.item is None else self.item.icon()
	
	# Can we rename it
	def canRename(self):
		return False if self.item is None else self.item.canRename()
	
	# Rename it
	def rename(self, newName):
		return self.item.rename(newName) if self.item is not None else False
	
	# Can we delete it
	def canDelete(self):
		return False if self.item is None else self.item.canDelete()
	
	# Delete child
	def deleteChild(self, ndx):
		return self.item.deleteChild(ndx)
	
	# Can we move children around
	def canMoveChildren(self):
		return self.item.canMoveChildren()
	
	# Move child
	def moveChild(self, src, dest):
		return self.item.moveChild(src, dest)
	
class QPTreeModel(QAbstractItemModel): 
	instanceCounter=0
	
	def __init__(self, data, parent=None, *args):
		QAbstractItemModel.__init__(self, parent=parent, *args)
		self.instanceIndex=self.instanceCounter
		self.rootPath=QPTreePath(self.instanceCounter, ())
		self.rootPath.item=QPTreeItemRoot("Project", data, None)
		self.instanceCounter+=1
	
	# Purges cache entries because this model is no longer needed
	def destroy(self):
		#print "before"
		#QPTreePath.dumpCache()
		QPTreePath.purgeCache(self.instanceIndex)
		#print "after"
		#QPTreePath.dumpCache()
		
	# index.internalPointer() is the path pointing to the object's parent
	# row is the index of the object within its parent
	def rowCount(self, parent = QModelIndex()):
		# Receiving an invalid parent means to count the children of root node
		if parent.column() > 0:
			return 0
		if not parent.isValid(): 
			path=self.rootPath
		else:
			path=parent.internalPointer().child(parent.row())
		return path.countChildren()
	
	def columnCount(self, parentIndex = QModelIndex()):
		return 1
	
	def data(self, index, role):
		if not index.isValid():
			return QVariant()
		path = index.internalPointer().child(index.row())
		if role == Qt.DisplayRole or role == Qt.UserRole or role == Qt.EditRole:
			return path.name()
		elif role == Qt.DecorationRole:
			return QVariant(path.icon())
		else:
			return QVariant()
	
	def headerData(self, column, orientation, role):
		if (orientation == Qt.Horizontal and role == Qt.DisplayRole):
			return QVariant(self.rootPath.name())
	
		return QVariant()
	
	def flags(self, index):
		f=Qt.ItemIsEnabled | Qt.ItemIsSelectable
		if index.internalPointer().child(index.row()).canRename():
			f |= Qt.ItemIsEditable
		return f
	
	def setData(self, index, value, role):
		path=index.internalPointer().child(index.row())
		if path.canRename():
			path.rename(value)
			self.dataChanged.emit(index, index)
			return True
		else:
			return False

	# Construct index of a child
	def index(self, row, column, parent):
		if not self.hasIndex(row, column, parent):
			return QModelIndex()
		
		# Invalid parent means root
		if not parent.isValid():
			parentPath=self.rootPath
		else:
			parentPath = parent.internalPointer().child(parent.row())
		
		# Construct child's index
		return self.createIndex(row, column, parentPath)
		
	# Construct index of a parent
	def parent(self, index):
		# Not a valid index
		if not index.isValid():
			return QModelIndex()
		
		path=index.internalPointer().child(index.row())
		
		if not path.isValid():
			return QModelIndex()
		
		parentPath=path.parent()
		
		# If parent is not valid, index was the root
		if not parentPath.isValid():
			return QModelIndex()
		
		return self.createIndex(parentPath.index(), 0, parentPath.parent())
	
	# Layout change notification from outside, somebody else changed the layout of our data
	def beginLayoutChange(self, parentIndex):
		self.layoutAboutToBeChanged.emit([QPersistentModelIndex(parentIndex)])
		
	def endLayoutChange(self, parentIndex):
		self.layoutChanged.emit([QPersistentModelIndex(parentIndex)])
	
	# Removing children from the tree
	def removeChildren(self, parentIndex, first, last):
		self.beginRemoveRows(parentIndex, first, last)
		parentItem=parentIndex.internalPointer().child(parentIndex.row())
		for ndx in range(last, first-1, -1):
			if parentItem.child(ndx).canDelete():
				parentItem.deleteChild(ndx)
		self.endRemoveRows()
		
	# Move a child
	def moveChild(self, parentIndex, sourceNdx, destinationNdx):
		parentItem=parentIndex.internalPointer().child(parentIndex.row())
		
		if not parentItem.canMoveChildren():
			return
		
		nChildren=parentItem.countChildren()
		src=sourceNdx.row()
		dest=destinationNdx.row()
		
		if src<0:
			src=nChildren+src
		if src<0 or src>nChildren:
			raise Exception("Bad index in moveChild()")
		if dest<0:
			dest=nChildren+dest
		if dest<0 or dest>nChildren:
			raise Exception("Bad index in moveChild()")
		
		self.beginMoveRows(parentIndex, src, src, parentIndex, dest)
		parentItem.moveChild(src, dest)
		self.endMoveRows()
		

	# TODO: newChildren
	# def newChildren(self, parentIndex, first, last):
	# 	self.rowsAboutToBeInserted.emit(parentIndex, first, last)
	# 	parentItem=parentIndex.internalPointer().child(parentIndex.row())
	# 	for ndx in range(first, last+1):
	# 		parentItem.newChild(ndx)
	# 	self.rowsInserted.emit(parentIndex, first, last)
	# 
	
class QPTreeView(QTreeView):
	def __init__(self, parent):
		QTreeView.__init__(self, parent)
		
		# Create child/sibling after
		
		# Create child/sibling before
		
		# On single selected
		# CTRL+ENTER
		# Node can create children
		#   create child at end
		# Node can create siblings
		#   create sibling after
		# Node can create children and siblings
		#   Ask
		
		# CTRL+SHIFT+ENTER
		# Node can create children
		#   create child at beginning
		# Node can create siblings
		#   create sibling before
		# Node can create children and siblings
		#   Ask
		
		# On mutiple selected items, 
		# operation is allowed if permissions are the same for all selected items
		
		# When child is added the parent is expanded
		
		# Define actions
		self.selectAllAction=QAction("Select all siblings", self)
		self.selectAllAction.setShortcut(QKeySequence("Ctrl+A"))
		self.selectAllAction.setStatusTip("Select all siblings")
		self.selectAllAction.triggered.connect(self.onSelectAll)
		self.selectAllAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.invertSelectionAction=QAction("Invert selection", self)
		self.invertSelectionAction.setShortcut(QKeySequence("Ctrl+I"))
		self.invertSelectionAction.setStatusTip("Invert selection")
		self.invertSelectionAction.triggered.connect(self.onInvertSelection)
		self.invertSelectionAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.deleteAction=QAction("Delete", self)
		self.deleteAction.setShortcut(QKeySequence("Shift+Delete"))
		self.deleteAction.setStatusTip("Delete selected items")
		self.deleteAction.triggered.connect(self.onDeleteNodes)
		self.deleteAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.expandAction=QAction("Expand", self)
		self.expandAction.setShortcut(QKeySequence("Right"))
		self.expandAction.setStatusTip("Expand selected items")
		self.expandAction.triggered.connect(self.onExpandNodes)
		self.expandAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.collapseAction=QAction("Collapse", self)
		self.collapseAction.setShortcut(QKeySequence("Left"))
		self.collapseAction.setStatusTip("Collapse selected items")
		self.collapseAction.triggered.connect(self.onCollapseNodes)
		self.collapseAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.renameAction=QAction("Rename", self)
		self.renameAction.setShortcut(QKeySequence("F2"))
		self.renameAction.setStatusTip("Rename item")
		self.renameAction.triggered.connect(self.onRenameNode)
		self.renameAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.moveUpAction=QAction("Move up", self)
		self.moveUpAction.setShortcut(QKeySequence("Ctrl+Shift+Up"))
		self.moveUpAction.setStatusTip("Move selected items up")
		self.moveUpAction.triggered.connect(self.onMoveUp)
		self.moveUpAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		self.moveDownAction=QAction("Move down", self)
		self.moveDownAction.setShortcut(QKeySequence("Ctrl+Shift+Down"))
		self.moveDownAction.setStatusTip("Move selected items down")
		self.moveDownAction.triggered.connect(self.onMoveDown)
		self.moveDownAction.setShortcutContext(Qt.WidgetWithChildrenShortcut)
		
		# Add actions to widget
		self.addAction(self.selectAllAction)
		self.addAction(self.invertSelectionAction)
		self.addAction(self.deleteAction)
		self.addAction(self.expandAction)
		self.addAction(self.collapseAction)
		self.addAction(self.renameAction)
		self.addAction(self.moveUpAction)
		self.addAction(self.moveDownAction)
		
	def setModel(self, model):
		# Disconnect signals from previous model
		if self.selectionModel() is not None:
			self.selectionModel().selectionChanged.disconnect()
			self.selectionModel().currentChanged.disconnect()
		
		QTreeView.setModel(self, model)
		
		# Connect signals from new model
		# Handle selection change
		self.selectionModel().selectionChanged.connect(self.handleSelectionChange)
		# Handle current item change
		self.selectionModel().currentChanged.connect(self.handleCurrentChange)
	
	# Force commit of uncommited changes
	def forceCommit(self):
		ndx=self.currentIndex();
		if ndx.isValid():
			self.currentChanged(ndx, ndx)
	
	# Context menu
	def contextMenuEvent(self, event):
		# Get selection
		indexes=readSelectedIndexes()
		rows=[ndx.row() for ndx in indexes]
		rmin=min(rows)
		rmax=max(rows)
		
		self.menu=QMenu(self)
		
		if len(indexes)>0:
			self.menu.addAction(self.selectAllAction)
			self.menu.addAction(self.invertSelectionAction)
		self.menu.addAction(self.deleteAction)
		self.menu.addAction(self.expandAction)
		self.menu.addAction(self.collapseAction)
		if len(indexes)==1:
			self.menu.addAction(self.renameAction)
		if len(indexes)>0:
			if rmin>0:
				self.menu.addAction(self.moveUpAction)
			if rmax<len(indexes)-1:
				self.menu.addAction(self.moveDownAction)
		self.menu.popup(QCursor.pos())
	
	def readSelectedIndexes(self):
		return [ndx for ndx in self.selectionModel().selectedIndexes()]
	
	def readCurrentIndex(self):
		ix=self.selectionModel().currentIndex()
		if ix.isValid():
			return ix
		else: 
			return None
	
	def updateIndexesOnDelete(self, ndxs, pos):
		for ii in range(len(ndxs)):
			if ndxs[ii] is not None:
				ndx=ndxs[ii]
				row = ndx.row()
				if pos<row:
					ndxs[ii]=self.model().index(row-1, 0, ndx.parent())
				elif pos==row:
					ndxs[ii]=None
	
	def updateIndexesOnMove(self, ndxs, delta):
		for ii in range(len(ndxs)):
			ndx=ndxs[ii]
			if ndx is not None:
				ndxs[ii]=self.model().index(ndx.row()+delta, 0, ndx.parent())
	
	def writeCurrentIndex(self, index):
		self.selectionModel().setCurrentIndex(
			self.model().index(index.row(), 0, index.parent()) if index is not None else QModelIndex(), 
			QItemSelectionModel.NoUpdate
		)
	
	def writeSelection(self, indexes):
		sel=QItemSelection()
		for ndx in indexes:
			if ndx is not None:
				sel.select(ndx, ndx)
		self.selectionModel().select(
			sel, 
			QItemSelectionModel.ClearAndSelect
		)
	
	# Select all action handler
	@pyqtSlot(bool)
	def onSelectAll(self, checked):
		# Get selection
		indexes=self.readSelectedIndexes()
		# Assume all selected items have the same parent, get the first item
		if len(indexes)>0:
			parentIndex=indexes[0].parent()
			sel=[]
			for ii in range(self.model().rowCount(parentIndex)):
				ndx=self.model().index(ii, 0, parentIndex)
				sel.append(ndx)
			self.writeSelection(sel)
	
	# Invert selection action handler
	@pyqtSlot(bool)
	def onInvertSelection(self, checked):
		# Get selection
		indexes=self.readSelectedIndexes()
		# Assume all selected items have the same parent, get the first item
		if len(indexes)>0:
			rows=set([ndx.row() for ndx in indexes])
			parentIndex=indexes[0].parent()
			sel=[]
			for ii in range(self.model().rowCount(parentIndex)):
				if ii in rows:
					continue
				ndx=self.model().index(ii, 0, parentIndex)
				sel.append(ndx)
			self.writeSelection(sel)
	
	# Delete nodes action handler
	@pyqtSlot(bool)
	def onDeleteNodes(self, checked):
		# Get selection
		indexes=self.readSelectedIndexes()
		current=self.readCurrentIndex()
		ndxlist=indexes+[current]
		
		parentIndex=indexes[0].parent()
		parentPath=indexes[0].internalPointer()
		
		# List row numbers for deletion
		rows=[index.row() for index in indexes]
		
		# Delete
		for row in reversed(sorted(rows)):
			path=parentPath.child(row)
			
			if not path.canDelete:
				continue
			
			# Remove items from tree, do it via tree model
			self.model().removeChildren(parentIndex, row, row)
			
			# Update index list
			self.updateIndexesOnDelete(ndxlist, row)
		
		self.writeSelection(ndxlist[:-1])
		self.writeCurrentIndex(ndxlist[-1])
	
	# Expand nodes action handler
	@pyqtSlot(bool)
	def onExpandNodes(self, checked):
		# Get selection
		indexes=readSelectedIndexes()
		for index in indexes:
			if not self.isExpanded(index):
				self.setExpanded(index, True)
	
	# Collapse nodes action handler
	@pyqtSlot(bool)
	def onCollapseNodes(self, checked):
		# Get selection
		indexes=readSelectedIndexes()
		for index in indexes:
			if self.isExpanded(index):
				self.setExpanded(index, False)
	
	# Rename node action handler
	@pyqtSlot(bool)
	def onRenameNode(self, checked):
		# Get selection
		indexes=readSelectedIndexes()
		if len(indexes)==1:
			self.edit(indexes[0])
	
	# Move up action handler
	@pyqtSlot(bool)
	def onMoveUp(self, checked):
		indexes=self.selectedIndexes()
		current=self.currentIndex()
		ndxlist=indexes+[current]
		
		# List row numbers for moving
		rows=[ndx.row() for ndx in indexes]
		rows=sorted(rows)
		
		# Check feasibility
		if len(rows)<=0:
			return
		lowestRow=rows[0]
		if lowestRow<=0:
			return
		
		parent=indexes[0].parent()
		
		# Move
		for row in rows:
			src=self.model().index(row, 0, parent)
			dest=self.model().index(row-1, 0, parent)
			self.model().moveChild(parent, src, dest)
		
		self.updateIndexesOnMove(ndxlist, -1)
		
		self.writeSelection(ndxlist[:-1])
		self.writeCurrentIndex(ndxlist[-1])
	
	# Move down action handler
	@pyqtSlot(bool)
	def onMoveDown(self, checked):
		indexes=self.selectedIndexes()
		current=self.currentIndex()
		ndxlist=indexes+[current]
		
		# List row numbers for moving
		rows=[ndx.row() for ndx in indexes]
		rows=sorted(rows)
		
		# Check feasibility
		if len(rows)<=0:
			return
		parent=indexes[0].parent()
		highestRow=rows[-1]
		if highestRow>=self.model().rowCount(parent)-1:
			return
		
		# Move
		for row in rows:
			src=self.model().index(row, 0, parent)
			dest=self.model().index(row+1, 0, parent)
			self.model().moveChild(parent, src, dest)
		
		self.updateIndexesOnMove(ndxlist, 1)
		
		self.writeSelection(ndxlist[:-1])
		self.writeCurrentIndex(ndxlist[-1])
	
	# Set current item. By default set it to first item. 
	def activateItem(self, index=None):
		if index is None:
			index=self.model().index(0, 0, QModelIndex())
		self.selectionModel().setCurrentIndex(index, QItemSelectionModel.Select)
		
	# Emit when selection changes, list contains the indices of selected items
	treeSelectionChanged=pyqtSignal(list)
	
	# Emit when current item changes
	treeCurrentItemChanged=pyqtSignal(QModelIndex)
	
	# Deselect previously selected children of different parent
	# Emit selectionChanged signal
	@pyqtSlot(QItemSelection, QItemSelection)
	def handleSelectionChange(self, selected, deselected):
		# Get selection
		selectionModel=self.selectionModel()
		selection=selectionModel.selection()
		parent=self.currentIndex().parent()
		
		# New empty selection
		bad=QItemSelection()
		
		# Add all items that don't have the same parent as current index to bad selection
		for index in selection.indexes():
			if index.parent() != parent:
				bad.select(index, index)
		
		# Deselect all items in bad selection
		selectionModel.select(bad, QItemSelectionModel.Deselect)
		
		# Get indexes of all selected items
		indexes=selectionModel.selection().indexes()
		
		# Emit selectionChanged signal
		self.treeSelectionChanged.emit(indexes)
		
	@pyqtSlot(QModelIndex, QModelIndex)
	def handleCurrentChange(self, index, previousIndex):
		self.treeCurrentItemChanged.emit(index)
	
	
if __name__=='__main__':
	from pprint import pprint
	import sip 
	import sampledata
	sip.setdestroyonexit(True)
	
	app = QApplication([])
	
	w=QWidget()
	vl=QVBoxLayout(w)
	
	tv=QTreeView()
	m=QPTreeModel(sampledata.data, "Demo Tree", parent=tv)
	tv.setModel(m)
	
	@pyqtSlot(bool)
	def action(checked):
		pprint(sampledata.data)
		m.beginLayoutChange()
		f1=sampledata.data["files"][0]
		f2=sampledata.data["files"][1]
		print(f1, f2)
		sampledata.data["files"][0]=f2
		sampledata.data["files"][1]=f1
		m.endLayoutChange()
		pprint(sampledata.data)
	
	vl.addWidget(tv)
	
	b=QPushButton("click", parent=w)
	b.clicked.connect(action)
	
	vl.addWidget(b)
	
	w.show()
	app.exec_()
	
	pprint(sampledata.data)
	