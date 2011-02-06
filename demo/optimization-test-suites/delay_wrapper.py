# Delaying the evaluation of a test function. 

from pyopus.optimizer.mgh import Rosenbrock, RandomDelay, MGHf, MGHg
from numpy import where, zeros, sqrt
from time import time

if __name__=='__main__':
	callable=Rosenbrock()
	xini=callable.initial
	# Delay is chones randomly from [1.0, 2.0] with uniform distribution. 
	delayedCallable=RandomDelay(callable, [1.0, 2.0])
	
	print("Starting evaluation without delay.")
	t1=time()
	callable(xini)
	dt=time()-t1
	print("Evaluation took %.3fs." % dt)
	
	print("\nStarting evaluation with delay.")
	t1=time()
	delayedCallable(xini)
	dt=time()-t1
	print("Evaluation took %.3fs." % dt)
	
	# Calling a test suite function evaluates both f and g. To delay
	# the call to f() or g() method, use wrapper objects. 
	rosenbrockObject=Rosenbrock()
	# Delaying function evaluation
	delayedF=RandomDelay(MGHf(rosenbrockObject), [1.0, 2.0])
	print("\n\nStarting f evaluation with delay.")
	t1=time()
	f=delayedF(xini)
	print("Evaluation took %.3fs, f=%e" % (dt, f))
	
	# Delaying gradient evaluation
	delayedG=RandomDelay(MGHg(rosenbrockObject), [1.0, 2.0])
	print("\n\nStarting g evaluation with delay.")
	t1=time()
	g=delayedG(xini)
	print("Evaluation took %.3fs, g=%s" % (dt, str(g)))
	