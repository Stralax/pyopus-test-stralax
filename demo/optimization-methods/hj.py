# Optimize Rosenbrock function with Hooke-Jeeves optimizer. 

from cirsimlib.optimizer.methods import HookeJeevesOptimizer
from cirsimlib.optimizer.base import Reporter
from cirsimlib.optimizer.mgh import *
from time import clock

prob=Rosenbrock()
opt=HookeJeevesOptimizer(prob.f, debug=1)
opt.step0=array(1e-1)
opt.minstep=array(1e-4)
opt.reset(Rosenbrock.initial)
opt.maxiter=100000
opt.run()

print("x=%s f=%e" % (str(opt.x), opt.f))
