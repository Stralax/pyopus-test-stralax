from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .delegates import QPComboBox
from .table import *
from .editbase import *
from . import values

__all__ = [ 'QPEditPostTrace' ]


# Model of the head structure excluding data in tables
class QPTraceModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 6
	
	def rowCount(self, parent):
		return 1
	
	columnNames=[
		'name', 'analysis', 'expression', 'scale', 
		'otheranalyses', 'othercorners'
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
			elif col>=1 and col<=5:
				return self.data[1][self.columnNames[col]]
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col==0 and self.data[0]!=value :
			self.data[0]=value 
		elif col>=1 and col<=5 and self.data[1][self.columnNames[col]]!=value:
			self.data[1][self.columnNames[col]]=value
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

class QPEditPostTrace(QPEditBase):
	def __init__(self, treePath=None, logger=None, parent=None, *args):
		QPEditBase.__init__(self, treePath, logger, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.nameBox=QLineEdit(self)
		self.analysisBox=QLineEdit(self)
		self.expressionBox=QPlainTextEdit(self)
		self.scaleBox=QPlainTextEdit(self)
		
		self.otherAnalysesCheckbox=QCheckBox(self)
		self.otherCornersCheckbox=QCheckBox(self)
		
		# QCheckBox and QPComboBox change trigger QDataWidgetMapper submit() immediately
		self.otherAnalysesCheckbox.stateChanged.connect(self.triggerSubmit)
		self.otherCornersCheckbox.stateChanged.connect(self.triggerSubmit)
		
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPTraceModel(self.data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.nameBox, 0, b"text")
		self.dm.addMapping(self.analysisBox, 1, b"text")
		self.dm.addMapping(self.expressionBox, 2, b"plainText")
		self.dm.addMapping(self.scaleBox, 3, b"plainText")
		self.dm.addMapping(self.otherAnalysesCheckbox, 4)
		self.dm.addMapping(self.otherCornersCheckbox, 5)
		self.dm.toFirst()
		
		layout.addWidget(QLabel("Trace name", self))
		layout.addWidget(self.nameBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Analysis name", self))
		layout.addWidget(self.analysisBox)
		layout.addSpacing(2*layout.spacing())
		self.otherAnalysesCheckbox.setText("Use results of mutiple analyses")
		layout.addWidget(self.otherAnalysesCheckbox)
		layout.addSpacing(2*layout.spacing())
		self.otherCornersCheckbox.setText("Use results of mutiple corners")
		layout.addWidget(self.otherCornersCheckbox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Expression", self))
		layout.addWidget(self.expressionBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Scale", self))
		layout.addWidget(self.scaleBox)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		# Register model/view pairs
		self.registerModelView(self.model, self.dm)
		
		# Handle dataChanged() signal from the model to notify parent about name change 
		self.model.dataChanged.connect(self.onDataChanged)
	
	# For combo boxes and checkboxes, should be triggered on change
	@pyqtSlot(int)
	def triggerSubmit(self, i):
		self.dm.submit()
	
	# @pyqtSlot(QModelIndex, QModelIndex, list) # Requires QVector instead of list. Just do not specify types. 
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in head name
		if topLeft.column()<=0 and bottomRight.column()>=0:
			self.dataChanged.emit()
	

	
	

