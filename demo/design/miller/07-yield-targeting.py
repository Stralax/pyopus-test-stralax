# Yield targeting

from definitions import *
from pyopus.design.yt import YieldTargeting
from pyopus.evaluator.aggregate import formatParameters
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	# Result of sizing across corners
	atDesign={
		'c_out':    4.496976e-12, 
		'diff_l':   3.237868e-06, 
		'diff_w':   1.541743e-05, 
		'load_l':   3.077559e-06, 
		'load_w':   5.160282e-05, 
		'mirr_l':   2.677943e-06, 
		'mirr_ld':  3.758176e-06, 
		'mirr_w':   5.644932e-05, 
		'mirr_wd':  8.414813e-06, 
		'mirr_wo':  3.312984e-05, 
		'out_l':    1.272839e-06, 
		'out_w':    1.719281e-05, 
		'r_out':    2.216717e+04,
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
	wcList.remove('gain_com')
	wcList.remove('gain_vdd')
	wcList.remove('gain_vss')
	
	# Skip transient analysis measures
	#for name in ['tsetup', 'tsetdn', 'slewup', 'slewdn', 'overshup', 'overshdn' ]:
	#	wcList.remove(name)
	#	if 'lower' in measures[name]:
	#		del measures[name]['lower']
	#	if 'upper' in measures[name]:
	#		del measures[name]['upper']
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# CBD settings
	cbdOptions={ 
		'debug': 1, 'method': 'global', 'stepTol': 1e-5, 
		'norms': { 'area': 100e-12, 'vgs_drv': 1e-3, 'vds_drv':1e-3 }, 
		'failurePenalty': 1e6, 
		'tradeoffs': 1e-6, # Tradeoff optimization weight, can be overridden in *CbdOptions
		'stopWhenAllSatisfied': True, 
	}
	
	wcOptions={
		'debug': 0, 
	}
	
	# 3-sigma target yield
	yt=YieldTargeting(
		designParams, statParams, opParams, 
		heads, analyses, measures, corners, variables=variables, 
		beta=3.0, wcSpecs=wcList, 
		# Comment out to use default initial point (lo+hi)/2
		initial=atDesign, 
		initialNominalDesign=False, 
		# Initial nominal optimization
		initialCbdOptions=cbdOptions, 
		# First pass optiomation
		firstPassCbdOptions=cbdOptions, 
		# Main optimization
		cbdOptions=cbdOptions, 
		# Worst-case analysis
		wcOptions=wcOptions, 
		debug=2, spawnerLevel=1
	)
	atDesign, agg, wc, anCount = yt()
	print(formatParameters(atDesign))
	print(wc.formatResults())
	print(agg.formatResults())
	print(anCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
