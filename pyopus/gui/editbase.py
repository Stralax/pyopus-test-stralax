from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ 'QPEditBase' ]

# TODO: datawidgetmapper checkbox and drop down boxes trigger commit as soon as the value changes
class QPEditBase(QWidget):
	def __init__(self, data=None, parent=None, *args):
		QWidget.__init__(self, parent=parent, *args)
		self.data=data
		self.logger=None
		self.modelView=[]
	
	def registerModelView(self, model, view):
		self.modelView.append([model, view])
		
		# Connect model's dataChanged signal to emit a contentChanged signal
		model.dataChanged.connect(self.generateContentChanged)
	
	def refreshView(self):
		for m, v in self.modelView:
			if type(v) is QDataWidgetMapper:
				# QDataWidgetMapper must be set to first (and only) entry
				v.toFirst()
			else:
				# Other widgets must have a refreshView() method which is invoked here
				v.refreshView()
	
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
	
	# Slot receiving dataChanged signal from models and generating contentChanged signal
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def generateContentChanged(self, topLeft, bottomRight, roles):
		self.contentChanged.emit()
	
	def setRootData(self, rootData):
		self.rootData=rootData
		
	def setLogger(self, logger):
		self.logger=logger
	
	def log(self, txt, isError=False, asHtml=True):
		if self.logger is not None:
			self.logger.log(txt, isError, asHtml)
			