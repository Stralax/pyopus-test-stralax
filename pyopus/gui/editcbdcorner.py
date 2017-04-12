from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from table import *
from editbase import *


__all__ = [ 'QPEditCBDCorner' ]

headsHeader = [ 'Name' ]

paramsHeader = [ 'Name', 'Value' ]

modulesHeader = [ 'Label' ]


# Model of the head structure excluding data in tables
class QPCBDCornerModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 1
	
	def rowCount(self, parent):
		return 1
	
	columnNames=['name']
	
	def headerData(self, ii, orientation, role):
		if orientation == Qt.Horizontal and role == Qt.DisplayRole:
			return self.columnNames[ii]
		elif orientation == Qt.Vertical and role == Qt.DisplayRole:
			return ii+1
		return None
	
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			col=index.column()
			if col==0:
				return self.data[0]
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col==0:
			self.data[0]=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable


class QPEditCBDCorner(QPEditBase):
	def __init__(self, data, parent=None, *args):
		QPEditBase.__init__(self, data=data, parent=parent, *args)
		
		
		self.hmodel=QPTableModel(data[1]['heads'], headsHeader, parent=self)
		self.htable=QPTable(self.hmodel, parent=self)
		
		self.mmodel=QPTableModel(data[1]['modules'], modulesHeader, parent=self)
		self.mtable=QPTable(self.mmodel, parent=self)
		
		self.pmodel=QPTableModel(data[1]['params'], paramsHeader, parent=self)
		self.ptable=QPTable(self.pmodel, parent=self)
		
		self.nameBox=QLineEdit(self)
		
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPCBDCornerModel(data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.nameBox, 0, "text")
		self.dm.toFirst()
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		layout.addWidget(QLabel("Corner name", self))
		layout.addWidget(self.nameBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Simulator setups", self))
		layout.addWidget(self.htable)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Input modules", self))
		layout.addWidget(self.mtable)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Parameters", self))
		layout.addWidget(self.ptable)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		# Handle contentChanged() signal from table models
		self.hmodel.contentChanged.connect(self.handleContentChanged)
		self.mmodel.contentChanged.connect(self.handleContentChanged)
		self.pmodel.contentChanged.connect(self.handleContentChanged)
	
		# Handle dataChanged() signal from the model
		self.model.dataChanged.connect(self.onDataChanged)
		
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in corner name
		if topLeft.column()==0:
			self.dataChanged.emit()
		self.contentChanged.emit()

	def refreshView(self):
		# The structure does not change with tree manipulations, a refresh is enough
		self.dm.toFirst()
		