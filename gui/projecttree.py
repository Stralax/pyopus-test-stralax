from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from treeitems import QPTreeItemRoot

__all__ = [ "QPTreeModel" ]
		
class QPTreeModel(QAbstractItemModel): 
	def __init__(self, data, title="Project", parent=None, *args):
		QAbstractItemModel.__init__(self, parent=parent, *args)
		self.rootItem=QPTreeItemRoot(title, data)
				
	def rowCount(self, parentIndex = QModelIndex()):
		# Only column 0 is allowed
		if parentIndex.column() > 0:
			return 0
		
		if not parentIndex.isValid():
			# Parent is not a valid index, return children count of the root item
			parentItem = self.rootItem
		else:
			# Parent index is valid, get the item
			parentItem = parentIndex.internalPointer().child(parentIndex.row())
		return parentItem.countChildren() 
	
	def columnCount(self, parentIndex = QModelIndex()):
		return 1

	def data(self, index, role):
		if not index.isValid():
			return QVariant()

		item = index.internalPointer().child(index.row())
		if role == Qt.DisplayRole or role == Qt.UserRole or role == Qt.EditRole:
			return QVariant(item.label)
		elif role == Qt.DecorationRole:
			return QVariant(item.icon)
		else:
			return QVariant()
	
	def headerData(self, column, orientation, role):
		if (orientation == Qt.Horizontal and role == Qt.DisplayRole):
			return QVariant(self.rootItem.label)
	
		return QVariant()
	
	def flags(self, index):
		f=Qt.ItemIsEnabled | Qt.ItemIsSelectable
		if index.internalPointer().child(index.row()).canRename:
			f |= Qt.ItemIsEditable
		return f
	
	def setData(self, index, value, role):
		item=index.internalPointer().child(index.row())
		if item.canRename:
			item.label=value
			self.dataChanged.emit(index, index)
			return True
		else:
			return False

	# Construct an index object for an object with given parent index and (row, column)
	def index(self, row, column, parentIndex):
		if not self.hasIndex(row, column, parentIndex):
			return QModelIndex()
	
		if not parentIndex.isValid():
			parentItem = self.rootItem
		else:
			parentItem = parentIndex.internalPointer().child(parentIndex.row())
		
		childItem = parentItem.child(row)
		if childItem:
			return self.createIndex(row, column, parentItem)
		else:
			return QModelIndex()
	
	# For an object given by its index return the index of its parent
	def parent(self, index):
		if not index.isValid():
			return QModelIndex()

		parentItem = index.internalPointer()
		
		# If index's parent item is invalid, index represents the root item which has no parent. 
		if not parentItem:
			return QModelIndex()
		
		# If parent item is the root item it has no parent. 
		if parentItem == self.rootItem:
			return QModelIndex()

		return self.createIndex(parentItem.childIndex(), 0, parentItem.parent)
	
	def newChildren(self, parentIndex, first, last):
		self.rowsAboutToBeInserted.emit(parentIndex, first, last)
		parentItem=parentIndex.internalPointer().child(parentIndex.row())
		for ndx in range(first, last+1):
			parentItem.newChild(ndx)
		self.rowsInserted.emit(parentIndex, first, last)
	
	def removeChildren(self, parentIndex, first, last):
		self.rowsAboutToBeRemoved.emit(parentIndex, first, last)
		parentItem=parentIndex.internalPointer().child(parentIndex.row())
		for ndx in range(last, first-1, -1):
			parentItem.removeChild(ndx)
		self.rowsRemoved.emit(parentIndex, first, last)
	
	def updateChildren(self, parentIndex, first, last):
		parentItem=parentIndex.internalPointer().child(parentIndex.row())
		for ndx in range(first, last+1):
			parentItem.child(ndx).updateValue()
		self.dataChanged.emit(self.index(first, 0, parentIndex), self.index(last, 0, parentIndex))
	
	def moveChildren(self, parentIndex, first, last, destination):
		self.rowsAboutToBeMoved.emit(parentIndex, first, last, parentIndex, destination)
		parentItem=parentIndex.internalPointer().child(parentIndex.row())
		# TODO
		for ndx in range(last, first-1, -1):
			parentItem.removeChild(ndx)
		self.rowsMoved.emit(parentIndex, first, last, parentIndex, destination)
	
	
if __name__=='__main__':
	from pprint import pprint
	import sip 
	import sampledata
	sip.setdestroyonexit(True)
	
	app = QApplication([])
	
	
	tv=QTreeView()
	m=QPTreeModel(sampledata.data, "Demo Tree", parent=tv)
	tv.setModel(m)
	
	tv.show()
	app.exec_()
	