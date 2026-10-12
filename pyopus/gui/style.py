from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import platform

__all__ = [ 'styleWidget', 'enableWidget', 'showMenuShortcuts' ]

styles = {
	'monospace': "font-family: Monospace;", 
	'folder': "background-color: rgb(200,255,200); color: black;", 
	'error': "background-color: rgb(255,200,200); color: black;", 
	'disabled': "color: gray; background: lightgray;",
}

# Courier is ugly and Monospace is not recognized under Windows
# Set Lucida Console as fixed width font
if platform.platform().startswith('Windows'):
	styles['monospace']="font-family: Lucida Console;"

def styleWidget(w, nameList):
	w.setStyleSheet(" ".join([ styles[s] for s in nameList ]))

def enableWidget(w, flag=True, baselineStyle=[]):
	# w.setReadOnly(not flag)
	w.setEnabled(flag)
	styleWidget(w, baselineStyle if flag else baselineStyle+['disabled'])

# Fix shortcut display in context menus
def showMenuShortcuts(menu):
	for action in menu.actions():
		if action.isSeparator():
			pass
		elif action.menu():
			showMenuShortcuts(action.menu())
		else:
			try:
				action.setShortcutVisibleInContextMenu(True)
			except:
				return
	
