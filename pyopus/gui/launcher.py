from ..misc.debug import DbgMsgOut, DbgSetup

from pprint import pprint
import sys, os, subprocess, time
from socket import gethostname
import uuid, json, platform

# Launch a task, collect output in a log

if __name__=='__main__':
	name=sys.argv[1]
	
	os.chdir(name)
	cwd=os.getcwd()
	
	# Set debug output format (print time, one decimal place)
	DbgSetup(True, 1)
	
	# Create lock.started file to indicate the task has started
	# TODO: REMOVE
	with open("lock.started", "w") as fl:
		fl.write(" ")
	
	# Open log, line-buffered
	with open(name+".log", "w", 1) as f:
		f.write(str(uuid.uuid4())+"\n")
		DbgMsgOut("LNCH", "Logging started.", f)
		DbgMsgOut("LNCH", "Folder "+cwd, f)
		
		_, executable = os.path.split(sys.executable)
		if len(sys.argv)<=2:
			p=subprocess.Popen([sys.executable, 'runme.py'], stdout=f, bufsize=1)
			_, executable = os.path.split(sys.executable)
		else:
			if platform.platform().startswith('Windows'):
				p=subprocess.Popen(['mpiexec', '/machinefile', 'hosts', '/np', sys.argv[2], executable, 'runme.py'], stdout=f, bufsize=1)
				executable="mpiexec "+executable
			else:
				p=subprocess.Popen(['mpirun', '--hostfile', 'hosts', '-n', sys.argv[2], executable, 'runme.py'], stdout=f, bufsize=1)
				executable="mpirun "+executable
		
		pid=p.pid
		DbgMsgOut("LNCH", "Task (%s) started on host %s, pid=0x%x (%d)" % (executable, gethostname(), pid, pid), f)
		
		if len(sys.argv)>2:
			DbgMsgOut("LNCH", "Running in parallel on %s processors" % (sys.argv[2]), f)
			
			with open("vmlayout", "r") as fvm:
				try:
					vmLayout=json.loads(fvm.read())
					ns=max([len(hname) for hname in vmLayout.keys()])
					DbgMsgOut("LNCH", "Processes allocated to hosts", f)
					for host in sorted(list(vmLayout.keys())):
						ncpu=vmLayout[host]
						DbgMsgOut("LNCH", "  %*s: %d" % (ns, host, ncpu), f)
				except:
					DbgMsgOut("LNCH", "Failed to read vmlayout file. Weird!", f)
			
		
		# TODO: REMOVE
		with open("lock", "w") as fl:
			fl.write("%d" % pid)
		DbgMsgOut("LNCH", "Lock file created.", f)
		
		# Write to lock.response
		with open("lock.response", "w") as fl:
			fl.write("%.1f started %d (0x%x)\n" % (time.time(), pid, pid))
		DbgMsgOut("LNCH", "lock.response file created at task start.", f)
		
		# p.communicate()
		st=p.wait()
		
		# OS dependent
		if st==0:
			sttxt="OK"
		elif st==-15:
			# Only for single CPU runs, mpirun from OpenMPI returns 1 on SIGINT
			sttxt="INTERRUPTED"
		else:
			sttxt="FAILED"
			
		DbgMsgOut("LNCH", "Task finished with exit status %d (%s)" % (st, sttxt), f)
		
		# TODO: REMOVE
		os.remove("lock")
		DbgMsgOut("LNCH", "Lock file removed.", f)
		
		# Write to lock.response
		with open("lock.response", "a") as fl:
			fl.write("%.1f finished %d\n" % (time.time(), st))
		DbgMsgOut("LNCH", "lock.response file updated at task exit.", f)
		
	
