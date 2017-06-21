from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .editbase import *

__all__ = [ 'QPEditSelection' ]

class QPEditSelection(QPEditBase):
	def __init__(self, treePath=None, logger=None, parent=None, *args):
		QPEditBase.__init__(self, treePath, logger, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.listing=QTextEdit("", self)
		self.listing.setReadOnly(True)
		layout.addWidget(self.listing)
		
		self.setLayout(layout)
	
	def updateDisplay(self, categoryPath, itemList):
		str=( 
			""+
			" :: " . join(categoryPath) + "\n    " +
			"\n    " . join(itemList)
		)
		self.listing.setText(str)
	