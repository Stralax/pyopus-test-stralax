from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

import math

__all__ = [ 'QPRelativePosition', 'QPPerformanceConstraint' ]

class QPRelativePosition(QWidget):
	def __init__(self, pos, hborder=4, vborder=6, parent=None, *args):
		QWidget.__init__(self, parent, *args)
		self.pos=pos 
		self.hborder=hborder
		self.vborder=vborder
		
	def setPos(self, pos):
		self.pos=pos 
		self.update()
		
	def minimumSizeHint(self):
		return QSize(50+2*self.hborder, 10+2*self.vborder);
	
	def paintEvent(self, ev):
		w=self.width()
		h=self.height()
		
		we=w-2*self.hborder
		he=h-2*self.vborder
		
		pos=self.pos
		pos=pos if pos>=0.0 else 0.0
		pos=pos if pos<=1.0 else 1.0
		
		dw=math.floor(we*pos)
				
		p=QPainter(self)
		p.setRenderHint(QPainter.Antialiasing, False)
		
		# Frame
		p.setBrush(QBrush(Qt.lightGray))
		p.setPen(QPen(Qt.black))
		p.drawRect(self.hborder, self.vborder, we, he)
		
		# Indicator
		p.setBrush(QBrush(Qt.green))
		p.drawRect(self.hborder, self.vborder, dw, he)
		
		
class QPPerformanceConstraint(QWidget):
	def __init__(self, pos, constraint='above', lo=-10.0, hi=10.0, tick=1.0, hborder=4, vborder=6, parent=None, *args):
		QWidget.__init__(self, parent, *args)
		self.pos=pos 
		self.constraint=constraint
		self.lo=lo
		self.hi=hi
		self.tick=tick
		self.hborder=hborder
		self.vborder=vborder
		
	def setPos(self, pos):
		self.pos=pos 
		self.update()
		
	def minimumSizeHint(self):
		return QSize(50+2*self.hborder, 10+2*self.vborder);
	
	def paintEvent(self, ev):
		w=self.width()
		h=self.height()
		
		we=w-2*self.hborder
		he=h-2*self.vborder
		
		rel=self.pos
		if rel is not None:
			rel=rel if rel>=self.lo else self.lo
			rel=rel if rel<=self.hi else self.hi
			
			w0=round(we*(-self.lo/(self.hi-self.lo)))
			dw=math.floor(we*rel/(self.hi-self.lo))
			
			if (
				(self.constraint=='above' and rel>=0) or
				(self.constraint=='below' and rel<=0)
			):
				baseColor=QColor(Qt.green)
			else:
				baseColor=QColor(Qt.red)
		else:
			baseColor=QColor(Qt.red)
			
		p=QPainter(self)
		pen=p.pen()
		pen.setWidth(0)
		p.setPen(pen)
		p.setRenderHint(QPainter.Antialiasing, False)
		pen=p.pen()
		pen.setWidth(0)
		p.setPen(pen)
		
		# Frame
		if rel is not None:
			p.setBrush(QBrush(baseColor.lighter(180)))
		else:
			p.setBrush(QBrush(baseColor))
		p.setPen(QPen(Qt.black))
		p.drawRect(self.hborder, self.vborder, we, he)
		
		if rel is not None:
			# Indicator
			p.setRenderHint(QPainter.Antialiasing, False)
			p.setBrush(QBrush(baseColor))
			if dw>=0:
				p.drawRect(self.hborder+w0, self.vborder, dw, he)
			else:
				p.drawRect(self.hborder+w0+dw, self.vborder, -dw, he)
		# Tick list
		tlist=[]
		tnl=math.ceil(self.lo/self.tick)
		tnh=math.floor(self.hi/self.tick)
		
		# Ticks
		p.setRenderHint(QPainter.Antialiasing, False)
		
		ypos=math.floor(0.25*he)
		ypos=ypos if ypos>2 else 2
		for pos in [ ii*self.tick for ii in range(tnl, tnh+1) ]:
			xpos=self.hborder+math.floor(we*(pos-self.lo)/(self.hi-self.lo))
			p.drawLine(xpos, h-self.vborder-1, xpos, h-self.vborder-ypos-1)
		
		
		
		
if __name__=='__main__':
	import sip, sys
	
	sip.setdestroyonexit(True)
	
	app = QApplication(sys.argv)
	
	ind = QPRelativePosition(0.5)
	ind.show()
	
	app.exec_()
	
	
