from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ 'QPComboBoxDelegate' ]

class QPComboBoxDelegate(QStyledItemDelegate):
	def __init__(self, options, editable=False, parent=None, *args):
		QStyledItemDelegate.__init__(self, parent=parent, *args)
		self.options=options
		self.editable=editable
	
	def createEditor(self, parent, option, index):
		editor=QComboBox(parent)
		editor.setEditable(self.editable)
		for item in self.options:
			editor.addItem(item)
		return editor
	
	def setEditorData(self, editor, index):
		value=index.model().data(index, Qt.EditRole)
		editor.setCurrentText(value.value())
			
	def setModelData(self, editor, model, index):
		value=editor.currentText()
		model.setData(index, value, Qt.EditRole)
		
	def updateEditorGeometry(self, editor, option, index):
		editor.setGeometry(option.rect)
