# Optimize Rosenbrock function with coordinate search optimizer. 

from cirsimlib.optimizer.methods import CoordinateSearchOptimizer
from cirsimlib.optimizer.base import Reporter
from cirsimlib.optimizer.mgh import *
from time import clock

prob=Rosenbrock()
opt=CoordinateSearchOptimizer(prob.f, debug=1)
opt.step0=array(1e-1)
opt.minstep=array(1e-4)
opt.reset(Rosenbrock.initial)
opt.maxiter=100000
opt.run()

print("x=%s f=%e" % (str(opt.x), opt.f))