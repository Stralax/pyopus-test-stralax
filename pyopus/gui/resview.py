from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..misc.sqlite import *
from .restree import *
from .restext import *
from .style import styleWidget
from .fileview import *

import os, platform, datetime

__all__ = [ "QPResultsViewer" ]


class QPResultsViewer(QPFileViewer):
	def __init__(self, fileName, parent=None):
		QPFileViewer.__init__(self, fileName, parent)
		
		self.tree=QPResultsTree(self.realPath, self)
		
		self.viewScroller=QScrollArea(parent=self)
		self.viewScroller.setWidgetResizable(True)
				
		self.splitter=QSplitter(Qt.Horizontal, parent=self)
		self.splitter.addWidget(self.tree)
		self.splitter.addWidget(self.viewScroller)
		
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)
		self.splitter.setStretchFactor(0, 0)
		self.splitter.setStretchFactor(1, 1)
		
		self.vlayout.addWidget(self.splitter)
		
		self.tree.newDisplay.connect(self.showResults)
		
	def statFile(self):
		db=SQLiteDatabase(self.realPath)
		rec=db.get(0)
	
		uuid=rec.payload.uuid
		t0=rec.timestamp
		
		return uuid, t0, True
	
	def clearView(self):
		self.tree.clearTree()
		
	def updateView(self):
		self.tree.update()
		self.tree.expandToDepth(1)
		
	def setViewerError(self, flag):
		if flag:
			styleWidget(self.splitter, ["error"])
		else:
			styleWidget(self.splitter, [])
	
	@pyqtSlot(int, str)
	def showResults(self, resId, aspect):
		self.viewScroller.takeWidget()
		if resId>=0:
			w=QPTextResults(self.realPath, resId, aspect, self.t0, self.viewScroller)
			self.viewScroller.setWidget(w)
		

if __name__=="__main__":
	from pprint import pprint
	import sip 
	import sys
	
	sip.setdestroyonexit(True)
	
	app = QApplication(sys.argv)
	
	w=QPResultsViewer(sys.argv[1])
	
	w.resize(QSize(800, 600))
	w.show()
	app.exec_()
	
	
