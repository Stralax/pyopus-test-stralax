# Optimize Rosenbrock function with coordinate search optimizer. 

from pyopus.optimizer.coordinate import CoordinateSearch
from pyopus.optimizer.mgh import Rosenbrock, Quadratic
from numpy import array

if __name__=='__main__':
	prob=Quadratic()
	opt=CoordinateSearch(prob.f, debug=1, maxiter=100000, 
			step0=array(1e-1), minstep=array(1e-15))
	opt.reset(Rosenbrock.initial)
	opt.run()

	print("x=%s f=%e" % (str(opt.x), opt.f))
	