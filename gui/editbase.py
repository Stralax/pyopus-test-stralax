from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ 'QPEditBase' ]

class QPEditBase(QWidget):
	def __init__(self, data=None, parent=None, *args):
		QWidget.__init__(self, parent=parent, *args)
		self.data=data
	
	def refreshView(self):
		pass
	
	# These signals are there for notifying the tree about changes made in the editor widget 
	
	# Emit when data that affects the tree is changed (usually the label)
	dataChanged=pyqtSignal()
	
	# Emit when a child is changed (usually its label)
	childrenChanged=pyqtSignal(int, int)
	
	# Emit when a child is deleted (removed subnode)
	childrenRemoved=pyqtSignal(int, int)
	
	# Emit when a child is created (new subnode)
	childrenAdded=pyqtSignal(int, int)
	
	# Emit when children are moved
	childrenMoved=pyqtSignal(int, int, int)
	
	# Emit when the contents of the editor are changed
	contentChanged=pyqtSignal()
	
	# Slot for emiting (forwarding a signal from child models)
	@pyqtSlot()
	def handleContentChanged(self):
		self.contentChanged.emit()
