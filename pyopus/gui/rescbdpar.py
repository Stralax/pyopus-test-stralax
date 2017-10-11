from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .table import *
from .widgets import *
from ..misc.sqlite import *
from . import resources
from .style import styleWidget
import datetime

from .indicators import *

__all__ = [ "QPCBDResultsParameters" ]


class QPCBDResultsParameters(QWidget):
	def __init__(self, rec, aspect, subaspect, parent=None):
		QWidget.__init__(self, parent)
		
		# Build table (it is static so why complicate things with a model)
		task=rec.auxData['task']
		pConfig=task['parameters']
		tab=[]
		for name in task['parameterNames']:
			lo=pConfig[name]['lo']
			hi=pConfig[name]['hi']
			value=rec.payload.parameters[name]
			tab.append([ name, str(value), str((value-lo)/(hi-lo)) ])
		
		
		model=QPTableModel(tab, header=['Name', 'Value', 'Value wrt. bounds'], parent=self)
		model.setReadOnly(True)
		self.table=QPTable(model, canDelete=False, canCreate=False, canMove=False, parent=self)
		
		for ii in range(len(tab)):
			self.table.setIndexWidget(ii, 2, QPRelativePosition(float(tab[ii][2])))
		
		l=QVBoxLayout(self)
		l.setSpacing(4)
		l.addWidget(self.table)
		# l.setContentsMargins(0, 0, 0, 0)
		
		l.addStretch(1)
		
		self.setLayout(l)
		
