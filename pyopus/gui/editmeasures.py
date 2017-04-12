from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editgroup import *
from table import *
from values import blankMeasure

__all__ = [ 'QPEditMeasures' ]


class QPMeasuresTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Measure name", "Analysis", "Expression/script"], 
			dfl=blankMeasure, 
			sortingIndices=[], 
			parent=None, *args
		)
	
	# For display role the text is used, but otherwise codes are stored
	# Need to override these two because we are accessing stuff deeper in the data structure
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			row=index.row()
			col=index.column()
			if col==0:
				return QVariant(self.mylist[row][0])
			elif col==1:
				return QVariant(self.mylist[row][1]["analysis"])
			elif col==2:
				return QVariant(self.mylist[row][1]["expression"])
			else:
				return None
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if col==0:
			self.mylist[row][0]=value 
		elif col==1:
			self.mylist[row][1]["analysis"]=value
		elif col==2:
			self.mylist[row][1]["expression"]=value
		else:
			return False
		
		self.dataChanged.emit(index, index)
		self.contentChanged.emit()
		
		return True
	
	
class QPEditMeasures(QPEditGroup):
	def __init__(self, data=None, parent=None, *args):
		QPEditGroup.__init__(self, QPMeasuresTableModel, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.tab=QPTable(
			self.model, 
			buttons=False, parent=self
		)
		layout.addWidget(QLabel("Measures", self))
		layout.addWidget(self.tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
	
	# Refresh editor request from outside, somebody else changed our data
	def refreshView(self):
		# The structure can change with tree manipulations, a rebuild is required
		self.tab.reset()
	