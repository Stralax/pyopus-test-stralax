from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

from .table import *
from .editbase import *


__all__ = [ 'QPEditCBDDesignPar' ]

header = [ 'Name', 'Initial', 'Low', 'High' ]

class QPEditCBDDesignPar(QPEditBase):
	def __init__(self, treePath=None, logger=None, parent=None, *args):
		QPEditBase.__init__(self, treePath, logger, parent=parent, *args)
		
		self.model=QPTableModel(self.data, header, dfl=[], parent=self)
		self.table=QPTable(self.model, parent=self)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SizeConstraint.SetMinAndMaxSize)
		
		layout.addWidget(QLabel("Design parameters", self))
		layout.addWidget(QLabel("Parameters with specified Low and High are subject to optimization.", self))
		layout.addWidget(self.table)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		# Register model/view pairs
		self.registerModelView(self.model, self.table)
		
