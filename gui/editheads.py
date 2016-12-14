from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editbase import *
from table import *
from values import simulators, blankHead
from delegates import QPComboBoxDelegate

__all__ = [ 'QPEditHeads' ]


class QPHeadsTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Setup name", "Simulator type"], 
			dfl=blankHead, 
			sortingIndices=[], 
			parent=None, *args
		)
	
	def columnCount(self, parent):
		return 2
	
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			row=index.row()
			col=index.column()
			if col==0:
				return QVariant(self.mylist[row][col])
			elif col==1:
				return QVariant(self.mylist[row][col]["simulator"])
			else:
				return None
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if col==0:
			self.mylist[row][col]=value 
		elif col==1:
			self.mylist[row][col]["simulator"]=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
	
	
class QPEditHeads(QPEditBase):
	def __init__(self, data=None, parent=None, *args):
		QPEditBase.__init__(self, data=None, parent=None, *args)
		self.data=data
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.model=QPHeadsTableModel(self.data, parent=self)
		tab=QPTable(
			self.model, 
			buttons=False, parent=self
		)
		# Collect extra simulator types
		simNames=set(simulators)
		for head in data:
			simNames.add(head[1]["simulator"])
		simNames=list(simNames)
		simNames.sort()
		tab.setItemDelegateForColumn(
			1, QPComboBoxDelegate(options=simNames, editable=True, parent=self)
		)
		layout.addWidget(tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
	
		# Connect signals from table model and emit own signals
		self.model.dataChanged.connect(self.handleDataChanged)
		self.model.rowsRemoved.connect(self.handleRowsRemoved)
		self.model.rowsInserted.connect(self.handleRowsInserted)
		self.model.rowsMoved.connect(self.handleRowsMoved)
		
		# Handle contentChanged() signal from table model
		self.model.contentChanged.connect(self.handleContentChanged)
		
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def handleDataChanged(self, topLeftIndex, bottomRightIndex, roles=[]):
		self.childrenChanged.emit(topLeftIndex.row(), bottomRightIndex.row())
	
	@pyqtSlot(QModelIndex, int, int)
	def handleRowsRemoved(self, parentIndex, first, last):
		self.childrenRemoved.emit(first, last)
	
	@pyqtSlot(QModelIndex, int, int)
	def handleRowsInserted(self, parentIndex, first, last):
		self.childrenAdded.emit(first, last)
	
	@pyqtSlot(QModelIndex, int, int, QModelIndex, int)
	def handleRowsMoved(self, sourceIndex, first, last, destinationIndex, position):
		self.childrenMoved.emit(first, last, position)
	
	def refreshView(self):
		# The structure can change with tree manipulations, a rebuild is required
		self.reset()
	
	
