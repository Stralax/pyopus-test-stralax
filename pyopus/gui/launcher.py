from ..misc.dbgprint import FileMessagePrinter
from ..misc.debug import DbgMsgOut, DbgSetup
from .liveness import hostIdentity, createTime, touchHeartbeat, heartbeatInterval

from pprint import pprint
import sys, os, subprocess, time
from socket import gethostname
import uuid, json, platform

# Launch a task, collect output in a log

if __name__=='__main__':
	name=sys.argv[1]
	
	os.chdir(name)
	cwd=os.getcwd()

	# First heartbeat, before anything else can fail
	touchHeartbeat()

	# Record launcher identity in lock.response (lost task detection)
	lnchHostId, lnchNs = hostIdentity()
	lnchCtime=createTime()
	with open("lock.response", "w") as fl:
		fl.write(f"{time.time():.1f} launcher {os.getpid()} {lnchCtime!r} {lnchHostId} {lnchNs}\n")

	# Set debug output format (print time, one decimal place)
	DbgSetup(True, 1)
	
	# Open log, line-buffered
	with open(name+".log", "w", 1) as f:
		fpr=FileMessagePrinter(f)
		f.write(str(uuid.uuid4())+"\n")
		lnchPid=os.getpid()
		lnchHost=gethostname()
		DbgMsgOut("LNCH", f"Logging started by launcher process on host {lnchHost}, pid=0x{lnchPid:x} ({lnchPid})", fpr)
		DbgMsgOut("LNCH", "Folder "+cwd, fpr)
		
		# Do not remove path prefix because we might be using a virtual environment
		# _, executable = os.path.split(sys.executable)
		executable = sys.executable
		if len(sys.argv)<=2:
			p=subprocess.Popen([sys.executable, 'runme.py'], stdout=f, bufsize=1)
			executable = executable+" runme.py"
		else:
			if platform.platform().startswith('Windows'):
				p=subprocess.Popen([
					'mpiexec', '/machinefile', 'hosts', 
					executable, 'runme.py'], stdout=f, bufsize=1)
				executable="mpiexec "+executable+" runme.py"
			else:
				p=subprocess.Popen([
					'mpirun', '--hostfile', 'hosts', '-oversubscribe', 
					executable, 'runme.py'], stdout=f, bufsize=1)
				executable="mpirun "+executable+" runme.py"
		
		pid=p.pid
		DbgMsgOut("LNCH", f"Engine process ({executable}) started on host {lnchHost}, pid=0x{pid:x} ({pid})", fpr)
		
		# Write to lock.response, engine create time is the 5th field
		engCtime=createTime(pid)
		with open("lock.response", "a") as fl:
			fl.write(f"{time.time():.1f} started {pid} (0x{pid:x}) {engCtime!r}\n")
		DbgMsgOut("LNCH", "lock.response file updated at task start.", fpr)

		# Wait for the engine, touch heartbeat periodically
		while True:
			try:
				st=p.wait(timeout=heartbeatInterval)
				break
			except subprocess.TimeoutExpired:
				pass
			try:
				touchHeartbeat()
			except Exception:
				pass
		
		# OS dependent
		if st==0:
			sttxt="OK"
		elif st==-15:
			# Only for single CPU runs, mpirun from OpenMPI returns 1 on SIGINT
			sttxt="INTERRUPTED"
		else:
			sttxt="FAILED"
			
		DbgMsgOut("LNCH", "", fpr)
		DbgMsgOut("LNCH", f"Task finished with exit status {st} ({sttxt})", fpr)

		
		# Write to lock.response
		with open("lock.response", "a") as fl:
			fl.write(f"{time.time():.1f} finished {st}\n")
		DbgMsgOut("LNCH", "lock.response file updated at task exit.", fpr)
		
	
