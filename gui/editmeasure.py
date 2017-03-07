from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from delegates import QPComboBox
from table import *
from editbase import *
from delegates import QPComboBoxDelegate

from values import measureTypes, blankSave

__all__ = [ 'QPEditMeasure' ]

	
# Model of the head structure excluding data in tables
class QPMeasureModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 6
	
	def rowCount(self, parent):
		return 1
	
	columnNames=['name', 'analysis', 'type', 'components', 'depends', 'expression']
	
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
			elif col==1:
				return self.data[1]['analysis']
			elif col==2:
				return self.data[1]['type']
			elif col==3:
				return self.data[1]['components']
			elif col==4:
				return self.data[1]['depends']
			elif col==5:
				return self.data[1]['expression']
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col==0:
			self.data[0]=value 
		elif col==1:
			self.data[1]['analysis']=value 
		elif col==2:
			self.data[1]['type']=value 
		elif col==3:
			self.data[1]['components']=value 
		elif col==4:
			self.data[1]['depends']=value 
		elif col==5:
			self.data[1]['expression']=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable


class QPEditMeasure(QPEditBase):
	def __init__(self, data, parent=None, *args):
		QPEditBase.__init__(self, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.nameBox=QLineEdit(self)
		
		self.analysisBox=QLineEdit(self)
		
		self.vecnamesBox=QPlainTextEdit(self)
		
		self.dependsBox=QLineEdit(self)
		
		self.expressionBox=QPlainTextEdit(self)
		
		self.typeBox=QPComboBox(self)
		for s in measureTypes:
			self.typeBox.addItem(s[0], QVariant(s[1]))
			
		self.typeBox.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
		
		self.analysisBox.textChanged.connect(self.onSimulatorChanged)
		self.typeBox.currentIndexChanged.connect(self.onTypeChanged)
		
		self.onSimulatorChanged(self.analysisBox.text())
		self.onTypeChanged(self.typeBox.currentIndex())
				
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPMeasureModel(data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.nameBox, 0, "text")
		self.dm.addMapping(self.analysisBox, 1, "text")
		self.dm.addMapping(self.typeBox, 2, "customData")
		self.dm.addMapping(self.vecnamesBox, 3, "plainText")
		self.dm.addMapping(self.dependsBox, 4, "text")
		self.dm.addMapping(self.expressionBox, 5, "plainText")
		self.dm.toFirst()
		
		layout.addWidget(QLabel("Measure name", self))
		layout.addWidget(self.nameBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Analysis name", self))
		layout.addWidget(self.analysisBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Measure type", self))
		layout.addWidget(self.typeBox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Vector component name list/expression", self))
		layout.addWidget(self.vecnamesBox, stretch=1)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Names of measures the expression/script depends on", self))
		layout.addWidget(self.dependsBox, stretch=0)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Measure definition expression/script", self))
		layout.addWidget(self.expressionBox, stretch=3)
		
		self.setLayout(layout)
		
		# Handle dataChanged() signal from the model
		self.model.dataChanged.connect(self.onDataChanged)
	
	def enableVecNames(self, flag=True):
		self.vecnamesBox.setReadOnly(not flag)
		if flag:
			self.vecnamesBox.setStyleSheet('background-color: white');
		else:
			self.vecnamesBox.setStyleSheet(
				'background-color: lightgray;'+
				'color: gray'
			);
	
	def enableDepends(self, flag=True):
		self.dependsBox.setReadOnly(not flag)
		if flag:
			self.dependsBox.setStyleSheet('background-color: white');
		else:
			self.dependsBox.setStyleSheet(
				'background-color: lightgray;'+
				'color: gray'
			);
			
	@pyqtSlot(QModelIndex, QModelIndex, list)
	def onDataChanged(self, topLeft, bottomRight, roles):
		# Change in head name
		if topLeft.column()==0:
			self.dataChanged.emit()
		self.contentChanged.emit()
	
	@pyqtSlot(str)
	def onSimulatorChanged(self, txt):
		if len(txt)<=0:
			self.enableDepends(True)
		else:
			self.enableDepends(False)
	
	@pyqtSlot(str, int)
	def onTypeChanged(self, ndx):
		if self.typeBox.itemData(ndx) in set(['scalar', 'vector']):
			self.enableVecNames(False)
		else:
			self.enableVecNames(True)
	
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
	sa.setWindowTitle("Measure editor demo")
	sa.setWidgetResizable(True)
	
	# Add widget
	win=QPEditMeasure(sampledata.data['measures'][0])
	sa.setWidget(win)
	
	# Show and run
	sa.show()
	app.exec_()
	
	# Print data
	pprint(sampledata.data)
	
	


