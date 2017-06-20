"""
.. inheritance-diagram:: pyopus.plotter.plotwidget
    :parts: 1
	
**PyQt canvas for displaying Matplotlib plots**

This module provides a PyQt canvas for Matplotlib to render its plots on. 
The canvas supports zooming and displays cursor position in axes coordinates 
as the cursor moves across the canvas. 

A plot window is an object of the :class:`QWidget` class. The canvas itself 
is an object of the :class:`PlotPanel` class. 

The module also provides print preview, printing, and saving of the plots to 
raster (e.g. PNG) or vector files (e.g. Postscript). 
"""

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *

import sys
import os.path
import weakref

# Import dialogs
## import page_setup_xrc

import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib import rcParams
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

__version__ = '1.0'

__all__ = [ 'QPPlotWindow', 'QPFigureCanvas' ]

## 	'PlotFrame', 'PlotPanel', 
## 	'AxesLimits',
## 	'FigurePrinter', 'FigurePrintout' ]


class AxesLimits(object):
	"""
	Stores the zoom history for Matplotlib :class:`Axes` objects. The history 
	is stored in a :class:`WeakKeyDictionary` with :class:`Axes` objects for 
	keys. 
	
	History is a list of tuples of the form (*xlim*, *ylim*) where *xlim* and 
	*ylim* are the return values of the :meth:`get_xlim` and :meth:`get_ylim` 
	methods of the corresponding :class:`Axes` object. 
	
	
	Alters the X and Y limits of C{Axes} objects while maintaining a history of
	the changes.
	"""
	def __init__(self):
		self.history = weakref.WeakKeyDictionary()

	def _get_history(self, axes):
		"""
		Returns the history list of X and Y limits associated with the *axes*
		object. 
		"""
		# Return history for axes, set history to [] if not in the dictionary
		return self.history.setdefault(axes, [])
	
	def zoomed(self, axes):
		"""
		Returns a boolean indicating whether *axes* has had its limits
		altered.
		"""
		# Return True if there is anything in the history for axes
		return not (not self._get_history(axes))

	def setNew(self, axes, xr, yr):
		"""
		Changes the X and Y limits of *axes* to *xrange* and *yrange*
		respectively by calling the :meth:`set_xlim` and :meth:`set_ylim` 
		methods of the *axes* object. The old state of axes is stored in the 
		history list. A boolean indicating whether or not the axes should be 
		redrawn is returned, because polar axes cannot have their limits 
		changed sensibly.
		"""
		# Can handle only rectilinear exes
		if axes.name!='rectilinear':
			return False

		# Retrieve history
		history = self._get_history(axes)
		
		# Get current axes range as old range
		# Must copy because the returned value is always the same array with different contents
		# Need to do this because older versions of matplotlib return xlim and ylim as numpy array
		# while newer versions return a tuple
		try:
			oldRange = axes.get_xlim().copy(), axes.get_ylim().copy()
		except:
			oldRange = axes.get_xlim(), axes.get_ylim()
		
		# Store old axes range in history
		history.append(oldRange)
		
		# Set new limits
		axes.set_xlim(xr)
		axes.set_ylim(yr)
		
		return True

	def restore(self, axes):
		"""
		Changes the X and Y limits of C{axes} to their previous values 
		obtained from teh corresponding history list. A boolean indicating 
		whether or not the axes should be redrawn is returned, because polar 
		axes cannot have their limits changed sensibly.
		"""
		# Get history for axes
		hist = self._get_history(axes)

		if not hist:
			# Nothing in history
			return False
		else:
			# Pop history
			xr, yr = hist.pop()
			
			# Is entry a range
			if xr is None and yr is None:
				# Autoscale if both are None
				axes.autoscale_view()
				return True
			elif xr is not None and yr is not None:
				# Set limits if both are not None
				axes.set_xlim(*xr)
				axes.set_ylim(*yr)
				return True
			else:
				# One is None and the other isn't, nothing to do
				return False

## #
## # Printing Framework
## #
## 
## # TODO: Map print quality settings onto PostScript resolutions automatically.
## #	   For now, it's set to something reasonable to work around the fact that
## #	   it defaults to `72' rather than `720' under wxPython 2.4.2.4
## # wx.PostScriptDC_SetResolution(300)
## 
## class FigurePrinter(DestructableViewMixin):
## 	"""
## 	Provides a simplified interface to the wxPython printing framework that's
## 	designed for printing Matplotlib figures.
## 	"""
## 
## 	# Collect paper sizes
## 	PAPER_ID={}
## 	PAPER_NAME={}
## 	for name in dir(wx):
## 		id=getattr(wx, name)
## 		if type(id) is int and name.find("PAPER_")==0:
## 			paper_name=name[6:]
## 			PAPER_ID[paper_name]=id
## 			PAPER_NAME[id]=paper_name
## 	
## 	# Default margins in mm
## 	marginL = 5
## 	marginT = 5
## 	marginR = 5
## 	marginB = 5
## 	
## 	# Default scaling and aspect ratio handling
## 	scaleFigure=True
## 	keepAspect=True
## 	
## 	# Default print data
## 	pData=wx.PrintData()
## 	pData.SetPaperId(wx.PAPER_A4)
## 	pData.SetOrientation(wx.PORTRAIT)
## 
## 	def __init__(self, view):
## 		"""
## 		Create a new :class:`FigurePrinter` associated with the wxPython widget
## 		*view*. 
## 		"""
## 		self.view = view
## 		
## 		# Create default print data
## 		if FigurePrinter.pData is None:
## 			FigurePrinter.pData = wx.PrintData()
## 			
## 			# Set the paper size and orientation
## 			FigurePrinter.pData.SetPaperId(self.paperSize)
## 			FigurePrinter.pData.SetOrientation(self.paperOrientation)
## 		
## 	def pageSetup(self):
## 		"""
## 		Opens a page setup dialog. Collects settings and stores them as static 
## 		members in the :class:`FigurePrinter` class so they become persistent 
## 		across plot windows. 
## 		"""
## 		
## 		# Create dialog
## 		res=page_setup_xrc.get_resources()
## 		dlg=res.LoadDialog(self.view, "page_setup")
## 		dlg.FindWindowByName('ID_OK').SetId(wx.ID_OK)
## 		dlg.FindWindowByName('ID_CANCEL').SetId(wx.ID_CANCEL)
## 		
## 		# Fill dialog
## 		paper_selector=dlg.FindWindowByName('paper_size')
## 		names=self.PAPER_ID.keys()
## 		names.sort()
## 		for name in names: 
## 			paper_selector.Append(name)
## 		paper_selector.SetStringSelection(self.PAPER_NAME[self.pData.GetPaperId()])
## 		
## 		if self.pData.GetOrientation() == wx.PORTRAIT:
## 			dlg.FindWindowByName('portrait').SetValue(True)
## 			dlg.FindWindowByName('landscape').SetValue(False)
## 		else: 
## 			dlg.FindWindowByName('portrait').SetValue(False)
## 			dlg.FindWindowByName('landscape').SetValue(True)
## 		
## 		dlg.FindWindowByName('left').SetValue(self.marginL)
## 		dlg.FindWindowByName('right').SetValue(self.marginR)
## 		dlg.FindWindowByName('top').SetValue(self.marginT)
## 		dlg.FindWindowByName('bottom').SetValue(self.marginB)
## 		
## 		dlg.FindWindowByName('scale_to_page').SetValue(self.scaleFigure)
## 		dlg.FindWindowByName('keep_aspect').SetValue(self.keepAspect)
## 		
## 		# Run dialog
## 		if dlg.ShowModal() == wx.ID_OK:
## 			# Collect data
## 			FigurePrinter.pData.SetPaperId(self.PAPER_ID[paper_selector.GetStringSelection()])
## 			
## 			if dlg.FindWindowByName('portrait').GetValue():
## 				FigurePrinter.pData.SetOrientation(wx.PORTRAIT)
## 			else:
## 				FigurePrinter.pData.SetOrientation(wx.LANDSCAPE)
## 				
## 			FigurePrinter.marginL=dlg.FindWindowByName('left').GetValue()
## 			FigurePrinter.marginR=dlg.FindWindowByName('right').GetValue()
## 			FigurePrinter.marginT=dlg.FindWindowByName('top').GetValue()
## 			FigurePrinter.marginB=dlg.FindWindowByName('bottom').GetValue()
## 			
## 			FigurePrinter.scaleFigure=dlg.FindWindowByName('scale_to_page').GetValue()
## 			FigurePrinter.keepAspect=dlg.FindWindowByName('keep_aspect').GetValue()
## 			
## 		dlg.Destroy()
## 		
## 	def previewFigure(self, figure, title=None):
## 		"""
## 		Open a "Print Preview" window for the matplotlib *figure*.  The
## 		keyword argument *title* provides the printing framework with a title
## 		for the print job.
## 		"""
## 		# Make a copy of print data in print dialog data
## 		data = wx.PrintDialogData(wx.PrintData(self.pData))
## 		printout1 = FigurePrintout(figure, "Matplotlib Figure", 
## 						(self.marginL, self.marginT), (self.marginR, self.marginB), 
## 						scaleFigure=self.scaleFigure, keepAspect=self.keepAspect
## 					)
## 		printout2 = None #TextDocPrintout(text, "title", self.margins)
## 		preview = wx.PrintPreview(printout1, printout2, data)
## 		if not preview.Ok():
## 			wx.MessageBox("Unable to create PrintPreview!", "Error")
## 		else:
## 			# Create the preview frame
## 			frame = wx.PreviewFrame(preview, self.view, "Matplotlib Figure Print Preview")
## 			
## 			# Initialize frame so that the dimensions get calculated
## 			frame.Initialize()
## 			
## 			# Get the canvas showing the preview
## 			canvas=preview.GetCanvas()
## 			# Get the actual size of the canvas
## 			canvasVirtualSize=wx.Size(*(canvas.GetVirtualSize())) # virtual size is a tuple, convert to wxSize
## 			# Calculate overhead between frame and canvas size
## 			overhead=frame.GetSize()-canvas.GetSize()
## 			# Calculate window size so that the whole canvas is showed
## 			newSize=canvasVirtualSize+overhead+wx.Size(20,20)
## 			# Limit it to screen size
## 			newSize.DecTo(wx.ScreenDC().GetSize())
## 			# Resize frame
## 			frame.SetSize(newSize)
## 		
## 			frame.Show()
## 		
## 	def printFigure(self, figure, title=None):
## 		"""
## 		Open a "Print" dialog to print the matplotlib chart *figure*.  The
## 		keyword argument *title* provides the printing framework with a title
## 		for the print job.
## 		"""
## 		# Make a copy of print data in print dialog data
## 		data = wx.PrintDialogData(wx.PrintData(self.pData))
## 		printer = wx.Printer(data)
## 		printout = FigurePrintout(figure, "title", 
## 						(self.marginL, self.marginT), (self.marginR, self.marginB), 
## 						scaleFigure=self.scaleFigure, keepAspect=self.keepAspect
## 					)
## 		useSetupDialog = True
## 		if not printer.Print(self.view, printout, useSetupDialog) and printer.GetLastError() == wx.PRINTER_ERROR:
## 			wx.MessageBox(
## 				"There was a problem printing.\n"
## 				"Perhaps your current printer is not set correctly?",
## 				"Printing Error", wx.OK
## 			)
## 		else:
## 			data = printer.GetPrintDialogData()
## 			
## 			# Copy PrintData
## 			FigurePrinter.pData = wx.PrintData(data.GetPrintData()) 
## 			
## 			# Collect paper size and orientation
## 			FigurePrinter.paperSize=self.pData.GetPaperId()
## 			FigurePrinter.paperOrientation=self.pData.GetOrientation()
## 		
## 		printout.Destroy()
## 		
## 
## class FigurePrintout(wx.Printout):
## 	"""
## 	Render a matplotlib :class:`Figure` object *figure* to a page or file using 
## 	wxPython's printing framework. *title* is used for the print job title. 
## 	
## 	*marginTL* and *marginBR* specify the top-left and the bottom-right 
## 	margins in the form of tuples with two members (i.e. (*left*, *top*) and 
## 	(*right*, *bottom*)). The margins are in millimeters. 
## 	
## 	If *scaleFigure* is ``True`` the figure is scaled to the paper size. 
## 	If *keepAspect* is not ``True`` the aspect ration of the figure can be 
## 	broken when the figure is scaled to the paper size. 
## 	
## 	The figure is rendered as a raster image. The DPI setting of the printer 
## 	is used for image rasterization. 
## 	
## 	Use the :meth:`print_figure` method of the :class:`PlotPanel` class 
## 	(inherited from its base class) for saving vector images in a vector 
## 	format (i.e. Postscript). 
## 	"""
## 
## 	def __init__(self, figure, title=None, marginTL=(5,5), marginBR=(5,5), scaleFigure=True, keepAspect=True):
## 		self.figure = figure
## 		
## 		# Store margins in inches
## 		self.mLeft=marginTL[0]/25.4
## 		self.mTop=marginTL[1]/25.4
## 		self.mRight=marginBR[0]/25.4
## 		self.mBottom=marginBR[1]/25.4
## 		
## 		# Figure scaling
## 		self.scaleFigure=scaleFigure
## 		self.keepAspect=keepAspect
## 
## 		figTitle = figure.gca().title.get_text()
## 		if not figTitle:
## 			figTitle = title or 'Matplotlib Figure'
## 
## 		wx.Printout.__init__(self, figTitle)
## 
## 	def GetPageInfo(self):
## 		"""
## 		Overrides wx.Printout.GetPageInfo() to provide the printing framework
## 		with the number of pages in this print job.
## 		"""
## 		return (1, 1, 1, 1)
## 
## 	def OnPrintPage(self, pageNumber):
## 		"""
## 		Overrides wx.Printout.OnPrintPage to render the matplotlib figure to
## 		a printing device context.
## 		"""
## 
## 		# Device context to draw the page
## 		dc = self.GetDC()
## 
## 		# PPI_P: Pixels Per Inch of the Printer
## 		wPPI_P, hPPI_P = [float(x) for x in self.GetPPIPrinter()]
## 		
## 		# PPI: Pixels Per Inch of the DC
## 		if self.IsPreview():
## 			wPPI, hPPI = [float(x) for x in self.GetPPIScreen()]
## 		else:
## 			wPPI, hPPI = wPPI_P, hPPI_P
## 
## 		# Pg_Px: Size of the page (pixels)
## 		wPg_Px,  hPg_Px  = [float(x) for x in self.GetPageSizePixels()]
## 
## 		# Dev_Px: Size of the DC (pixels)
## 		wDev_Px, hDev_Px = [float(x) for x in self.GetDC().GetSize()]
## 
## 		# Pg: Size of the page (inches)
## 		wPg = wPg_Px / wPPI_P
## 		hPg = hPg_Px / hPPI_P
## 
## 		# Area: printable area within the margins (inches)
## 		wArea = wPg - self.mLeft - self.mRight
## 		hArea = hPg - self.mTop - self.mBottom
## 		
## 		# If area is below 10% of page size, set it to 10%
## 		if wArea<0.1*wPg:
## 			wArea=0.1*wPg
## 		if hArea<0.1*hPg:
## 			hArea=0.1*hPg
## 
## 		# Get figure dimensions
## 		wFig=self.figure.get_figwidth()
## 		hFig=self.figure.get_figheight()
## 		
## 		# Figure aspect ratio
## 		aspectFig=wFig/hFig
## 		
## 		# Scale figure to paper size (if needed)
## 		if self.scaleFigure:
## 			if self.keepAspect:
## 				# Keep aspect ratio
## 				# Try wFig=wArea
## 				wFig=wArea
## 				hFig=wArea/aspectFig
## 				if hFig>hArea:
## 					# Try hFig=hArea
## 					hFig=hArea
## 					wFig=hArea*aspectFig
## 			else:
## 				# Fit to page
## 				wFig=wArea
## 				hFig=hArea
## 		else:
## 			# No scaling, keep original size (if possible)
## 			if self.keepAspect:
## 				# Must keep aspect ratio
## 				if wFig>wArea:
## 					# Scale down width
## 					sf=wArea*1.0/wFig
## 					wFig=wArea
## 					hFig=hFig*sf
## 				if hFig>hArea: 
## 					# Scale down height
## 					sf=hArea*1.0/hFig
## 					wFig=wFig*sf
## 					hFig=hArea
## 			else:
## 				# No need to keep aspect ratio
## 				if wFig>wArea:
## 					# Clip width
## 					wFig=wArea
## 				if hFig>hArea:
## 					# Clip height
## 					hFig=hArea
## 
## 		# scale factor = device size / page size (equals 1.0 for real printing)
## 		wS = (wDev_Px/wPPI)/wPg
## 		hS = (hDev_Px/hPPI)/hPg
## 
## 		# Fig_Dx: scaled printing size of the figure (device pixels)
## 		# M_Dx: scaled minimum margins (device pixels)
## 		wFig_Dx = int(wS * wPPI * wFig)
## 		hFig_Dx = int(hS * hPPI * hFig)
## 		wM_Dx = int(wS * wPPI * self.mLeft)
## 		hM_Dx = int(hS * hPPI * self.mTop)
## 
## 		# Render figure on bitmap using PPI of the DC
## 		image = self.render_figure_as_image(wFig, hFig, (wPPI + hPPI)/2.0)
## 
## 		# Rescale if this is the preview
## 		if self.IsPreview():
## 			image = image.Scale(wFig_Dx, hFig_Dx)
## 		
## 		# Draw bitmap
## 		self.GetDC().DrawBitmap(image.ConvertToBitmap(), wM_Dx, hM_Dx, False)
## 
## 		return True
## 
## 	# This renders an image and returns it as wxImage
## 	def render_figure_as_image(self, wFig, hFig, dpi):
## 		"""
## 		Renders a Matplotlib figure using the Agg backend and stores the result
## 		in a class:`wx.Image`.  The arguments *wFig* and *hFig* are the width 
## 		and the height of the figure, and *dpi* is the dots-per-inch to render 
## 		at.
## 		"""
## 		figure = self.figure
## 
## 		# Set new DPI, width, and height in inches
## 		old_dpi = figure.get_dpi()
## 		figure.set_dpi(dpi)
## 		old_width = figure.get_figwidth()
## 		figure.set_figwidth(wFig)
## 		old_height = figure.get_figheight()
## 		figure.set_figheight(hFig)
## 		old_frameon = figure.get_frameon()
## 		figure.set_frameon(False)
## 
## 		# Width and height in pixels
## 		wFig_Px = int(figure.bbox.width)
## 		hFig_Px = int(figure.bbox.height)
## 
## 		# Get renderer and use it to draw the figure
## 		# agg = RendererAgg(wFig_Px, hFig_Px, Value(dpi))
## 		agg = RendererAgg(wFig_Px, hFig_Px, dpi)
## 		figure.draw(agg)
## 
## 		# reset back to old DPI, width and height in inches
## 		figure.set_dpi(old_dpi)
## 		figure.set_figwidth(old_width)
## 		figure.set_figheight(old_height)
## 		figure.set_frameon(old_frameon)
## 
## 		# Create an empty image and set it to rendered image
## 		image = wx.EmptyImage(wFig_Px, hFig_Px)
## 		image.SetData(agg.tostring_rgb())
## 		return image
## 
## 
## #
## # wxPython event interface for the PlotPanel and PlotFrame
## #
## 
## EVT_POINT_ID = wx.NewId()
## "The wxPython identifier of a :class:`PointEvent` event."
## 
## def EVT_POINT(win, id, func):
## 	"""
## 	Register to receive wxPython :class:`PointEvent` events from a 
## 	:class:`PlotPanel` or :class:`PlotFrame`. 
## 	The events originating from *win* are to be handled by function *func*. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	win.Connect(id, -1, EVT_POINT_ID, func)
## 
## 
## class PointEvent(wx.PyCommandEvent):
## 	"""
## 	wxPython event emitted when a left-click-release occurs in a Matplotlib
## 	axes of a window without an area selection.
## 
## 	The :attr:`axes` member holds the :class:`Axes` object on which the 
## 	click occurred. :attr:`xdata` and :attr:`ydata` are the axes 
## 	coordinates of the click. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	def __init__(self, id, axes, xdata, ydata):
## 		wx.PyCommandEvent.__init__(self, EVT_POINT_ID, id)
## 		self.axes = axes
## 		self.xdata = xdata
## 		self.ydata = ydata
## 
## 	def Clone(self):
## 		"""
## 		Creates a clone of the :class:`PointEvent` object. 
## 		"""
## 		return PointEvent(self.GetId(), self.axes, self.xdata, self.ydata)
## 
## 
## EVT_SELECTION_ID = wx.NewId()
## "The wxPython identifier of a :class:`SelectionEvent` event."
## 
## def EVT_SELECTION(win, id, func):
## 	"""
## 	Register to receive wxPython :class:`SelectionEvent` events from a 
## 	:class:`PlotPanel` or :class:`PlotFrame`. 
## 	The events originating from *win* are to be handled by function *func*. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	win.Connect(id, -1, EVT_SELECTION_ID, func)
## 
## 
## class SelectionEvent(wx.PyCommandEvent):
## 	"""
## 	wxPython event emitted when an area selection occurs in a Matplotlib axes
## 	of a window for which zooming has been enabled.  The selection is
## 	described by a rectangle from (*x1*, *y1*) to (*x2*, *y2*), of which only
## 	one point is required to be inside the axes.
## 
## 	The :attr:`axes` member holds the :class:`Axes` object on which the 
## 	selection occurred. :attr:`x1data`, :attr:`y1data`, 
## 	:attr:`x2data`, and :attr:`y2data` are the axes coordinates of
## 	the selection. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	def __init__(self, id, axes, x1data, y1data, x2data, y2data):
## 		wx.PyCommandEvent.__init__(self, EVT_SELECTION_ID, id)
## 		self.axes = axes
## 		self.x1data = x1data
## 		self.y1data = y1data
## 		self.x2data = x2data
## 		self.y2data = y2data
## 
## 	def Clone(self):
## 		"""
## 		Creates a clone of the :class:`SelectionEvent` object. 
## 		"""
## 		return SelectionEvent(self.GetId(), self.axes, self.x1data, self.y1data, self.x2data, self.y2data)
## 
## 
## #
## # wxPython event interface for the PlotPanel and PlotFrame
## #
## 
## EVT_COORDINATES_ID = wx.NewId()
## "The wxPython identifier of a :class:`CoordinatesEvent` event."
## 
## def EVT_COORDINATES(win, id, func):
## 	"""
## 	Register to receive wxPython :class:`CoordinatesEvent` events from a 
## 	:class:`PlotPanel` or :class:`PlotFrame`. 
## 	The events originating from *win* are to be handled by function *func*. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	win.Connect(id, -1, EVT_COORDINATES_ID, func)
## 
## 
## class CoordinatesEvent(wx.PyCommandEvent):
## 	"""
## 	wxPython event emitted when cursor moves over axes. 
## 	
## 	The :attr:`cotype` member is a string describing the type of 
## 	coordinates given by :attr:`c1` and :attr:`c2` members. 
## 	:attr:`str` holds the formatted coordinates. 
## 	"""
## 	def __init__(self, identifier, cotype, c1, c2, string):
## 		"""
## 		Create a new C{CoordinatesEvent}. 
## 		"""
## 		wx.PyCommandEvent.__init__(self, EVT_COORDINATES_ID, identifier)
## 		self.cotype = cotype
## 		self.c1 = c1
## 		self.c2 = c2
## 		self.string = string
## 
## 	def Clone(self):
## 		"""
## 		Creates a clone of the :class:`CoordinatesEvent` object. 
## 		"""
## 		return CoordinatesEvent(self.GetId(), self.cotype, self.c1, self.c2, self.string)
## 
## 		
## #
## # wxPython close all event
## #
## 
## EVT_CLOSEALL_ID = wx.NewId()
## "The wxPython identifier of a :class:`CloseAll` event."
## 
## def EVT_CLOSEALL(win, id, func):
## 	"""
## 	Register to receive wxPython :class:`CloseAllEvent` events from a 
## 	:class:`PlotPanel` or :class:`PlotFrame`.  
## 	The events originating from *win* are to be handled by function *func*. 
## 	
## 	*id* is the identifier to be associated with the event. 
## 	"""
## 	win.Connect(id, -1, EVT_CLOSEALL_ID, func)
## 
## 
## class CloseAllEvent(wx.PyCommandEvent):
## 	"""
## 	wxPython event emitted when all plot windows should be closed. 
## 	"""
## 	def __init__(self, id):
## 		"""
## 		Create a new C{CloseAllEvent}. 
## 		"""
## 		wx.PyCommandEvent.__init__(self, EVT_CLOSEALL_ID, id)
## 
## 	def Clone(self):
## 		"""
## 		Creates a clone of the :class:`CloseAllEvent` object. 
## 		"""
## 		return CoordinatesEvent(self.GetId())


class QPOverlay(QWidget):
	"""
	A transparent Qt widget that overlays crosshair and rubberband. 
	"""
	def __init__(self, parent=None, enableCrosshair=True, enableRubberband=True):
		QWidget.__init__(self, parent)
		
		self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
		self.setAttribute(Qt.WA_TranslucentBackground, True)
		
		# self.setFocusPolicy(Qt.NoFocus)
		
		self.crosshair=None
		self.pos0=None
		self.pos=None
		
		self.crosshairEnabled=enableCrosshair
		self.rubberbandEnabled=enableRubberband
		
	def showCrosshair(self, state):
		self.crosshairEnabled=state
	
	def showRubberband(self, state):
		self.rubberbandEnabled=state
	
	def setCrosshair(self, pos):
		self.crosshair=pos
		self.update()
	
	def setRubberband(self, pos0=None, pos=None):
		self.pos0=pos0
		self.pos=pos
		self.update()
		
	def paintEvent(self, event):
		painter = QPainter()
		painter.begin(self)
		painter.setRenderHint(QPainter.NonCosmeticDefaultPen, False)
		painter.setRenderHint(QPainter.Antialiasing, False)
		
		if self.rubberbandEnabled and self.pos0 is not None and self.pos is not None:
			p=painter.pen()
			p.setWidth(0)
			painter.setPen(p)
			x0, y0 = self.pos0
			x, y = self.pos
			
			y0 = self.height()-1-y0
			y = self.height()-1-y
			
			xo=min(x0, x)
			yo=min(y0, y)
			
			w=abs(x-x0)
			h=abs(y-y0)
			
			painter.fillRect(xo, yo, w, h, QColor(0, 0, 128, 32))
		
		if self.crosshairEnabled and self.crosshair is not None:
			p=painter.pen()
			p.setWidth(0)
			painter.setPen(p)
			x, y = self.crosshair
			y = self.height()-1-y
			painter.drawLine(0, y, self.width(), y)
			painter.drawLine(x, 0, x, self.height())
		
		painter.setPen(QPen(Qt.NoPen))   
		
	def keyPressEvent(self, event):
		# Make sure keypress events are sent to the parent
		event.ignore()
		

#
# Matplotlib canvas in a PyQt window
#

class QPFigureCanvas(FigureCanvas):
	"""
	A Matplotlib canvas suitable for embedding in PyQt5 applications. 
	
	Setting *crosshairs* and *rubberband* to ``True`` enables the 
	corresponding facilities of the canvas. 
	
	By setting *point* and *selection* to ``True`` the canvas emits 
	:class:`PointEvent` and :class:`SelectionEvent` events. 
	
	Setting *zoom* to ``True`` enables zooming. 
	
	*figsize* is a tuple specifying the figure width and height in inches. 
	Together with *dpi* they define the size of the figure in pixels. 
	
	*figpx* is a tuple with the horizontal and vertical size of the figure 
	in pixels. If it is given it overrides the *figsize* setting. *dpi* is used 
	for obtaining the figure size in inches. 
	
	For *parent* see PyQt documentation. 
	
	If neither *figsize* nor *figpx* are given the settings from matplotlibrc 
	are used. The same holds for *dpi*. 
	
	Holding down the left button and moving the mouse selects the area to be 
	zoomed. The zooming is performed when the button is released. 
	
	Right-clicking zooms out to the previous view. 
	
	Pressing the ``I`` key identifies the nearest curve. 
	"""
	def __init__(
		self, parent=None, lock=None, 
		showCrosshair=True, showRubberband=True, 
		pointEvents=True, selectionEvents=True, 
		zooming=True, 
		figpx=None, figsize=None, dpi=None
	):
		self.guiLock=lock
		self.lockedInEventHandler=0
		
		# If no figsize is given, use figure.figsize from matplotlibrc
		if figsize is None:
			figsize=rcParams['figure.figsize']
		
		# If no dpi is given, use figure.dpi from matplotlibrc
		if dpi is None:
			dpi=rcParams['figure.dpi']
		
		# When given, figpx overrides figsize. 
		# figsize is calculated from figpx and dpi. 
		if figpx is not None:
			figsize=(figpx[0]*1.0/dpi, figpx[1]*1.0/dpi)
			pxsize=figpx
		else:
			pxsize=figsize[0]*dpi,figsize[1]*dpi
		
		self.figureObject=Figure(figsize=figsize, dpi=dpi)
		
		FigureCanvas.__init__(self, self.figureObject)
		self.setParent(parent)
		
		self.overlay=QPOverlay(self, enableCrosshair=showCrosshair, enableRubberband=showRubberband)
		
		FigureCanvas.setSizePolicy(
			self,
			QSizePolicy.Expanding,
			QSizePolicy.Expanding
		)
		
		FigureCanvas.updateGeometry(self)
		
		self.pointEvents = pointEvents
		self.selectionEvents = selectionEvents
		self.zooming = zooming

		self.figureObject.set_edgecolor('black')
		self.figureObject.set_facecolor('white')
		
		# Turn on repaint
		self.repaintEnabled=True
		
		# Zoom corner 1, data and Qt coordinates
		self.axes1 = None
		self.zoom1 = None
		self.point1 = None
		
		# Axes history
		self.limits=AxesLimits()
		
		# Connect matplotlib event handlers
		self.figureObject.canvas.mpl_connect('motion_notify_event', self.on_motion_notify_event)
		self.figureObject.canvas.mpl_connect('button_press_event', self.on_button_press_event)
		self.figureObject.canvas.mpl_connect('button_release_event', self.on_button_release_event)
		self.figureObject.canvas.mpl_connect('pick_event', self.on_pick_event)
		self.figureObject.canvas.mpl_connect('key_press_event', self.on_key_press_event)
		
		# find the toplevel parent window and register an activation event
		# handler that is keyed to the id of this PlotPanel
		## topwin = self._get_toplevel_parent()
		
		# Connect wx event handlers
		# topwin is a PlotFrame object - the toplevel window of a figure
		## topwin.Connect(self.GetId(), self.GetId(), wx.wxEVT_ACTIVATE, self.OnActivate)
	
	# Override main event handler so that we can lock the gui before events are handled
	def event(self, e):
		# print("Enter event", e, type(e))
		if self.guiLock is not None:
			# Events are invoked recursively. We may lock only when we start to handle first event. 
			if self.lockedInEventHandler==0:
				self.guiLock.acquire()
			self.lockedInEventHandler+=1
		retval=super(QPFigureCanvas, self).event(e)
		if self.guiLock is not None:
			# Events are invoked recursively. We may unlock only when we finish handling first event. 
			if self.lockedInEventHandler==1:
				self.guiLock.release()
			self.lockedInEventHandler-=1
		# print("Leave event", e)
		return retval
			
	def resizeEvent(self, e):
		self.overlay.resize(e.size())
		super(QPFigureCanvas, self).resizeEvent(e)
		
		
	newCoordinates=pyqtSignal(list)
	
	newSelection=pyqtSignal(list)
	
	## def _get_toplevel_parent(self):
	## 	"""
	## 	Returns the first toplevel parent of this window.
	## 	"""
	## 	topwin = self.GetParent()
	## 	while not isinstance(topwin, (wx.Frame, wx.Dialog)):
	## 		topwin = topwin.GetParent()
	## 	return topwin	   
	
	def _to_data_coords(self, axes, x, y):
		"""
		Takes Qt coordinates with y reversed and converts them to 
		axes coordinates. Returns a tuple of two values. 
		"""
		
		# No axes, nothing to do
		if axes is None:
			return (None, None)
			
		# Convert to coordinates on axes
		try:
			xdata, ydata = axes.transData.inverted().transform_point((x, y))
		except ValueError:
			return (None, None)
		else:
			return (xdata, ydata)

	#
	# Matplotlib event handling 
	#
	
	def emitCoordinates(self, event):
		"""
		Extracts coordinate information and generates a coordinate 
		event that updates the coordinate display. 
		"""
		axes=event.inaxes
		x = event.x
		y = event.y
		xdata = event.xdata
		ydata = event.ydata
		if axes is not None:
			# Get history
			zoomHistory=self.limits._get_history(axes)
			if len(zoomHistory)>0:
				zoomStr=" zoom level %d" % len(zoomHistory)
			else:
				zoomStr=""
			
			# Post coordinates events with data
			self.newCoordinates.emit([
				axes.name, xdata, ydata, axes.format_coord(xdata, ydata)+zoomStr
			])
		else:
			# Outside axes
			# Post coordinates event
			self.newCoordinates.emit([
				"No axes", None, None, "unknown"
			])
	
	def on_motion_notify_event(self, event):
		"""
		A handler for matplotlib ``motion_notify_event`` events. 
		Invoked every time mouse moves across the canvas and on 
		when a mouse button is released.  
		"""
		self.overlay.setFocus()
		axes=event.inaxes
		x = event.x
		y = event.y
		xdata = event.xdata
		ydata = event.ydata
		
		# If we are in selection mode we must draw a rubberband
		if self.axes1 is not None:
			# Yes, draw rubberband
			x0, y0 = self.point1
			self.overlay.setRubberband((x0, y0), (x, y))
			
		# If we are inside axes 
		if axes is not None:
			# Set a cross cursor and draw crosshairs
			self.setCursor(Qt.BlankCursor)
			self.overlay.setCrosshair((x, y))
		else:
			# Outside axes
			# If there is any rubberband, it remains where it was
			
			# Normal cursor, no crosshairs
			self.setCursor(Qt.ArrowCursor)
			self.overlay.setCrosshair(None)
		
		# Update coordinates display
		if self.pointEvents:
			self.emitCoordinates(event)
		
		# Remove tooltip 
		## self.SetToolTip(None)
		
	def on_button_press_event(self, event):
		"""
		A handler for matplotlib ``button_press_event`` events. 
		Invoked every time a mouse button is pressed. 
		"""
		axes=event.inaxes
		x = event.x
		y = event.y
		xdata = event.xdata
		ydata = event.ydata
		
		if event.button==1:
			# Left button pressed
			
			# Are we inside axes
			if axes is not None:
				# Are the axes rectilinear
				if axes.name=='rectilinear':
					# OK, we have zoom point 1
					self.axes1 = axes
					self.zoom1 = xdata, ydata
					self.point1 = x, y
		elif event.button==3:
			# Right button pressed and zooming enabled
			if axes is not None:
				if self.zooming and self.limits.restore(axes):
					# We have axes and zoom out requires a redraw
					self.draw()
					
					# Update coordinates display
					if self.pointEvents:
						self.emitCoordinates(event)
	
	def on_button_release_event(self, event):
		"""
		A handler for matplotlib ``button_release_event`` events. 
		Invoked every time a mouse button is released. 
		"""
		axes=event.inaxes
		x = event.x
		y = event.y
		xdata = event.xdata
		ydata = event.ydata
		
		if event.button==1:
			# Left button released
			
			# If we are in selection mode, clear rubberband
			if self.axes1 is not None:
				self.overlay.setRubberband()
			
			# Calculate second point coordinates from x,y based on self.axes1
			# This way we get to zoom beyond axes. 
			actualxdata, actualydata = self._to_data_coords(self.axes1, x, y)
			
			# Are we in selection mode and do we have a second point
			if self.zooming and self.axes1 is not None and actualxdata is not None and actualydata is not None:
				# Prepare ranges
				xr=self.zoom1[0], actualxdata
				yr=self.zoom1[1], actualydata
					
				# Fix ranges
				if xr[0]>xr[1]:
					xr=xr[-1::-1]
				if yr[0]>yr[1]:
					yr=yr[-1::-1]
					
				# Is the range nonzero?
				if xr[1]-xr[0]>0 and yr[1]-yr[0]>0:
					# Yes, it is
					# Emit a selection event if selection events are enabled
					if self.selectionEvents: 
						self.newSelection.emit([self.axes1, xr[0], yr[0], xr[1], yr[1]])
						
					# Are coordinates rectilinear and is zoom allowed. 
					if self.axes1.name=='rectilinear' and self.zooming:
						# Yes, zoom ... 
						if self.limits.setNew(self.axes1, xr, yr):
							# ... and redraw if needed
							self.draw()
							
							# Update coordinates display
							if self.pointEvents:
								self.emitCoordinates(event)
				else:
					# We have no range, just a point
					# Emit a point event if point events are enabled
					
					if self.pointEvents:
						self.emitCoordinates(event)
					
			# Reset zoom point 1, leave selection mode
			self.axes1 = None
			self.zoom1 = None
			self.point1 = None
			
		# Normal cursor if no axes
		if axes is None:
			self.setCursor(Qt.ArrowCursor)
		else:
			# No cursor if we have axes
			self.setCursor(Qt.BlankCursor)
	
	def enablePicking(self, axes, width=8):
		for artist in axes.get_children():
			artist.set_picker(width)
		
	def on_key_press_event(self, event):
		"""
		A handler for matplotlib ``key_press_event`` events. 
		Invoked every time a key is pressed. 
		"""
		if event.key=='i':
			# Identification
			# Hide tooltip
			pos=self.mapFromGlobal(QCursor.pos())
			QToolTip.showText(pos, "", self)
			if event.inaxes is not None:
				# Set picker width to 8 for all children
				self.enablePicking(event.inaxes, 8)
				
				# Tell artists to fire pick events
				event.inaxes.pick(event)
				
	def on_pick_event(self, event):
		"""
		A handler for matplotlib ``pick_event`` events. 
		Invoked every time user picks a location close to some object. 
		"""
		label=event.artist.get_label()
		
		# Ignore artists without labels
		if type(label)==str and len(label)>0:
			pos=self.mapFromGlobal(QCursor.pos())
			QToolTip.showText(pos, "hello", self, QRect(), 1500)
			
	#
	# wxPython event handling 
	#
	
##	def OnActivate(self, evt):
##		"""
##		Handles the wxPython window activation event.
##		"""
##		
##		active=evt.GetActive()
##		if not active:
##			# On deactivation make cursor normal
##			self.cursor.setNormal()
##		
##		evt.Skip()
##
##	def OnEraseBackground(self, evt):
##		"""
##		Overrides the wxPython backround repainting event to reduce flicker.
##		"""
##		pass
##
##	def OnDestroy(self, evt):
##		"""
##		Handles the wxPython window destruction event.
##		"""
##		
##		if self.GetId() == evt.GetEventObject().GetId():
##			objects = [self.cursor, self.rubberband, self.crosshairs]
##			for obj in objects:
##				obj.destroy()
##
##			# unregister the activation event handler for this PlotPanel
##			topwin = self._get_toplevel_parent()
##			topwin.Disconnect(-1, self.GetId(), wx.wxEVT_ACTIVATE)
##
##	#
##	# Force drawing 
##	#
##	
##	def forceDraw(self):
##		"""
##		Forces the drawing of the associated :class:`Figure` onto the canvas. 
##		"""
##		if self.repaintEnabled:
##			dc = wx.ClientDC(self)
##			ch=self.crosshairs.clear(dc)
##			rb=self.rubberband.clear(dc)
##			del dc
##			
##			self.draw()
##			
##			dc = wx.ClientDC(self)
##			self.crosshairs.redraw(dc, ch)
##			self.rubberband.redraw(dc, rb)
##			del dc
	
	#
	# Getters and setters
	#
	
	def getFigure(self):
		"""
		Returns the figure associated with this canvas.
		"""
		return self.figureObject
		
	def showCrosshair(self, state):
		"""
		Enable or disable drawing crosshairs through the mouse cursor when it
		is inside a matplotlib axes.
		"""
		self.crosshair=overlay.showCrosshair(state)
	
	def showRubberband(self, state):
		"""
		Enable or disable drawing a rubberband. 
		"""
		self.rubberband=self.overlay.showRubberband(state)

	def enablePointEvents(self, state):
		"""
		Enable or disable point events.
		"""
		self.pointEvents = state
		
	def enableSelectionEvents(self, state):
		"""
		Enable or disable selection events. 
		"""
		self.selectionEvents = state

	def enableZooming(self, state):
		"""
		Enable or disable zooming in/out when the user makes an area selection 
		or right-clicks the axes. 
		"""
		self.zooming=state
	
	def set_repaint(self, state):
		"""
		Enable or disable repainting. 
		"""
		self.repaintEnabled=state

#
# A class derived from PyEvtHandler that overrides the EventHandler
#

## class ProtectedEvtHandler(wx.PyEvtHandler):
## 	"""
## 	An event handler object that wraps the EventHandler of a wxPython object 
## 	and inserts a :class:`Lock` that prevents other threads from accessing 
## 	Matplotlib objects while wxPython events are handled. 
## 	
## 	*lock* is the :class:`Lock` object. 
## 	
## 	*obj* is the wxPython object whose events are going to be intercepted. 
## 	"""
## 	def __init__(self, lock, obj):
## 		wx.PyEvtHandler.__init__(self)
## 		self.lock=lock
## 		self.obj=obj
## 		
## 	def ProcessEvent(self, evt):
## 		"""
## 		Wrapper for the EventHandler. 
## 		"""
## 		if self.lock:
## 			self.lock.acquire()
## 		retval=self.obj.ProcessEvent(evt)
## 		if self.lock:
## 			self.lock.release()
## 		return retval

		
#
# Matplotlib canvas in a top-level PyQt window
#

class QPPlotWindow(QMainWindow):
## 	"""
## 	A matplotlib canvas embedded in a PyQt window.
## 
## 	*title* is the title of the window. See PyQt documentation for *parent* 
## 	and *id*. 
## 	
## 	*lock* is a :class:`Lock` object that prevents other threads from accessing 
## 	Matplotlib objects while PyQt events are handled. It is passed to the 
## 	:class:`PlotPanel`. 
## 	
## 	All remaining arguments are passed to the :class:`PlotPanel` constructor. 
## 	"""
	def __init__(self, parent=None, title="Plot window", lock=None, **kwargs):
		QMainWindow.__init__(self, parent)
		
		# We are the PlotPanel's parent, id is chosen automatically
		# kwargs go to PlotPanel
		self.canvasWidget = QPFigureCanvas(parent, lock=lock, **kwargs)

		# Push a new event handler that wraps ProcesEvent and inserts a lock 
		# thereby preventing other threads from accessing Matplotlib objects 
		# while wxPython events are processed. 
		## self.peh=ProtectedEvtHandler(lock, self.panel)
		## self.panel.SetEventHandler(self.peh)
		
		# Get the canvas size and print it (to check it)
		# print(self.canvasWidget.size())
		
		self.setWindowTitle(title)
		
		self.createStatusBar()
		
		self.setCentralWidget(self.canvasWidget)
		
		self.canvasWidget.newCoordinates.connect(self.updateCoordinates)
		
		## self.printer = FigurePrinter(self)

		self.createActions()
		
	windowClosing=pyqtSignal(QWidget)
	closeAllRequest=pyqtSignal()
	
	def createStatusBar(self):
		return self.statusBar()
	
	@pyqtSlot(list)
	def updateCoordinates(self, data):
		axtxt, x, y, txt = data
		self.statusBar().showMessage("%s: %s" % (axtxt, txt))
	
	def createActions(self):
		self.fileMenu=self.menuBar().addMenu("&File")
		
		newAction=QAction("&Save as...", self)
		newAction.setShortcuts(QKeySequence("CTRL+S"))
		newAction.setStatusTip("Save plot to a file")
		# newAction.triggered.connect(self.savePlot)
		self.fileMenu.addAction(newAction)
		
		# Page setup
		# Print preview
		# Print
		
		self.fileMenu.addSeparator()
		
		closeAction=QAction("&Close window", self)
		closeAction.setShortcuts(QKeySequence("CTRL+W"))
		closeAction.setStatusTip("Close window")
		closeAction.triggered.connect(self.onClose)
		self.fileMenu.addAction(closeAction)
		
		closeAllAction=QAction("&Close all windows", self)
		closeAllAction.setStatusTip("Close all windows")
		closeAllAction.triggered.connect(self.onCloseAll)
		self.fileMenu.addAction(closeAllAction)
		
		
		self.helpMenu=self.menuBar().addMenu("&Help")
		
		aboutAction=QAction("About", self)
		aboutAction.setStatusTip("About this window")
		aboutAction.triggered.connect(self.onAbout)
		self.helpMenu.addAction(aboutAction)
		
	@pyqtSlot()
	def onAbout(self):
		QMessageBox.information(
			self, 'About PyOPUS plot window',
			'<p>This is <b>PyOPUS plot window</b></p>'
			'Copyright 2017 Arpad Buermen</p>'
			'<p>'
			'Zoom in: left mouse button and drag.<br />'
			'Zoom out: right mouse button.<br />'
			'Press I for object identification.'
			'</p>'
		)
	
	@pyqtSlot()
	def onClose(self):
		self.close()
	
	@pyqtSlot()
	def onCloseAll(self):
		self.closeAllRequest.emit()
	
	def closeEvent(self, e):
		self.windowClosing.emit(self)
		e.accept()
		
## 
## 	def OnMenuFileSave(self, evt):
## 		"""
## 		Handles File->Save menu events.
## 		"""
## 		# Build list of supported formats
## 		wildcards=''
## 		for extension, description in FigureCanvasWxAgg.filetypes.items():
## 			if len(wildcards)>0:
## 				wildcards+='|'
## 			wildcards+=description+' (*.'+extension+')|*.'+extension
## 		
## 		fileName = wx.FileSelector('Save Plot', default_extension='png',
## 			wildcard=wildcards, 
## 			parent=self, flags=wx.SAVE|wx.OVERWRITE_PROMPT)
## 
## 		if not fileName:
## 			return
## 
## 		path, ext = os.path.splitext(fileName)
## 		ext = ext[1:].lower()
## 
## 		# figpx (figsize*dpi) is used for raster images
## 		# figsize and dpi are used for postscript and pdf
## 		try:
## 			self.panel.print_figure(fileName)
## 		except IOError, e:
## 			if e.strerror:
## 				err = e.strerror
## 			else:
## 				err = e
## 
## 			wx.MessageBox('Could not save file: %s' % err, 'Error - plotit', parent=self, style=wx.OK|wx.ICON_ERROR)
## 
## 	def OnMenuFilePageSetup(self, evt):
## 		"""
## 		Handles File->Page Setup menu events
## 		"""
## 		self.printer.pageSetup()
## 
## 	def OnMenuFilePrintPreview(self, evt):
## 		"""
## 		Handles File->Print Preview menu events
## 		"""
## 		self.printer.previewFigure(self.get_figure())
## 
## 	def OnMenuFilePrint(self, evt):
## 		"""
## 		Handles File->Print menu events
## 		"""
## 		self.printer.printFigure(self.get_figure())
## 

	def getFigure(self):
		"""
		Returns the figure associated with this canvas.
		"""
		return self.canvasWidget.getFigure()
	
	def getCanvas(self):
		"""
		Returns the canvas object associated with this window. 
		"""
		return self.canvasWidget

	def draw(self):
		"""
		Draw the associated :class:`Figure` onto the screen. 
		Shortcut to the QPFigureCanvas's :meth:`draw` method. 
		"""
		self.canvasWidget.draw()


if __name__ == '__main__':
	import sip 
	import sys
	
	sip.setdestroyonexit(False)
	
	app = QApplication(sys.argv[1:])
	
	#w=QPPlotWindow(figsize=(6,4), dpi=72)
	w=QPPlotWindow(figpx=(800,600))
	f=w.getFigure()
	a=f.add_subplot(111)
	a.plot([0,1,2,3], [4,3,2,5], 'r')
		
	w.show()
	app.exec_()
	