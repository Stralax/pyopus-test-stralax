import sys

if len(sys.argv)>1 and sys.argv[1]=='pvm':
	print("Using PVM")
	from pyopus.parallel.pvm import PVM as VM
	VM.setCatchout(True)
else:
	from pyopus.parallel.mpi import MPI as VM
	
import funclib
import os

if __name__=='__main__':
	vm=VM(debug=2)
	
	# Clean up local storage on all machines in the virtual machine. 
	print("\nCleaning up.")
	vm.clearLocalStorage(timeout=6.0)

	vm.finalize()
	