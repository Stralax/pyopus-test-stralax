# Liveness of design task launchers (lost task detection).
# Does not import Qt so that the launcher can use it.
#
# The launcher records its host, pid namespace, pid, and process create
# time in lock.response and touches a heartbeat file in the task folder
# every heartbeatInterval seconds. A reader decides whether the launcher
# is still alive with processAlive() (same host and pid namespace only)
# and heartbeatAge() (works on shared filesystems across hosts).

import os, time
from socket import gethostname

import psutil

__all__ = [
	'heartbeatFile', 'heartbeatInterval', 'lostThreshold',
	'hostIdentity', 'createTime', 'processAlive',
	'touchHeartbeat', 'heartbeatAge',
]

# Heartbeat file in the task folder
heartbeatFile="heartbeat"

# Heartbeat interval and the age after which a task is lost (s)
heartbeatInterval=10.0
lostThreshold=60.0

# Create times closer than this are considered equal (s). Values computed
# by psutil in different processes on the same machine are equal unless
# the system clock was stepped in between (psutil derives the create time
# from the boot time, which follows the wall clock on Linux).
_createTimeTolerance=0.5

def hostIdentity():
	"""
	Returns (host, namespace) identifying the pid space of this process.
	*host* is the host name from :func:`socket.gethostname`, *namespace*
	is the pid namespace on Linux (``'-'`` on other systems). Neither
	contains spaces.
	"""
	try:
		ns=os.readlink("/proc/self/ns/pid")
	except Exception:
		ns="-"
	host=gethostname().strip()
	return host.replace(" ", "_") or "-", ns.replace(" ", "_") or "-"

def createTime(pid=None):
	"""
	Returns the create time of process *pid* (this process if ``None``),
	``None`` if it cannot be obtained.
	"""
	try:
		return psutil.Process(pid).create_time()
	except Exception:
		return None

def processAlive(host, ns, pid, ctime):
	"""
	Checks if the process recorded as (*host*, *ns*, *pid*, *ctime*) is
	alive. Returns ``True`` (alive), ``False`` (gone), or ``None``
	(unknown: another host or pid namespace, missing data, or a process
	with this pid whose create time does not match, which is either a
	reused pid or a clock step).
	"""
	if pid is None or ctime is None or (host, ns)!=hostIdentity():
		return None
	try:
		p=psutil.Process(pid)
		if p.status()==psutil.STATUS_ZOMBIE:
			return False
		if abs(p.create_time()-ctime)<=_createTimeTolerance:
			return True
		return None
	except psutil.NoSuchProcess:
		return False
	except psutil.AccessDenied:
		# Exists, but belongs to someone else or is protected
		return True
	except Exception:
		return None

def touchHeartbeat(folder="."):
	"""
	Creates the heartbeat file in *folder* or updates its modification
	time.
	"""
	p=os.path.join(folder, heartbeatFile)
	with open(p, "a"):
		pass
	os.utime(p, None)

def heartbeatAge(folder="."):
	"""
	Returns the age of the heartbeat file in *folder* in seconds,
	``None`` if there is no heartbeat file.
	"""
	try:
		return time.time()-os.stat(os.path.join(folder, heartbeatFile)).st_mtime
	except Exception:
		return None
