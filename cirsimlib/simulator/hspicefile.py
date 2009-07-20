# Determine platform and load binary module
import platform
os_name=platform.system()
arch_info=platform.architecture()
if os_name=='Windows':
	import _hspice_read
elif os_name=='Linux':
	if arch_info[0]=='64bit':
		import _hspice_read_amd64 as _hspice_read
	else:
		import _hspice_read_i386 as _hspice_read
else:
	raise Exception, "Unsupported platform"
del os_name
del arch_info

from numpy import array
from time import strftime

__all__ = [ 'hspice_read' ]

# hspice_read() returns a list of tuples with one tuple representing one plot.
# HSPICE files contain only one plot contrary to spice3 where one raw file can contain multiple plots. 
# A tuple comprises
#   - a tuple containing sweeps
#     a) some variable was swept
#          - sweep parameter name string
#          - numpy array with N values of swept parameter
#          - list of N dictionaries, one for every swept parameter value
#            #vector name is the key and the values are numpy arrays
#	  b) no variable was swept
#          - None
#          - None 
#          - list with one dictionary
#            vector name is the key and the values are numpy arrays
#   - default scale name string
#	- None (would be raw file scale names dictionary with vector name as key for vectors that have their own scale)
#   - title string
#   - date string
#   - None (would be plot name string from raw file)
# Returns None on error. 
def hspice_read(filename, debug=0):
	return _hspice_read.hspice_read(filename, debug)
