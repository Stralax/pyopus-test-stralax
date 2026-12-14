from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

__all__ = [ 'QPComboBox', 'QPComboBoxDelegate' ]

# Need to do this so that currentData behaves as a settable property
class QPComboBox(QComboBox):
	def __init__(self, *args, **kwargs):
		QComboBox.__init__(self, *args, **kwargs)
	
	#@Property(object)
	#def customData(self):
	#	return QPComboBox.currentData(self)
	
	#@customData.setter
	#def customData(self, userData):
	#	QPComboBox.setCurrentIndex(self, QPComboBox.findData(self, userData))
	
	def getCustomData(self):
		return QPComboBox.currentData(self)
	
	def setCustomData(self, userData):
		# Block signals so that programmatic changes (e.g. QDataWidgetMapper
		# populating widgets) do not emit currentIndexChanged and trigger
		# a submit() while the mapper is still loading other widgets.
		blocked=self.blockSignals(True)
		try:
			QPComboBox.setCurrentIndex(self, QPComboBox.findData(self, userData))
		finally:
			self.blockSignals(blocked)

	customData=Property("QVariant", getCustomData, setCustomData, user=True)
	

class QPComboBoxDelegate(QStyledItemDelegate):
	def __init__(self, options, parent=None, *args):
		QStyledItemDelegate.__init__(self, parent=parent, *args)
		self.options=options
	
	def createEditor(self, parent, option, index):
		editor=QPComboBox(parent)
		# Paint an opaque background so the cell's own text does not show
		# through the editor (the windows11 style draws translucent combos).
		editor.setAutoFillBackground(True)
		for item in self.options:
			editor.addItem(item[0], item[1])
		# Commit as soon as the user picks an item instead of relying on
		# focus-out timing (which differs across platforms, e.g. Windows).
		editor.activated.connect(lambda i, e=editor: self.commitData.emit(e))
		return editor
	
	def setEditorData(self, editor, index):
		value=index.model().data(index, Qt.ItemDataRole.EditRole)
		editor.customData=value
			
	def setModelData(self, editor, model, index):
		value=editor.customData
		model.setData(index, value, Qt.ItemDataRole.EditRole)
		
	def updateEditorGeometry(self, editor, option, index):
		editor.setGeometry(option.rect)
