# Monte Carlo verification of yiled

from definitions import *
from pyopus.design.mc import MonteCarlo
from pyopus.design.wc import WorstCase
from pyopus.design.wcd import WorstCaseDistance
from pyopus.evaluator.aggregate import formatParameters
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	# Result of yield targeting
	atDesign={
		'c_out':   1.120676e-11,
		'dif_l':   1.953434e-06,
		'dif_w':   4.940001e-05,
		'load_l':  3.109132e-06,
		'load_w':  5.774698e-05,
		'mirr_l':  6.905416e-07,
		'mirr_ld': 3.240166e-06,
		'mirr_w':  5.129117e-05,
		'mirr_wd': 3.515057e-05,
		'mirr_wo': 2.131095e-05,
		'out_l':   1.985722e-06,
		'out_w':   3.999204e-05,
		'r_out':   1.008610e+04,
	}
	
	# Add 'wcd' module to all analyses (we have no corners)
	for name,an in analyses.iteritems():
		an['modules'].append('wcd')
		
	# Worst case performances (skip area, transistor op conditions, and auxiliary measures)
	wcList=measures.keys()
	wcList.sort()
	wcList.remove('area')
	wcList.remove('vgs_drv')
	wcList.remove('vds_drv')
	wcList.remove('gain_com')
	wcList.remove('gain_vdd')
	wcList.remove('gain_vss')
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# Verify yield with Monte-Carlo 
	#mc=MonteCarlo(
	#	heads, analyses, measures, 
	#	statParams, opParams, atDesign, 
	#	variables=variables, debug=2, 
	#	wcOptions={ 'debug': 0 }, 
	#	nSamples=10000, 
	#	spawnerLevel=2
	#)
	#results, anCount = mc(wcList)
	#print mc.formatResults() 
	#print anCount
	
	# Verify yield with worst case distances
	wcd=WorstCaseDistance(
		heads, analyses, measures, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		debug=1, 
		spawnerLevel=1
	)
	res, anCount = wcd(wcList)
	print wcd.formatResults()
	print anCount
	
	# Verify yield with worst case analysis
	#wc=WorstCase(
	#	heads, analyses, measures, statParams, opParams, variables=variables, 
	#	fixedParams=atDesign, beta=3.0, 
	#	debug=1, 
	#	spawnerLevel=1
	#)
	#res, anCount = wc(wcList)
	#print wc.formatResults()
	#print anCount
	
	# Finalize cOS parallel environment
	cOS.finalize()
	