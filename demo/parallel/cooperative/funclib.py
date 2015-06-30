from pyopus.parallel.cooperative import cOS
from pyopus.parallel.mpi import MPI

__all__=[ 'printMsg', 'printMsgMPI', 'jobGenerator', 'jobProcessor', 'jobCollector' ]

# Prints a message n times, allows a context switch after every printed line
# Context switch takes place at every OS system call. 
def printMsg(msg, n):
	for ii in range(n):
		print(msg+" : "+str(ii))
		cOS.Yield()
	return n

# Same as previous, except that prints the host and the task before the message
def printMsgMPI(msg, n):
	hostID=MPI.hostID()
	taskID=MPI.taskID()
	
	for ii in range(n):
		print("h="+str(hostID)+" t="+str(taskID)+": "+msg+" : "+str(ii))
		cOS.Yield()
	return n

# Generate jobs
def jobGenerator(values):
	for value in values:
		yield value

# Process a job (value), return result (multiply value by 2)
def jobProcessor(value):
	hostID=MPI.hostID()
	taskID=MPI.taskID()
	
	print("Processing "+str(value)+ " on "+ str(hostID)+" "+str(taskID))
	return 2*value

# Collect results
def jobCollector(resultStorage):
	try:
		while True:
			(index, value, result)=yield
			print("Result for value="+str(value)+" is "+str(result))
			resultStorage[index]=result
	except GeneratorExit:
		print("Finished")
	