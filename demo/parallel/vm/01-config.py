import sys

if len(sys.argv)>1 and sys.argv[1]=='pvm':
	print("Using PVM")
	from pyopus.parallel.pvm import PVM as VM
	# 2 tasks per CPU
	VM.oversubscribe(2)
else:
	from pyopus.parallel.mpi import MPI as VM

if __name__=='__main__':
	vm=VM(debug=0)
	
	# Print info
	print("---- This host")
	print("Host ID   : "+str(vm.hostID()))
	print("Task ID   : "+str(vm.taskID()))
	print("Parent ID : "+str(vm.parentTaskID()))
	
	# Print hosts and processes
	print("---- Hosts and tasks\n"+vm.formatSpawnerConfig()+"----")
	
	# Print process slot info
	print("Total process slots: "+str(vm.slots()))
	print("Free process slots : "+str(vm.freeSlots()))
	
	vm.finalize()
	