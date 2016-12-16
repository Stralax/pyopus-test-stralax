from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editbase import *

__all__ = [ 'QPEditFile' ]

# Model of the file structure excluding data in tables
class QPFileModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 2
	
	def rowCount(self, parent):
		return 1
	
	columnNames=['name']
	
	def headerData(self, ii, orientation, role):
		if orientation == Qt.Horizontal and role == Qt.DisplayRole:
			return self.columnNames[ii]
		elif orientation == Qt.Vertical and role == Qt.DisplayRole:
			return ii+1
		return None
	
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			col=index.column()
			if col==0:
				return self.data[0]
			if col==1:
				return self.data[1]
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col==0:
			self.data[0]=value
		elif col==1:
			self.data[1]=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

class QPEditFile(QPEditBase):
	def __init__(self, data=None, parent=None, *args):
		QPEditBase.__init__(self, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.nameBox=QLineEdit(self)
		self.editBox=QPlainTextEdit(self)
		
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPFileModel(data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.nameBox, 0, "text")
		self.dm.addMapping(self.editBox, 1, "plainText")
		self.dm.toFirst()
		
		layout.addWidget(QLabel("File name", self))
		layout.addWidget(self.nameBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Contents", self))
		layout.addWidget(self.editBox)
		
		self.setLayout(layout)
		
		# Handle dataChanged() signal from the model
		self.model.dataChanged.connect(self.onDataChanged)
	
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in file name
		if topLeft.column()==0:
			self.dataChanged.emit()
		self.contentChanged.emit()
		
	def refreshView(self):
		# The structure does not change with tree manipulations, a refresh is enough
		self.dm.toFirst()
		
			
if __name__=='__main__':
	from pprint import pprint
	import sip 
	import sampledata
	sip.setdestroyonexit(True)

	app = QApplication([])
	
	# Create scroll area
	sa=QScrollArea()
	sa.setWindowTitle("File editor demo")
	sa.setWidgetResizable(True)
	
	# Add widget
	win=QPEditFile(sampledata.data['files'][0])
	sa.setWidget(win)
	
	# Show and run
	sa.show()
	app.exec_()
	
	# Print data
	pprint(sampledata.data)
	
	

