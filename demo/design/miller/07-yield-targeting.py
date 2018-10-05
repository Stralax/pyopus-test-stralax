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
	
	# Solution (16 decimals)
	# atDesign={
	# 	'c_out':    5.4355167364080190e-12, 
	# 	'diff_l':   3.0516560233114567e-06, 
	# 	'diff_w':   2.5105032091618457e-05, 
	# 	'load_l':   3.9980186162242531e-06, 
	# 	'load_w':   3.2780397745687868e-05, 
	# 	'mirr_l':   1.3159230165124825e-06, 
	# 	'mirr_ld':  3.7578989166427548e-06, 
	# 	'mirr_w':   9.2965037986324090e-05, 
	# 	'mirr_wd':  2.7411895892890841e-05, 
	# 	'mirr_wo':  2.9098022016059564e-05, 
	# 	'out_l':    1.0602587067858092e-06, 
	# 	'out_w':    9.4171841547603952e-06, 
	# 	'r_out':    2.5441327864505354e+04,
	# }
	
	# Create corner with the Monte Carlo model
	corners={
		'mc': {
			'params': {}, 
			'modules': [ 'mc' ]
		}
	}
	
	# Remove transient analysis measures
	for name in ['tsetup', 'tsetdn', 'slewup', 'slewdn', 'overshup', 'overshdn' ]:
		del measures[name]
		
	# Worst case performances (skip area)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# CBD settings
	initialCbdOptions={ 
		'debug': 1, 'method': 'global', 'stepTol': 1e-5, 
		'norms': { 'area': 100e-12, 'vgs_drv': 1e-3, 'vds_drv':1e-3 }, 
		'failurePenalty': 1e6, 
		'tradeoffs': 1e-6, 
		'stopWhenAllSatisfied': True, 
	}
	
	# CBD settings for second and later passes
	cbdOptions={}
	cbdOptions.update(initialCbdOptions)
	# cbdOptions['method']='local'
	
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
		initialCbdOptions=initialCbdOptions, 
		# First pass optiomation
		firstPassCbdOptions=initialCbdOptions, 
		# Main optimization
		cbdOptions=cbdOptions, 
		# Worst-case analysis
		wcOptions=wcOptions, 
		debug=2, spawnerLevel=1
	)
	atDesign, agg, wc, anCount = yt()
	print(formatParameters(atDesign))
	print(wc.formatResults())
	if agg is not None:
		print(agg.formatResults())
	print(anCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
