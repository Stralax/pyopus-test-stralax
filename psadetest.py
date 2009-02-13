from cirsimlib import *
from cirsimlib.optimizer.mgh import RandomDelay, MGHf
from cirsimlib.optimizer.globtest import *
from cirsimlib.parallel.pvm import PVM
from pickle import dump

from numpy import array, random, ones

from time import time
import sys

def testalg(f, maxiter, nw, xlo, xhi):
	if nw<0:
		t1=time()
		for iter in range(0,maxiter):
			print iter+1
			f(xlo)
		t2=time()
	
		return (maxiter, t2-t1)
	else:
		pvm=PVM(debug=0)
		
		pmc=ParallelSADE(f, xlo, xhi, pvm, nw, 0, debug=0)
		
		pmc.installTrigger(OptReporter())
		
		pmc.debugEvt=1
		pmc.masterCPUweight=1
		pmc.maxiter=maxiter
		pmc.reset(xlo)
		
		pmc.run()
		
		dump(pmc, open('summary', 'w'))
		

if __name__=='__main__':
	random.seed(0)
	
	if len(sys.argv)>1:
		nw=int(sys.argv[1])
	else:
		# Default is all workers
		nw=1000
	
	ndim=30
	
	function=Rosenbrock(ndim)
	# function=Quadratic(ndim)
	# function=SchwefelD(ndim)
	# function=Rastrigin(ndim)
	# f=RandomDelay(MGHf(function), [0.0000625, 0.00125])
	f=MGHf(function)
	
	xlo=function.xl
	xhi=function.xh
	
	maxiter=100000
	
	testalg(f, maxiter, nw, xlo, xhi)
