from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ "QPResultsWidget" ]


class QPResultsWidget(QWidget):
	def __init__(self, rec, aspect, parent=None):
		QWidget.__init__(self, parent)
		self.rec=rec
		self.aspect=aspect
	
	def viewerConfig(self):
		return {}
	
	def setViewerConfig(self, cfg):
		pass
	
