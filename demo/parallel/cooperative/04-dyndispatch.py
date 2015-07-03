# Dispatches tasks to computational nodes until specified result is reached or exceeded
#  mpirun -n 4 python 04-dyndispatch.py

from pyopus.parallel.cooperative import cOS
from pyopus.parallel.mpi import MPI
from funclib import dynJobGenerator, jobProcessor, jobCollector

# Set up MPI
cOS.setVM(MPI())

# This list will be filled with results
results=[]

cOS.dispatch(
	dynJobGenerator(start=0, step=1), # Start at 0, increase by one
	jobProcessor, 
	jobCollector(results, stopAtResult=150), 
	remote=True
)

print("Results: "+str(results))

# Finish, need to do this if MPI is used
cOS.finalize()
