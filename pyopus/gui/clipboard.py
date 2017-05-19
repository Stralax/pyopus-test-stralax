from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from copy import deepcopy
import json

from values import version

__all__ = [ 
	'isTreeOnClipboard', 
	'treeToClipboard', 
	'treeFromClipboard' 
]

# Tree payload is a tuple
#  - parent item type name
#  - list of children data
#
# Children data is 
#  - a list of data for parents that store their children in a list
#  - a list of tuples for parents that store their children in a dictionary
#    - dictionary key
#    - data

# Table cells payload is a tuple
#   - QPTable string
#   - list of tuples representing cells
#     - row    (lowest row number in list is 0)
#     - column (lowest column number in list is 0)
#     - data

# Data versio on clipoard must match the version of the application reading the clipboard
# If it does not the data on the clipboard is ignored. 
# Version in an integral part of mime type name. 

def isTreeOnClipboard():
	cb=QGuiApplication.clipboard()
	md=cb.mimeData(QClipboard.Clipboard)
	types=set(md.formats())
	
	return 'pyopus-gui/subtree-'+version in types
	
def treeToClipboard(payload):
	mimeData=QMimeData()
	mimeData.setData("pyopus-gui/subtree-"+version, QByteArray(json.dumps(payload)))
	
	cb=QGuiApplication.clipboard()
	cb.setMimeData(mimeData, QClipboard.Clipboard)

def treeFromClipboard():
	cb=QGuiApplication.clipboard()
	md=cb.mimeData(QClipboard.Clipboard)
	byteArray=md.data("pyopus-gui/subtree-"+version)
	jsonData=byteArray.data()
	payload=json.loads(jsonData)
	return payload
	
	
