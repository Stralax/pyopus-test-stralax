from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from delegates import QPComboBox
from table import *
from editbase import *
from values import optimizers

__all__ = [ 'QPEditCBDSettings' ]

settingsHeader = [ 'Name', 'Value' ]

paramsHeader = [ 'Name', 'Value' ]

modulesHeader = [ 'Label' ]


# Model of the head structure excluding data in tables
class QPCBDSettingsModel(QAbstractTableModel):
	def __init__(self, data, parent=None, *args):
		QAbstractTableModel.__init__(self, parent, *args)
		self.data=data
	
	def columnCount(self, parent):
		return 7
	
	def rowCount(self, parent):
		return 1
	
	columnNames=[
		'failurepenalty', 'stopsatisfied', 'tradeoffmultiplier', 'method', 
		'maxiter', 'forwardsolution', 'relevantcorners',
	]
	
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
			if col>=0 and col<=6:
				return self.data[self.columnNames[col]]
		return None
	
	def setData(self, index, value, role):
		col=index.column()
		if col>=0 and col<=6:
			self.data[self.columnNames[col]]=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		return True
		
	def flags(self, index):
		return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable


class QPEditCBDSettings(QPEditBase):
	def __init__(self, data, parent=None, *args):
		QPEditBase.__init__(self, data=data, parent=parent, *args)
		
		self.evSettingsModel=QPTableModel(data['evaluatorsettings'], settingsHeader, parent=self)
		self.evSettingsWidget=QPTable(self.evSettingsModel, parent=self)
		
		self.agSettingsModel=QPTableModel(data['aggregatorsettings'], settingsHeader, parent=self)
		self.agSettingsWidget=QPTable(self.agSettingsModel, parent=self)
		
		self.optSettingsModel=QPTableModel(data['optimizersettings'], settingsHeader, parent=self)
		self.optSettingsWidget=QPTable(self.optSettingsModel, parent=self)
		
		self.failPenaltyBox=QLineEdit(self)
		self.stopSatisfiedCheckbox=QCheckBox(self)
		self.tradeoffMulBox=QLineEdit(self)
		
		self.forwardSolutionCheckbox=QCheckBox(self)
		self.relevantCornersCheckbox=QCheckBox(self)
		
		self.optBox=QPComboBox(self)
		for s in optimizers:
			self.optBox.addItem(s[0], QVariant(s[1]))
			
		# self.simBox.setEditable(True)
		self.optBox.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
		
		self.maxiterBox=QLineEdit(self)
		
		# Map data to widgets
		self.dm=QDataWidgetMapper(self)
		self.model=QPCBDSettingsModel(data, parent=self)
		self.dm.setModel(self.model)
		self.dm.addMapping(self.failPenaltyBox, 0, "text")
		self.dm.addMapping(self.stopSatisfiedCheckbox, 1)
		self.dm.addMapping(self.tradeoffMulBox, 2, "text")
		self.dm.addMapping(self.optBox, 3, "customData")
		self.dm.addMapping(self.maxiterBox, 4, "text")
		self.dm.addMapping(self.forwardSolutionCheckbox, 5)
		self.dm.addMapping(self.relevantCornersCheckbox, 6)
		self.dm.toFirst()
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		layout.addWidget(QLabel("Penalty for failed measure", self))
		layout.addWidget(self.failPenaltyBox)
		layout.addSpacing(2*layout.spacing())
		
		hl1 = QHBoxLayout()
		hl1.addWidget(self.stopSatisfiedCheckbox, 0)
		hl1.addWidget(QLabel("Stop when all requirements are satisfied", self), 1)
		layout.addLayout(hl1)
		layout.addSpacing(2*layout.spacing())
		
		layout.addWidget(QLabel("Tradeoff weight multiplier", self))
		layout.addWidget(self.tradeoffMulBox)
		layout.addSpacing(2*layout.spacing())
		
		layout.addWidget(QLabel("Optimization method", self))
		layout.addWidget(self.optBox)
		layout.addSpacing(2*layout.spacing())
		
		layout.addWidget(QLabel("Upper limit for the number of candidate circuits per pass", self))
		layout.addWidget(self.maxiterBox)
		layout.addSpacing(2*layout.spacing())
		
		hl2 = QHBoxLayout()
		hl2.addWidget(self.forwardSolutionCheckbox, 0)
		hl2.addWidget(QLabel("Use solution from previous pass as initial point", self), 1)
		layout.addLayout(hl2)
		layout.addSpacing(2*layout.spacing())
		
		hl3 = QHBoxLayout()
		hl3.addWidget(self.relevantCornersCheckbox, 0)
		hl3.addWidget(QLabel("Use only relevant corners in optimization", self), 1)
		layout.addLayout(hl3)
		layout.addSpacing(2*layout.spacing())
		
		layout.addWidget(QLabel("Evaluator settings", self))
		layout.addWidget(self.evSettingsWidget)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Aggregator settings", self))
		layout.addWidget(self.agSettingsWidget)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Optimizer settings", self))
		layout.addWidget(self.optSettingsWidget)
		layout.addSpacing(2*layout.spacing())
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		# Handle contentChanged() signal from table model
		self.evSettingsModel.contentChanged.connect(self.handleContentChanged)
		self.agSettingsModel.contentChanged.connect(self.handleContentChanged)
		self.optSettingsModel.contentChanged.connect(self.handleContentChanged)
	
	def refreshView(self):
		# The structure does not change with tree manipulations, a refresh is enough
		self.dm.toFirst()
		