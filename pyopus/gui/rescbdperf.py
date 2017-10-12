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

__all__ = [ "QPCBDResultsPerformance" ]


class QPCBDResultsPerformance(QWidget):
	def __init__(self, rec, aspect, subaspect, parent=None):
		QWidget.__init__(self, parent)
		
		# Build table (it is static so why complicate things with a model)
		project=rec.auxData['project']
		task=rec.auxData['task']
		cornerNames=task['cornerNames']
		aggregatorSetup=rec.auxData['aggregatorSetup']
		
		ev=rec.payload.evaluatorData
		
		relval=[]
		tab=[]
		
		# Collect aggregator setup data
		constraints={}
		for ii in range(len(aggregatorSetup)):
			setup=aggregatorSetup[ii]
			name=setup['measure']
			norm=setup['norm']
			typeChar=">" if type(norm)is Nabove else "<"
			constr="above" if typeChar==">" else "below"
			goal=norm.goal
			normValue=norm.norm
			
			if name not in constraints:
				constraints[name]={
					"lo": None, 
					"hi": None
				}
			
			if constr=="above":
				constraints[name]["lo"]=goal
			else:
				constraints[name]["hi"]=goal
			constraints[name]["norm"]=normValue
		
		nameList=task['requirementNames']
		widgets=[]
		for mName in nameList:
			if mName not in ev:
				continue
			
			evMeas=ev[mName]
			con=constraints[mName]
			conLo=con["lo"]
			conHi=con["hi"]
			conNorm=con["norm"]
			normGiven=True if mName in task["requirements"]["norm"] else False
			
			for cName in task['cornerNames']:
				if cName not in evMeas:
					continue
				
				measVal=evMeas[cName]
				
				if project['measures'][mName]['vector']:
					# Handle possible vector
					if type(measVal) is np.ndarray:
						# Vector
						for ii in range(len(ev)):
							lst=project['componentNames'][mName]
							if lst is not None and len(lst)>ii:
								compName=lst[ii]
							else:
								compName="%d" % (ii)
							
							val=measVal[ii]
							tab.append([
								mName, cName, compName, ("%e" % (val)), ""
							])
							
							widgets.append(self.createWidget(val, conLo, conHi, conNorm, normGiven))
					else:
						# Scalar posing as a vector
						lst=project['componentNames'][mName]
						if lst is not None and len(lst)>0:
							compName=lst[0]
						else:
							compName="%d" % (0)
							
						val=measVal
						
						tab.append([
							mName, cName, compName, ("%e" % (val)), ""
						])
						
						widgets.append(self.createWidget(val, conLo, conHi, conNorm, normGiven))
				else:
					# Handle scalar
					val=measVal
					
					tab.append([
						mName, cName, "", ("%e" % (val)), ""
					])
					
					widgets.append(self.createWidget(val, conLo, conHi, conNorm, normGiven))
				
		model=QPTableModel(
			tab, 
			header=['Name', 'Corner', 'Component', 'Value', 'Value wrt. requirements'], parent=self
		)
		model.setReadOnly(True)
		self.table=QPTable(model, canDelete=False, canCreate=False, canMove=False, parent=self)
		
		for ii in range(len(widgets)):
			w = widgets[ii]
			if w is not None:
				self.table.setIndexWidget(ii, 4, w)
			
		l=QVBoxLayout(self)
		l.setSpacing(4)
		# l.setContentsMargins(0, 0, 0, 0)
		
		l.addWidget(self.table)
		
		l.addStretch(1)
		
		self.setLayout(l)
	
	def createWidget(self, value, lo, hi, norm, normGiven):
		if lo is not None and hi is None:
			relval=(value-lo)/norm
			return QPPerformanceConstraint(relval, "above")
		elif lo is None and hi is not None:
			relval=(value-hi)/norm
			return QPPerformanceConstraint(relval, "below")
		elif lo is not None and hi is not None:
			if value<lo:
				relval=(value-lo)/norm
				return QPPerformanceConstraint(relval, "above")
			
			if value>hi:
				relval=(value-hi)/norm
				return QPPerformanceConstraint(relval, "below")
			
			return None
