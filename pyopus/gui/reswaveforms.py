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
		
		anList={}
		for cor, an in files.keys():
			if an not in anList:
				anList[an]=[]
			anList[an].append(cor)
		
		txt="Number of available waveform files: %d\n" % (len(files))
		for an in anList.keys():
			corners=anList[an]
			txt+=an+":\n"
			for cor in corners:
				txt+="  "+cor+": "+files[(cor, an)]+"\n"
		
		self.listing.setText(txt)
		
	
	
	
