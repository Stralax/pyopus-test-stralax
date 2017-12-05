from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .table import *
from .widgets import *
from ..design.sqlite import *
from . import resources
from .style import styleWidget
from .resbase import *

import datetime

from .indicators import *

__all__ = [ "QPResultsWaveforms" ]

class QPResultsWaveforms(QWidget):
	def __init__(self, files, parent=None):
		QWidget.__init__(self, parent)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.listing=QTextEdit("", self)
		self.listing.setReadOnly(True)
		layout.addWidget(self.listing)
		
		self.setLayout(layout)
		
		resList=[]
		
		self.listing.setText(str(files))
		
	
	
	
