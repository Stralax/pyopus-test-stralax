from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from delegates import QPComboBox
from table import *
from editbase import *
from values import optimizers

__all__ = [ 'QPEditCBD' ]


# Model of the head structure excluding data in tables
class QPCBDModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 2
	
	def rowCount(self, parent):
		return 1
	
	columnNames=[
		'name', 'description'
	]
	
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
			elif col==1:
				return self.data[1]['description']
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col==0:
			self.data[0]=value
		elif col==1:
			self.data[1]['description']=value
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable


class QPEditCBD(QPEditBase):
	def __init__(self, data, parent=None, *args):
		QPEditBase.__init__(self, data=data, parent=parent, *args)
		
		self.nameBox=QLineEdit(self)
		self.descriptionBox=QPlainTextEdit(self)
		
		self.startButton=QPushButton("Start", self)
		self.stopButton=QPushButton("Stop", self)
		
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPCBDModel(data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.nameBox, 0, "text")
		self.dm.addMapping(self.descriptionBox, 1, "plainText")
		self.dm.toFirst()
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		layout.addWidget(QLabel("Design/evaluation across corners", self))
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Task name", self))
		layout.addWidget(self.nameBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Description", self))
		layout.addWidget(self.descriptionBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Not running", self))
		# Running for ...
		# Started ... ago, stale lock
		
		hl=QHBoxLayout()
		hl.addWidget(self.startButton)
		hl.addWidget(self.stopButton)
		layout.addLayout(hl)
		layout.addSpacing(2*layout.spacing())
		
		layout.addWidget(QLabel("No results", self))
		# Results file not valid 
		# Results file with xxx events
		layout.addSpacing(2*layout.spacing())
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		# layout.addStretch(1)
		self.setLayout(layout)
		
		# Handle dataChanged() signal from the model
		self.model.dataChanged.connect(self.onDataChanged)
	
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in head name
		if topLeft.column()==0:
			self.dataChanged.emit()
		self.contentChanged.emit()
	
	def refreshView(self):
		# The structure does not change with tree manipulations, a refresh is enough
		self.dm.toFirst()
	
		