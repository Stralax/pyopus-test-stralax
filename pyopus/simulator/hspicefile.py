import _hspice_read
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
