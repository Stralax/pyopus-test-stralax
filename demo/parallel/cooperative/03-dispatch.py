# Dispatches a fixed number of tasks to computational nodes
#  mpirun -n 4 python 03-dispatch.py

from pyopus.parallel.cooperative import cOS
from pyopus.parallel.mpi import MPI
from funclib import jobGenerator, jobProcessor, jobCollector

# Set up MPI
cOS.setVM(MPI())

nJobs=100
values=range(nJobs)
# This list will be filled with results
results=[]

cOS.dispatch(
	jobGenerator(values), 
	jobProcessor, 
	jobCollector(results), 
	remote=True
)

print("Results: "+str(results))

# Finish, need to do this if MPI is used
cOS.finalize()
