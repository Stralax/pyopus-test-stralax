import pyopus.wxmplplot as pyopl

if __name__ == '__main__':
	# Initialize gui thread. The thread exits when control window is closed. 
	pyopl.init()
	
	# If gui thread was running before init(), there might be some plot windows around. 
	# Close them. 
	pyopl.closeAllFigures()
	
	# Create a figure with default size (matplotlibrc). 
	# The tag is assigned by the sistem. 
	f0=pyopl.figure()
	
	# Create a figure with 400x300 pixels, 100dpi. This gives a 4x3 inch image. 
	# Figure has no tag, the tag is assigned by the system. 
	f1=pyopl.figure(None, windowTitle="Window title 1", figpx=(400,300), dpi=100)	
	
	# Create a figure with tag 'myfig', 4x4 inches, default dpi (matplotlibrc). 
	f2=pyopl.figure('myfig', windowTitle="Window title 2", figsize=(4,4))	

	print("Figure tags: "+str(pyopl.getAllFigures()))