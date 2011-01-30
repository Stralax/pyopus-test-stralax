# Debug message output

from cirsimlib import locationID

__all__ = [ 'DbgMsg', 'DbgMsgOut' ]

# Format a debug message. 
# Text can be a multiline text. Prefix every line with locationID and subsystem. 
def DbgMsg(subsystem, text):
	prefix="%s %s: " % (locationID, subsystem)
	rows=text.split("\n");
	out=[]
	for row in rows:
		out.append(prefix+row)
	return out
	
# Format and print debug message. 
def DbgMsgOut(subsystem, text):
	prefix="%s %s: " % (locationID, subsystem)
	rows=text.split("\n");
	for row in rows:
		print(prefix+row)
