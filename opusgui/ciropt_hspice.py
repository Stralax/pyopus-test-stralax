
#c:\Python25\python.exe -c "from opusgui.ciropt_hspice import main; main();"

# Test optimizer
import user

from cirsimlib import *
from cirsimlib.optimizer.base import OptStopper
from opusgui.results import OpusGUIresultsWriter
from cirsimlib.simulator.hspice import Hspice
from cirsimlib.parallel.pvm import PVM
from cirsimlib.visual.response import ResponseVisualizer, OptResponseVisualizer
from cirsimlib.wxmplplot import wxmgr
# Force the use of threading module instead of multiprocessing module for wxmplplot
# wxmgr.use_multiprocessing=False

from numpy import array, arange, random

from traceback import format_exception, format_exception_only
from sys import exc_info

import pdb
from cProfile import runctx
import pstats
import sys

from time import time

def localOptimizer(ce, xini, xlo, xhi, xstep, classObject, debugLevel):
	# opt=BoxComplexOptimizer(ce, array(xlo), array(xhi), debug=0)
	opt=classObject(ce, array(xlo), array(xhi), debugLevel['optimizer'])
	
	# Set starting point
	opt.reset(array(xini))
	
	return opt

def parallelOptimizer(ce, xini, xlo, xhi, size, pop, xstep, classObject, debugLevel, storageMap=None):
	# Set up VM
	# pvm=PVM(debug=0, localStorageMap={'cir-opamp': 'cir-opamp'})
	pvm=PVM(debug=debugLevel['vm'], localStorageMap=storageMap)

	# Optimizer
	# opt=ParallelSADE(ce, array(xlo), array(xhi), popSize=size, initPop=pop, vm=pvm, maxSlaves=1000, minSlaves=2, debug=0)
	opt=classObject(ce, array(xlo), array(xhi), popSize=size, initPop=pop, vm=pvm, maxSlaves=1000, minSlaves=2, debug=debugLevel['optimizer'])
	opt.debugEvt=debugLevel['event']
	
	# If we set this to 0, master's CPU will also run one slave. 
	# This can degrade the performance by additional 3-4% because
	# master won't have a dedicated CPU. 
	opt.masterCPUweight=2
	
	# Set starting point
	opt.reset(array(xini))
	
	return opt

def build_objects(setup, forceVisualization=False):
	circuit=setup['circuit']
	analyses=setup['analyses']
	corners=setup['corners']
	measures=setup['measures']
	inputOrder=setup['inputOrder']
	costDefinition=setup['costDefinition']
	vis=setup['vis']
	visMeasures=setup['visMeasures']
	
	# Do this only if visualisation takes place
	if forceVisualization or ('visualizeImprovements' in setup and setup['visualizeImprovements']):
		measures.update(visMeasures)
		
	# Parallel storage map
	if 'storageMap' in setup:
		storageMap=setup['storageMap']
	else:
		storageMap=None
	
	# Debug options
	debugLevel = {
		'simulator': 0, 
		'evaluator': 0, 
		'cost': 0,
		'optimizer': 0, 
		'event': 0, 
		'vm': 0
	}
	if 'debugSwitch' in setup and setup['debugSwitch'] and 'debug' in setup:
		debugLevel.update(setup['debug'])
		
	#
	# Set up cost chain
	#

	# Set up simulator
	# sim=SpiceOpus('d:/pytest/spiceopus.exe', debug=0)
	# sim=SpiceOpus(debug=0)
	# sim=SpiceOpusInteractive(debug=0, restartPeriod=None)
	# sim=Hspice('c:/synopsys/Hspice_Z-2007.03/BIN/hspice.exe', debug=0)
	sim=Hspice(args=['-mt', '0'], debug=debugLevel['simulator'])
	
	# Set up performance evaluator
	# Evaluate only measures that are in outputOrder list. 
	# pe=PerformanceEvaluator(sim, circuit, analyses, corners, reduceMeasures(outputOrder, measures), debug=0)
	# Evaluate all measures
	pe=PerformanceEvaluator(sim, circuit, analyses, corners, measures, debug=debugLevel['evaluator'])
	
	# Set up cost evaluator
	ce=CostEvaluator(pe, inputOrder, costDefinition, debug=debugLevel['cost'])
	
	# Visualization
	orv=OptResponseVisualizer(vis, pe, debug=0)
	
	return (sim, pe, ce, orv, storageMap, debugLevel)
	
def run_optimization():
	setup={}
	execfile('hspice.dump', setup)
	costInput=setup['costInput']
	inputOrder=setup['inputOrder']
	outputOrder=setup['outputOrder']
	
	# Simulator, performance, cost, visualizer
	(sim, pe, ce, orv, storageMap, debugLevel)=build_objects(setup)
	
	# Parameter initial values, low and high limits, and steps
	(xini, xlo, xhi, xstep)=parameterVectors(inputOrder, costInput)
	
	#
	# Set up optimizer 
	#
	
	# Method
	if setup['method']=='local':
		opt=localOptimizer(ce, xini, xlo, xhi, xstep,  HookeJeevesOptimizer, debugLevel)
	elif setup['method']=='global':
		opt=parallelOptimizer(ce, xini, xlo, xhi, 20, None, xstep, ParallelSADE, debugLevel, storageMap)
	elif setup['method']=='heuristic':
		opt=localOptimizer(ce, xini, xlo, xhi, xstep, BoxComplexOptimizer, debugLevel)
	else:
		raise "Unknown method."
		
	# Stop at given cost
	if 'stopCost' in setup and setup['stopCost'] is not None:
		opt.fstop=setup['stopCost']
		
	# Stop at given iteration count
	if 'maxIter' in setup and setup['maxIter'] is not None:
		opt.maxiter=setup['maxIter']
	# opt.maxiter=0
	
	# Stopping condition (when all goals are fulfilled)
	if 'stopWhenAllSatisfied' in setup and setup['stopWhenAllSatisfied']:
		opt.installTrigger(OptStopWhenAllSatisfied(ce))
	
	# Propagate stop condition to master
	opt.installTrigger(OptStopper())
	
	# Reporter
	costReporter=OptReportCostCorners(ce)
	opt.installTrigger(costReporter)
	
	# results.txt reporter
	gw=OpusGUIresultsWriter("results.txt", pe, ce, setup['costAbsTol'], setup['costRelTol'])
	opt.installTrigger(gw)
	
	# Do this only if visualisation takes place in this file
	if 'visualizeImprovements' in setup and setup['visualizeImprovements']:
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
	except:
		ei=exc_info()
		sim.stopSimulator()
		for line in format_exception(ei[0], ei[1], ei[2]):
			print line, 
		raise
		
	print "Time needed", time()-t1
	
	#
	# Final evaluation of results
	#
	
	# Optimization result
	cf=opt.f
	xresult=opt.x
	iterresult=opt.bestIter
	
	# Final evaluation
	# cf=ce(xresult)
	
	#
	# Print and visualize result
	#
	
	# print "Performance in corners"
	# print pe.formatResults(outputOrder)
	print "\n\nFinal cost: "+str(cf)+", found in iter "+str(iterresult)+", total "+str(opt.niter)+" iteration(s)"
	# Need not specify parameters. The evaluation was local so the parameters are stored in ce. 
	# print ce.formatParameters()
	# print ce.formatResults()
	
	# Visualize final result
	# orv.visualizer('Final: f='+str(cf))
	
	gw.finalize()
	
	sim.stopSimulator()
	
	# sim.cleanup()

def run_plot():
	setup={}
	execfile('hspice.dump', setup)
	costInput=setup['costInput']
	inputOrder=setup['inputOrder']
	outputOrder=setup['outputOrder']
	
	plot_setup={}
	execfile('plot_hspice.dump', plot_setup)
	
	# Create parameter vector
	x=array(parameterVector(inputOrder, plot_setup['parameters']))
			
	# Simulator, performance, cost, visualizer
	(sim, pe, ce, orv, storageMap, debugLevel)=build_objects(setup, True)
	
	# Parameter initial values, low and high limits, and steps
	(xini, xlo, xhi, xstep)=parameterVectors(inputOrder, costInput)
	
	# 
	# Evaluate
	#
	
	# Reset random generator
	random.seed(0)
	
	# Run
	sim.startSimulator()
	try:
		cf=ce(x)
	except:
		ei=exc_info()
		sim.stopSimulator()
		for line in format_exception(ei[0], ei[1], ei[2]):
			print line, 
		raise
		
	#
	# Print and visualize result
	#
	
	print "\n\n"
	print "Reevaluating iteration "+plot_setup['iteration']
	print
	# print "Performance in corners"
	# print pe.formatResults(outputOrder)
	print "Iteration "+plot_setup['iteration']+" cost="+str(cf)
	# Need not specify parameters. The evaluation was local so the parameters are stored in ce. 
	print ce.formatParameters()
	print ce.formatResults()
	print "\n"
	
	# Visualize final result
	orv.visualizer('Iteration '+plot_setup['iteration']+' f='+str(cf))
	
	sim.stopSimulator()
	sim.cleanup()
	
	
if __name__=='__main__':
	run_optimization()
	
	# runctx('run_optimization()', globals(), locals(), 'profile.dat')
	# p=pstats.Stats('profile.dat')
	# p.sort_stats('cumulative').print_stats(100)
	
