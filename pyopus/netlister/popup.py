# -*- coding: UTF-8 -*-
"""
A simple TkInter popup with customizable title that displays text. 
"""

from tkinter import Tk, Text, TOP, BOTH, X, N, LEFT, RIGHT, DISABLED, StringVar, END
from tkinter.ttk import Frame, Label, Entry, Button

__all__ = [ "popup" ]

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

		txt = Text(frame1)
		txt.pack(fill=BOTH, pady=5, padx=5, expand=True)           
		txt.insert(END, self.message)
		txt.config(state=DISABLED)
		
		frame2 = Frame(self)
		frame2.pack(fill=BOTH, expand=True)
		
		ok = Button(frame2, text="Close", command=self.root.destroy)
		ok.pack(side=RIGHT)
		ok.focus_set()
		ok.bind("<Return>", self.close)
		ok.bind("<Escape>", self.close)
	
	def close(self, event):
		self.root.destroy()
	
def popup(title, text):
	root = Tk()
	app = MessageBox(root, title, text)
	root.mainloop()  

if __name__ == '__main__':
	popup("Title", "Hello")
