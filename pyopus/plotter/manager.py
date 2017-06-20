"""
.. inheritance-diagram:: pyopus.plotter.wxmgr
    :parts: 1
	
**Manager for Matplotlib plot windows**

The graphical part (PyQt + matplotlib) is running in a thread and the 
part that issues the plotting commands (defined in the 
:mod:`~pyopus.plotter.plotitf` module) runs in the main thread (or process). 

The main thread uses a :class:`GUIControl` object for sending and receiving 
messages from the graphical thread. The messages are sent yo the GUI using
a :class:`Queue` object. On the graphical thread's side a :class:`ControlApp` 
application is running. The main window of the application is a 
:class:`ControlWindow` object. Commands to the GUI are sent by posting 
:class:`ControlEvent` events to the :class:`ControlApp`.

The :class:`ControlEvent` handler in :class:`ControlApp` calls the 
:meth:`ControlWindow.interpretCommand` method that dispatches the message to 
the corresponding command handler. 
"""

import threading
import queue
import pickle
import traceback
import time

from matplotlib import rcParams
from matplotlib.lines import Line2D
try:
	from mpl_toolkits.mplot3d import Axes3D
except:
	print("Failed to import Axes3D. 3D plotting is not available.")

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

from ..gui.style import styleWidget

from .plotwidget import *

__all__ = [ 'QPController' ]

#
# QPControlWindow providing a main window for messages
#

class QPControlWindow(QMainWindow):
	"""
	This is the main GUI ControlWindow and command dispatcher. 
	
	*parent* is the parent window. *title* is the window title. 
	
	*lock* is the :class:`Lock` object that prevents other threads from 
	messing up Matplotlib objects while Qt events are processed. 
	"""
	def __init__(self, parent=None, title="Plot manager", queue=None, lock=None):
		QMainWindow.__init__(self, parent)
		
		self.setWindowTitle(title)
		
		# Store the lock and queue
		self.lock=lock
		self.queue=queue
		
		# And a menu 
		self.createActions()
		
		# Create staus bar
		self.statusBar()
		
		# Create display for messages
		self.messages=QPlainTextEdit(self)
		self.messages.setReadOnly(True)
		styleWidget(self.messages, ["monospace"])
		
		self.setCentralWidget(self.messages)
		
		# Create message frame
		self.outputMessage("Control window ready.\n")

		# Plot window storage
		self.plotWindows={}
		self.plotTagIndex={}
		
		# Initialize interpreter
		self.plot_cmdtab={}
		self.InitInterpreter()
		
		self.resize(400,200)
		
	def createActions(self):
		self.fileMenu=self.menuBar().addMenu("&File")
		
		newAction=QAction("&New plot", self)
		newAction.setShortcuts(QKeySequence("CTRL+N"))
		newAction.setStatusTip("Open new plot window")
		newAction.triggered.connect(self.onNewPlot)
		self.fileMenu.addAction(newAction)
		
		closeAction=QAction("&Close all plots", self)
		closeAction.setStatusTip("Close all plot windows")
		closeAction.triggered.connect(self.onCloseAll)
		self.fileMenu.addAction(closeAction)
		
		exitAction=QAction("E&xit", self)
		exitAction.setStatusTip("Exit")
		exitAction.triggered.connect(self.onExit)
		self.fileMenu.addAction(exitAction)
		
	def outputMessage(self, msg, colour=(0,0,0)):
		"""
		Displays a message given by *msg* in the control window. 
		The message colour is specified by *colour*. 
		"""
		prefix="<font color='#%02x%02x%02x'>" % (colour)
		suffix="</font>"
		self.messages.appendHtml(prefix+msg.replace("\n","<br />")+suffix)
		
	def InitInterpreter(self):
		"""
		Initializes the interpreter command tables. 
		
		Every command is a list of strings. The first string specifies the 
		command group and the second string the command. Currently only one 
		command group is available (``plot``). 
		
		Every command is passed an *args* tuple of positional arguments and a 
		*kwargs* dictionary of keyword arguments. 
		
		Every plot window is actually a 
		:class:`~pyopus.plotter.plotwidget.QPPlotWindow` object displaying a 
		Matplotlib :class:`Figure`. Every plot window is associated with a tag 
		at its creation. A tag is a hashable object (usually a string). 
		If not tag is specified at creation a tag is assigned automatically. 
		
		Every Matplotlib :class:`Figure` can have multiple :class:`Axes`. 
		Every axes represent a part of the figure where plotting takes place 
		within the coordinate system of the :class:`Axes`. Every axes in a 
		figure are associated with a numeric tag in a similar way as every plot 
		window has its tag. Axes tags are unique because they cannot be 
		assigned by the user. 
		
		Tags should be unique. If a duplicate figure tag occurs that older 
		figure with that tag becomes inaccessible. 
		
		The ``plot`` command group has the following commands:
		
		* ``exit`` - exits the interpreter
		* ``updatercparams`` - update the rc parameters with the given 
		  dictionary
		* ``new`` - create a new plot window and return its tag
		* ``close`` - close a plot window
		* ``closeall`` - close all plot windows
		* ``setwindowtitle`` - sets the title of a plot window
		* ``show`` - show or hide aplot window
		* ``raise`` - raise a plot window
		* ``savefigure`` - saves the contents of a figure to a file
		
		"""
		self.plot_cmdtab={
			'exit':				self.exitInterpreter, 
			'updatercparams':	self.updateRCParams, 
			'new':				self.newPlotWindow, 
			'close':			self.closePlotWindow, 
			'closeall':			self.closeAllPlotWindows, 
			'setwindowtitle':	self.setPlotWindowTitle, 
			'show':				self.showPlotWindow,
			'raise':			self.raisePlotWindow, 
			'savefigure':		self.saveFigure, 
		}
		
	def exitInterpreter(self):
		"""
		Handles the ``['plot', 'exit']`` command.
		
		Exits the interpreter (thread or process).
		"""
		self.close()
	
	def updateRCParams(self, dict):
		"""
		Handles the ``['plot', 'updatercparams']`` command.
		
		Update the rcParams structure of Matplotlib with the given dictionary.
		Returns ``True`` on success. 
		"""
		try:
			rcParams.update(dict);
			retval=True
		except:
			retval=False
		
		return retval
		
	def newPlotWindow(self, windowTitle="Untitled", show=True, inFront=True, **kwargs):
		"""
		Handles the ``['plot', 'new']`` command.
		
		*windowTitle* is the title string for the plot window. 
		
		If *show* is ``True`` the window becomes visible immediately after it 
		is created. 
		
		If *inFront* is ``True`` the window is created atop of all other 
		windows. 
		
		All remaining arguments are passed on to the constructor of the 
		:class:`~pyopus.wxmplplot.wxmplitf.PlotFrame` object. 
		
		Returns the plot window's :class:`Figure` object or ``None`` on failure.
		"""
		
		# Pass the lock to the PlotFrame (plot window). 
		window=QPPlotWindow(None, title=windowTitle, lock=self.lock, **kwargs)
		tag=window.getFigure()
		
		self.plotTagIndex[window]=tag
		self.plotWindows[tag]={}
		self.plotWindows[tag]['obj']=window
		
		# Connection must be queued because just before the window is closed a signal
		# is emitted that triggers the deletion of the window from manager's structures. 
		# Then the garbage collector deletes the window object. Unfortunately if 
		# DirectConnection is used we return from the slot that did the deletion to the 
		# place where the signal was emitted. Now Qt tries to do the final steps of 
		# closing a window but the window is gone already which results in a crash. 
		# This does not happen with a QueuedConnection because deletion is performed after 
		# Qt does its window closing stuff. 
		window.windowClosing.connect(self.onChildClosed, Qt.QueuedConnection)
		window.closeAllRequest.connect(self.onCloseAll, Qt.QueuedConnection)
		
		if show:
			window.show()
		
		if inFront:
			window.raise_()
		
		return tag
		
	def closePlotWindow(self, tag=None):
		"""
		Handles the ``['plot', 'close']`` command.
		
		Closes a plot window with given *tag*. 
		
		Returns ``True`` on success.
		"""
		if tag in self.plotWindows:
			self.plotWindows[tag]['obj'].close()
			return True
		else:
			return False
			
	def closeAllPlotWindows(self):
		"""
		Handles the ``['plot', 'closeall']`` command.
		
		Closes all plot windows.
		"""
		tags=list(self.plotWindows.keys())
		for tag in tags:
			self.plotWindows[tag]['obj'].close()
		
		return True
	
	def setPlotWindowTitle(self, tag, title):
		"""
		Handles the ``['plot', 'setwindowtitle']`` command.
		
		Sets the window title of the active plot window. 
		
		Returns ``True`` on success. 
		"""
		if tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		window.setWindowTitle(title)
		
		return True
	
	def showPlotWindow(self, tag, on=True):
		"""
		Handles the ``['plot', 'show']`` command.
		
		Shows (*on* set to ``True``) or hides a plot window. 
		
		Returns ``True`` on success. 
		"""
		if tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		if on:
			window.show()
		else:
			window.hide()
		
		return True
	
	def raisePlotWindow(self, tag):
		"""
		Handles the ``['plot', 'raise']`` command.
		
		Raises a plot window with given *tag*. 
		
		Returns ``True`` on success. 
		"""
		if tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		window.raise_()
		
		return True
		
	def saveFigure(self, tag, fileName):
		"""
		Handles the ``['plot', 'savefigure']`` command.
		
		Saves the contents of a plot window with given *tag* to a file with a 
		name given by *fileName*. File type is determined from the extension 
		in the *fileName*. 
		
		See the :meth:`FigureCanvasQTAgg.print_figure` method. The available 
		file types are listed in the :attr:`FigureCanvasQTAgg.filetypes` 
		dictionary. 
		
		Returns ``True`` on success. 
		"""
		# Get window (PlotFrame)
		if tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		else:
			return False
		
		# Get canvas
		fig=window.getCanvas()
		
		# Save to file
		fig.print_figure(fileName)
		
		return True
		
	def FigureAlive(self, tag):
		"""
		Returns ``True`` if figure *tag* is alive (i.e. window is not closed). 
		"""
		if tag in self.plotWindows and self.plotWindows[tag]['obj']:
			return True
		else:
			return False
		
	def figureDraw(self, tag):
		"""
		Redraws the figure *tag* immediately. 
		
		If *tag* is not alive doesn't do anything. 
		"""
		if tag in self.plotWindows:
			window=self.plotWindows[tag]['obj']
		
			if window:
				window.draw()
		
	def _RemovePlotWindow(self, window):
		"""
		Removes a plot window given by object *window* from the list of plot 
		windows. 
		
		Returns ``True`` on success.
		
		This should not be called directly. Call closePlotWindow() instead.
		"""
		if window in self.plotTagIndex:
			tag=self.plotTagIndex[window]
		else:
			return False
		
		if tag is not None:
			del self.plotWindows[tag]
			del self.plotTagIndex[window]
			
			return True
		else:
			return False
				
	def interpretCommand(self, command, args=[], kwargs={}):
		"""
		Interprets the command given by the *command* list of strings. The 
		first string is the command family and the second string is the 
		command. Currently only one command family is available (``plot``). 
		
		The arguments to the command are given by *args* and *kwargs*. 
		
		The command handlers are given in handler dictionaries with command 
		name for key. The handler dictionary for the ``plot`` command family 
		is is the :attr:`plot_cmdtab` member. 
		
		Every command is handled in a ``try-except`` block If an error occurs 
		during command execution the error is displayed in the command window. 
		
		The return value of the command handler is returned. 
		
		This method is invoked by the :class:`ControlApp` on every 
		:class:`ControlEvent`. The contents of the event specify the command, 
		the arguments and a talkback flag which is ``True`` if the return value 
		of the command handler should be sent back to the main thread 
		(process). 
		"""
		response=None
		
		if command[0]=='plot':
			# Plot commands
			# In future this will be a part of the plot controller object
			# Figure commands
			if command[1] in self.plot_cmdtab:
				try:
					# self.outputMessage("Command: '"+str(command)+" "+str(args)+str(kwargs)+"'\n")
					response=self.plot_cmdtab[command[1]](*args, **kwargs)
					# self.outputMessage("Response: '"+str(response)+"'\n")
				except:
					self.outputMessage('Exception in '+str(command)+'\n', colour=(0,0,0))
					self.outputMessage(traceback.format_exc(), colour=(180,0,0))
					response=None
			else:
				self.outputMessage("Unknown command [1]: '"+str(command)+"'\n")
		else:
			self.outputMessage("Unknown command [0]: '"+str(command)+"'\n")
		
		return response
	
	@pyqtSlot()
	def onNewPlot(self):
		"""
		Event handler for the menu option 'New plot'.
		"""

		self.newPlotWindow()
	
	@pyqtSlot()
	def onCloseAll(self):
		"""
		Event handler for the menu option 'Close all plots'.
		"""
		keys=self.closeAllPlotWindows()
	
	@pyqtSlot(QWidget)
	def onChildClosed(self, w):
		"""
		Called when a child (plot window) receives a close event.
		"""
		# Remove it from the list
		self._RemovePlotWindow(w)
		
	@pyqtSlot()
	def onExit(self):
		"""
		Event handler for the menu option 'Exit'.
		"""
		self.close()
	
	@pyqtSlot(object)
	def processMessage(self, message):
		response=self.interpretCommand(message['cmd'], message['args'], message['kwargs'])
		self.queue.put(response)
		
	def closeEvent(self, e):
		self.onCloseAll()
		e.accept()
	
#
# This are the GUIcontrol classes.  
#

def GUIentry(args, queue, lock):
	"""
	Entry point of the GUI thread. 
	
	This function creates a :class:`ControlApp` object and starts the GUI 
	application's main loop. *queueFromGUI* is the queue that is used for 
	returning values from the GUI. Commands are sent to the GUI by posting 
	events to the ControlApp object.
	
	If set to ``True`` *redirect* redirects ``stdout`` and ``stderr`` to a 
	window that pops up when needed. *redirect* is passed to the constructor of 
	:class:`wx.App`. 
	"""
	app=QApplication(args)
		
	w=QPControlWindow(None, queue=queue, lock=lock)
	w.show()
	w.raise_()
	
	# Send the QPControlWindow object to the main thread
	# so that we can connect to its slots
	queue.put(w, True)
	
	# Enter GUI main loop. 
	#while True:
	#	app.processEvents()
	app.exec_()
	
	# This is reached after main loop finishes
	
	

#
# ControlApp running in a separate thread with its own event loop that handles the plot windows
#

class QPController(QObject):
	"""
	This is the controller responsible for sending commands to the GUI 
	and collection responses. 
	"""
	messagePoster=pyqtSignal(object)
	
	def __init__(self, args=[]):
		QObject.__init__(self)
		
		self.controlWindow=None
		self.responseQueue=queue.Queue(-1)
		self.lock=threading.Lock()
		self.locked=False
		self.guiThread=None
		self.controlWindow=None

	def startGUI(self):
		self.guiThread=threading.Thread(
			target=GUIentry, args=[[], self.responseQueue, self.lock]
		)
		# self.guiThread.daemon=True
		self.guiThread.start()
		# Get the control app from the GUI (wait for thread to start)
		self.controlWindow=self.responseQueue.get(True)
		self.messagePoster.connect(self.controlWindow.processMessage, Qt.QueuedConnection)

	def checkIfAlive(self):
		"""
		Returns ``True`` if the graphical thread (or process) is running. 
		"""
		if self.guiThread is not None: 
			if self.guiThread.isAlive():
				return True
			else: 
				self.guiThread=None
				self.messagePoster.disconnect()
				return False
		else:
			return False

	def stopGUI(self):
		"""
		Stops the graphical thread by sending it the ``['plot', 'exit']`` 
		command. 
		"""
		self.postMessage({
				'cmd':['plot', 'exit'], 
				'args': [], 
				'kwargs': {}
			}
		)
	
	def join(self):
		"""
		Waits for the GUI thread to finish. 
		
		:obj:`KeyboardInterrupt` and :obj:`SystemExit` are caught and the GUI 
		is stopped upon which the exception is re-raised. 
		"""
		try:
			while self.guiThread.is_alive():
				self.guiThread.join(timeout=0.1)
		except (KeyboardInterrupt, SystemExit):
			self.stopGUI()
			raise
	
	def postMessage(self, message): 
		"""
		This is the function that is invoked for every command that is sent to 
		the GUI. It posts a :class:`ControlEvent` event to :class:`ControlApp`. 
		"""
		if self.checkIfAlive():
			self.messagePoster.emit(message)
			response=self.responseQueue.get()
			return response
		else:
			return None
		
	def figureAlive(self, tag):
		try:
			retval=self.controlWindow.FigureAlive(tag)
		except (KeyboardInterrupt, SystemExit):
			# Re-reaise these two exceptions
			raise
		except:
			# Everything else is an error
			raise Exception("Matplotlib GUI thread is not running.")
	
		return retval
		
	def figureDraw(self, tag):
		try:
			self.controlWindow.figureDraw(tag)
		except (KeyboardInterrupt, SystemExit):
			# Re-reaise these two exceptions
			raise
		except:
			# Everything else is an error
			raise
			raise Exception("Matplotlib GUI thread is not running.")
	
	def lockGUI(self):
		"""
		Marks the beginning of a section of code where Matplotlib API calls are 
		made. Locking prevents these calls from interfering with the wxPython
		event loop and crashing the application. 
		"""
		# Lock if not already locked
		if not self.locked:
			self.locked=True
			self.lock.acquire(True)
	
	def unlockGUI(self):
		"""
		Marks the end of a section of code where Matplotlib API calls are made. 
		It reenables the wxPython event loop.  
		"""
		if self.locked:
			self.lock.release()
			self.locked=False
			
	
				
## #
## # This is the EVT_CONTROL event. 
## #
## 
## EVT_CONTROL_ID = wx.NewId()
## "The wxPyhton identifier of a :class:`ControlEvent` event."
## 
## CONTROL_MSG = wx.NewId()
## "The wxPyhton identifier of a message sender carried by a :class:`ControlEvent` event."
## 
## def EVT_CONTROL(win, id, func):
## 	"""
## 	Register to receive :class:`ControlEvent` events from a 
## 	:class:`ControlApp`.
## 	The events originating from *win* are to be handled by function *func*. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	win.Connect(id, -1, EVT_CONTROL_ID, func)
## 
## class ControlEvent(wx.PyCommandEvent):
## 	"""
## 	Control event for the ControlApp's main window. 
## 	
## 	The event carries a *message*. 
## 	
## 	*id* is the identifier associated with the event. 
## 	"""
## 	def __init__(self, id, message):
## 		wx.PyCommandEvent.__init__(self, EVT_CONTROL_ID, id)
## 		
## 		self.message=message
## 		
## 	def Clone(self):
## 		"""
## 		Creates a clone of the :class:`ControlEvent` object. 
## 		"""
## 		return ControlEvent(self.GetId(), self.message)
## 
## 
## #
## # This are the GUIcontrol classes.  
## #
## 
## def GUIentry(app, queue, lock, redirect):
## 	"""
## 	Entry point of the GUI thread. 
## 	
## 	This function creates a :class:`ControlApp` object and starts the GUI 
## 	application's main loop. *queueFromGUI* is the queue that is used for 
## 	returning values from the GUI. Commands are sent to the GUI by posting 
## 	events to the ControlApp object.
## 	
## 	If set to ``True`` *redirect* redirects ``stdout`` and ``stderr`` to a 
## 	window that pops up when needed. *redirect* is passed to the constructor of 
## 	:class:`wx.App`. 
## 	"""
## 	
## 	# Send the ControlApp object to the main thread. 
## 	queue.put(app, True)
## 	
## 	# Enter GUI main loop. 
## 	app.MainLoop()
## 
## 	# This is reached after main loop finishes
## 
## class GUIControl(object):
## 	"""
## 	This object is used in the main thread (or process) for sending the plot 
## 	commands to the graphical thread. It can also collect the value returned 
## 	by the functions called by the graphical thread for every command sent. 
## 	
## 	If *redirect* is ``True`` all output from ``stdout`` and ``stderr`` is 
## 	redirected to a window that pops up when needed. *redirect* is passed to 
## 	the constructor of :class:`wx.App`. 
## 	"""
## 	def __init__(self, redirect=False):
## 		self.redirect=redirect
## 		self.queueFromGUI=queue.Queue(-1)
## 		self.controlThread=None
## 		self.lock=threading.Lock()
## 		self.locked=False
## 		self.controlApp=None
## 		
## 	def CheckIfAlive(self):
## 		"""
## 		Returns ``True`` if the graphical thread (or process) is running. 
## 		"""
## 		if self.controlThread is not None: 
## 			if self.controlThread.isAlive():
## 				return True
## 			else: 
## 				self.controlThread=None
## 				return False
## 		else:
## 			return False
## 		
## 	def StartGUI(self):
## 		"""
## 		Starts the graphical thread. The thread entry point is the 
## 		:func:`GUIentry` function. 
## 		"""
## 		if not self.CheckIfAlive():
## 			# When wxApp is created the thread where this takes place is
## 			# noted as the main thread. In OnExit() assertions are made 
## 			# that check if it is run in the main thread. Because OnExit() 
## 			# is called from thme main thread, wxApp must be created there, 
## 			# i.e. before MainLoop() is started in a separate thread. 
## 			self.controlApp=ControlApp(
## 						responseQueue=self.queueFromGUI, 
## 						lock=self.lock, 
## 						redirect=self.redirect
## 					)
## 			self.controlThread=threading.Thread(
## 				target=GUIentry, args=[self.controlApp, self.queueFromGUI, self.lock, self.redirect]
## 			)
## 			self.controlThread.setDaemon(True)
## 			# self.controlThread.daemon=True
## 			self.controlThread.start()
## 			# Get the control app from the GUI (wait for thread to start)
## 			self.controlApp=self.queueFromGUI.get(True)
## 			
## 			# We pass control to the rest of the program here. GUI thread is running now. 
## 			
## 	
## 	def SendMessage(self, message):
## 		"""
## 		Sends a *message* (Python object) to the graphical thread. 
## 		
## 		Collects the return value of the executed graphical command and 
## 		returns it. 
## 		
## 		Returns ``None`` if talkback is disabled. This is also the case if 
## 		the graphical thread is not running. 
## 		"""
## 		if self.CheckIfAlive():
## 			# print "sending command", message['cmd']
## 			
## 			# Send the message to the GUI
## 			try:
## 				wx.CallAfter(self.controlApp.ProcessMessage, message)
## 			except (KeyboardInterrupt, SystemExit):
## 				# Re-reaise these two exceptions
## 				raise
## 			except:
## 				# Everything else is an error
## 				raise Exception("Matplotlib GUI thread is not running.")
## 			
## 			# print "  awaiting response"
## 			response=self.queueFromGUI.get(True)
## 			# print "    got it"
## 			
## 			return response
## 		else:
## 			return None
## 			
## 	def FigureAlive(self, tag):
## 		try:
## 			retval=self.controlApp.ControlWindow().FigureAlive(tag)
## 		except (KeyboardInterrupt, SystemExit):
## 			# Re-reaise these two exceptions
## 			raise
## 		except:
## 			# Everything else is an error
## 			raise Exception("Matplotlib GUI thread is not running.")
## 	
## 		return retval
## 		
## 	def FigureDraw(self, tag):
## 		try:
## 			self.controlApp.ControlWindow().FigureDraw(tag)
## 		except (KeyboardInterrupt, SystemExit):
## 			# Re-reaise these two exceptions
## 			raise
## 		except:
## 			# Everything else is an error
## 			raise Exception("Matplotlib GUI thread is not running.")
## 	
## 	def StopGUI(self):
## 		"""
## 		Stops the graphical thread by sending it the ``['plot', 'exit']`` 
## 		command. 
## 		"""
## 		self.SendMessage({
## 				'cmd':['plot', 'exit'], 
## 				'args': [], 
## 				'kwargs': {}
## 			}
## 		)
## 		
## 	def Lock(self):
## 		"""
## 		Marks the beginning of a section of code where Matplotlib API calls are 
## 		made. Locking prevents these calls from interfering with the wxPython
## 		event loop and crashing the application. 
## 		"""
## 		# Lock if not already locked
## 		if not self.locked:
## 			self.locked=True
## 			self.lock.acquire(True)
## 	
## 	def UnLock(self):
## 		"""
## 		Marks the end of a section of code where Matplotlib API calls are made. 
## 		It reenables the wxPython event loop.  
## 		"""
## 		if self.locked:
## 			self.lock.release()
## 			self.locked=False
## 			
## 	def Join(self):
## 		"""
## 		Waits for the GUI thread to finish. 
## 		
## 		:obj:`KeyboardInterrupt` and :obj:`SystemExit` are caught and the GUI 
## 		is stopped upon which the exception is re-raised. 
## 		"""
## 		try:
## 			while self.controlThread.is_alive():
## 				self.controlThread.join(timeout=0.1)
## 		except (KeyboardInterrupt, SystemExit):
## 			self.StopGUI()
## 			raise
## 			

if __name__=='__main__':
	import sip 
	import sys
	
	sip.setdestroyonexit(False)
	
	if 0:
		app = QApplication(sys.argv[1:])
		
		w=QPControlWindow()
		
		w.show()
		app.exec_()
		
	c=QPController()
	c.startGUI()
	
	ret=c.postMessage({
			'cmd':['plot', 'new'], 
			'args': [], 
			'kwargs': {}
		})
	print(ret)
	
	c.join()
	