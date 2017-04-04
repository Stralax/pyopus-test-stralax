from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ 'QPEditBase' ]

class QPEditBase(QWidget):
	def __init__(self, data=None, parent=None, *args):
		QWidget.__init__(self, parent=parent, *args)
		self.data=data
		self.logger=None
	
	def refreshView(self):
		pass
	
	# Editor -> tree signals
	
	# Emit when data that affects the active tree item is changed (usually the label)
	dataChanged=pyqtSignal()
	
	# Emit when data that affects the active tree item's children is changed (usually the label)
	childrenChanged=pyqtSignal(int, int)
	
	# Emit when data that affects the tree structure is about to be changed
	structureAboutToBeChanged=pyqtSignal()
	
	# Emit when data that affects the tree structure has been changed
	structureChanged=pyqtSignal()
	
	# Emit when the contents of the editor are changed
	contentChanged=pyqtSignal()
	
	# Slot for emiting (forwarding a signal from child models)
	# Emits contentChanged() whenever the values in the editor are changed (the project is changed)
	@pyqtSlot()
	def handleContentChanged(self):
		self.contentChanged.emit()
	
	def setRootData(self, rootData):
		self.rootData=rootData
		
	def setLogger(self, logger):
		self.logger=logger
	
	def log(self, txt, isError=False, asHtml=True):
		if self.logger is not None:
			self.logger.log(txt, isError, asHtml)
			