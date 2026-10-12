from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

from .fstools import fileInfo
from .editgroup import *
from .table import *
from .values import blankFile

__all__ = [ 'QPEditFiles' ]


class QPFilesTableModel(QPGroupTableModel):
	def __init__(self, treePath, parent=None, *args):
		QPGroupTableModel.__init__(
			self, treePath, 
			header=[ "Name", "External", "" ], 
			editable=[ treePath.canRenameChildren(), True, False ], 
			dfl=treePath.childTemplate(), 
			parent=None, *args
		)
		
	def data(self, index, role):
		if not index.isValid():
			return None
		
		row=index.row()
		col=index.column()
			
		if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
			if col==0:
				return self.mylist[row][0]
			if col==2:
				if self.mylist[row][1]['external']:
					info=fileInfo(self.mylist[row][0])
					txt=''
					if info['type']==None:
						txt+='not found'
					else:
						if info['symlink']:
							txt+='link to '
						if info['type']=='dir':
							txt+='folder'
						else:
							txt+='file'
					return txt
				else:
					return ''
			else:
				return None
		elif role == Qt.ItemDataRole.CheckStateRole:
			if col==1:
				return Qt.CheckState.Checked if self.mylist[row][1]['external'] is True else Qt.CheckState.Unchecked
			else:
				return None
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if role==Qt.ItemDataRole.CheckStateRole:
			# Value can arrive as Qt.CheckState or as a plain int depending on the Qt/PySide6 version
			setval=True if (value==Qt.CheckState.Checked or value==Qt.CheckState.Checked.value) else False
			if col==1 and self.mylist[row][1]["external"]!=setval:
				self.mylist[row][1]["external"]=setval
			else:
				return False
		else:
			if col==0 and self.mylist[row][0]!=value:
				self.mylist[row][0]=value 
			else:
				return False
		
		# Refresh whole row if columns 0 or 1 are changed
		self.dataChanged.emit(self.index(row, 0, QModelIndex()), self.index(row, self.columnCount(QModelIndex())-1, QModelIndex()))
		
		return True
	
	def flags(self, index):
		col=index.column()
		f=QPTableModel.flags(self, index)
		if col==1:
			f|=Qt.ItemFlag.ItemIsUserCheckable
		return f
	
	
class QPEditFiles(QPEditGroup):
	def __init__(self, treePath=None, logger=None, parent=None, *args):
		QPEditGroup.__init__(self, QPFilesTableModel, treePath, logger, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SizeConstraint.SetMinAndMaxSize)
		
		self.tab=QPGroupTable(
			self.model, 
			canDelete=treePath.canDeleteChildren(), 
			canCreate=treePath.canCreateChildren(), 
			canMove=treePath.canMoveChildren(),
			stretch=[ False, False, True ], 
			buttons=False, 
			parent=self
		)
		
		layout.addWidget(QLabel("Files and folders", self))
		layout.addWidget(self.tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		# Register model/view pairs
		self.registerModelView(self.model, self.tab)
	
