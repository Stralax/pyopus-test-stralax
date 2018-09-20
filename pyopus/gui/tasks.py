from .cbddump import dumpCBD
from .cbdrun import runCBD
from .cbdnew import *

__all__ = [ 'taskTypeList', 'taskTitle', 'blankTask', 'createTask', 'taskDumper', 'taskRunner' ]

taskTypeList = [
	'cbd',
]

taskTitle = {
	'cbd': 'Design/evaluation across corners',
}

blankTask = {
	'cbd': blankCBDTask, 
}

createTask = {
	'cbd': newCBDTask, 
}

taskDumper = {
	'cbd': dumpCBD, 
}

taskRunner = {
	'cbd': runCBD, 
}
