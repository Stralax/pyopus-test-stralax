# Msg class definition

# Msg must be picklable

# Nothing is imported on import *
__all__ = [  ] 

class Msg(object):
	pass

# Define messages that are used in the pvm module

class MsgTaskExit(Msg):
	def __init__(self, tid):
		Msg.__init__(self)
		self.taskID=tid
		
class MsgHostDelete(Msg):
	def __init__(self, dtid):
		Msg.__init__(self)
		self.hostID=dtid

class MsgHostAdd(Msg):
	def __init__(self, dtids):
		Msg.__init__(self)
		self.hostIDs=dtids
