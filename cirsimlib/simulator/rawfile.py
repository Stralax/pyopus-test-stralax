# Determine platform and load binary module
import platform
os_name=platform.system()
arch_info=platform.architecture()
if os_name=='Windows':
	import _rawfile
elif os_name=='Linux':
	if arch_info[0]=='64bit':
		import _rawfile_amd64 as _rawfile
	else:
		import _rawfile_i386 as _rawfile	
else:
	raise Exception, "Unsupported platform"
del os_name
del arch_info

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
