# Worst case distance

from definitions import *
from pyopus.design.wcd import WorstCaseDistance
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	# Result of sizing across corners
	atDesign={
		'c_out':    1.110200e-12,
		'diff_l':   3.247602e-06,
		'diff_w':   6.042974e-06,
		'load_l':   1.614003e-06,
		'load_w':   5.796995e-05,
		'mirr_l':   7.731257e-07,
		'mirr_ld':  3.243680e-06,
		'mirr_w':   9.007543e-05,
		'mirr_wd':  1.878471e-05,
		'mirr_wo':  8.233483e-05,
		'out_l':    4.108898e-07,
		'out_w':    6.003844e-05,
		'r_out':    3.574993e+04,
	}
	
	# Create corner with the Monte Carlo model
	corners={
		'mc': {
			'params': {}, 
			'modules': [ 'mc' ]
		}
	}
		
	# Worst case performances (skip area, transistor op conditions, and auxiliary measures)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
	wcList.remove('gain_com')
	wcList.remove('gain_vdd')
	wcList.remove('gain_vss')
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# 3-sigma worst case
	wc=WorstCaseDistance(
		heads, analyses, measures, corners, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		debug=2, vectorLengths={
			'vgs_drv': len(variables['mosList']),
			'vds_drv': len(variables['mosList'])
		}, sigmaBox=10, 
		spawnerLevel=0
	)
	# wcresults, analysisCount = wc(wcList)
	# wcresults, analysisCount = wc(['vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr', 'vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr'])
	wcresults, analysisCount = wc(['ugbw'])
	# wcresults, analysisCount = wc(['vgs_drv'])
	
	print(wc.formatResults())
	print(wc.analysisCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
