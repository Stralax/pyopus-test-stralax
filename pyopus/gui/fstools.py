import os, os.path, time, math, json, signal, sys, subprocess, platform

__all__ = [ 
	'fileInfo', 'listDir', 'formatPassedTime', 
	'daemonLaunch'
]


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
		result['mtime']=None
	else:
		if os.path.isdir(p):
			result['type']='dir'
		else:
			result['type']='file'
		result['symlink']=os.path.islink(p)
		
		# Get last modification time
		result['mtime']=os.path.getmtime(p)
		
	return result 

def listDir(path):
	root, dirs, files = next(os.walk(path))
	dirs.sort()
	files.sort()
	
	return dirs, files
	
def formatPassedTime(t):
	dt=time.time()-t
	# Format in days, h, m, s
	days=int(math.floor(dt/3600/24))
	dt=dt-days*3600*24
	hours=int(math.floor(dt/3600))
	dt=dt-hours*3600
	minutes=int(math.floor(dt/60))
	seconds=int(dt-minutes*60)
	
	return f"{days} day(s) {hours:2d}:{minutes:02d}:{seconds:02d}"

# Stage 1 of launching. Spawn Python module pyopus.gui.daemonize with cmd line arguments
def daemonLaunch(cmdLineList):
	if platform.platform().startswith('Windows'):
		# Under Windows start as detached process
		info = subprocess.STARTUPINFO()
		info.dwFlags |= subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NEW_CONSOLE
		info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
		info.wShowWindow = subprocess.SW_HIDE
		p=subprocess.Popen(cmdLineList, startupinfo=info)
	else:
		# Under Linux daemonize it with double fork, wait for stage 1 to return.
		# Detach it from our stdin/stdout/stderr, otherwise a pipe reading our
		# output stays open until the task finishes. Start it in a new session
		# so that Ctrl-C (SIGINT) and SIGHUP sent to our process group do not
		# kill the launcher and the task. Stage 2 inherits both.
		# The launcher writes everything to the task log.
		p=subprocess.Popen(
			[sys.executable, '-m', 'pyopus.gui.daemonize']+cmdLineList,
			stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
			start_new_session=True
		)
		p.wait()