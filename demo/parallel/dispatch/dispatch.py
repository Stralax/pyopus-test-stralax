from squares import Squares
from pyopus.parallel.mpi import MPI

if __name__=='__main__':
	vm=MPI()
	
	sq=Squares(range(100), vm=vm, debug=1)
	
	sq.run()
	
	print sq.results
	
	vm.finalize()
	