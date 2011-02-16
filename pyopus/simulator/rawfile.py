import _rawfile
from numpy import array
from time import strftime

__all__ = [ 'raw_read', 'raw_write' ]

# Returns 0 on error, 1 on OK
def raw_write(filename, vectors, defaultScale='', scales={},  
				title='Untitled', date=None, plotName='unknown', 
				binary=True, append=False, padding=True, precision=15, debug=0):
	if date is None:
		date=strftime('%a %b %d %H:%M:%S %Y')
	return _rawfile.raw_write(filename, vectors, defaultScale, scales, 
								title, date, plotName, 
								binary, append, padding, precision, debug)

# Returns a list of tuples (one per plot) with tuple members:
#   - vector dictionary (vecname: array)
#   - default vector name (string)
#   - scales dictionary  (vecname: vecname)
#   - title (string)
#   - date (string)
#   - plot name (string)
# Returns None on error. 
def raw_read(filename, debug=0):
	return _rawfile.raw_read(filename, debug)
