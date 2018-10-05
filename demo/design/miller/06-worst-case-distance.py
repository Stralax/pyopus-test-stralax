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
		'c_out':    5.4355167364080190e-12, 
		'diff_l':   3.0516560233114567e-06, 
		'diff_w':   2.5105032091618457e-05, 
		'load_l':   3.9980186162242531e-06, 
		'load_w':   3.2780397745687868e-05, 
		'mirr_l':   1.3159230165124825e-06, 
		'mirr_ld':  3.7578989166427548e-06, 
		'mirr_w':   9.2965037986324090e-05, 
		'mirr_wd':  2.7411895892890841e-05, 
		'mirr_wo':  2.9098022016059564e-05, 
		'out_l':    1.0602587067858092e-06, 
		'out_w':    9.4171841547603952e-06, 
		'r_out':    2.5441327864505354e+04,
	}
	
	# Create corner with the Monte Carlo model
	corners={
		'mc': {
			'params': {}, 
			'modules': [ 'mc' ]
		}
	}
		
	# Worst case performances (skip area and auxiliary measures)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
	for name in ['tsetup', 'tsetdn', 'slewup', 'slewdn', 'overshup', 'overshdn' ]:
		wcList.remove(name)
		
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# 3-sigma worst case
	wc=WorstCaseDistance(
		heads, analyses, measures, corners, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		debug=2, sigmaBox=10, 
		spawnerLevel=0
	)
	wcresults, analysisCount = wc(wcList)
	# wcresults, analysisCount = wc(['vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr', 'vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr'])
	# wcresults, analysisCount = wc(['ugbw'])
	# wcresults, analysisCount = wc(['vgs_drv'])
	
	print(wc.formatResults())
	print(wc.analysisCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
