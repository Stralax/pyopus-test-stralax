from ..misc.debug import DbgMsgOut, DbgSetup

from pprint import pprint
import sys, os, subprocess
from socket import gethostname
import uuid

# Launch a task, collect output in a log

if __name__=='__main__':
	name=sys.argv[1]
	
	os.chdir(name)
	cwd=os.getcwd()
	
	# Set debug output format (print time, one decimal place)
	DbgSetup(True, 1)
	
	# Open log, line-buffered
	f=open(name+".log", "w", 1) 
	
	f.write(str(uuid.uuid4())+"\n")
	DbgMsgOut("LNCH", "Logging started.", f)
	DbgMsgOut("LNCH", "Folder "+cwd, f)
	
	p=subprocess.Popen([sys.executable, 'runme.py'], stdout=f, bufsize=1)
	pid=p.pid
	DbgMsgOut("LNCH", "Task started on host %s, pid 0x%x" % (gethostname(), pid), f)
	
	fl=open("lock", "w")
	fl.write("%d" % pid)
	fl.close()
	DbgMsgOut("LNCH", "Lock file created.", f)
	
	# p.communicate()
	st=p.wait()
	
	# OS dependent
	if st==0:
		sttxt="OK"
	elif st==-15:
		sttxt="INTERRUPTED"
	else:
		sttxt="FAILED"
		
	DbgMsgOut("LNCH", "Task finished with exit status %d (%s)" % (st, sttxt), f)
	
	os.remove("lock")
	DbgMsgOut("LNCH", "Lock file removed.", f)
	
	f.close()
	