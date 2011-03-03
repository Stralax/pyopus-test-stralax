# PlotPanel manager and interface to gui thread.
# Copyright 2008 Arpad Buermen

import threading
# Use multiprocessing, if available. 
try:
	import multiprocessing
	use_multiprocessing=True
except:
	use_multiprocessing=False

import Queue
import cPickle
import traceback

from matplotlib import rcParams
from matplotlib.lines import Line2D

import wx 
from wxmplitf import *

__all__ = [ 'ControlWindow', 'GUIfactory', 'ControlEvent', 
			'EVT_CONTROL', 'EVT_CONTROL_ID', 'CONTROL_MSG',
			'use_multiprocessing' ]
#
# MessageCanvas providing a main window for messages
#
class ControlWindow(wx.Frame):
	"""
	This is the GUI ControlWindow.
	"""
	def __init__(self, parent, title):
		wx.Frame.__init__(self, parent, -1, title, pos=(150, 150), size=(350, 200))

		# Create the menubar
		menuBar = wx.MenuBar()

		# And a menu 
		menu = wx.Menu()
		
		# Add an item to the menu, using \tKeyName automatically
		# creates an accelerator, the third param is some help text
		# that will show up in the statusbar
		IDnewWin=menu.Append(-1, "&New plot\tCtrl-N", "New plot window")
		IDcloseAll=menu.Append(-1, "Close all plots", "Close all plot windows")
		menu.Append(wx.ID_EXIT, "E&xit\tAlt-X", "Exit")

		# Bind the menu event to an event handler
		self.Bind(wx.EVT_MENU, self.OnNewPlot, IDnewWin)
		self.Bind(wx.EVT_MENU, self.OnCloseAll, IDcloseAll)
		self.Bind(wx.EVT_MENU, self.OnExit, id=wx.ID_EXIT)

		# Put the menu on the menubar
		menuBar.Append(menu, "&File")
		self.SetMenuBar(menuBar)

		# Create staus bar
		self.CreateStatusBar()
		
		# Now create the Panel to put the other controls on.
		panel = wx.Panel(self)

		# Create message frame
		self.messages = wx.TextCtrl(panel, -1, style=wx.TE_MULTILINE|wx.TE_RICH2)
		self.messages.SetFont(wx.Font(8, wx.SWISS, wx.NORMAL, wx.NORMAL))
		self.messages.SetSize(self.messages.GetBestSize())
		self.messages.SetEditable(False)
		self.OutputMessage("Control window ready.\n")

		# Use a sizer to layout the controls
		sizer = wx.BoxSizer(wx.VERTICAL)
		sizer.Add(self.messages, 1, wx.EXPAND)
		panel.SetSizer(sizer)
		panel.Layout()
		
		# Plot window storage
		self.plotWindows={}
		self.plotTagIndex={}
		
		# Active plot window
		self.activePlotWindowTag=None
		
		# Window counter
		self.plotWindowCounter=0
		
		# Initialize interpreter
		self.cmdtab={}
		self.InitInterpreter()
		
		wx.EVT_WINDOW_DESTROY(self, self.OnDestroy)
		wx.EVT_CLOSE(self, self.OnClose)
		
	def InitInterpreter(self):
		self.cmdtab={
			'exit':				self.ExitInterpreter, 
			'updatercparams':		self.UpdateRCParams, 
			'new':				self.NewPlotWindow, 
			'set':				self.ActivatePlotWindow, 
			'get':				self.GetActivePlotWindow, 
			'getall':			self.GetAllPlotWindows, 
			'close':			self.ClosePlotWindow, 
			'closeall':			self.CloseAllPlotWindows, 
			'clear':			self.ClearPlotWindow, 
			'show':				self.ShowPlotWindow,
			'raise':			self.RaisePlotWindow, 
			'enablerepaint':	self.EnableRepaint, 
			'setwindowtitle':	self.SetPlotWindowTitle, 
			'setfiguretitle':	self.SetFigureTitle, 
			'setaxes':			self.ActivateAxes, 
			'getaxes':			self.GetActiveAxes, 
			'getallaxes':			self.GetAllAxes, 
			'axes':				self.NewAxes, 
			'subplot':			self.NewSubplot, 
			'delaxes':			self.DeleteAxes, 
			'clearaxes':		self.ClearAxes, 
			'savefigure':		self.SaveFigure, 
			'onfigure':			self.DoOnFigure, 
			'onaxes':			self.DoOnAxes
		}
		
	def ExitInterpreter(self):
		"""Exits the interpreter (GUI thread).
		"""
		self.Close()
	
	def UpdateRCParams(self, dict):
		"""Update the rcParams structure with the given dictionary.
		Returns True on success. 
		"""
		try:
			rcParams.update(dict);
			retval=True
		except:
			retval=False
		
		return retval
		
	def ActivatePlotWindow(self, tag):
		"""Activates a plot window.
		Returns True on success."""
		
		if tag in self.plotWindows:
			self.activePlotWindowTag=tag
			return True
		else:
			self.activePlotWindowTag=None
			return False
	
	def GetActivePlotWindow(self):
		"""
		Returns the tag of the active plot window.
		Returns None if no plot window is active. 
		"""
		
		return self.activePlotWindowTag
	
	def GetAllPlotWindows(self):
		"""
		Returns the tags of all plot windows. 
		"""
		
		return self.plotWindows.keys() 
		
	def NewPlotWindow(self, tag=None, windowTitle="Untitled", show=True, inFront=True, **kwargs):
		"""
		Creates a new plot window. 
		If tag is None, generates a unique tag. 
		Returns tag or None on failure.
		"""
		
		if tag in self.plotWindows:
			return None
		else:
			if tag is None:
				tag=self.plotWindowCounter
			self.plotWindowCounter+=1
			
			window=PlotFrame(self, -1, str(tag)+": "+windowTitle, **kwargs)
			
			self.plotTagIndex[window]=tag
			self.plotWindows[tag]={}
			self.plotWindows[tag]['obj']=window
			self.plotWindows[tag]['titleArtist']=window.get_figure().suptitle('')
			self.plotWindows[tag]['axes']={}
			self.plotWindows[tag]['axesTagIndex']={}
			self.plotWindows[tag]['activeAxesTag']=None
			self.plotWindows[tag]['axndx']=0
			
			window.Connect(window.GetId(), -1, wx.wxEVT_CLOSE_WINDOW, self.OnChildClosed)
			EVT_CLOSEALL(window, window.GetId(), self.OnCloseAll)
			
			self.activePlotWindowTag=tag
		
			if show:
				window.Show(True)
			
			if inFront:
				window.Raise()
			
			return tag
			
	def RemovePlotWindow(self, tag):
		"""
		Removes a plot window from the list.
		Returns True on success.
		This should not be called directly. 
		Call ClosePlotWindow() instead.
		"""
		
		if tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		if window is not None:
			if tag is self.activePlotWindowTag:
				self.activePlotWindow=None
			
			del self.plotWindows[tag]
			del self.plotTagIndex[window]
			
			return True
		else:
			return False
		
	def RemovePlotWindowByObject(self, window):
		"""
		Removes a plot window from the list.
		Returns True on success.
		This should not be called directly. 
		Call ClosePlotWindow() instead.
		"""
		
		if window in self.plotTagIndex:
			tag=self.plotTagIndex[window]
		else:
			return False
		
		if tag is not None:
			if tag is self.activePlotWindowTag:
				self.activePlotWindow=None
			
			del self.plotWindows[tag]
			del self.plotTagIndex[window]
			
			return True
		else:
			return False
		
	def ClosePlotWindow(self, tag=None):
		"""
		Closes a plot window. If tag is None closes the active window.
		Returns True on success.
		"""
		
		if tag is None:
			tag=self.activePlotWindowTag
		
		if tag in self.plotWindows:
			self.plotWindows[tag]['obj'].Close()
		else:
			return False
			
	def CloseAllPlotWindows(self):
		"""
		Closes all plot windows.
		"""
		
		tags=self.plotWindows.keys()
		for tag in tags:
			self.plotWindows[tag]['obj'].Close()
	
	def EnableRepaint(self, on=True, tags=None):
		"""
		Enables/disables repaint for a figure. 
		If tag is None the active figure is used. 
		Returns True on success. 
		
		See Figure.clf() in matplotlib. 
		"""
		
		if tags is None:
			tags=[self.activePlotWindowTag]
			
		response=[]
		for tag in tags:
			if tag is not None and tag in self.plotWindows:
				window=self.plotWindows[tag]['obj']
				window.get_panel().set_repaint(on)
				if on:
					window.draw()
				response.append(True)
			else: 
				response.append(False)

		return response
	
	def ClearPlotWindow(self, tag=None):
		"""
		Clears a figure. If tag is None clears the active figure. 
		Returns True on success. 
		
		See Figure.clf() in matplotlib. 
		"""
		
		if tag is None:
			tag=self.activePlotWindowTag
			
		if tag is not None:
			window=self.plotWindows[tag]['obj']
			fig=window.get_figure()
		else:
			return False
		
		# Remove all axes, set active axes to None, but leave counter untouched
		self.plotWindows[tag]['axes']={}
		self.plotWindows[tag]['axesTagIndex']={}
		self.plotWindows[tag]['activeAxesTag']=None
			
		fig.clf()
		window.draw();
		
		return True
	
	def ShowPlotWindow(self, on=True, tag=None):
		"""
		Shows/hides a figure. If tag is None shows/hides the active figure. 
		Returns True on success. 
		"""
		
		if tag is None:
			tag=self.activePlotWindowTag
			
		if tag is not None and tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		window.Show(on)
		
		return True
	
	def RaisePlotWindow(self, tag=None):
		"""
		Raises a figure. If tag is None raises the active figure. 
		Returns True on success. 
		"""
		
		if tag is None:
			tag=self.activePlotWindowTag
			
		if tag is not None and tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		window.Raise()
		
		return True
		
	def SetPlotWindowTitle(self, title):
		"""
		Sets the window title of the active figure. 
		"""
		
		tag=self.activePlotWindowTag
		if tag is not None:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		window.SetTitle(str(tag)+": "+title)
		
		return True
	
	def SetFigureTitle(self, title):
		"""
		Sets the window title of the active figure. 
		"""
		
		tag=self.activePlotWindowTag
		if tag is not None:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		artist=self.plotWindows[tag]['titleArtist'].set_text(title)
		window.draw()
		
		return True
		
	def ActivateAxes(self, axndx):
		"""
		Activates axes on active figure. 
		Returns True on success.
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			fig=self.plotWindows[tag]['obj'].get_figure()
		else:
			return False
		
		if axndx in self.plotWindows[tag]['axes']:
			self.plotWindows[tag]['activeAxesTag']=axndx
			return True
		else:
			self.plotWindows[tag]['activeAxesTag']=None
			return False
	
	def GetActiveAxes(self):
		"""
		Returns active axes of active figure.
		Returns None if no plot window or no axes are active. 
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			fig=self.plotWindows[tag]['obj'].get_figure()
		else:
			return None
		
		return self.plotWindows[tag]['activeAxesTag']
	
	def GetAllAxes(self):
		"""
		Returns all axes of active figure.
		Returns None if no plot window is active. 
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			fig=self.plotWindows[tag]['obj'].get_figure()
		else:
			return None
		
		return self.plotWindows[tag]['axes'].keys()
		
	def NewAxes(self, *args, **kwargs):
		"""
		Creates axes in active figure. 
		Returns axes tag or None on failure.
		
		See Figure.gca() in matplotlib. 
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			window=self.plotWindows[tag]['obj']
			fig=window.get_figure()
		else:
			return None
		
		axes=fig.add_axes(*args, **kwargs)
		if axes is None:
			return None
		
		if axes in self.plotWindows[tag]['axesTagIndex']:
			# Old axes returned
			axndx=self.plotWindows[tag]['axesTagIndex'][axes]
		else:
			# New axes
			axndx=self.plotWindows[tag]['axndx']
			self.plotWindows[tag]['axndx']+=1
			self.plotWindows[tag]['axes'][axndx]=axes
			self.plotWindows[tag]['axesTagIndex'][axes]=axndx
		
		# Activate
		self.plotWindows[tag]['activeAxesTag']=axndx
		
		window.draw()
		
		return axndx
		
	def NewSubplot(self, *args, **kwargs):
		"""
		Creates a subplot in active figure. 
		Returns axes tag or None on failure.
		
		See Figure.subplot() in matplotlib. 
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			window=self.plotWindows[tag]['obj']
			fig=window.get_figure()
		else:
			return None
		
		axes=fig.add_subplot(*args, **kwargs)
		if axes in self.plotWindows[tag]['axesTagIndex']:
			# Old axes returned
			axndx=self.plotWindows[tag]['axesTagIndex'][axes]
		else:
			# New axes
			axndx=self.plotWindows[tag]['axndx']
			self.plotWindows[tag]['axndx']+=1
			self.plotWindows[tag]['axes'][axndx]=axes
			self.plotWindows[tag]['axesTagIndex'][axes]=axndx
		
		# Activate
		self.plotWindows[tag]['activeAxesTag']=axndx
		
		window.draw()
		
		return axndx
	
	def DeleteAxes(self, axndx):
		"""
		Deletes axes from active figure. 
		Returns True on success.
		
		See Figure.delaxes() in matplotlib. 
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			window=self.plotWindows[tag]['obj']
			fig=window.get_figure()
		else:
			return False
			
		if axndx in self.plotWindows[tag]['axes']:
			axes=self.plotWindows[tag]['axes'][axndx]
			del self.plotWindows[tag]['axes'][axndx]
			del self.plotWindows[tag]['axesTagIndex'][axes]
			if axndx is self.plotWindows[tag]['activeAxesTag']:
				plotWindows[tag]['activeAxesTag']=None
			fig.delaxes(axes)
			window.draw()
			
			return True
		else:
			return False
	
	def ClearAxes(self, axndx=None):
		"""
		Deletes axes from active figure. 
		Returns True on success.
		
		See Figure.delaxes() in matplotlib. 
		"""
		
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
			window=self.plotWindows[tag]['obj']
			fig=window.get_figure()
		else:
			return False
		
		if axndx is None:
			axndx=self.plotWindows[tag]['activeAxesTag']
		
		if axndx is not None:
			axes=self.plotWindows[tag]['axes'][axndx]
			
			axes.clear()
			window.draw()
			
			return True
		else:
			return False
	
	def SaveFigure(self, fileName, tag=None):
		"""
		Saves plot window with given tag to a file named by fileName. 
		File type is determined from extension. 
		None tag stands for active figure. 
		See print_figure() method of FigureCanvasWxAgg. 
		Returns True on success. 
		"""
		
		# Default tag (active plot window)
		if tag is None:
			tag=self.activePlotWindowTag
		
		# Get window (PlotFrame)
		if tag is not None and tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		# Get panel (PlotPanel)
		fig=window.get_panel()
		
		# Save to file
		fig.print_figure(fileName)
		
		return True
		
	def DoOnFigure(self, *args, **kwargs):
		"""
		Runs a method of the figure object. 
		Returns None on failure (no plot). 
		"""
		
		# Get figure tag
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
		else:
			return None
			
		# Get window (PlotFrame) and its figure (PlotPanel)
		window=self.plotWindows[tag]['obj']
		fig=window.get_figure()
		
		# Run the command
		retval=(eval('fig.'+args[0]))(*(args[1:]), **kwargs)
		window.draw();
			
		return retval
	
	def DoOnAxes(self, *args, **kwargs):
		"""
		Runs a method of the axes object. 
		Returns None on failure (no plot or no axes). 
		"""
		
		# Get figure tag
		if self.activePlotWindowTag is not None:
			tag=self.activePlotWindowTag
		else:
			return None
			
		# Get window and its figure
		window=self.plotWindows[tag]['obj']
		fig=window.get_figure()
		
		# Get axes tag
		if self.plotWindows[tag]['activeAxesTag'] is not None:
			axndx=self.plotWindows[tag]['activeAxesTag']
		else:
			return None
		
		# Get axes
		axes=self.plotWindows[tag]['axes'][axndx]
		
		# Run the command
		retval=(eval('axes.'+args[0]))(*(args[1:]), **kwargs)
		
		# If picker not specified, use default picker with 10 pt tolerance
		if 'picker' not in kwargs:
			if type(retval) is not list:
				artists=[retval]
			else:
				artists=retval

			for artist in artists: 
				if isinstance(artist, (Line2D,)):
					artist.set_picker(10.0)
	
		window.draw();
			
		return retval
			
	def OutputMessage(self, msg, colour=(0,0,0), bgcolour=(255,255,255), fontfamily=wx.FONTFAMILY_SWISS):
		self.messages.SetInsertionPointEnd()
		style=self.messages.GetDefaultStyle()
		style.SetTextColour(wx.Colour(*colour))
		style.SetBackgroundColour(wx.Colour(*bgcolour))
		wxfont=style.GetFont()
		wxfont.SetFamily(fontfamily)
		style.SetFont(wxfont)
		self.messages.AppendText(msg)
			
	def InterpretCommand(self, command, args=[], kwargs={}):
		response=None
		
		if command[0]=='plot':
			# Plot commands
			# In future this will be a part of the plot controller object
			# Figure commands
			if command[1] in self.cmdtab:
				try:
					# self.OutputMessage("Command: '"+str(command)+" "+str(args)+str(kwargs)+"'\n")
					response=self.cmdtab[command[1]](*args, **kwargs)
					# self.OutputMessage("Response: '"+str(response)+"'\n")
				except:
					self.OutputMessage('Exception in '+str(command)+'\n', bgcolour=(255,200,200), colour=(0,0,0))
					self.OutputMessage(traceback.format_exc(), colour=(180,0,0))
					response=None
			else:
				self.OutputMessage("Unknown command [1]: '"+str(command)+"'\n")
		else:
			self.OutputMessage("Unknown command [0]: '"+str(command)+"'\n")
		
		return response
	
	def OnNewPlot(self, evt):
		"""
		Event handler for the menu option 'New plot'.
		"""

		self.NewPlotWindow()
	
	def OnCloseAll(self, evt):
		"""
		Event handler for the menu option 'Close all plots'.
		"""

		keys=self.CloseAllPlotWindows()
		
	def OnExit(self, evt):
		"""
		Event handler for the menu option 'Exit'.
		"""
		self.Close()
	
	def OnDestroy(self, evt):
		"""
		Event handler for EVT_WINDOW_DESTROY.
		"""
		pass
	
	def OnClose(self, evt):
		"""
		Event handler for EVT_CLOSE
		"""
		self.OnCloseAll(None)
		self.Destroy()
		
	def OnChildClosed(self, evt):
		"""
		Called when a child (plot window) receives a close event.
		"""
		
		# Remove it from the list
		self.RemovePlotWindowByObject(evt.GetEventObject())
		
		evt.Skip()


#
# ControlApp providing a matplotlib canvas in a top-level wxPython window
#

class ControlApp(wx.App):
	"""
	This is the GUI control application that will run in a separate thread.
	"""

	def __init__(self, title="GUI Control App", responseQueue=None, commandQueue=None, **kwds):
		"""
		Creates a new PlotApp, which creates a PlotFrame top-level window.

		The keyword argument C{title} specifies the title of this top-level
		window.

		All of other the named keyword arguments to this constructor have the
		same meaning as those arguments to the constructor of C{PlotPanel}.

		Any additional keyword arguments are passed to the constructor of
		C{wx.App}.
		"""
		
		self.controlWindow=None
		self.responseQueue=responseQueue
		self.commandQueue=commandQueue
		
		# Create a queue monitor that will pass the messages to us
		if self.commandQueue is not None:
			self.inputMonitor=QueueMonitor(self.commandQueue, self.ProcessMessage)
		else:
			self.inputMonitor=None
		
		wx.App.__init__(self, **kwds)

	def OnInit(self):
		self.controlWindow=controlWindow=ControlWindow(None, "GUI Control Window")
		
		EVT_CONTROL(self, CONTROL_MSG, self.OnControlEvent)
		
		self.SetTopWindow(controlWindow)
		
		controlWindow.Raise()
		controlWindow.Show(True)
		
		# Start queue monitor
		if self.inputMonitor is not None:
			self.inputMonitor.run()
		
		return True
		
	def OnExit(self):
		if self.inputMonitor is not None:
			self.inputMonitor.halt()
			self.inputMonitor=None
			
		return True # wx.App.OnExit()
		
	def ProcessMessage(self, message, wantResponse=True): 
		wx.PostEvent(self, ControlEvent(CONTROL_MSG, message, wantResponse))

	def OnControlEvent(self, evt):
		response=self.controlWindow.InterpretCommand(evt.message['cmd'], evt.message['args'], evt.message['kwargs'])
		if self.responseQueue and evt.wantResponse: 
			try:
				pr=cPickle.dumps(response)
			except:
				pr=cPickle.dumps(None)
			self.responseQueue.put(pr, True)
			

#
# Monitor a queue in a thread and post events to the wx event loop
#

class QueueMonitor(object):
	def __init__(self, queue, callback):
		self.queue=queue
		self.callback=callback
	
	def mainLoop(self):
		while self.doLoop:
			try:
				msg=self.queue.get(True, 1)
				wx.CallAfter(self.callback, *msg)
			except: 
				pass
				
	def run(self):
		self.doLoop=True
		self.thread=threading.Thread(target=self.mainLoop)
		self.thread.start()
	
	def halt(self):
		self.doLoop=False


#
# This is the EVT_CONTROL event. 
#

EVT_CONTROL_ID = wx.NewId()
CONTROL_MSG = wx.NewId()

def EVT_CONTROL(win, id, func):
	"""
	Register to receive wxPython C{PointEvent}s from a C{PlotPanel} or
	C{PlotFrame}.
	"""
	win.Connect(id, -1, EVT_CONTROL_ID, func)


class ControlEvent(wx.PyCommandEvent):
	"""
	Control event for the ControlApp's main window. 
	"""
	def __init__(self, id, message, wantResponse=True):
		"""
		Create a new C{PointEvent} for the matplotlib coordinates C{(x, y)} of
		an C{axes}.
		"""
		wx.PyCommandEvent.__init__(self, EVT_CONTROL_ID, id)
		
		self.message=message
		self.wantResponse=wantResponse

	def Clone(self):
		return ControlEvent(self.GetId(), self.message, self.wantResponse)

#
# This are the GUIcontrol classes.  
#

# Create ControlApp, put it in a Queue, and start the main loop
# This is supposed to happen in the GUI thread
def GUIentry(queueFromGUI, queueToGUI, redirect):
	app=ControlApp(responseQueue=queueFromGUI, commandQueue=queueToGUI, redirect=redirect)
	app.MainLoop()
	# This is reached after main loop finishes

class GUIControl(object):
	def __init__(self, redirect=False):
		self.redirect=redirect
		self.talkback=True
	
	def setTalkback(self, on):
		self.talkback=on
	
	def SendMessage(self, message):
		if self.CheckIfAlive():
			# print "sending command", message['cmd']
			
			# Put message in the queue
			self.queueToGUI.put((message, self.talkback), True)

			if self.talkback:
				# print "  awaiting response"
				response=cPickle.loads(self.queueFromGUI.get(True))
				# print "    got it"
				return response
		else:
			return None
	
	def StopGUI(self):
		self.SendMessage({
				'cmd':['plot', 'exit'], 
				'args': [], 
				'kwargs': {}
			}
		)

class GUIControlThreading(GUIControl):
	def __init__(self, redirect=False):
		GUIControl.__init__(self, redirect)
		self.queueFromGUI=Queue.Queue(-1)
		self.queueToGUI=Queue.Queue(-1)
		self.controlThread=None
	
	def CheckIfAlive(self):
		if self.controlThread is not None: 
			if self.controlThread.isAlive():
				return True
			else: 
				self.controlThread=None
				return False
		else:
			return False
		
	# This should be run in the main thread
	def StartGUI(self):
		if not self.CheckIfAlive():
			self.controlThread=threading.Thread(target=GUIentry, args=(self.queueFromGUI, self.queueToGUI, self.redirect))
			self.controlThread.start()
			# We pass control to the rest of the program here. GUI thread is running now. 
		

class GUIControlMultiprocessing(GUIControl):			
	def __init__(self, redirect=False):
		GUIControl.__init__(self, redirect)
		self.queueFromGUI=None
		self.queueToGUI=None
		self.controlProcess=None
	
	def CheckIfAlive(self):
		if self.controlProcess is not None: 
			if self.controlProcess.is_alive():
				return True
			else: 
				self.controlProcess=None
				self.app=None
				return False
		else:
			return False
	
	# This should be run in the main thread
	def StartGUI(self):
		if not self.CheckIfAlive():
			self.queueFromGUI=multiprocessing.Queue(-1)
			self.queueToGUI=multiprocessing.Queue(-1)
		
			self.controlProcess=multiprocessing.Process(target=GUIentry, 
					args=(self.queueFromGUI, self.queueToGUI, self.redirect)
				)
			self.controlProcess.start()
			# We pass control to the rest of the program here. GUI thread is running now. 
			

#
# This is the factory for creating GUIcontrol objects
#
			
def GUIfactory(*args, **kwargs):
	global use_multiprocessing
	
	if use_multiprocessing:
		return GUIControlMultiprocessing(*args, **kwargs)
	else:
		return GUIControlThreading(*args, **kwargs)
		
		
		
		
		
		
		
		
		
		
		
		
		
		
		