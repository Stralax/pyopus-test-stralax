from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editbase import *
from table import *

__all__ = [ 'QPEditGroup' ]

	
class QPEditGroup(QPEditBase):
	def __init__(self, ModelClass, treePath=None, logger=None, parent=None, *args):
		QPEditBase.__init__(self, treePath, logger, parent=parent, *args)
		
		self.model=ModelClass(treePath, parent=self)
		
		# Connect signals from table model and emit own signals for notifying the outside world
		self.model.dataChanged.connect(self.handleDataChanged)
		self.model.rowsAboutToBeRemoved.connect(self.handleRowsAboutToBeRemoved)
		self.model.rowsAboutToBeInserted.connect(self.handleRowsAboutToBeInserted)
		self.model.rowsAboutToBeMoved.connect(self.handleRowsAboutToBeMoved)
		
		self.model.rowsRemoved.connect(self.handleRowsRemoved)
		self.model.rowsInserted.connect(self.handleRowsInserted)
		self.model.rowsMoved.connect(self.handleRowsMoved)
	
	# Refresh editor request from outside, somebody else changed our data
	def refreshView(self):
		for m, v in self.modelView:
			if type(v) is QDataWidgetMapper:
				# QDataWidgetMapper must be set to first (and only) entry
				v.toFirst()
			else:
				# The structure can change with tree manipulations, a rebuild is required
				# Widgets must implement reset() method which is invoked here
				v.reset()
	
	# Notifications for outside world that we changed their data
	
	# @pyqtSlot(QModelIndex, QModelIndex, list)
	@pyqtSlot(QModelIndex, QModelIndex)
	def handleDataChanged(self, topLeftIndex, bottomRightIndex, roles=[]):
		self.childrenChanged.emit(topLeftIndex.row(), bottomRightIndex.row())
	
	
	@pyqtSlot(QModelIndex, int, int)
	def handleRowsAboutToBeRemoved(self, parentIndex, first, last):
		self.structureAboutToBeChanged.emit()
	
	@pyqtSlot(QModelIndex, int, int)
	def handleRowsAboutToBeInserted(self, parentIndex, first, last):
		self.structureAboutToBeChanged.emit()
	
	@pyqtSlot(QModelIndex, int, int, QModelIndex, int)
	def handleRowsAboutToBeMoved(self, sourceIndex, first, last, destinationIndex, position):
		self.structureAboutToBeChanged.emit()
	
	
	@pyqtSlot(QModelIndex, int, int)
	def handleRowsRemoved(self, parentIndex, first, last):
		self.structureChanged.emit()
	
	@pyqtSlot(QModelIndex, int, int)
	def handleRowsInserted(self, parentIndex, first, last):
		self.structureChanged.emit()
	
	@pyqtSlot(QModelIndex, int, int, QModelIndex, int)
	def handleRowsMoved(self, sourceIndex, first, last, destinationIndex, position):
		self.structureChanged.emit()
	