from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ 'QPLogger' ]


class QPLogger(QPlainTextEdit):
	def __init__(self, parent=None):
		QPlainTextEdit.__init__(self, parent)
		self.setReadOnly(True)
		
	def log(self, txt):
		self.appendPlainText(txt.rstrip())
		self.verticalScrollBar().setValue(
			self.verticalScrollBar().maximum()
		)
		
	def clear(self):
		self.setPlainText("")
	
	def sizeHint(self):
		return QSize(0, 50)
	