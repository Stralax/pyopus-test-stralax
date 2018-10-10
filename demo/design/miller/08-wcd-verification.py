# Worst case distance

from definitions import *
from pyopus.design.wcd import WorstCaseDistance
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	atDesign={
		# Result of yield targeting starting from result of design across corners
		'c_out':    4.2908805139268511e-13,
		'diff_l':   2.5196750544168627e-06,
		'diff_w':   3.0678217138148228e-05,
		'load_l':   3.9999991104935485e-06,
		'load_w':   4.1773817698265572e-05,
		'mirr_l':   5.6355392607953051e-07,
		'mirr_ld':  2.2216428040807886e-06,
		'mirr_w':   8.1152346573624981e-05,
		'mirr_wd':  1.7629003875278926e-05,
		'mirr_wo':  7.1662678649582148e-05,
		'out_l':    3.7754870350545849e-07,
		'out_w':    8.9634957683940210e-05,
		'r_out':    1.4460235335701002e+04,
	}
	
	# Create corner with the Monte Carlo model
	corners={
		'mc': {
			'params': {}, 
			'modules': [ 'mc' ]
		}
	}
		
	# Worst case performances (skip area)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
		
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# 3-sigma worst case
	wc=WorstCaseDistance(
		heads, analyses, measures, corners, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		stepTol=0.01,  # Try 0.0001
		sigmaBox=10, 
		debug=2, 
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

# Result (starting with result of design across corners)
#       cmrr >    9.00000e+01 wc=   9.00021e+01 wcd=   2.73272e+00 neval= 439 2 OK
#       gain >    6.00000e+01 wc=   5.97250e+01 wcd=   1.36640e+01 neval= 372 3 OK
#       isup <    1.00000e-03 wc=   3.61729e-04 wcd=   1.86168e+01 neval= 276 1 SENS+
#   overshdn <    1.00000e-01 wc=   3.34403e-01 wcd=  -2.99312e+01 neval= 351 4 OUTSIDE-
#   overshup <    1.00000e-01 wc=   2.96347e-01 wcd=  -3.09271e+01 neval= 336 2 OUTSIDE-
#         pm >    5.00000e+01 wc=   4.99936e+01 wcd=   1.57980e+01 neval= 673 3 OK
#   psrr_vdd >    6.00000e+01 wc=   7.76239e+01 wcd=   3.32262e+01 neval= 254 2 OUTSIDE+
#   psrr_vss >    6.00000e+01 wc=   6.00000e+01 wcd=   1.18831e+01 neval= 809 4 OK
#     slewdn >    2.00000e+06 wc=   4.47028e+06 wcd=   2.12249e+01 neval= 289 1 OUTSIDE+
#     slewup >    2.00000e+06 wc=   3.04571e+06 wcd=   2.10188e+01 neval= 199 2 OUTSIDE+
#      swing >    1.00000e+00 wc=   1.00000e+00 wcd=   1.29243e+01 neval= 400 2 OK
#     tsetdn <    1.00000e-06 wc=   1.32389e-06 wcd=  -2.16379e+01 neval= 222 2 OUTSIDE-
#     tsetup <    1.00000e-06 wc=   1.37543e-06 wcd=  -2.26096e+01 neval= 411 2 OUTSIDE-
#       ugbw >    1.00000e+07 wc=   1.00022e+07 wcd=   5.01063e+00 neval= 131 1 OK
# vds_drv[0] >    0.00000e+00 wc=   9.26859e-05 wcd=   1.56826e+01 neval= 136 1 OK
# vds_drv[1] >    0.00000e+00 wc=  -3.95074e-04 wcd=   1.51557e+01 neval= 127 1 OK
# vds_drv[2] >    0.00000e+00 wc=   1.08464e-01 wcd=   1.00000e+01 neval= 117 1 OUTSIDE+
# vds_drv[3] >    0.00000e+00 wc=  -6.14307e-09 wcd=   8.06913e+00 neval= 171 2 OK
# vds_drv[4] >    0.00000e+00 wc=   7.11013e-01 wcd=   2.49357e+01 neval= 235 2 SENS+
# vds_drv[5] >    0.00000e+00 wc=   7.32822e-02 wcd=   1.00000e+01 neval= 111 1 OUTSIDE+
# vds_drv[6] >    0.00000e+00 wc=   9.40030e-02 wcd=   1.00000e+01 neval= 111 1 OUTSIDE+
# vds_drv[7] >    0.00000e+00 wc=   5.44395e-01 wcd=   1.70619e+01 neval= 225 1 SENS+
# vgs_drv[0] >    0.00000e+00 wc=  -3.41503e-07 wcd=   1.52398e+01 neval= 195 2 OK
# vgs_drv[1] >    0.00000e+00 wc=  -8.75411e-13 wcd=   1.52646e+01 neval= 146 1 OK
# vgs_drv[2] >    0.00000e+00 wc=  -8.71336e-06 wcd=   1.01249e+01 neval= 120 1 OK
# vgs_drv[3] >    0.00000e+00 wc=   9.24696e-02 wcd=   1.78964e+01 neval= 177 1 SENS+
# vgs_drv[4] >    0.00000e+00 wc=  -5.85705e-11 wcd=   8.72595e+00 neval= 126 1 OK
# vgs_drv[5] >    0.00000e+00 wc=   1.07560e-01 wcd=   1.84898e+01 neval= 146 1 OUTSIDE+
# vgs_drv[6] >    0.00000e+00 wc=   1.07560e-01 wcd=   1.84898e+01 neval= 147 1 OUTSIDE+
# vgs_drv[7] >    0.00000e+00 wc=   9.89273e-02 wcd=   1.99962e+01 neval= 316 2 OUTSIDE+

