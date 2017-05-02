from ..misc.debug import DbgMsgOut

from pprint import pprint
import sys, os, subprocess
from socket import gethostname

if __name__=='__main__':
	name=sys.argv[1]
	
	os.chdir(name)
	cwd=os.getcwd()
	
	# Open log, line-buffered
	f=open("log", "w", 1) 
	
	DbgMsgOut("LNCH", "Logging started.", f)
	DbgMsgOut("LNCH", "Folder "+cwd, f)
	
	p=subprocess.Popen([sys.executable, 'runme.py'], stdout=f, bufsize=1)
	pid=p.pid
	DbgMsgOut("LNCH", "Task started on host %s, pid %x" % (gethostname(), pid), f)
	
	fl=open("lock", "w")
	fl.write("%d" % pid)
	fl.close()
	DbgMsgOut("LNCH", "Lock file created.", f)
	
	# p.communicate()
	st=p.wait()
	DbgMsgOut("LNCH", "Task finished with return value "+str(st), f)
	
	os.remove("lock")
	DbgMsgOut("LNCH", "Lock file removed.", f)
	
	f.close()
	