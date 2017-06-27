from .cbddump import dumpCBD
from .cbdrun import runCBD


__all__ = [ 'taskTitle', 'taskDumper', 'taskRunner' ]


taskTitle = {
	'cbd': 'Design/evaluation across corners', 
}

taskDumper = {
	'cbd': dumpCBD, 
}

taskRunner = {
	'cbd': runCBD, 
}
