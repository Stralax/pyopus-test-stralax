# Design task control without the GUI window.
# Used by the GUI (start, stop, unlock) and by the pyog command line
# actions (--start, --stop, --status, ...).

from .fstools import fileInfo, daemonLaunch
from .dumptools import dumpProject, writeFiles, QPDumpError
from .tasks import taskDumper
from .mpidump import dumpMPI, generateVMLayout, dumpHostsFile
from .convert import convertProject, convertConfig
from .fixproject import projectFixer
from .tasksmonitor import readTaskStatus, readTaskInfo, QPTasksMonitor
from .liveness import heartbeatFile
from . import guiglobals
from .. import PyOpusError

import os, sys, json, shutil, time, signal
from pprint import pprint

__all__ = [
	'TaskCtlError', 'activeStates', 'unlockStates', 'findTask', 'resultsExist',
	'removeTaskFolder', 'dumpTask', 'launchTask', 'requestStop', 'unlockTask',
	'lostMessage', 'runActions',
]

# States in which a task must not be started or cleared
activeStates=[ "starting", "running", "stopping" ]

# States in which a task can be unlocked without --force
unlockStates=[ "lost", "error" ]

# Lock files and other files removed by unlock
unlockFiles=[ "lock.request", "lock.response", "vmlayout", "hosts", heartbeatFile ]

class TaskCtlError(PyOpusError):
	def __init__(self, message, *args):
		super(TaskCtlError, self).__init__(message, *args)

def _defaultLog(txt, isError=False):
	f=sys.stderr if isError else sys.stdout
	f.write(txt+"\n")
	f.flush()

def findTask(data, name):
	"""
	Returns the task data of task *name* in project *data*, ``None``
	if there is no such task.
	"""
	for taskData in data['tasks']:
		if taskData[0]==name:
			return taskData
	return None

def resultsExist(name):
	"""
	Returns ``True`` if the task folder (or a file with the task's name)
	exists. This is the same condition the GUI uses to ask for
	confirmation before starting a task.
	"""
	return fileInfo(name)['type'] is not None

def removeTaskFolder(name, log=_defaultLog):
	"""
	Removes the task folder (or a file with the task's name).
	"""
	info=fileInfo(name)
	if info['type'] is None:
		return

	log("Removing folder/file '"+name+"'.")
	try:
		if info['type']=='dir':
			shutil.rmtree(name)
		else:
			os.remove(name)
	except Exception:
		raise QPDumpError("Failed to remove file/folder '"+name+"'.")

def dumpTask(data, taskData, mpi=False, log=_defaultLog):
	"""
	Prepares the folder of task *taskData* in project *data*. Removes
	the existing folder first. Raises :class:`QPDumpError` on failure
	(the partially created folder is removed).
	"""
	name=taskData[0]

	try:
		removeTaskFolder(name, log)

		log("Dumping data.")

		# Create folder
		try:
			os.makedirs(name)
		except Exception:
			raise QPDumpError("Failed to create folder '"+name+"'.")

		# Copy files
		try:
			writeFiles(data, name)
		except QPDumpError as e:
			raise QPDumpError("Error copying files/folders.\n"+str(e))

		# Dump common part
		try:
			dictCommon, varDict = dumpProject(data)
		except QPDumpError as e:
			raise QPDumpError("Error dumping problem description (common part).\n"+str(e))

		# Dump task part
		try:
			dumper=taskDumper[taskData[1]['type']]
			dictTask = dumper(data, taskData, varDict)
		except QPDumpError as e:
			raise QPDumpError("Error dumping problem description (task part).\n"+str(e))

		# Prepare MPI part
		if mpi:
			# MPI settings from task
			try:
				dictMPI = dumpMPI(data, taskData, varDict)
			except QPDumpError as e:
				raise QPDumpError("Error dumping MPI setup (task part).\n"+str(e))

			# Prepare VM layout
			try:
				vmLayout=generateVMLayout(taskData)
			except QPDumpError as e:
				raise QPDumpError("Error generating tasks layout.\n"+str(e))

			# Prepare hosts file
			try:
				hostsFileTxt=dumpHostsFile(vmLayout)
			except QPDumpError as e:
				raise QPDumpError("Failed to generate hosts file.\n"+str(e))

		# Write to files
		if mpi:
			try:
				with open(os.path.join(name, "vmlayout"), "w") as f:
					f.write(json.dumps(vmLayout))
			except Exception:
				raise QPDumpError("Failed to write vmlayout file for task '"+name+"'.")

			try:
				with open(os.path.join(name, "hosts"), "w") as f:
					f.write(hostsFileTxt)
			except Exception:
				raise QPDumpError("Failed to write hosts file for task '"+name+"'.")

		try:
			with open(os.path.join(name, "runme.py"), "w") as f:
				# Encoding
				f.write("# -*- coding: UTF-8 -*-\n")
				f.write("import os, sys, traceback, json\n")
				f.write("from pyopus.misc.debug import DbgSetup, DbgMsgOut\n")
				f.write("DbgSetup(True, 1)\n")
				f.write("\n")

				# MPI disabled for now
				if not mpi:
					f.write("useMPI=False\n")
				else:
					f.write("useMPI=True\n")
					f.write("mpiData="); pprint(dictMPI, stream=f)
					f.write("\n")

				f.write("\n")
				f.write("projData="); pprint(dictCommon, stream=f)
				f.write("\n")
				f.write("taskData="); pprint(dictTask, stream=f)
				f.write("\n")
				f.write("if __name__=='__main__':\n")

				# Random seed 0 for default random generator
				f.write("  import numpy as np\n")
				f.write("  np.random.seed(0)\n")
				f.write("\n")

				# MPI preamble
				f.write("  if useMPI:\n")
				f.write("    from pyopus.parallel.mpi import MPI\n")
				f.write("    from pyopus.parallel.cooperative import cOS\n")
				f.write("\n")
				f.write("    cOS.setDebug(mpiData['cosdebug'])\n")
				f.write("    if mpiData['mirror']:\n")
				f.write("      vm=MPI(mirrorMap=projData['mirrormap'], persistentStorage=mpiData['persistent'], debug=mpiData['vmdebug'])\n")
				f.write("    else:\n")
				f.write("      vm=MPI(debug=mpiData['vmdebug'])\n")
				f.write("    cOS.setVM(vm)\n")
				f.write("\n")
				f.write("    hosts=MPI.vmStatus['hosts']\n")
				f.write("    slots=MPI.vmStatus['slots']\n")
				f.write("    DbgMsgOut('VM', f'Process list (total {len(slots)}):')\n")
				f.write("    for host in hosts.keys():\n")
				f.write("      DbgMsgOut('VM', f'  Host {host} with {len(hosts[host]['slots'])} process(es)')\n")
				f.write("      for slot in hosts[host]['slots']:\n")
				f.write("        DbgMsgOut('VM', f'    slot {slot}: pid=0x{slots[slot]['pid']:x} ({slots[slot]['pid']})')\n")
				f.write("\n")

				# SQLite database
				f.write("  from pyopus.design.sqlite import SQLiteDatabase\n")
				# f.write("  sqld=SQLiteDatabase(taskData['name']+'.sqlite')\n")
				f.write("  sqld=SQLiteDatabase(os.path.join('..', taskData['name']+'.sqlite'))\n")
				f.write("\n")

				# Start task
				f.write("  from pyopus.gui.tasks import taskRunner\n\n")
				f.write("  try:\n")
				f.write("    runner=taskRunner[taskData['type']]\n")
				f.write("    runner(projData, taskData, sqld)\n")
				f.write("  except Exception as e:\n")
				f.write("    DbgMsgOut('TASK', 'Task terminated due to exception.')\n")
				f.write("    DbgMsgOut('TASK', traceback.format_exc())\n")
				f.write("    sys.exit(1)\n")
				f.write("\n")

				# MPI finalize
				f.write("  if useMPI:\n")
				f.write("    cOS.finalize()\n")
		except Exception:
			raise QPDumpError("Failed to write startup script for task '"+name+"'.")

	except QPDumpError:
		if fileInfo(name)['type'] is not None:
			log("Removing folder '"+name+"'.")
			shutil.rmtree(name, ignore_errors=True)
		raise

def launchTask(name, mpi=False, log=_defaultLog):
	"""
	Launches a dumped task in the background. Does not wait for the
	task to start.
	"""
	# Write to lock.request to indicate start of launch process
	with open(os.path.join(name, "lock.request"), "w") as fl:
		fl.write(f"{time.time():.1f} starting\n")

	# Start pyopus.gui.launcher module with task name and optional "mpi"
	argList=[sys.executable, '-m', 'pyopus.gui.launcher', name]
	if mpi:
		argList+=["mpi"]
		log("Task '"+name+"' starting in MPI mode.")
	else:
		log("Task '"+name+"' starting in single process mode.")

	daemonLaunch(argList)

def requestStop(name, pid, log=_defaultLog):
	"""
	Marks task *name* as stopping and sends SIGTERM to its engine
	process *pid*. Raises :class:`TaskCtlError` if the signal cannot
	be sent.
	"""
	# Write to lock.request to indicate that task is being stopped
	with open(os.path.join(name, "lock.request"), "a") as fl:
		fl.write(f"{time.time():.1f} stopping\n")

	log("Stopping task '"+name+"'.")

	if pid is None:
		raise TaskCtlError("Engine process of task '"+name+"' is unknown.")
	try:
		os.kill(pid, signal.SIGTERM)
	except Exception:
		raise TaskCtlError("Failed to terminate task '"+name+"'.")

def unlockTask(name):
	"""
	Removes the lock files and the hosts list of task *name*. Missing
	files are ignored. Raises :class:`TaskCtlError` if a file cannot
	be removed.
	"""
	for fn in unlockFiles:
		p=os.path.join(name, fn)
		try:
			os.remove(p)
		except FileNotFoundError:
			pass
		except Exception:
			raise TaskCtlError("Failed to remove '"+p+"'.")

def lostMessage(name, pid, engineAlive, refusal=None):
	"""
	Returns the text describing lost task *name* whose engine process
	*pid* is alive (*engineAlive* is ``True``), gone, or unknown.
	*refusal* (e.g. ``"cannot start it"``) is inserted before the hint.
	"""
	if engineAlive:
		txt=f"Task '{name}' is lost, engine still running (pid {pid})"
		hint="Terminate it, then use --unlock."
	else:
		txt=f"Task '{name}' is lost (stale lock files)"
		hint="Use --unlock."
	if refusal is not None:
		txt+=", "+refusal
	return txt+". "+hint

#
# Command line actions
#

def _loadProject(projectPath):
	# Load project file, same steps as QPMainWindow.loadFile()
	p=os.path.abspath(os.path.expanduser(projectPath))
	fpath, fname = os.path.split(p)
	try:
		with open(p, "r") as f:
			data=json.loads(f.read())
		data['info']['version']
	except Exception:
		raise TaskCtlError("Failed to open project '"+projectPath+"'.")

	convMsg, convStatus = convertProject(data)
	if convMsg!="OK":
		raise TaskCtlError(f"Failed to convert '{projectPath}': {convMsg}")

	projectFixer(data)

	# Task folders are relative to the project folder
	os.chdir(fpath)

	return data

def _loadConfig(log):
	# Load hosts list from the GUI config in the project folder,
	# keep defaults if there is no config.
	p=os.path.realpath("pyopusgui.config")
	if not os.path.exists(p):
		return
	try:
		with open(p, "r") as f:
			guidata=json.loads(f.read())
		convMsg, convStatus = convertConfig(guidata)
		if convMsg!="OK":
			raise TaskCtlError("Conversion failed.")
		guiglobals.hosts=guidata['hosts']
	except Exception:
		log(f"Failed to load config '{p}'. Using defaults.", isError=True)

def _waitState(name, doneStates, timeout, period=0.1):
	# Wait until the task reaches one of doneStates.
	# timeout is in seconds, None means wait forever.
	# Returns the last state read.
	deadline=None if timeout is None else time.time()+timeout
	while True:
		state=readTaskStatus(name)[0]
		if state in doneStates or (deadline is not None and time.time()>=deadline):
			return state
		time.sleep(period)

def runActions(projectPath, actions, overwrite=False, force=False, log=_defaultLog):
	"""
	Performs command line *actions* on tasks of project *projectPath*.
	*actions* is a list of (action, taskName, timeout, waitTimeout)
	tuples. *timeout* (in ms) applies to start, start-parallel, stop,
	and unlock. *waitTimeout* (in s, ``None`` for infinity) applies to
	wait. Actions are performed in the order given. The first error
	aborts the sequence. Unlock is allowed only for lost tasks and tasks
	with inconsistent lock files unless *force* is ``True``.

	Returns the exit code: 0 on success, 1 on error. Actions
	``status`` and ``finished`` end the sequence with their own
	exit code (see pyog --help).
	"""
	def fail(msg):
		log(msg, isError=True)
		return 1

	try:
		data=_loadProject(projectPath)
	except TaskCtlError as e:
		return fail(str(e))

	_loadConfig(log)

	# Task monitor is used for computing the MPI layout (CPUs used by running tasks)
	guiglobals.tasksMonitor=QPTasksMonitor(data)

	for action, name, timeout, waitTimeout in actions:
		taskData=findTask(data, name)
		if taskData is None:
			return fail(f"Design task '{name}' not found in project.")

		info=readTaskInfo(name)
		state, pid, exitStatus = info['state'], info['pid'], info['exitStatus']
		lostTxt=lostMessage(name, pid, info['engineAlive'])

		if action=="status":
			if state in [ "starting", "running" ] or (state=="finished" and exitStatus==0):
				return 0
			elif state=="finished":
				log(f"Task '{name}' finished with exit status {exitStatus}.", isError=True)
				return 2
			elif state=="stopping":
				log(f"Task '{name}' is stopping.", isError=True)
				return 3
			elif state=="lost":
				log(lostTxt, isError=True)
				return 4
			else:
				log(f"Task '{name}' state is '{state}'.", isError=True)
				return 1

		elif action=="finished":
			if state=="finished":
				return 0
			log(f"Task '{name}' state is '{state}'.", isError=True)
			return 1

		elif action=="clear":
			if state=="lost":
				return fail(lostMessage(name, pid, info['engineAlive'], "cannot clear results"))
			if state in activeStates:
				return fail(f"Task '{name}' is {state}, cannot clear results.")
			try:
				removeTaskFolder(name, log)
				db=name+".sqlite"
				if os.path.exists(db):
					log("Removing file '"+db+"'.")
					os.remove(db)
			except Exception as e:
				return fail(f"Failed to clear results of task '{name}'. {e}")
			log(f"Results of task '{name}' cleared.")

		elif action=="start" or action=="start-parallel":
			mpi=action=="start-parallel"
			if state=="lost":
				return fail(lostMessage(name, pid, info['engineAlive'], "cannot start it"))
			if state in activeStates:
				return fail(f"Task '{name}' is {state}, cannot start it.")
			if mpi and not guiglobals.mpiSupported:
				return fail("MPI is not available (mpirun/mpiexec not found).")
			if resultsExist(name):
				if not overwrite:
					return fail(f"Results of task '{name}' exist (folder/file '{name}'). Use --overwrite or --clear.")
				log("Preparing folder and files for running task '"+name+"'.")

			# Recompute CPUs used by running tasks before computing the MPI layout
			guiglobals.tasksMonitor.poll(sendStatusChanged=False)

			try:
				dumpTask(data, taskData, mpi, log)
				launchTask(name, mpi, log)
			except (QPDumpError, OSError) as e:
				return fail(str(e))

			state=_waitState(name, [ "running", "finished", "error", "lost" ], timeout/1000.0)
			if state=="running" or state=="finished":
				log(f"Task '{name}' started.")
			elif state=="starting":
				return fail(f"Task '{name}' did not start in {timeout} ms.")
			elif state=="lost":
				return fail(lostMessage(name, None, None))
			else:
				return fail(f"Task '{name}' failed to start, state is '{state}'.")

		elif action=="stop":
			if state=="finished":
				log(f"Task '{name}' is not running.")
				continue
			if state=="lost":
				return fail(lostMessage(name, pid, info['engineAlive'], "cannot stop it"))
			if state not in [ "running", "stopping" ]:
				return fail(f"Task '{name}' is {state}, cannot stop it.")
			if state=="running":
				try:
					requestStop(name, pid, log)
				except (TaskCtlError, OSError) as e:
					return fail(str(e)+" Terminate it manually and use --unlock.")

			state=_waitState(name, [ "finished", "error", "lost" ], timeout/1000.0)
			if state=="finished":
				log(f"Task '{name}' stopped.")
			elif state=="stopping":
				return fail(f"Task '{name}' did not stop in {timeout} ms.")
			elif state=="lost":
				info=readTaskInfo(name)
				return fail(lostMessage(name, info['pid'], info['engineAlive']))
			else:
				return fail(f"Task '{name}' failed to stop, state is '{state}'.")

		elif action=="unlock":
			if state not in unlockStates and not force:
				return fail(
					f"Task '{name}' is {state}. Only lost tasks and tasks with inconsistent "
					"lock files can be unlocked. Use --force to unlock it anyway."
				)
			if state=="lost" and info['engineAlive']:
				log(f"Warning: engine of task '{name}' is still running (pid {pid}).", isError=True)
			try:
				unlockTask(name)
			except TaskCtlError as e:
				return fail(str(e))

			state=_waitState(name, [ "ready" ], timeout/1000.0)
			if state!="ready":
				return fail(f"Task '{name}' is still locked, state is '{state}'.")
			log(f"Task '{name}' unlocked.")

		elif action=="wait":
			if state=="lost":
				return fail(lostTxt)
			if state not in activeStates+[ "finished" ]:
				return fail(f"Task '{name}' is {state}, cannot wait for it.")

			state=_waitState(name, [ "finished", "error", "ready", "lost" ], waitTimeout, period=0.5)

			if state=="finished":
				exitStatus=readTaskStatus(name)[3]
				if exitStatus==0:
					log(f"Task '{name}' finished with exit status 0.")
				else:
					return fail(f"Task '{name}' finished with exit status {exitStatus}.")
			elif state in activeStates:
				return fail(f"Task '{name}' is still {state} after {waitTimeout:g} s.")
			elif state=="lost":
				info=readTaskInfo(name)
				return fail(lostMessage(name, info['pid'], info['engineAlive']))
			else:
				return fail(f"Task '{name}' is {state}, waiting aborted.")

		else:
			return fail(f"Unknown action '{action}'.")

	return 0
