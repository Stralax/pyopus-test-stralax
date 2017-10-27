"""
**Debug message printing module** 

This module implements a wrapper for printing debug messages. 
The wrapper also handles buffering and flushing. 
"""

import sys

__all__ = [ 'MessagePrinter', 'FileMessagePrinter', 'stdoutPrinter' ]


class MessagePrinter(object):
	def __init__(self):
		pass
	
	def write(self, msg):
		pass
	
	def flush(self):
		pass
	
	
class FileMessagePrinter(MessagePrinter):
	def __init__(self, file):
		self.file=file
		
	def write(self, msg):
		self.file.write(msg)
		
	def flush(self):
		self.file.flush()
		
stdoutPrinter=FileMessagePrinter(sys.stdout)
