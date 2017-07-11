from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from ..misc.sqlite import *
from . import resources

__all__ = [ "QPResultsTree" ]


# TODO: add selection, expand, collapse

class QPResultsTree(QWidget):
	def __init__(self, fileName, parent=None):
		QWidget.__init__(self, parent)
		
		self.fileName=fileName
		
		
		splitter=QSplitter(Qt.Vertical, self)
		
		self.tree=QTreeWidget(splitter)
		self.tree.setHeaderHidden(True)
		# self.tree.setHeaderLabels(["Event tree"])
		self.tree.currentItemChanged.connect(self.onTreeItemChanged)
		
		self.aspects=QListWidget(splitter)
		self.aspects.itemClicked.connect(self.onAspectsItemClicked)
		
		splitter.addWidget(self.tree)
		splitter.addWidget(self.aspects)
		
		splitter.setCollapsible(0, False)
		splitter.setCollapsible(1, False)
		splitter.setStretchFactor(0, 5)
		splitter.setStretchFactor(1, 1)
		
		layout=QVBoxLayout(self)
		layout.setContentsMargins(QMargins(0,0,0,0))
		layout.setSpacing(0)
		layout.addWidget(splitter)
		self.setLayout(layout)
		
		root=self.tree.invisibleRootItem()
		root.setData(1, Qt.EditRole, QVariant(0))
		
		self.id2item={ 0: root }
		
		self.lastId=None
		
		self.defaultAspect={}
		
	newDisplay=pyqtSignal(int, str)
	
	def getTaskIcon(self, db, iid):
		try:
			rec=db.get(iid)
		except PyOpusSqliteError:
			return QIcon(":resources/file.png")
		
		ttype=rec.payload.task['type']
		if ttype=="cbd":
			return QIcon(":resources/cbd.png")
		else:
			return QIcon(":resources/file.png")

	def getIcon(self, db, iid, typeName):
		if typeName=="SQLDataTask":
			return self.getTaskIcon(db, iid)
		elif typeName=="SQLDataTaskCBD":
			return QIcon(":resources/cbd.png")
		elif typeName=="SQLDataCorners":
			return QIcon(":resources/corners.png")
		elif typeName=="SQLDataOptIter":
			return QIcon(":resources/performance.png")
		elif typeName=="SQLDataConclusion":
			return QIcon(":resources/sum.png")
		else:
			return QIcon(":resources/file.png")
	
	def getAspectIcon(self, aspect):
		if aspect=="parameters":
			return QIcon(":resources/designpar.png")
		if aspect=="performance":
			return QIcon(":resources/measures.png")
		if aspect=="cost function":
			return QIcon(":resources/scales.png")
		if aspect=="corners":
			return QIcon(":resources/corners.png")
		if aspect=="summary":
			return QIcon(":resources/sum.png")
		else:
			return QIcon(":resources/file.png")
	
	def clearTree(self):
		self.tree.clear()
		self.aspects.clear()
		self.lastId=None
		self.newDisplay.emit(-1, "")
	
	def update(self):
		db=SQLiteDatabase(self.fileName)
		
		ids, parents, names, types = db.getNewNodes(
			self.lastId+1 if self.lastId is not None else 0
		)
		
		if len(ids)>0:
			self.lastId=max(ids)
		
		for ii in range(len(ids)):
			iid=ids[ii]
			parentId=parents[ii]
			name=names[ii]
			typeName=types[ii]
			
			if parentId>=0:
				# Add to existing parent
				parentItem=self.id2item[parentId]
				item=QTreeWidgetItem(parentItem, [name])
				item.setData(1, Qt.EditRole, QVariant(iid))
				item.setData(2, Qt.EditRole, QVariant(typeName))
				icon=self.getIcon(db, iid, typeName)
				item.setIcon(0, icon)
				
				self.id2item[iid]=item
			else:
				# This is root node, do nothing
				pass
			
	def expandToDepth(self, depth):
		self.tree.expandToDepth(depth)
	
	def populateAspectsList(self, db, recId):
		# Clear spects list
		self.aspects.clear()
		
		# Get record
		try:
			rec=db.get(recId)
			aspects=rec.payload.textAspects()
		except PyOpusSqliteError:
			return
		
		# Get default aspect
		if rec.typename in self.defaultAspect:
			defaultAspect=self.defaultAspect[rec.typename]
		elif len(aspects)>0:
			# No default aspect, but have at least one aspect
			# Make first aspect default
			defaultAspect=aspects[0]
			self.defaultAspect[rec.typename]=defaultAspect
		else:
			# No default
			defaultAspect=None
			
		# Populate list
		for aspect in aspects:
			item=QListWidgetItem(aspect, self.aspects)
			item.setIcon(self.getAspectIcon(aspect))
			self.aspects.addItem(item)
			if defaultAspect is not None and aspect==defaultAspect:
				self.aspects.setCurrentItem(item)
		
	@pyqtSlot(QTreeWidgetItem, QTreeWidgetItem)
	def onTreeItemChanged(self, current, previous):
		if current is not None:
			recId=int(current.data(1, Qt.EditRole))
			db=SQLiteDatabase(self.fileName)
			self.populateAspectsList(db, recId)
			
			aspectItem=self.aspects.currentItem()
			if aspectItem is not None:
				self.newDisplay.emit(recId, aspectItem.data(Qt.EditRole))
			else:
				self.newDisplay.emit(recId, "")
			
	@pyqtSlot(QListWidgetItem)		
	def onAspectsItemClicked(self, item):
		aspect=item.data(Qt.EditRole)
		treeItem=self.tree.currentItem()
		if treeItem is not None:
			typeName=treeItem.data(2, Qt.EditRole)
			self.defaultAspect[typeName]=aspect
		
		self.newDisplay.emit(treeItem.data(1, Qt.EditRole), aspect)

if __name__ == "__main__":
	from pprint import pprint
	import sip 
	import sys
	
	@pyqtSlot(int, str)
	def slot(i, n):
		print(i, n)
		
	sip.setdestroyonexit(True)
	
	app = QApplication(sys.argv)
	
	w=QPResultsTree(fileName="corner.sqlite")
	w.newDisplay.connect(slot)
	
	w.update()
	w.expandToDepth(1)
	
	w.show()
	app.exec_()
	
	
