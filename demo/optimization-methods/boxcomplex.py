# Optimize Rosenbrock function using Box complex optimizer. 

from cirsimlib.optimizer.methods import BoxComplexOptimizer
from cirsimlib.optimizer.mgh import *
from time import clock

prob=Rosenbrock()

opt=BoxComplexOptimizer(prob.f, array([-10,-10]), array([10,10]), debug=1)
opt.maxiter=100000
opt.reset(prob.initial)
opt.run()

print("x=%s f=%e" % (opt.x, opt.f))
	