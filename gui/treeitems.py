from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ "QPTreeItem", "QPTreeItemRoot", "QPTreeItemInfo", 
		    "QPTreeItemSimulators", "QPTreeItemSimulator", "QPTreeItemFiles", "QPTreeItemFile", 
		    "QPTreeItemVariables", "QPTreeItemVariable", "QPTreeItemAnalyses", "QPTreeItemAnalysis", 
		    "QPTreeItemMeasures", "QPTreeItemMeasure", "QPTreeItemDesignPar", 
		    "QPTreeItemOpPar", "QPTreeItemStatPar", "QPTreeItemTasks"]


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
		return QApplication.style().standardIcon(QStyle.SP_FileIcon)
	
	# Can rename
	def canRename(self):
		return False
	
	# Rename
	def rename(self, newName):
		return False
	
	# Can delete
	def canDelete(self):
		return False
	
	# Default implementation
	def deleteChild(self, ndx):
		return False
		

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
		return QApplication.style().standardIcon(QStyle.SP_MessageBoxInformation)
	
# Files tree item
class QPTreeItemFiles(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Files"
	
	def countChildren(self):
		return len(self.data)
	
	def childItem(self, ndx):
		return QPTreeItemFile(self.data[ndx], self)
	
	def icon(self):
		return QApplication.style().standardIcon(QStyle.SP_DirIcon)
	
	def deleteChild(self, ndx):
		del self.data[ndx]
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
		return QApplication.style().standardIcon(QStyle.SP_DirIcon)
	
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
		return QApplication.style().standardIcon(QStyle.SP_DirIcon)
	
	def deleteChild(self, ndx):
		del self.data[ndx]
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
		return QApplication.style().standardIcon(QStyle.SP_DirIcon)
	
	def deleteChild(self, ndx):
		del self.data[ndx]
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
		return QApplication.style().standardIcon(QStyle.SP_DirIcon)
	
	def deleteChild(self, ndx):
		del self.data[ndx]
		return True
	
# Design parameters tree item
class QPTreeItemDesignPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Design parameters"

# Operating parameters tree item
class QPTreeItemOpPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Operating parameters"

# Statistical parameters tree item
class QPTreeItemStatPar(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Statistical parameters"

# Design tasks tree item
class QPTreeItemTasks(QPTreeItem):
	def __init__(self, data, parentItem):
		QPTreeItem.__init__(self, data, parentItem)
	
	def name(self):
		return "Design tasks"
	
	def icon(self):
		return QApplication.style().standardIcon(QStyle.SP_CommandLink)
	
rootChildren=[
	[ 'info', QPTreeItemInfo ],
	[ 'files', QPTreeItemFiles ],
	[ 'heads', QPTreeItemSimulators ],
	[ 'variables', QPTreeItemVariables ],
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
