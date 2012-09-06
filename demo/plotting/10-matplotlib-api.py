import pyopus.wxmplplot as pyopl
from numpy import arange, sin, cos, exp, pi, e

if __name__ == '__main__':
	# Initialize gui thread, clean up. 
	pyopl.init()
	pyopl.closeAllFigures()

	# Plot data - sin(x), cos(x), exp(x/pi) .. for x in [0, 2pi] with 0.2 step. 
	x = arange(0.0, 2*pi, 0.2)
	y1 = sin(x)
	y2 = cos(x)
	y3 = exp(x/pi)
	
	# Create first figure (plot window). This is now the active figure. 
	# Tag is assigned automatically by the system. 
	f1=pyopl.figure(None, windowTitle="Figure - single axes", figpx=(600,400), dpi=100)	
	(panel, fig)=pyopl.objects(f1)
	
	# Stop repainting and lock the main GUI event loop. 
	pyopl.repaintFigure(False)
	pyopl.lock(True)
	
	# If the window is closed the C++ part of the panel object is deleted, 
	# but the wxPython wrapper is still around. Accessing any attribute then 
	# results in an exception. To check if the C++ part is still there, simply 
	# use an 'if' statement. 
	if panel:
		ax=fig.add_axes((0.12,0.12,0.76,0.76))
		#ax=fig.gca()
		ax.plot(x, y1, '-o', label='sin(x)', color=(1,0,0))
		ax.hold(True)
		ax.plot(x, y2, 'rx', label='cos(x)')
		ax.plot(x, y3, '--k|', label='exp(x/pi)')
		ax.legend()
		ax.set_xlabel("x-axis")
		ax.set_xlabel("y-axis")
		ax.set_title("Axes title")
		ax.grid(True)
		ax.hold(False)
		fig.suptitle("Figure title")
	
	# Now unlock the main GUI event loop and enable repainting. 
	pyopl.lock(False)
	pyopl.repaintFigure(True)
	
	# Once you used the Matplotlib API on a figure, you can no longer use 
	# drawing functions from the wxmplplot module with that figure. 
	# If you do it anyway, weird things will happen. 
	
	# Shuts down the GUI immediately. 
	# pyopl.shutdown()
	
	# Wait for the user to close the GUI Control Window. 
	pyopl.join()
	