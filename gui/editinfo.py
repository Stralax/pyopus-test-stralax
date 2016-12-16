from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from editbase import *

__all__ = [ 'QPEditInfo' ]

class QPEditInfo(QPEditBase):
	def __init__(self, data=None, parent=None, *args):
		QPEditBase.__init__(self, data=data, parent=parent, *args)
		
		layout = QVBoxLayout(self)
		layout.setSpacing(4)
		# Layout should set the minimum and maximum size of the widget
		layout.setSizeConstraint(QLayout.SetMinAndMaxSize);
		
		layout.addWidget(QLabel("Project details", self))
		layout.addWidget(QLabel("File format version: "+data['version'], self))
		
		# Add a stretch at the bottom so that when member widgets shrink they are ordered at the top
		layout.addStretch(1)
		self.setLayout(layout)
		
if __name__=='__main__':
	from pprint import pprint
	import sip 
	import sampledata
	sip.setdestroyonexit(True)

	app = QApplication([])
	
	# Create scroll area
	sa=QScrollArea()
	sa.setWindowTitle("Info editor demo")
	sa.setWidgetResizable(True)
	
	# Add widget
	win=QPEditInfo(sampledata.data['info'])
	sa.setWidget(win)
	
	# Show and run
	sa.show()
	app.exec_()
	
	# Print data
	pprint(sampledata.data)
	
	

