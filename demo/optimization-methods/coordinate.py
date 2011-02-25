# Optimize Rosenbrock function with coordinate search optimizer. 

from pyopus import *
from pyopus.optimizer.mgh import *
from numpy import array
from time import clock

if __name__=='__main__':
	prob=Rosenbrock()
	opt=CoordinateSearchOptimizer(prob.f, debug=1)
	opt.step0=array(1e-1)
	opt.minstep=array(1e-4)
	opt.reset(Rosenbrock.initial)
	opt.maxiter=100000
	opt.run()

	print("x=%s f=%e" % (str(opt.x), opt.f))
	