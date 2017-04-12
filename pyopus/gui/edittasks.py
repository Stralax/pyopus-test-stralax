from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editgroup import *
from table import *
from values import simulators, blankHead, simulatorTranslator
from delegates import QPComboBoxDelegate

__all__ = [ 'QPEditTasks' ]

# TODO: wizard for new task creation

taskTranslator = {
	"cbd": "Design/evaluation across corners", 
	"monte": "Monte Carlo analysis"
}

def newTask(root):
	task=[ "NewTask", {
		'type': 'cbd', 
		'description': "", 
		'requirements': [], 
		'designpar': [],
		'corners': [], 
		'settings': {
			'aggregatorsettings': [],
			'evaluatorsettings': [],
			'failurepenalty': '1e6',
			'forwardsolution': True,
			'maxiter': '',
			'stoptol': '1e-5',
			'initialstep': '0.25', 
			'method': 'QPMADS',
			'optimizersettings': [],
			'relevantcorners': True,
			'stopsatisfied': True,
			'tradeoffmultiplier': '0',
		}, 
		'output': {
			'aggregatordebug': '0',
			'evaluatordebug': '0',
			'optimizerdebug': '0',
			'saveallresults': False,
			'savewaveforms': 'verification',
			'simulatordebug': '0',
			'taskdebug': '0'
		}, 
	}]
	
	# Copy measures as requirements
	tmp=[]
	for row in root['measures']:
		tmp.append([True, row[0], '', '', '', ''])
		
	task[1]['requirements']=tmp
	
	# Copy design parameters
	tmp=[]
	for row in root['designpar']:
		tmp.append([row[0], row[1], row[2], row[3]])
		
	task[1]['designpar']=tmp
	
	# Create nominal corner
	
	tmp=[]
	for row in root['oppar']:
		tmp.append([row[0], row[3]])
	
	for row in root['statpar']:
		tmp.append([row[0], "0"])
	
	tmpheads=[]
	for head in root['heads']:
		tmpheads.append([ head[0] ])
		
	corner=[ 
		'nominal', {
			'heads': tmpheads, 
			'modules': [], 
			'params': tmp, 
		}
	]
	
	task[1]['corners'].append(corner)
	
	return task
	

class QPTasksTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Task name", "Task type" ],
			editable=[True, False], 
			dfl=blankHead, 
			sortingIndices=[], 
			parent=None, *args
		)
	
	# For display role the text is used, but otherwise codes are stored
	# Need to override these two because we are accessing stuff deeper in the data structure
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			row=index.row()
			col=index.column()
			if col==0:
				return QVariant(self.mylist[row][0])
			elif col==1:
				if role == Qt.DisplayRole:
					return QVariant(taskTranslator[self.mylist[row][1]["type"]])
				else:
					return None
			else:
				return None
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if col==0:
			self.mylist[row][0]=value 
		else:
			return False
		
		self.dataChanged.emit(index, index)
		self.contentChanged.emit()
		
		return True
	
	
class QPEditTasks(QPEditGroup):
	def __init__(self, data=None, parent=None, *args):
		QPEditGroup.__init__(
			self, QPTasksTableModel, data=data, 
			parent=parent, *args
		)
		
		self.newTask=QPushButton("New design/evaluation across corners", self)
		
		layout = QVBoxLayout(self)
		
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		self.tab=QPTable(
			self.model, 
			canCreate=False, canMove=False, 
			buttons=False, parent=self
		)
		
		hl=QHBoxLayout()
		hl.addWidget(self.newTask)
		hl.addStretch(1)
		layout.addLayout(hl)
		layout.addWidget(QLabel("Design tasks", self))
		layout.addWidget(self.tab)
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
		self.newTask.clicked.connect(self.createTask)
	
	# Refresh editor request from outside, somebody else changed our data
	def refreshView(self):
		# The structure can change with tree manipulations, a rebuild is required
		self.tab.reset()
	
	@pyqtSlot(bool)
	def createTask(self, checked):
		task=newTask(self.rootData)
		
		if task is not None:
			self.tab.extendData([task])
	