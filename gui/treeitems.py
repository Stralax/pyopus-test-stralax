from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

__all__ = [ "QPTreeItem", "QPTreeItemRoot", "QPTreeItemInfo", 
		    "QPTreeItemSimulators", "QPTreeItemSimulator", "QPTreeItemFiles", "QPTreeItemFile", 
		    "QPTreeItemVariables", "QPTreeItemAnalyses", "QPTreeItemAnalysis", 
		    "QPTreeItemMeasures", "QPTreeItemMeasure", "QPTreeItemDesignPar", 
		    "QPTreeItemOpPar", "QPTreeItemStatPar", "QPTreeItemTasks"]


class QPTreeItem(object):
	canRename=False
	canDelete=False
	canCreateSibling=False
	canCreateChild=False
	
	def __init__(self,  label, content, icon=None, parent=None):
		self.label=label
		self.content=content
		self.parent=parent
		self.children=[]
		self.icon=QApplication.style().standardIcon(QStyle.SP_FileIcon)
	
	def appendChild(self, item, pos=-1):
		item.parent=self
		if pos<0:
			pos=len(self.children)+pos+1
		self.children.insert(pos, item)
	
	def removeChild(self, ndx):
		if ndx<0:
			ndx=len(self.children)+ndx
		self.children.pop(ndx)
		
	def newChild(self, ndx):
		self.appendChild(self.createChild(ndx), ndx)
		
	def child(self, ndx):
		return self.children[ndx]
	
	def countChildren(self):
		return len(self.children)
	
	def parent(self):
		return self.parent
	
	def childIndex(self):
		if self.parent:
			return self.parent.children.index(self)
		return 0
	
	def populate(self):
		self.children=[]
		for ndx in range(len(self.content)):
			self.appendChild(self.createChild(ndx), ndx)

	def canRenamex(self):
		return False
	
	# Update the item based on the content, do not update substructure (children)
	def updateValue(self):
		pass
	
	def updateDataValue(self):
		pass
	
	# Create a child at index ndx
	def createChild(self, ndx):
		pass
	
	
class QPTreeItemRoot(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.appendChild(QPTreeItemInfo("Information", content["info"]))
		self.appendChild(QPTreeItemFiles("Files", content["files"]))
		self.appendChild(QPTreeItemSimulators("Simulator setups", content["heads"]))
		self.appendChild(QPTreeItemVariables("Variables", content["variables"]))
		self.appendChild(QPTreeItemAnalyses("Analyses", content["analyses"]))
		self.appendChild(QPTreeItemMeasures("Measures", content["measures"]))
		self.appendChild(QPTreeItemDesignPar("Design parameters", content["designpar"]))
		self.appendChild(QPTreeItemOpPar("Operating parameters", content["oppar"]))
		self.appendChild(QPTreeItemStatPar("Statistical parameters", content["statpar"]))
		self.appendChild(QPTreeItemTasks("Tasks", content["tasks"]))
		
	
class QPTreeItemInfo(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_MessageBoxInformation)


class QPTreeItemSimulators(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_DirIcon)
		self.populate()
	
	def createChild(self, ndx):
		return QPTreeItemSimulator(self.content[ndx][0], self.content[ndx])

class QPTreeItemSimulator(QPTreeItem):
	canRename=True
	canDelete=True
	
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		
	def canRenamex(self):
		return True
	
	def updateValue(self):
		# Only need to update label
		self.label=self.content[0]
		
	def updateDataValue(self):
		# Only need to update label
		self.content[0]=self.label


class QPTreeItemFiles(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_DirIcon)
		self.populate()
		
	def createChild(self, ndx):
		return QPTreeItemFile(self.content[ndx][0], self.content[ndx])
	
class QPTreeItemFile(QPTreeItem):
	canRename=True
	canDelete=True
	
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_FileIcon)
		
	def canRenamex(self):
		return True
	
	def updateValue(self):
		# Only need to update label
		self.label=self.content[0]
	
	def updateDataValue(self):
		# Only need to update label
		self.content[0]=self.label


class QPTreeItemVariables(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)


class QPTreeItemAnalyses(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_DirIcon)
		self.populate()
	
	def createChild(self, ndx):
		return QPTreeItemAnalysis(self.content[ndx][0], self.content[ndx])

class QPTreeItemAnalysis(QPTreeItem):
	canRename=True
	canDelete=True
	
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		
	def canRenamex(self):
			return True
		
	def updateValue(self):
		# Only need to update label
		self.label=self.content[0]
	
	def updateDataValue(self):
		# Only need to update label
		self.content[0]=self.label
	
	
class QPTreeItemMeasures(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_DirIcon)
		self.populate()
	
	def createChild(self, ndx):
		return QPTreeItemMeasure(self.content[ndx][0], self.content[ndx])
	
class QPTreeItemMeasure(QPTreeItem):
	canRename=True
	canDelete=True
	
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
	
	def canRenamex(self):
		return True
	
	def updateValue(self):
		# Only need to update label
		self.label=self.content[0]
	
	def updateDataValue(self):
		# Only need to update label
		self.content[0]=self.label
	
	
class QPTreeItemDesignPar(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)


class QPTreeItemOpPar(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)


class QPTreeItemStatPar(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)


class QPTreeItemTasks(QPTreeItem):
	def __init__(self, label, content, parent=None):
		QPTreeItem.__init__(self, label, content, parent)
		self.icon=QApplication.style().standardIcon(QStyle.SP_CommandLink)
		
