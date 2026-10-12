"""
**Threaded plotting support based on Matplotlib and PySide6**

This module uses PySide6. 

It provides the basic plot window managemet that is performed in a separate 
thread so that MATLAB style plotting is possible in Python. The rendering is 
performed by Matplotlib on a PySide6 canvas.

Because this module depends on Matplotlib and PySide6 its members are not 
imported into the main PyOPUS module. 

You can import the plotting interface as::

	from pyopus.plotter import interface as pyopl
"""
