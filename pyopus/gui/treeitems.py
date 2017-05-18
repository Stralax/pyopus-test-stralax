from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from copy import deepcopy
import inspect

# Default values
from values import *

# Editors
from editnone import *
from editinfo import *
from editfiles import *
from editfile import *
from editheads import *
from edithead import *
from editvars import *
from editvar import *
from editanalyses import *
from editanalysis import *
from editmeasures import *
from editmeasure import *
from editdesignpar import *
from editoppar import *
from editstatpar import *

from edittask import *

from editcbdreq import *
from editcbddesignpar import *
from editcbdcorner import *
from editcbdcorners import *
from editcbdsettings import *
from editcbdoutput import *

# Task creators
from cbdnew import *

__all__ = [ "QPTreeItem", "QPTreeItemProjectRoot", "QPTreeItemTasksRoot", "QPTreeItemInfo", 
		    "QPTreeItemSimulators", "QPTreeItemSimulator", "QPTreeItemFiles", "QPTreeItemFile", 
		    "QPTreeItemVariables", "QPTreeItemVariable", "QPTreeItemAnalyses", "QPTreeItemAnalysis", 
		    "QPTreeItemMeasures", "QPTreeItemMeasure", "QPTreeItemDesignPar", 
		    "QPTreeItemOpPar", "QPTreeItemStatPar", 
		    
		    "QPTreeItemTaskCBD", "QPTreeItemCBDRequirements", "QPTreeItemCBDDesignPar", 
		    "QPTreeItemCBDCorners", "QPTreeItemCBDCorner", "QPTreeItemCBDSettings",    
		    "QPTreeItemCBDOutput", 
		    "itemEditorMap", "DefaultEditorClass", "name2class"
		    ]


# Some of the icons are from / based on
#   https://icons8.com

from pprint import pprint

def buildDictKeysIndex(dictKeys):
	if dictKeys is None:
		return None, None, None
	else:
		type2index={}
		type2key={}
		for ii in range(len(dictKeys)):
			n, t = dictKeys[ii]
			type2index[t]=ii
			type2key[t]=n
			
		return dictKeys, type2index, type2key
	
# Base class for tree items
# Contains information what can be done with a node in the tree
# What can be done in the editor is defined in editor classes
class QPTreeItem(object):
	dictKeys, type2index, type2key = buildDictKeysIndex(None)
	
	def __init__(self, data, parentItem):
		self.data=data
		self.parentItem=parentItem
		
		if self.dictKeys is not None:
			self.type2index = {}
			for ii in range(len(self.dictKeys)):
				n, t = self.dictKeys[ii]
				self.type2index[t]=ii
	
	# Default implementation
	def name(self):
		return "Unnamed"
	
	# Parent item
	def parent(self):
		return self.parentItem
	
	# Default implementation
	def countChildren(self):
		return 0
	
	# Must override this method
	def childItem(self, ndx):
		return None
	
	# Icon
	def icon(self):
		return QIcon(":resources/file.png")
	
	def canRenameChildren(self):
		return False
	
	# Can delete children
	def canDeleteChildren(self):
		return False
	
	# Can move children 
	def canMoveChildren(self):
		return False
	
	# Can create children
	def canCreateChildren(self):
		return False
	
	# Rename child default implementation 
	# (assumes list of children, name is first element of child list)
	def renameChild(self, ndx, name):
		self.data[ndx][0]=name
		return True
	
	# Delete child default implementation (assumes list of children)
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
		
	# Move child default implementation (assumes list of children)
	def moveChild(self, src, dest):
		el=self.data[src]
		self.data.insert(dest, el)
		if src<=dest:
			self.data.pop(src)
		else:
			self.data.pop(src+1)
		return True
	
	# Create a child, no default implementation
	def createChild(self, ndx):
		pass
	
	# Return child template (by default no template is defined)
	def childTemplate(self):
		return None
	
	def copyChildren(self, indices):
		children=[]
		for ndx in indices:
			child=self.childItem(ndx)
			children.append((type(child).__name__, child.data))
		
		# Return payload (parent type name, [(child type name, data), ...])
		return (type(self).__name__, children)
	
	def pasteOverwrites(self, payload, position=-1):
		if self.dictKeys is not None:
			return True
		else:
			return False
	
	def canPasteChildren(self, payload, position=-1):
		return payload[0] == type(self).__name__
			
		
	# Paste children, position is ignored when pasting in a dictionary. 
	# The type name is used insted for positioning a child. 
	def pasteChildren(self, payload, position=-1):
		if position<0:
			position=len(self.data)+1
		
		# Build a list of pairs (index, data)
		ndxs=[]
		if self.dictKeys is not None:
			# Children in a dict
			for entry in payload[1]:
				cls=name2class[entry[0]]
				ndx=self.type2index[cls]
				key=self.type2key[cls]
				value=entry[1]
				self.data[key]=value
				ndxs.append(ndx)
		else: 
			# Children in a list
			dataList=[entry[1] for entry in payload[1]]
		
			for ii in range(len(dataList)):
				self.data.insert(position+ii, dataList[ii])
				ndxs.append(position+ii-1)
				
		return ndxs
			 
# Level one items
	
# Info tree item
class QPTreeItemInfo(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Information"
	
	def icon(self):
		return QIcon(":resources/info.png")
	
# Files tree item
class QPTreeItemFiles(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Files & folders"
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemFile(self.data[ndx], self)
	
	def icon(self):
		return QIcon(":resources/folder-open.png")
	
	def canRenameChildren(self):
		return True
	
	def canMoveChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	def createChild(self, ndx):
		self.data.insert(ndx, deepcopy(self.childTemplate()))
		return True
	
	def childTemplate(self):
		return blankFile
	
# Heads tree item
class QPTreeItemSimulators(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Simulator setups"
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemSimulator(self.data[ndx], self)
	
	def icon(self):
		return QIcon(":resources/heads.png")
	
	def canRenameChildren(self):
		return True
	
	def canMoveChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	def createChild(self, ndx):
		self.data.insert(ndx, deepcopy(self.childTemplate()))
		return True
	
	def childTemplate(self):
		return blankHead
	
# Variables tree item
class QPTreeItemVariables(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Predefined variables"
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemVariable(self.data[ndx], self)
	
	def icon(self):
		return QIcon(":resources/variables.png")
	
	def canRenameChildren(self):
		return True
	
	def canMoveChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	def createChild(self, ndx):
		self.data.insert(ndx, deepcopy(self.childTemplate()))
		return True
	
	def childTemplate(self):
		return blankVariable
		
# Analyses tree item
class QPTreeItemAnalyses(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Analyses"
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemAnalysis(self.data[ndx], self)
	
	def icon(self):
		return QIcon(":resources/analyses.png")
	
	def canRenameChildren(self):
		return True
	
	def canMoveChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	def createChild(self, ndx):
		self.data.insert(ndx, deepcopy(self.childTemplate()))
		return True
	
	def childTemplate(self):
		return blankAnalysis
	
# Measures tree item
class QPTreeItemMeasures(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Measures"
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemMeasure(self.data[ndx], self)
	
	def icon(self):
		return QIcon(":resources/measures.png")
	
	def canRenameChildren(self):
		return True
	
	def canMoveChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	def createChild(self, ndx):
		self.data.insert(ndx, deepcopy(self.childTemplate()))
		return True
	
	def childTemplate(self):
		return blankMeasure
	
# Design parameters tree item
class QPTreeItemDesignPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Design parameters"
	
	def icon(self):
		return QIcon(":resources/designpar.png")
	
# Operating parameters tree item
class QPTreeItemOpPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Operating parameters"
	
	def icon(self):
		return QIcon(":resources/oppar.png")
	
# Statistical parameters tree item
class QPTreeItemStatPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Statistical parameters"
	
	def icon(self):
		return QIcon(":resources/statpar.png")
	
# Level two items

# File tree item
class QPTreeItemFile(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]

# Head tree item
class QPTreeItemSimulator(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def icon(self):
		return QIcon(":resources/head.png")

# Variable tree item
class QPTreeItemVariable(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def icon(self):
		return QIcon(":resources/variable.png")
	
# Analysis tree item
class QPTreeItemAnalysis(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def icon(self):
		return QIcon(":resources/analysis.png")

# Measure tree item
class QPTreeItemMeasure(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def icon(self):
		return QIcon(":resources/measure.png")


# CBD requirements tree item
class QPTreeItemCBDRequirements(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Requirements"
	
	def icon(self):
		return QIcon(":resources/requirements.png")

# CBD design parameters tree item
class QPTreeItemCBDDesignPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Parameters"
	
	def icon(self):
		return QIcon(":resources/designpar.png")
	
# CBD corners tree item
class QPTreeItemCBDCorners(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Corners"	
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemCBDCorner(self.data[ndx], self)
	
	def icon(self):
		return QIcon(":resources/corners.png")
	
	def canRenameChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	def canMoveChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	def createChild(self, ndx):
		self.data.insert(ndx, deepcopy(self.childTemplate()))
		return True
	
	def childTemplate(self):
		return blankCorner
	
# CBD settings tree item
class QPTreeItemCBDSettings(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Settings"
	
	def icon(self):
		return QIcon(":resources/settings.png")
	
# CBD output tree item
class QPTreeItemCBDOutput(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Output"
	
	def icon(self):
		return QIcon(":resources/output.png")

# CBD corner tree item
class QPTreeItemCBDCorner(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]	
	
	def icon(self):
		return QIcon(":resources/corner.png")

# CBD task
class QPTreeItemTaskCBD(QPTreeItem):
	dictKeys, type2index, type2key = buildDictKeysIndex(
		[
			[ 'requirements', QPTreeItemCBDRequirements ],
			[ 'designpar', QPTreeItemCBDDesignPar ],
			[ 'corners', QPTreeItemCBDCorners ],
			[ 'settings', QPTreeItemCBDSettings ],
			[ 'output', QPTreeItemCBDOutput ],
		]
	)
	
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def countChildren(self):
		return len(QPTreeItemTaskCBD.dictKeys)
	
	def childItem(self, ndx):
		childKey=QPTreeItemTaskCBD.dictKeys[ndx][0]
		child=self.data[1][childKey]
		childClass=QPTreeItemTaskCBD.dictKeys[ndx][1]
		return childClass(child, self)
	
	def icon(self):
		return QIcon(":resources/cbd.png")

# Root project tree item	
class QPTreeItemProjectRoot(QPTreeItem):
	dictKeys, type2index, type2key = buildDictKeysIndex(
		[
			[ 'info', QPTreeItemInfo ],
			[ 'files', QPTreeItemFiles ],
			[ 'variables', QPTreeItemVariables ],
			[ 'heads', QPTreeItemSimulators ],
			[ 'analyses', QPTreeItemAnalyses ],
			[ 'measures', QPTreeItemMeasures ],
			[ 'designpar', QPTreeItemDesignPar ],
			[ 'oppar', QPTreeItemOpPar ],
			[ 'statpar', QPTreeItemStatPar ],
		]
	)
	
	def __init__(self, title, data, parentItem=None):
		QPTreeItem.__init__(self, data, parentItem)
		self.nodeName=title
	
	def name(self):
		return self.nodeName
	
	def countChildren(self):
		return len(QPTreeItemProjectRoot.dictKeys)
	
	def childItem(self, ndx):
		childData=self.data[QPTreeItemProjectRoot.dictKeys[ndx][0]]
		ChildClass=QPTreeItemProjectRoot.dictKeys[ndx][1]
		return ChildClass(childData, self)

# Root tasks tree item	
class QPTreeItemTasksRoot(QPTreeItem):
	def __init__(self, data, parentItem=None):
		QPTreeItem.__init__(self, data, parentItem)
		
	def name(self):
		return "Design tasks"
	
	def countChildren(self):
		return len(self.data['tasks'])
	
	def childItem(self, ndx):
		childData=self.data['tasks'][ndx]
		return QPTreeItemTaskCBD(childData, self)
	
	def canRenameChildren(self):
		return True
	
	def canDeleteChildren(self):
		return True
	
	# Can move children 
	def canMoveChildren(self):
		return True
	
	def canCreateChildren(self):
		return True
	
	# Override, because we are not editing an immediate child
	def renameChild(self, ndx, name):
		self.data['tasks'][ndx][0]=name
		return True
	
	# Override, because we are not editing an immediate child
	def deleteChild(self, ndx):
		del self.data['tasks'][ndx]
		return True
		
	# Override, because we are not editing an immediate child
	def moveChild(self, src, dest):
		el=self.data['tasks'][src]
		self.data['tasks'].insert(dest, el)
		if src<=dest:
			self.data['tasks'].pop(src)
		else:
			self.data['tasks'].pop(src+1)
		return True
	
	def createChild(self, ndx):
		# Start a wizard, for now only create a new CBD task
		tmp=newCBDTask(self.data)
		self.data['tasks'].insert(ndx, tmp)
		return True
	
# Map from item type to editor class
itemEditorMap={
	QPTreeItemInfo: QPEditInfo, 
	QPTreeItemFiles: QPEditFiles, 
	QPTreeItemFile: QPEditFile, 
	QPTreeItemSimulators: QPEditHeads,
	QPTreeItemSimulator: QPEditHead,
	QPTreeItemVariables: QPEditVariables,
	QPTreeItemVariable: QPEditVariable,
	QPTreeItemAnalyses: QPEditAnalyses,
	QPTreeItemAnalysis: QPEditAnalysis,
	QPTreeItemMeasures: QPEditMeasures,
	QPTreeItemMeasure: QPEditMeasure,
	QPTreeItemDesignPar: QPEditDesignPar,
	QPTreeItemOpPar: QPEditOpPar, 
	QPTreeItemStatPar: QPEditStatPar, 
	
	QPTreeItemTaskCBD: QPEditTask,
	QPTreeItemCBDRequirements: QPEditCBDRequirements,
	QPTreeItemCBDDesignPar: QPEditCBDDesignPar,
	QPTreeItemCBDCorner: QPEditCBDCorner,
	QPTreeItemCBDCorners: QPEditCBDCorners,
	QPTreeItemCBDSettings: QPEditCBDSettings,
	QPTreeItemCBDOutput: QPEditCBDOutput, 
}

DefaultEditorClass=QPEditNone

# Class name to class map 
name2class={}
for className in __all__:
	cls=eval(className)
	if inspect.isclass(cls) and QPTreeItem in cls.mro():
		name2class[className]=cls
