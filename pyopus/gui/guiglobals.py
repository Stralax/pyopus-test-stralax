
# tasksMonitor.vmLayout(taskName) returns a dictionary
#   - startTime - timestamp at which the task was started
#   - pid       - task's master pid
#   - vmLayout  - dictionary with host as key and ncpu as value

# tasksMonitor.hostLayout(hostName) returns a dictionary 
# with taskName as key and ncpu as value

tasksMonitor=None

# hostname, cpus
hosts=[["localhost", 1]]

starting=set()

stopping=set()

def availableCPUcount():
	slots=0
	for h in hosts:
		try:
			ncpu=int(h[1])
		except:
			# Bad CPU count, skip host
			continue
		slots+=ncpu
	
	return slots
