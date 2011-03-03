# Functional interface to gui thread running a PlotPanel manager. 
# Copyright 2008 Arpad Buermen

from wxmgr import *
from matplotlib import rcParams
import os

__all__ = [ 'init', 'shutdown', 'setTalkback', 'updateRCParams', 
			'plot', 'semilogx', 'semilogy', 'loglog', 
			'setXAxisScale', 'setYAxisScale', 
			'grid', 'xgridline', 'ygridline', 
			'getXlim', 'getYlim', 'getRlim', 'setXlim', 'setYlim', 'setRlim', 'autoscale', 
			'legend', 'xlabel', 'ylabel', 'title', 'text', 'annotate', 
			'figure', 'setFigure', 'getFigure', 'getAllFigures', 'closeFigure', 'closeAllFigures', 'clearFigure', 
			'showFigure', 'raiseFigure', 'repaintFigure', 'saveFigure', 
			'figureTitle', 'windowTitle', 
			'axes', 'subplot', 'setAxes', 'getAxes', 'getAllAxes', 'deleteAxes', 'clearAxes', 'hold'
		]

# TODO: plot axrlines, axthetalines, get/set thetalim

GUIctl=None
			
def init():
	global GUIctl
	
	if GUIctl is None:
		GUIctl=GUIfactory()
		
	GUIctl.StartGUI()
	updateRCParams({
		'font.size': 10,
		'axes.titlesize': 10,
		'axes.labelsize': 9,
		'xtick.labelsize': 9,
		'ytick.labelsize': 9,
		'legend.fontsize': 9
	})
	GUIctl.setTalkback(True)

def shutdown():
	global GUIctl 
	
	if GUIctl is not None:
		GUIctl.StopGUI()

def updateRCParams(*args, **kwargs): 
	return GUIctl.SendMessage({
			'cmd':['plot', 'updatercparams'], 
			'args': args, 
			'kwargs': kwargs
		}
	)
		
def setTalkback(on=True):
	# Turns on/off collecting results from plot commands. 
	global GUIctl
	
	GUIctl.setTalkback(on)
	
	
def plot(*args, **kwargs):
	# Simple plot. See axes.plot()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('plot',) + args, 
			'kwargs': kwargs
		}
	)

def semilogx(*args, **kwargs):
	# x-axis logarithmic plot. See axes.semilogx()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('semilogx',) + args, 
			'kwargs': kwargs
		}
	)

def semilogy(*args, **kwargs):
	# y-axis logarithmic plot. See axes.semilogy()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('semilogy',) + args, 
			'kwargs': kwargs
		}
	)

def loglog(*args, **kwargs):
	# x,y-axis logarithmic plot. See axes.loglog()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('loglog',) + args, 
			'kwargs': kwargs
		}
	)

def getXlim():
	# Get x-axis range. See axes.get_xlim()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('get_xlim',), 
			'kwargs': {}
		}
	)
	
def getYlim():
	# Get y-axis range. See axes.get_ylim()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('get_ylim',), 
			'kwargs': {}
		}
	)

def getRlim():
	# Get R range of polar axes. See axes.get_rmax()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('get_rmax',), 
			'kwargs': {}
		}
	)
	
def setXlim(*args, **kwargs):
	# Get x-axis range. See axes.set_xlim()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('set_xlim',) + args, 
			'kwargs': kwargs
		}
	)

def setYlim(*args, **kwargs):
	# Get y-axis range. See axes.set_ylim()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('set_ylim',) + args, 
			'kwargs': kwargs
		}
	)

def setRlim(*args, **kwargs):
	# Get R range of polar axes. See axes.set_rmax()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('set_rmax',) + args, 
			'kwargs': kwargs
		}
	)

def autoscale(*args, **kwargs):
	# Get y-axis range. See axes.autoscale_view()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('autoscale_view',) + args, 
			'kwargs': kwargs
		}
	)

def grid(*args, **kwargs):
	# Enables/disables grid. See axes.grid()
	GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('grid',) + args, 
			'kwargs': kwargs
		}
	)

def xgridline(*args, **kwargs):
	# Draws an x grid line. See axes.axvline()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('axvline',) + args, 
			'kwargs': kwargs
		}
	)

def ygridline(*args, **kwargs):
	# Draws an y grid line. See axes.axhline()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('axhline',) + args, 
			'kwargs': kwargs
		}
	)
	
def legend(*args, **kwargs):
	# Displays a legend. See axes.legend()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('legend',) + args, 
			'kwargs': kwargs
		}
	)

def xlabel(__xlabel, *args, **kwargs):
	# Label x-axis. See axes.set_xlabel()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('set_xlabel', __xlabel) + args, 
			'kwargs': kwargs
		}
	)

def ylabel(__ylabel, *args, **kwargs):
	# Label x-axis. See axes.set_ylabel()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('set_ylabel', __ylabel) + args, 
			'kwargs': kwargs
		}
	)

def title(__title, *args, **kwargs):
	# Set title. See axes.set_title()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('set_title', __title) + args, 
			'kwargs': kwargs
		}
	)

def text(*args, **kwargs):
	# Print text. See axes.text()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('text', ) + args, 
			'kwargs': kwargs
		}
	)

def annotate(*args, **kwargs):
	# Print annotation. See axes.annotate()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ('annotate', ) + args, 
			'kwargs': kwargs
		}
	)

def axes(__rect=(0.12,0.12,0.76,0.76), *args, **kwargs):
	# Create axes in active figure and activate them. 
	# See figure.add_axes()
	return GUIctl.SendMessage({
			'cmd':['plot', 'axes'], 
			'args': (__rect,) + args, 
			'kwargs': kwargs
		}
	)

def subplot(__nx, __ny, __pos, *args, **kwargs):
	# Create subplot in active figure.
	# See figure.add_subplot()
	return GUIctl.SendMessage({
			'cmd':['plot', 'subplot'], 
			'args': (__nx, __ny, __pos) + args, 
			'kwargs': kwargs
		}
	)
	
def setAxes(tag):
	# Activate axes. 
	# Arguments of GUIControl.ActivateAxes() apply
	return GUIctl.SendMessage({
			'cmd':['plot', 'setaxes'], 
			'args': (tag,),  
			'kwargs': {}
		}
	)

def getAxes():
	# Get active axes' tag.  
	# Arguments of GUIControl.GetActiveAxes() apply
	return GUIctl.SendMessage({
			'cmd':['plot', 'getaxes'], 
			'args': (),  
			'kwargs': {}
		}
	)

def getAllAxes():
	# Get all axes' tags.  
	# Arguments of GUIControl.GetActiveAxes() apply
	return GUIctl.SendMessage({
			'cmd':['plot', 'getallaxes'], 
			'args': (),  
			'kwargs': {}
		}
	)

def deleteAxes(tag=None):
	# Delete axes (or the active axes)
	return GUIctl.SendMessage({
			'cmd':['plot', 'delaxes'], 
			'args': (tag,),  
			'kwargs': {}
		}
	)

def clearAxes(tag=None):
	# Clear axes (or the active axes)
	# See axes.clear()
	return GUIctl.SendMessage({
			'cmd':['plot', 'clearaxes'], 
			'args': ( tag, ), 
			'kwargs': {}
		}
	)

def hold(on=True):
	# Set axes hold state
	# See axes.hold()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ( 'hold', on ), 
			'kwargs': {}
		}
	)

def setXAxisScale(*args, **kwargs):
	# Set axes scale
	# See axes.set_xscale()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ( 'set_xscale', ) + args, 
			'kwargs': kwargs
		}
	)

def setYAxisScale(*args, **kwargs):
	# Set axes scale
	# See axes.set_yscale()
	return GUIctl.SendMessage({
			'cmd':['plot', 'onaxes'], 
			'args': ( 'set_yscale', ) + args, 
			'kwargs': kwargs
		}
	)
	
def figure(tag=None, *args, **kwargs):
	# Create a figure and make it active
	# Arguments of GUIControl.NewPlotWindow() apply
	return GUIctl.SendMessage({
			'cmd':['plot', 'new'], 
			'args': ( tag, ) + args, 
			'kwargs': kwargs
		}
	)

def setFigure(tag):
	# Set the active figure
	# tag is the only argument
	return GUIctl.SendMessage({
			'cmd':['plot', 'set'], 
			'args': ( tag, ), 
			'kwargs': {}
		}
	)

def getFigure():
	# Get the active figure's tag
	return GUIctl.SendMessage({
			'cmd':['plot', 'get'], 
			'args': (), 
			'kwargs': {}
		}
	)

def getAllFigures():
	# Get all figures' tags
	return GUIctl.SendMessage({
			'cmd':['plot', 'getall'], 
			'args': (), 
			'kwargs': {}
		}
	)

def closeFigure(tag=None):
	# Close a figure (or the active figure)
	return GUIctl.SendMessage({
			'cmd':['plot', 'close'], 
			'args': ( tag, ), 
			'kwargs': {}
		}
	)
	
def closeAllFigures():
	# Close all figures
	return GUIctl.SendMessage({
			'cmd':['plot', 'closeall'], 
			'args': (), 
			'kwargs': {}
		}
	)

def clearFigure(tag=None):
	# Clear a figure (or the active figure)
	# See figure.clf()
	return GUIctl.SendMessage({
			'cmd':['plot', 'clear'], 
			'args': ( tag, ), 
			'kwargs': {}
		}
	)

def showFigure(on=True, tag=None):
	# Shows/hides a figure (or the active figure)
	return GUIctl.SendMessage({
			'cmd':['plot', 'show'], 
			'args': ( on, tag ), 
			'kwargs': {}
		}
	)

def raiseFigure(tag=None):
	# Raises a figure (or the active figure)
	return GUIctl.SendMessage({
			'cmd':['plot', 'raise'], 
			'args': ( tag, ), 
			'kwargs': {}
		}
	)
	
def repaintFigure(on=True, tag=None):
	# Enables/disables figure repaints. 
	# The figure is repainted immediately when refresh is  
	# called with True as argument. 
	return GUIctl.SendMessage({
			'cmd':['plot', 'enablerepaint'], 
			'args': ( on, tag ), 
			'kwargs': {}
		}
	)

def saveFigure(fileName, tag=None):
	# Saves a figure to a file. 
	# Send full path (gui process may not have the same working directory). 
	return GUIctl.SendMessage({
			'cmd':['plot', 'savefigure'], 
			'args': ( os.path.realpath(fileName), tag ), 
			'kwargs': {}
		}
	)
	
def figureTitle(title):
	# Sets figure title of the active figure. 
	# Each new call replaces the old title. 
	# See figure.suptitle()
	return GUIctl.SendMessage({
			'cmd':['plot', 'setfiguretitle'], 
			'args': (title, ), 
			'kwargs': {}
		}
	)

def windowTitle(title):
	# Sets the window title of teh active figure. 
	return GUIctl.SendMessage({
			'cmd':['plot', 'setwindowtitle'], 
			'args': (title, ), 
			'kwargs': {}
		}
	)
	