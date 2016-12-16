from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editgroup import *
from table import *

from values import blankFile

__all__ = [ 'QPEditFiles' ]

class QPFilesTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "File name"], 
			dfl=blankFile, 
			sortingIndices=[], 
			parent=None, *args
		)
	
class QPEditFiles(QPEditGroup):
	def __init__(self, data=None, parent=None, *args):
		QPEditGroup.__init__(self, QPFilesTableModel, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.tab=QPTable(
			self.model, 
			buttons=False, parent=self
		)
		
		layout.addWidget(QLabel("Text files", self))
		layout.addWidget(self.tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
	
	# Refresh editor request from outside, somebody else changed our data
	def refreshView(self):
		# The structure can change with tree manipulations, a rebuild is required
		self.tab.reset()
	