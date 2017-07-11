from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from .widgets import *
from ..misc.sqlite import *
from . import resources
from .style import styleWidget
import datetime

__all__ = [ "QPTextResults" ]


class QPTextResults(QWidget):
	def __init__(self, fileName, recId, aspect, t0=0.0, parent=None):
		QWidget.__init__(self, parent)
		
		self.idWidget=QPAdaptiveLineEdit(self)
		self.typeWidget=QPAdaptiveLineEdit(self)
		self.timeWidget=QLineEdit(self)
		self.contentWidget=QPlainTextEdit(self)
		
		self.idWidget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
		self.typeWidget.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
		self.timeWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
		
		self.idWidget.setReadOnly(True)
		self.typeWidget.setReadOnly(True)
		self.timeWidget.setReadOnly(True)
		self.contentWidget.setReadOnly(True)
		self.contentWidget.setLineWrapMode(QPlainTextEdit.NoWrap)
		
		styleWidget(self.contentWidget, ["monospace"])
		
		l=QVBoxLayout(self)
		
		gl=QHBoxLayout()
		gl.addWidget(QLabel("Id"))
		gl.addWidget(self.idWidget)
		gl.addWidget(QLabel("Type"))
		gl.addWidget(self.typeWidget)
		gl.addWidget(QLabel("Time"))
		gl.addWidget(self.timeWidget)
		
		l.addLayout(gl)
		l.addWidget(self.contentWidget)
		
		self.setLayout(l)
		
		db=SQLiteDatabase(fileName)
		rec=db.get(recId)
		if aspect is not None and aspect is not "":
			txt=rec.formatStr(aspect, db)
		else:
			txt=""
		
		self.idWidget.setText("%d" % rec.recordId)
		self.typeWidget.setText(rec.typename[7:])
		self.timeWidget.setText(
			datetime.datetime.fromtimestamp(
				rec.timestamp
			).strftime("%Y-%m-%d %H:%M:%S")
			+ ( " (T0+%.1f)" % (rec.timestamp-t0))
		)
			
		self.contentWidget.setPlainText(txt)
		
if __name__ == "__main__":
	from pprint import pprint
	import sip 
	import sys
	
	sip.setdestroyonexit(True)
	
	app = QApplication(sys.argv)
	
	w=QPTextResults(sys.argv[1], recId=int(sys.argv[2]), aspect=sys.argv[3])
	
	w.show()
	
	app.exec_()
	
	
