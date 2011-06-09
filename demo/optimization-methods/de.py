# Optimize Rosenbrock function with differential evolution
# Collect cost function and plot progress

from pyopus import DifferentialEvolution, glbctf, Reporter, CostCollector
import pyopus.wxmplplot as pyopl
from numpy import array, zeros, arange
from time import clock

if __name__=='__main__':
	prob=glbctf.Rosenbrock(n=30)
	
	# 1500 generations
	popSize=50
	opt=DifferentialEvolution(
		prob, prob.xl, prob.xh, debug=0, 
		maxGen=1500, populationSize=popSize, w=0.5, pc=0.3
	)
	cc=CostCollector()
	opt.installPlugin(cc)
	opt.installPlugin(Reporter(onIterStep=1000))
	opt.reset(zeros(30))
	opt.run()
	cc.finalize()
	
	pyopl.init()
	pyopl.figure()
	pyopl.subplot(1,1,1)
	pyopl.semilogy(arange(len(cc.fval))/popSize, cc.fval)
	pyopl.xlabel('generations')
	pyopl.ylabel('f')
	pyopl.title('Progress of differential evolution')
	pyopl.grid()
	
	print("x=%s f=%e" % (str(opt.x), opt.f))
	