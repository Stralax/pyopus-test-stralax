# Optimize Rosenbrock function using Box complex optimizer. 

from pyopus import *
from pyopus.optimizer.mgh import *
from numpy import array
from time import clock

if __name__=='__main__':
	prob=Rosenbrock()

	opt=BoxComplexOptimizer(prob.f, array([-10,-10]), array([10,10]), debug=1)
	opt.maxiter=100000
	opt.reset(prob.initial)
	opt.run()

	print("x=%s f=%e" % (opt.x, opt.f))
		