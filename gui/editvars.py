from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editgroup import *
from table import *
from values import varTypes, blankVariable, varTypeTranslator
from delegates import QPComboBoxDelegate

__all__ = [ 'QPEditVariables' ]


class QPVariablesTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Variable name", "Type", "Value"], 
			dfl=blankVariable, 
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
				return QVariant(self.mylist[row][col])
			elif col==1:
				if role == Qt.DisplayRole:
					return QVariant(varTypeTranslator.toText(self.mylist[row][col]))
				else:
					return QVariant(self.mylist[row][col])
			elif col==2:
				return QVariant(self.mylist[row][col])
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
			self.mylist[row][col]=value
		elif col==2:
			self.mylist[row][col]=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
	
	
class QPEditVariables(QPEditGroup):
	def __init__(self, data=None, parent=None, *args):
		QPEditGroup.__init__(self, QPVariablesTableModel, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.tab=QPTable(
			self.model, 
			buttons=False, parent=self
		)
		self.tab.setItemDelegateForColumn(
			1, QPComboBoxDelegate(options=varTypes, parent=self)
		)
		
		layout.addWidget(QLabel("Predefined variables", self))
		layout.addWidget(self.tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
	
	# Refresh editor request from outside, somebody else changed our data
	def refreshView(self):
		# The structure can change with tree manipulations, a rebuild is required
		self.tab.reset()
	