import os, os.path

__all__ = [ 'fileInfo', 'listDir' ]

def fileInfo(path):
	p=os.path.expanduser(path)
	
	result={}
	
	# Absolute path (get rid of up-level references, redundant separators, ...)
	result['abspath']=os.path.abspath(p)
	
	# Get rid of symlinks
	result['realpath']=os.path.realpath(p)
		
	# Type refers to the type of the symlink target
	if not os.path.exists(p):
		result['type']=None
		result['symlink']=None
	else:
		if os.path.isdir(p):
			result['type']='dir'
		else:
			result['type']='file'
		result['symlink']=os.path.islink(p)
	
	return result 

def listDir(path):
	root, dirs, files = next(os.walk(path))
	dirs.sort()
	files.sort()
	
	return dirs, files
	
	