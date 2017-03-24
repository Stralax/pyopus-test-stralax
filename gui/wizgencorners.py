from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from table import *
from delegates import QPComboBox
from dumptools import validateIdentifier, validateAlphanumeric, readNumeric, QPDumpError

import itertools

__all__ = [ "QPWizardCorners" ]


class QPCornerGenError(Exception):
	def __init__(self, message, *args):
		self.message=message
		super(QPCornerGenError, self).__init__(message, *args)

class QPWizardCorners(QWizard):
	def __init__(self, data, parent=None, *args):
		QWizard.__init__(self, parent=parent, *args)
		
		self.addPage(HeadsPage(data))
		self.addPage(ModulesPage(data))
		self.addPage(ParametersPage(data))
		self.addPage(NamingPage(data))
		self.pp=PreviewPage(data)
		self.addPage(self.pp)
	
		self.setWindowTitle("Corners Wizard")
		
		self.setMaximumHeight(600)
	
	# No need to define accept, caller can check the ok member
	
	def output(self):
		if self.result()==QDialog.Accepted:
			return self.pp.corners
		else:
			return None
		
class HeadsPage(QWizardPage):
	def __init__(self, data, parent=None, *args):
		QWizardPage.__init__(self, parent=parent, *args)
		
		self.data=data
		
		self.headsBox=QPComboBox(self)
		
		self.setTitle("Simulator setup selection")
		
		self.registerField("headindex", self.headsBox, "currentIndex")
		self.registerField("headname", self.headsBox, "currentText")
		
		layout=QVBoxLayout(self)
		
		l=QLabel(
			"Select the simulator setup. Module variations will be generated for this setup. "
		)
		l.setWordWrap(True)
		
		layout.addWidget(l)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(self.headsBox)
		
		layout.addStretch(1)
		self.setLayout(layout)
	
	def initializePage(self):
		# Initialize always
		hlist = [ h[0] for h in self.data['heads'] ]
		
		for ii in range(self.headsBox.count()):
			self.headsBox.removeItem(ii)
		for ii in range(len(hlist)):
			self.headsBox.addItem(hlist[ii], QVariant(ii))
	
	# Disable cleanup, keep last set values
	def cleanupPage(self):
		pass
	
class QPModulesTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Group name", "Module name", "Alias"], 
			sortingIndices=[], 
			parent=None, *args
		)
	
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			row=index.row()
			col=index.column()
			return QVariant(self.mylist[row][col])
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if col>=0 or col<=2:
			self.mylist[row][col]=value
			self.dataChanged.emit(index, index)
			return True
		
		return False
	
class ModulesPage(QWizardPage):
	def __init__(self, data, parent=None, *args):
		QWizardPage.__init__(self, parent=parent, *args)
		self.data=data
		
		self.oldHeadIndex=None
		
		self.table=[]
		
		self.setTitle("Module groups")
		self.tableModel=QPModulesTableModel(self.table, parent=self)
		self.tableWidget=QPTable(self.tableModel, parent=self)
		self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
		
		self.registerField("moduletable", self.tableWidget, "dataTable")
		
		layout=QVBoxLayout(self)
		
		l=QLabel(
			"Modules are gouped based on the group name in this table. "
			"In every corner one module from every group is included. "+
			"If you don't want any of the listed modules in the generated corners, "+
			"you can delete the row or set the group name to an empty string. "+
			"Aliases can be incorporated into the names of the generated corners. "
		)
		l.setWordWrap(True)
		
		layout.addWidget(l)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(self.tableWidget)
		
		layout.addStretch(1)
		self.setLayout(layout)
		
	def initializePage(self):
		# Initialize always
		headIndex=self.field("headindex") # Get this from previous step
		
		# Skip initialization if head index is left unchanged
		if headIndex==self.oldHeadIndex:
			return 
		self.oldHeadIndex=headIndex
		
		self.table=[['', m[0], m[0]] for m in self.data['heads'][headIndex][1]['moddefs']]
		
		self.tableModel=QPModulesTableModel(self.table, parent=self)
		self.tableWidget.setModel(self.tableModel)
	
	# Disable cleanup, keep last set values
	def cleanupPage(self):
		pass
	
class QPParamsTableModel(QPTableModel):
	def __init__(self, data, parent=None, *args):
		QPTableModel.__init__(
			self, data, 
			header=[ "Name", "Value", "Alias"], 
			sortingIndices=[], 
			parent=None, *args
		)
	
	def data(self, index, role):
		if not index.isValid():
			return None
		elif role == Qt.DisplayRole or role == Qt.EditRole:
			row=index.row()
			col=index.column()
			return QVariant(self.mylist[row][col])
		else:
			return None
	
	def setData(self, index, value, role):
		row=index.row()
		col=index.column()
		if col>=0 or col<=2:
			self.mylist[row][col]=value
			self.dataChanged.emit(index, index)
			return True
		else:
			return False

class ParametersPage(QWizardPage):
	def __init__(self, data, parent=None, *args):
		QWizardPage.__init__(self, parent=parent, *args)
		self.data=data
		
		self.table=[]
		
		self.first=True
		
		self.setTitle("Parameter values")
		self.tableModel=QPParamsTableModel(self.table, parent=self)
		self.tableWidget=QPTable(self.tableModel, parent=self)
		self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
		
		self.registerField("paramtable", self.tableWidget, "dataTable")
		
		layout=QVBoxLayout(self)
		
		l=QLabel(
			"Specify the values of parameters that will be used for building corners. "
			"Multiple valeus can be specified for one parameter (one per row). "+
			"Aliases can be incorporated into the names of the generated corners. "
		)
		l.setWordWrap(True)
		
		layout.addWidget(l)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(self.tableWidget)
		
		layout.addStretch(1)
		self.setLayout(layout)
		
	def initializePage(self):
		# Initialize only the first time
		if not self.first:
			return
		self.first=False
		
		self.table=[]
		
		for opp in self.data['oppar']:
			self.table.append([opp[0], opp[1], ''])
			self.table.append([opp[0], opp[2], ''])
		
		for sp in self.data['statpar']:
			self.table.append([sp[0], '0.0', ''])
					
		self.tableModel=QPParamsTableModel(self.table, parent=self)
		self.tableWidget.setModel(self.tableModel)
	
	# Disable cleanup, keep last set values
	def cleanupPage(self):
		pass
	
class NamingPage(QWizardPage):
	def __init__(self, data, parent=None, *args):
		QWizardPage.__init__(self, parent=parent, *args)
		self.data=data
		
		self.first=True
		
		self.setTitle("Naming the corners")
		
		self.prefixBox=QLineEdit(self)
		self.enumerateCheckbox=QCheckBox(self)
		self.startBox=QLineEdit(self)
		
		self.registerField("prefix", self.prefixBox, "text")
		self.registerField("enumerate", self.enumerateCheckbox)
		self.registerField("start", self.startBox)
		
		layout=QVBoxLayout(self)
		
		l=QLabel(
			"Set the prefix and enumeration of corners. If module name and parameter value "+
			"alisases will be included in the corner name. "
		)
		l.setWordWrap(True)
		
		layout.addWidget(l)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Name prefix", self))
		layout.addWidget(self.prefixBox)
		layout.addSpacing(2*layout.spacing())
		self.enumerateCheckbox.setText("Enumerate the corners")
		layout.addWidget(self.enumerateCheckbox)
		layout.addSpacing(2*layout.spacing())
		layout.addWidget(QLabel("Start enumeration at", self))
		layout.addWidget(self.startBox)
		
		
		layout.addStretch(1)
		self.setLayout(layout)
		
	def initializePage(self):
		# Initialize only the first time this function is called
		if not self.first:
			return
		self.first=False
		
		self.setField("prefix", "c")
		self.setField("enumerate", True)
		self.setField("start", 1)
		
	# Disable cleanup, keep last set values
	def cleanupPage(self):
		pass
	
class PreviewPage(QWizardPage):
	def __init__(self, data, parent=None, *args):
		QWizardPage.__init__(self, parent=parent, *args)
		self.data=data
		
		self.ok=False
		
		self.reportBox=QPlainTextEdit(self)
		self.reportBox.setReadOnly(True)
		
		layout=QVBoxLayout(self)
		
		l=QLabel(
			"Set the prefix and enumeration of corners. If module name and parameter value "+
			"alisases will be included in the corner name. "
		)
		l.setWordWrap(True)
		
		layout.addWidget(self.reportBox)
		
		self.setLayout(layout)
		
	def initializePage(self):
		# Collect module groups
		headName=self.field("headname")
		
		self.ok=False
		
		try:
			# Collect aliases, verify module names, collect groups
			modAliases={}
			groups={}
			groupOrder=[]
			for row in self.field("moduletable"):
				grpName=row[0].strip()
				modName=row[1].strip()
				alias=row[2].strip()
				
				# Skip modules with no group
				if len(grpName)<=0:
					continue
				
				if not validateIdentifier(modName):
					raise QPCornerGenError("Module name '"+modName+"' is not a valid identifier.")
				
				if modName in modAliases:
					raise QPCornerGenError("Module name '"+modName+"' appears twice in modules table.")
				
				if len(alias)>0:
					if not validateAlphanumeric(alias):
						raise QPCornerGenError("Alias '"+alias+"' for module '"+modName+"' is not an alphanumeric string.")
					modAliases[modName]=alias.lower()
				else:
					modAliases[modName]=None
				
				if grpName not in groups:
					groupOrder.append(grpName)
					groups[grpName]=[]
					
				groups[grpName].append(modName)
				
			# Collect parameters
			paramAliases={}
			params={}
			paramOrder=[]
			for row in self.field("paramtable"): 
				paramName=row[0].strip()
				paramValue=row[1].strip()
				alias=row[2].strip()
				
				if not validateIdentifier(paramName):
					raise QPCornerGenError("Parameter name '"+modName+"' is not a valid identifier.")
				
				try:
					paramParsed=readNumeric(paramValue)
				except QPDumpError as e:
					raise QPCornerGenError("Failed to parse value '"+paramValue+"' for parameter '"+paramName+"'. \n"+e.message)
				
				if len(alias)>0:
					if not validateAlphanumeric(alias):
						raise QPCornerGenError("Alias '"+alias+"' for '"+paramName+"'='"+paramValue+"' is not an alphanumeric string.")
					paramAliases[(paramName, paramValue)]=alias.lower()
				else:
					paramAliases[(paramName, paramValue)]=None
				
				if paramName not in params:
					paramOrder.append(paramName)
					params[paramName]=[]
					
				params[paramName].append((paramValue, paramParsed))
			
			pfx=self.field("prefix")
			if not validateIdentifier(pfx):
				raise QPCornerGenError("Corner name prefix '"+pfx+"' is not a valid identifier.")
			
			enum=self.field("enumerate")
			
			try:
				start=int(self.field("start"))
			except Exception as e:
				raise QPCornerGenError("Bad initial value for enumeration.\n"+e.message)
			
			# Generate corners
			lst=[]
			for name in groupOrder:
				lst.append(groups[name])
			for name in paramOrder:
				lst.append(params[name])
			
			txt=""
			corners=[]
			cornerNames=set([])
			ii=0
			for c in itertools.product(*lst):
				# Prefix and numbering
				cornerName=pfx.lower()
				if enum:
					cornerName+=str(start+ii)
				
				# Generate corner, add aliases
				c=list(c)
				corner={ 'params': [], 'modules': [] }
				for name in groupOrder:
					modName=c.pop(0)
					corner['modules'].append([modName])
					if modName in modAliases and modAliases[modName] is not None:
						cornerName+="_"+modAliases[modName]
				
				for paramName in paramOrder:
					paramValue, paramParsed = c.pop(0)
					corner['params'].append([paramName, paramValue])
					key=(paramName, paramValue)
					if key in paramAliases and paramAliases[key] is not None:
						cornerName+="_"+paramAliases[key]
				
				# Add to list of names
				txt+="  "+cornerName+"\n"
				
				# Check uniqueness
				if cornerName in cornerNames:
					raise QPCornerGenError(
						"Duplicate corner name '"+cornerName+"'. \n"+
						"Turn on corner numbering or check all entries have unique aliases. \n\n"+
						"Generated corner names: \n"+txt)
				cornerNames.add(cornerName)
				
				corners.append([cornerName, corner])
				ii+=1
			
			# Prepare output
			txt=str(len(corners))+" corner(s) generated. \n"
			ii=1
			for c in corners:
				txt+="  "+str(ii)+": "+c[0]+"\n"
				ii+=1
				
			self.ok=True
			self.corners=corners
			
		except QPCornerGenError as e:
			txt=e.message
		
		self.reportBox.setPlainText(txt)
		if self.ok:
			self.setTitle("Confirm generated corners")
		else: 
			self.setTitle("Error")
	
	def isComplete(self):
		return self.ok
	
if __name__ == '__main__':
	from pprint import pprint
	import sip 
	import sampledata
	sip.setdestroyonexit(True)

	app = QApplication([])
	
	w=QPWizardCorners(sampledata.data)
	w.setModal(True)
	w.exec_()
	
	corners = w.output()
	if corners is not None:
		pprint(corners)
	else:
		print "Failed"
	
	
	
	

