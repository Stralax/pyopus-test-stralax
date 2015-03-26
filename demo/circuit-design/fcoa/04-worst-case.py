# Worst case analysis

from definitions import *
from pyopus.design.wc import WorstCase
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	# Result of sizing across corners
	atDesign={
		'dif_l':    3.187123e-06,
		'dif_w':    1.207072e-05,
		'nl_l':    8.762716e-07,
		'nl_w':    1.188304e-05,
		'nm_l':    3.909649e-06,
		'nm_w1':    7.490067e-05,
		'nm_w2':    7.391348e-05,
		'pm_l':    1.436755e-06,
		'pm_w1':    1.841781e-05,
		'pm_w2':    6.744029e-05,
		'pm_w3':    7.005660e-05,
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
	
	# wcList=[('out_offs','lower')]
        
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# 3-sigma worst case
	wc=WorstCase(
		heads, analyses, measures, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		beta=3.0, 
		debug=2, spawnerLevel=2
	)
	wcresults, analysisCount = wc(wcList)
	print(wc.formatResults())
	print(wc.analysisCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	