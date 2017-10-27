"""
**Debug message generation module** 

Every PyOPUS module generates debug messages of the form 

``locationID subsystem: bodyText``. 

*locationID* uniquely identifies a Python process on a host. 
See :mod:`pyopus.misc.identify` for details. 

*subsystem* is a string identifying the PyOPUS subsystem that generated the 
message. 
"""
# Debug message output

from .identify import locationID
from .dbgprint import stdoutPrinter

import sys, time

__all__ = [ 'printer', 'DbgSetup', 'DbgSetDefaultPrinter', 'DbgMsg', 'DbgMsgOut' ]

prependTime=False
timePrecision=1
defaultPrinter=stdoutPrinter

def DbgSetDefaultPrinter(p):
	global defaultPrinter
	defaultPrinter=p 
	
def DbgSetup(pTime=False, tPrec=1):
	global prependTime, timePrecision
	prependTime=pTime
	timePrecision=tPrec
	
# Format a debug message. 
# Text can be a multiline text. Prefix every line with locationID and subsystem. 
def DbgMsg(subsystem, text):
	"""
	Generates a debug message with *text* in its body. The message originates 
	from the given PyOPUS *subsystem*.
	"""
	if prependTime:
		t=time.time()
		prefix="%.*f %s %s: " % (timePrecision, t, locationID(), subsystem)
	else:
		prefix="%s %s: " % (locationID(), subsystem)
		
	rows=text.split("\n");
	out=[]
	for row in rows:
		out.append(prefix+row)
	return out
	
# Format and print debug message. 
def DbgMsgOut(subsystem, text, printer=None):
	"""
	Generates and prints on stdout a debug message with *text* in its body. 
	The message originates from the given PyOPUS *subsystem*.
	"""
	p=defaultPrinter if printer is None else printer
	if prependTime:
		t=time.time()
		prefix="%.*f %s %s: " % (timePrecision, t, locationID(), subsystem)
	else:
		prefix="%s %s: " % (locationID(), subsystem)
	rows=text.split("\n");
	for row in rows:
		p.write(prefix+row+"\n")
	p.flush()
		
