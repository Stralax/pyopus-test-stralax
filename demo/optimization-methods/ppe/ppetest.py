from pyopus import *
from pyopus.optimizer.mgh import *

from numpy import array, random, mgrid, concatenate

from time import time
import sys

def testalg(f, maxiter, nw, chunkSize):
	if nw<0:
		t1=time()
		for iter in range(0,maxiter):
			print iter+1
			f(array([1.1, 2.2]))
		t2=time()
	
		return (maxiter, t2-t1)
	else:
		try:
			vm=PVM(debug=0)
		except:
			vm=None
		
		# generator=GenUniform(array([-10.0, -10.0]), array([10.0, 10.0]))
		
		# generator=GenNormal(array([0.0, 0.0]), array([10.0, 10.0]))
		
		# 2D Rosenbrock, evaluate points on a grid covering [-10,10)x[-10,10), 
		# stepx=stepy=0.25
		gr=mgrid[-10:10:0.25,-10:10:0.25]
		xgr=gr[0]
		ygr=gr[1]
		shp=xgr.shape
		# Reshape x and y grid from 2D array to 1D array
		nshp=(xgr.size,1)
		# Create 1D array of points on the grid
		pts=concatenate((xgr.reshape(nshp),ygr.reshape(nshp)),1)
		generator=GenPointSet(pts)
		
		ppe=ParallelPointEvaluator(f, [generator], vm, nw, 0, debug=1)
		ppe.installPlugin(Reporter())
		
		# Event debugging
		ppe.debugEvt=0
		
		# Master takes 2 CPUs, no workers on master computer if it has two or less cores. 
		ppe.masterCPUweight=2
		ppe.maxiter=maxiter
		ppe.chunkSize=chunkSize
		
		# No need for reset (no initial point)
		# generator is reset when master loop is entered
		ppe.run()
		
		return (ppe.runIter, ppe.tRun)

if __name__=='__main__':
	random.seed(0)
	
	if len(sys.argv)<2:
		print "\nNot enough arguments. Use help to get help."
		sys.exit(1)
	
	action=sys.argv[1]
	
	if action=="run":
		# Number of workers
		if len(sys.argv)>2:
			nw=int(sys.argv[2])
		else:
			# Default is all workers
			nw=1000
		
		# Number of iterations
		if len(sys.argv)>3:
			maxiter=int(sys.argv[3])
		else:
			# Default is 1000
			maxiter=1000
		
		# Chunk size
		if len(sys.argv)>4:
			chunkSize=int(sys.argv[4])
		else:
			# Default is 1
			chunkSize=1
		
		# Delay expression
		if len(sys.argv)>5:
			delay=eval(sys.argv[5])
		else:
			delay=None
			
		if delay is not None:
			f=RandomDelay(MGHf(Rosenbrock()), delay)
		else:
			f=MGHf(Rosenbrock())
				
		(runIter, tRun)=testalg(f, maxiter, nw, chunkSize)
		
		print
		print "Workers:", nw
		print "Run time:", tRun
		print "Over", runIter, "iterations"
		print runIter/tRun, "iterations/s"
	
	
	else:
		if action!="help":
			print "Bad option."
		
		print """
Syntax: 
	ppetest.py run Nworkers Maxiter ChunkSize DelayExpr
		Runs with given number of workers, generates Maxiter points (up to, (20*4+1)**2)
		processes them in chunks of size ChunkSize, 
		uses delay delayExpr=[min,max] for calculating random evaluation delay of one point 
		
		Default Nworkers=1000, Maxiter=1000, ChunkSize=1, DelayExpr=None
		
		A realistic delay expression is "[0.000625, 0.00125]"
"""
	
# Random delay unif(max/2,max)
# ATHLON XP
# Rosenbrock 2D
# max delay		0.0		0.02	0.01		0.005		0.0025		0.00125
# 
# itps(-1)		3878.6	59.51	103.41		208.64		249.58		249.33
# itps(0)		1581.1	59.32	104.39		176.74		250.04		249.72
# itps(5)		527.18	286.93	445.83		472.78		498.76		503.56
