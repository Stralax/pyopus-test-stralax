# Monte Carlo verification of yiled

from definitions import *
from pyopus.design.mc import MonteCarlo
from pyopus.design.wc import WorstCase
from pyopus.design.wcd import WorstCaseDistance
from pyopus.evaluator.aggregate import formatParameters
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS
import sys

# Script arguments 
#   noop computes worst case without operating parameters (assumed initial)


# TODO: throw out ph slope from yt, wc, wcd; keep in cbd

if __name__=='__main__':
	# Result of yield targeting
	atDesign={
		#'c_out':    5.878921e-12,
		#'diff_l':   3.303722e-06,
		#'diff_w':   4.213081e-05,
		#'load_l':   2.738099e-06,
		#'load_w':   5.381707e-05,
		#'mirr_l':   2.688886e-06,
		#'mirr_ld':  3.504204e-06,
		#'mirr_w':   6.747047e-05,
		#'mirr_wd':  1.131046e-05,
		#'mirr_wo':  8.230304e-05,
		#'out_l':    2.409226e-07,
		#'out_w':    6.642604e-05,
		#'r_out':    2.663909e+04,
		
		'c_out':   6.400797e-12,
		'diff_l':  2.221779e-06,
		'diff_w':  3.537441e-05,
		'load_l':  2.738756e-06,
		'load_w':  8.889633e-05,
		'mirr_l':  1.482006e-06,
		'mirr_ld': 3.863808e-06,
		'mirr_w':  8.247913e-05,
		'mirr_wd': 2.789902e-05,
		'mirr_wo': 3.615814e-05,
		'out_l':   2.900445e-07,
		'out_w':   6.243379e-05,
		'r_out':   1.602595e+04,
	}
	
	# Worst case performances (skip area, transistor op conditions, and auxiliary measures)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
	wcList.remove('vgs_drv')
	wcList.remove('vds_drv')
	wcList.remove('gain_com')
	wcList.remove('gain_vdd')
	wcList.remove('gain_vss')
	wcList.remove('ph_slope')
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))

	# Set up a corner
	corners={
		'mc': {
			'params': {}, 
			'modules': [ 'mc' ]
		},
	}

	if len(sys.argv)>1 and sys.argv[1]=="noop":
		# No operating parameters
		corners['mc']['params'].update({
			name: v['init'] for name, v in opParams.items()
		})
		opParams = {}
	
	# Verify yield with Monte-Carlo 
	mc=MonteCarlo(
		heads, analyses, measures, corners, 
		statParams, opParams, atDesign, 
		variables=variables, debug=2, 
		nSamples=1000, # 0, 
		spawnerLevel=1, 
		wcOptions={'evaluatorOptions': {'debug': 0}}
	)
	results, anCount = mc(wcList)
	print(mc.formatResults())
	print(anCount)
	
	# Verify yield with worst case distances
	# wcd=WorstCaseDistance(
	# 	heads, analyses, measures, statParams, opParams, variables=variables, 
	# 	fixedParams=atDesign, 
	# 	debug=1, 
	# 	spawnerLevel=1
	# )
	# res, anCount = wcd(wcList)
	# print(wcd.formatResults())
	# print(anCount)
	
	# Verify yield with worst case analysis
	#wc=WorstCase(
	#	heads, analyses, measures, statParams, opParams, variables=variables, 
	#	fixedParams=atDesign, beta=3.0, 
	#	debug=1, 
	#	spawnerLevel=1
	#)
	#res, anCount = wc(wcList)
	#print(wc.formatResults())
	#print(anCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
