# -*- coding: UTF-8 -*-
"""
A simple TkInter/Qt popup with customizable title that displays text. 
"""
import sys, platform

try:
	from PyQt5.QtWidgets import *
	from PyQt5.QtGui import *
	from PyQt5.QtCore import *
	toolkit="Qt"
except:
	try:
		from tkinter import *
		from tkinter.ttk import Frame, Label, Entry, Button
		toolkit="Tkinter"
	except:
		toolkit=None

	
__all__ = [ "popup" ]

if toolkit == "Tkinter":
	class MessageBox(Frame):
		def __init__(self, root, title, message):
			self.title = title
			self.message = message
			self.root = root
			
			super().__init__()   
			self.initUI()
			
		def initUI(self):
	
			self.master.title(self.title)
			self.pack(fill=BOTH, expand=True)

			frame1 = Frame(self)
			frame1.pack(fill=BOTH, expand=True)
			
			ok = Button(frame1, text="Close", command=self.root.destroy)
			ok.pack(side=BOTTOM, fill=Y, expand=False, anchor=CENTER)
			ok.focus_set()
			ok.bind("<Return>", self.close)
			ok.bind("<Escape>", self.close)
			
			hscroll=Scrollbar(frame1, orient=HORIZONTAL)
			hscroll.pack(side=BOTTOM, fill=X)
			
			vscroll=Scrollbar(frame1)
			vscroll.pack(side=RIGHT, fill=Y)
			
			txt = Text(frame1, wrap=NONE)
			txt.configure(font='monospace 10')
			txt.pack(side=TOP, fill=BOTH, expand=True, pady=5, padx=5)
			txt.insert(END, self.message)
			txt.config(state=DISABLED)
			
			hscroll.config(command=txt.xview)
			vscroll.config(command=txt.yview)
			
			txt['yscrollcommand'] = vscroll.set
			txt['xscrollcommand'] = hscroll.set
			
		def close(self, event):
			self.root.destroy()
		
	def popup(title, text, error=False):
		root = Tk()
		app = MessageBox(root, title, text)
		root.geometry("600x400")
		root.mainloop()  

elif toolkit == "Qt":
	class PopupWidget(QWidget):
		def __init__(self, title="KiCad netlister", message="", parent=None, *args):
			QWidget.__init__(self, parent)
			
			self.title=title
			self.message=message
			
			vl=QVBoxLayout(self)
			
			self.txt=QPlainTextEdit(self)
			self.txt.setPlainText(self.message)
			self.txt.setReadOnly(True)
			if platform.platform().startswith('Windows'):
				self.txt.setStyleSheet("font-family: Lucida Console; font-size: 10;")
			else:
				self.txt.setStyleSheet("font-family: Monospace; font-size: 10;")
			vl.addWidget(self.txt)
			
			hl=QHBoxLayout()
			vl.addLayout(hl)
			
			self.btn=QPushButton("Close", self)
			hl.addStretch(1)
			hl.addWidget(self.btn)
			hl.addStretch(1)
			
			self.setLayout(vl)
			
			self.setWindowTitle(title)
			
			self.act=QAction("Close", self)
			self.act.setShortcuts([
				QKeySequence(Qt.Key_Return), 
				QKeySequence(Qt.Key_Enter),
				QKeySequence(Qt.Key_Escape), 
			])
			self.act.triggered.connect(self.close)
			self.act.setShortcutContext(Qt.WidgetWithChildrenShortcut)

			self.addAction(self.act)
			
			self.btn.clicked.connect(self.close)
	
	def popup(title, text, error=False):
		app=QApplication(sys.argv)
		w=PopupWidget(title, text)
		w.resize(600, 400)
		w.show()
		app.exec_()
		
else:
	def popup(title, text, error=False):
		stream=sys.stdout if not error else sys.stderr
		stream.write(title+"\n")
		stream.write("---------"+"\n")
		stream.write(text+"\n")
		stream.flush()
		
if __name__ == '__main__':
	popup("Title", "Hello")
