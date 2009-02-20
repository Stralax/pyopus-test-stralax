from cirsimlib import *
from cirsimlib.optimizer.mgh import *
from cirsimlib.parallel.pvm import PVM

from numpy import array, random

from time import time
import sys

def testalg(f, maxiter, nw):
	if nw<0:
		t1=time()
		for iter in range(0,maxiter):
			print iter+1
			f(array([1.1, 2.2]))
		t2=time()
	
		return (maxiter, t2-t1)
	else:
		pvm=PVM(debug=0)
		
		pmc=ParallelMonteCarlo(f, array([-10.0, -10.0]), array([10.0, 10.0]), pvm, nw, 0, debug=0)
		
		pmc.installTrigger(OptReporter())
		
		pmc.debugEvt=1
		# Master takes 2 CPUs
		pmc.masterCPUweight=2
		pmc.maxiter=maxiter
		pmc.reset(array([-5.0, -5.0]))
		
		pmc.run()
		
		return (pmc.runIter, pmc.tRun)

if __name__=='__main__':
	random.seed(0)
	
	if len(sys.argv)>1:
		nw=int(sys.argv[1])
	else:
		# Default is all workers
		nw=1000
	
	f=RandomDelay(MGHf(Rosenbrock()), [0.0000625, 0.00125])
	# f=MGHf(Rosenbrock())
	maxiter=1000
	
	(runIter, tRun)=testalg(f, maxiter, nw)
	
	print
	print "Workers:", nw
	print "Run time:", tRun
	print "Over", runIter, "iterations"
	print runIter/tRun, "iterations/s"
	
# Random delay unif(max/2,max)
# ATHLON XP
# Rosenbrock 2D
# max delay		0.0		0.02	0.01		0.005		0.0025		0.00125
# 
# itps(-1)		3878.6	59.51	103.41		208.64		249.58		249.33
# itps(0)		1581.1	59.32	104.39		176.74		250.04		249.72
# itps(5)		527.18	286.93	445.83		472.78		498.76		503.56
