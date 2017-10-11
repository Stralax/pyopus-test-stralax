from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .table import *
from .widgets import *
from ..misc.sqlite import *
from . import resources
from .style import styleWidget
import datetime

from ..evaluator.aggregate import *

from .indicators import *

__all__ = [ "QPCBDResultsCost" ]


class QPCBDResultsCost(QWidget):
	def __init__(self, rec, aspect, subaspect, parent=None):
		QWidget.__init__(self, parent)
		
		# Build table (it is static so why complicate things with a model)
		task=rec.auxData['task']
		cornerNames=task['cornerNames']
		aggregatorSetup=rec.auxData['aggregatorSetup']
		
		cost=0.0
		tab=[]
		constraints=[]
		for ii in range(len(aggregatorSetup)):
			setup=aggregatorSetup[ii]
			name=setup['measure']
			norm=setup['norm']
			typeChar=">" if type(norm)is Nabove else "<"
			if typeChar==">":
				constraints.append("above")
			else:
				constraints.append("below")
				
			goal=norm.goal
			normValue=norm.norm
			
			reqStr="%s%s%e" % (name, typeChar, goal)
			
			
			data=rec.payload.aggregatorData[ii]
			contrib=data['contribution']
			cost+=contrib
			strContrib="%e" % (contrib)
			
			failed=False
			if data['worst'] is None:
				failed=True
				failedCount=len(data['worst_corner_vector'])
				worstText="failed in %d corner(s)" % (failedCount, )
				visual="None"
				
				cornerList=[task['cornerNames'][ci] for ci in data['worst_corner_vector']]
				if len(cornerList)>3:
					cornerText=(" ".join(cornerList[:3]))+" ..."
				else:
					cornerText=(" ".join(cornerList))
			else:
				worst=data['worst']
				worstText="%e" % (worst)
				visual="%e" % ((worst-goal)/normValue)
				cornerText=cornerNames[data['worst_corner']]
			
			tab.append([
				reqStr, worstText, str(visual), strContrib, cornerText
			])
			
		model=QPTableModel(
			tab, 
			header=['Requirement', 'Worst value', 'Performance wrt. req.', 'Contribution', 'Worst corner(s)'], parent=self
		)
		model.setReadOnly(True)
		self.table=QPTable(model, canDelete=False, canCreate=False, canMove=False, parent=self)
		
		for ii in range(len(tab)):
			visTxt=tab[ii][2]
			visual=float(visTxt) if visTxt!="None" else None
			self.table.setIndexWidget(
				ii, 2, 
				QPPerformanceConstraint(visual, constraint=constraints[ii])
			)
		
		l=QVBoxLayout(self)
		l.setSpacing(4)
		# l.setContentsMargins(0, 0, 0, 0)
		
		label=QLabel("Cost function value", self)
		costBox=QLineEdit(self)
		costBox.setText("%e" % (cost))
		costBox.setReadOnly(True)
		
		l.addWidget(label)
		l.addWidget(costBox)
		
		l.addSpacing(2*l.spacing())
		l.addWidget(self.table)
		
		l.addStretch(1)
		
		self.setLayout(l)
		
