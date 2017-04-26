from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ "QPTreeItem", "QPTreeItemRoot", "QPTreeItemInfo", 
		    "QPTreeItemSimulators", "QPTreeItemSimulator", "QPTreeItemFiles", "QPTreeItemFile", 
		    "QPTreeItemVariables", "QPTreeItemVariable", "QPTreeItemAnalyses", "QPTreeItemAnalysis", 
		    "QPTreeItemMeasures", "QPTreeItemMeasure", "QPTreeItemDesignPar", 
		    "QPTreeItemOpPar", "QPTreeItemStatPar", "QPTreeItemTasks", 
		    
		    "QPTreeItemTaskCBD", "QPTreeItemCBDRequirements", "QPTreeItemCBDDesignPar", 
		    "QPTreeItemCBDCorners", "QPTreeItemCBDCorner", "QPTreeItemCBDSettings",    
		    "QPTreeItemCBDOutput", 
		    ]

# Some of the icons are from / based on
#   https://icons8.com

from pprint import pprint

# Base class for tree items
class QPTreeItem(object):
	def __init__(self, data, parentItem):
		self.data=data
		self.parentItem=parentItem
	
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
	
	# Can rename
	def canRename(self):
		return False
	
	# Rename
	def rename(self, newName):
		return False
	
	# Can delete
	def canDelete(self):
		return False
	
	# Can move children 
	def canMoveChildren(self):
		return False
	
	# Default implementation
	def deleteChild(self, ndx):
		return False
		
	# Move child default implementation (assumes list of children)
	def moveChild(self, src, dest):
		el=self.data[src]
		self.data.insert(dest, el)
		if src<=dest:
			self.data.pop(src)
		else:
			self.data.pop(src+1)
		
# Root tree item	
class QPTreeItemRoot(QPTreeItem):
	def __init__(self, title, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
		self.nodeName=title
	
	def name(self):
		return self.nodeName
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		childData=self.data[rootChildren[ndx][0]]
		ChildClass=rootChildren[ndx][1]
		return ChildClass(childData, self)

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
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
	
	def canMoveChildren(self):
		return True
	
	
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
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
	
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
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
	
	def canMoveChildren(self):
		return True
	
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
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
	
	def canMoveChildren(self):
		return True
	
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
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
	
	def canMoveChildren(self):
		return True
	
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
	
# Design tasks tree item
class QPTreeItemTasks(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		child=self.data[ndx]
		childType=child[1]['type']
		if childType=='cbd':
			return QPTreeItemTaskCBD(child, self)
		
	def name(self):
		return "Design tasks"
	
	def icon(self):
		return QIcon(":resources/design.png")
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		# TODO: delete results file
		# Prevent deletion if a run is in progress
		return True
	
rootChildren=[
	[ 'info', QPTreeItemInfo ],
	[ 'files', QPTreeItemFiles ],
	[ 'variables', QPTreeItemVariables ],
	[ 'heads', QPTreeItemSimulators ],
	[ 'analyses', QPTreeItemAnalyses ],
	[ 'measures', QPTreeItemMeasures ],
	[ 'designpar', QPTreeItemDesignPar ],
	[ 'oppar', QPTreeItemOpPar ],
	[ 'statpar', QPTreeItemStatPar ],
	[ 'tasks', QPTreeItemTasks ],
]

# Level two items

# File tree item
class QPTreeItemFile(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def canRename(self):
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		return True
	
	def canDelete(self):
		return True

# Head tree item
class QPTreeItemSimulator(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def canRename(self):
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		return True
	
	def canDelete(self):
		return True
	
	def icon(self):
		return QIcon(":resources/head.png")

# Variable tree item
class QPTreeItemVariable(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def canRename(self):
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		return True
	
	def canDelete(self):
		return True
	
	def icon(self):
		return QIcon(":resources/variable.png")
	
# Analysis tree item
class QPTreeItemAnalysis(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def canRename(self):
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		return True
	
	def canDelete(self):
		return True
	
	def icon(self):
		return QIcon(":resources/analysis.png")

# Measure tree item
class QPTreeItemMeasure(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def canRename(self):
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		return True
	
	def canDelete(self):
		return True
	
	def icon(self):
		return QIcon(":resources/measure.png")


# CBD task
class QPTreeItemTaskCBD(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return self.data[0]
	
	def canRename(self):
		# TODO: handle results file. Prevent renaming if it exists. 
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		# TODO: handle results file. Prevent renaming if results file exists. 
		return True
	
	def canDelete(self):
		return True
	
	def countChildren(self):
		return len(cbdChildren)
	
	def childItem(self, ndx):
		childKey=cbdChildren[ndx][0]
		child=self.data[1][childKey]
		childClass=cbdChildren[ndx][1]
		return childClass(child, self)
	
	def icon(self):
		return QIcon(":resources/cbd.png")
	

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
	
	def canMoveChildren(self):
		return True
	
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
	
	def canRename(self):
		return True
	
	def rename(self, newName):
		self.data[0]=newName
		return True
	
	def canDelete(self):
		return True
	
	def icon(self):
		return QIcon(":resources/corner.png")

	
cbdChildren=[
	[ 'requirements', QPTreeItemCBDRequirements ],
	[ 'designpar', QPTreeItemCBDDesignPar ],
	[ 'corners', QPTreeItemCBDCorners ],
	[ 'settings', QPTreeItemCBDSettings ],
	[ 'output', QPTreeItemCBDOutput ],
]
	