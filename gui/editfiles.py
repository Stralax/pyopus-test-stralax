from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from fstools import fileInfo
from editgroup import *
from table import *

from values import blankFile

__all__ = [ 'QPEditFiles' ]

class QPFilesTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Name", "External", "" ], 
			editable=[ True, True, False ], 
			dfl=blankFile, 
			sortingIndices=[], 
			parent=None, *args
		)
		
	def data(self, index, role):
		if not index.isValid():
			return None
		
		row=index.row()
		col=index.column()
			
		if role == Qt.DisplayRole or role == Qt.EditRole:
			if col==0:
				return QVariant(self.mylist[row][0])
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
					return QVariant(txt)
				else:
					return QVariant('')
			else:
				return None
		elif role == Qt.CheckStateRole:
			if col==1:
				return Qt.Checked if self.mylist[row][1]['external'] is True else Qt.Unchecked
			else:
				return None
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if role==Qt.CheckStateRole:
			if col==1:
				self.mylist[row][1]["external"]=True if value==Qt.Checked else False
			else:
				return False
		else:
			if col==0:
				self.mylist[row][0]=value 
			else:
				return False
		
		self.dataChanged.emit(index, index)
		return True
	
	def flags(self, index):
		col=index.column()
		f=QPTableModel.flags(self, index)
		if col==1:
			f|=Qt.ItemIsUserCheckable
		return f
	
	
class QPEditFiles(QPEditGroup):
	def __init__(self, data=None, parent=None, *args):
		QPEditGroup.__init__(self, QPFilesTableModel, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.tab=QPTable(
			self.model, 
			stretch=[ False, False, True ], 
			buttons=False, parent=self
		)
		
		layout.addWidget(QLabel("Files and folders", self))
		layout.addWidget(self.tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		self.model.dataChanged.connect(self.handleRefreshInfo)
	
	# Refresh editor request from outside, somebody else changed our data
	def refreshView(self):
		# The structure can change with tree manipulations, a rebuild is required
		self.tab.reset()
		
	@pyqtSlot(QModelIndex, QModelIndex)
	def handleRefreshInfo(self, i1, i2):
		col=i1.column()
		row=i1.row()
		if col==0 or col==1:
			# Force reset on name/external change
			self.tab.reset()