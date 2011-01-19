# Test optimizer
import user

from cirsimlib import *
from cirsimlib.simulator.hspice import Hspice
from cirsimlib.parallel.pvm import PVM
from cirsimlib.visual.response import ResponseVisualizer, OptResponseVisualizer
from cirsimlib.wxmplplot import wxmgr
# Force the use of threading module instead of multiprocessing module for wxmplplot
# wxmgr.use_multiprocessing=False

from numpy import array, arange, random

import pdb
from cProfile import runctx
import pstats
import sys

from time import time

def localOptimizer(ce, xini, xlo, xhi, xstep):
	# opt=BoxComplexOptimizer(ce, array(xlo), array(xhi), debug=0)
	opt=HookeJeevesOptimizer(ce, array(xlo), array(xhi), debug=0)
	# opt=BCSANelderMeadOptimizer(ce, array(xlo), array(xhi), debug=0)
	
	#opt.minstep=array(xstep)
	
	# Maximal number of evaluations
	opt.maxiter=1000
	
	# Set starting point
	opt.reset(array(xini))
	
	return opt
	
def parallelOptimizer(ce, xini, xlo, xhi, xstep):
	# Set up VM
	pvm=PVM(debug=0, localStorageMap={'cir-opamp': 'cir-opamp'})
	
	# Optimizer
	opt=ParallelSADE(ce, array(xlo), array(xhi), vm=pvm, maxSlaves=1000, minSlaves=2, debug=0)
	opt.debugEvt=1
	
	# If we set this to 0, master's CPU will also run one slave. 
	# This can degrade the performance by additional 3-4% because
	# master won't have a dedicated CPU. 
	opt.masterCPUweight=2
	
	# Maximal number of evaluations
	opt.maxiter=100000
	
	# Set starting point
	opt.reset(array(xini))
	
	return opt

def main():
	#
	# Define problem
	#
	
	setup={}
	execfile('cir-opamp-hspice/problem.py', setup)
	circuit=setup['circuit']
	analyses=setup['analyses']
	corners=setup['corners']
	measures=setup['measures']
	costInput=setup['costInput']
	costDefinition=setup['costDefinition']
	inputOrder=setup['inputOrder']
	outputOrder=setup['outputOrder']
	vis=setup['vis']
	visMeasures=setup['visMeasures']
	
	measures.update(visMeasures)
	
	#
	# Set up cost chain
	#

	# Set up simulator
	# sim=SpiceOpus('d:/pytest/spiceopus.exe', debug=0)
	# sim=SpiceOpus(debug=0)
	# sim=SpiceOpusInteractive(debug=0, restartPeriod=None)
	# sim=Hspice('c:/synopsys/Hspice_Z-2007.03/BIN/hspice.exe', debug=0)
	sim=Hspice(args=['-mt', '0'], debug=0)
	
	# Set up performance evaluator
	# Evaluate only measures that are in outputOrder list. 
	# pe=PerformanceEvaluator(sim, circuit, analyses, corners, reduceMeasures(outputOrder, measures), debug=0)
	# Evaluate all measures
	pe=PerformanceEvaluator(sim, circuit, analyses, corners, measures, debug=0)
	
	# Set up cost evaluator
	ce=CostEvaluator(pe, inputOrder, costDefinition, debug=0)
	
	# Parameter initial values, low and high limits, and steps
	(xini, xlo, xhi, xstep)=parameterVectors(inputOrder, costInput)
	
	#
	# Set up optimizer 
	#
	
	# Local
	opt=localOptimizer(ce, xini, xlo, xhi, xstep)
	
	# Global 
	# opt=parallelOptimizer(ce, xini, xlo, xhi, xstep)
	
	# Stopping condition (when all goals are fulfilled)
	opt.installTrigger(OptStopWhenAllSatisfied(ce))
	
	# Reporter
	costReporter=OptReportCostCorners(ce)
	opt.installTrigger(costReporter)
	
	# Visualization trigger
	orv=OptResponseVisualizer(vis, pe, debug=0)
	
	# Enable visualization during optimization
	opt.installTrigger(orv)

	# 
	# Run
	#
	
	# Reset random generator
	random.seed(0)
	
	# Run
	sim.startSimulator()
	t1=time()
	opt.check()
	try:
		opt.run()
		#for count in range(10):
		#	print count
		#	cf=ce(xini)
	except:
		sim.stopSimulator()
		raise
		
	print "Time needed", time()-t1
	
	#
	# Final evaluation of results
	#
	
	# Optimization result
	xresult=opt.x
	iterresult=opt.bestIter
	
	# Final evaluation
	cf=ce(xresult)
	
	#
	# Print and visualize result
	#
	
	# print "Performance in corners"
	# print pe.formatResults(outputOrder)
	print "\n\nFinal cost: "+str(cf)+", found in iter "+str(iterresult)+", total "+str(opt.niter)+" iteration(s)"
	# Need not specify parameters. The evaluation was local so the parameters are stored in ce. 
	print ce.formatParameters()
	print ce.formatResults()
	
	# Visualize final result
	orv.visualizer('Final: f='+str(cf))
	
	sim.stopSimulator()
	
	sim.cleanup()

if __name__=='__main__':
	main()
	
	# runctx('main()', globals(), locals(), 'profile.dat')
	# p=pstats.Stats('profile.dat')
	# p.sort_stats('cumulative').print_stats(100)
	
