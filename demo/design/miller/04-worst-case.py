# Worst case analysis

from definitions import *
from pyopus.design.wc import WorstCase
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	# Result of sizing across corners
	atDesign={
		#'c_out':    6.737942e-13,
		#'dif_l':    2.170269e-06,
		#'dif_w':    4.396577e-06,
		#'load_l':    2.800742e-06,
		#'load_w':    6.228898e-05,
		#'mirr_l':    3.378882e-07,
		#'mirr_ld':    2.072842e-06,
		#'mirr_w':    5.311666e-05,
		#'mirr_wd':    1.979695e-06,
		#'mirr_wo':    4.983195e-05,
		#'out_l':    6.257517e-07,
		#'out_w':    3.441845e-05,
		#'r_out':    1.402169e+05
		
		#'c_out':    3.400035e-12,
		#'dif_l':    3.638559e-06,
		#'dif_w':    1.666248e-05,
		#'load_l':    2.798431e-06,
		#'load_w':    7.975726e-05,
		#'mirr_l':    1.064361e-06,
		#'mirr_ld':    3.224229e-06,
		#'mirr_w':    8.242363e-05,
		#'mirr_wd':    1.874977e-05,
		#'mirr_wo':    8.647373e-05,
		#'out_l':    1.800013e-07,
		#'out_w':    1.839678e-05,
		#'r_out':    3.267431e+04
		
		'c_out':    3.293147e-12,
		'diff_l':    1.528948e-06,
		'diff_w':    2.086576e-05,
		'load_l':   3.219635e-06,
		'load_w':   7.017996e-05,
		'mirr_l':   3.179717e-07,
		'mirr_ld':  2.929402e-06,
		'mirr_w':   4.511896e-05,
		'mirr_wd':  1.424699e-05,
		'mirr_wo':  7.112520e-05,
		'out_l':    7.321417e-07,
		'out_w':    9.399774e-05,
		'r_out':    2.305440e+04,
	}
	
	# Add 'wcd' module to all analyses (we have no corners)
	for name,an in analyses.items():
		an['modules'].append('mc')
		
	# Worst case performances (skip area, transistor op conditions, and auxiliary measures)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
	wcList.remove('vgs_drv')
	wcList.remove('vds_drv')
	wcList.remove('gain_com')
	wcList.remove('gain_vdd')
	wcList.remove('gain_vss')
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# 3-sigma worst case
	wc=WorstCase(
		heads, analyses, measures, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		beta=3.0, 
		debug=4, 
		vectorLengths={'vgs_drv': len(variables['mosList'])},
		spawnerLevel=0
	)
	# wcresults, analysisCount = wc(wcList)
	wcresults, analysisCount = wc(['vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr'])
	print(wc.formatResults())
	print(wc.analysisCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
