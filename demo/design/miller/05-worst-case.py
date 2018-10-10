# Worst case analysis

from definitions import *
from pyopus.design.wc import WorstCase
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS


if __name__=='__main__':
	atDesign={
		# Result of design across corners
		'c_out':    3.0023247483610095e-12,
		'diff_l':   3.1292083967609905e-06,
		'diff_w':   1.6075178529017624e-05,
		'load_l':   3.9296446571691001e-06,
		'load_w':   2.4673861715111815e-05,
		'mirr_l':   1.5879952035457729e-06,
		'mirr_ld':  3.0136142629975919e-06,
		'mirr_w':   5.3810136843162569e-05,
		'mirr_wd':  6.4461049748054780e-06,
		'mirr_wo':  8.5809410329135556e-05,
		'out_l':    2.0703224876256311e-07,
		'out_w':    5.3458627656377985e-05,
		'r_out':    3.4395302457037928e+04,
		
		# Result of yield targeting
		# 'c_out':    4.5854697493542100e-11,
		# 'diff_l':   1.6901499096791445e-06,
		# 'diff_w':   3.7318635865622598e-05,
		# 'load_l':   2.7049191312869195e-06,
		# 'load_w':   8.7064371632540854e-05,
		# 'mirr_l':   2.6909462124989311e-06,
		# 'mirr_ld':  2.6040492295349756e-06,
		# 'mirr_w':   6.3342905653192730e-05,
		# 'mirr_wd':  1.9304031285395752e-05,
		# 'mirr_wo':  4.5431646364272868e-05,
		# 'out_l':    1.2092765433149033e-06,
		# 'out_w':    2.3303642359546048e-05,
		# 'r_out':    2.0519914012968839e+03,
	}
	
	# Create corner with the Monte Carlo model, defined for all heads
	corners={
		'mc': {
			'params': {}, 
			'modules': [ 'mc' ]
		},
	}
	
	# Worst case performances (skip area)
	wcList=list(measures.keys())
	wcList.sort()
	wcList.remove('area')
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}, debug=0))
	
	# 3-sigma worst case
	wc=WorstCase(
		heads, analyses, measures, corners, statParams, opParams, variables=variables, 
		fixedParams=atDesign, 
		beta=3.0, sigmaBox=10, 
		stepTol=0.01, 
		debug=4, 
		screenOptions={'debug': 1}, 
		spawnerLevel=0
	)
	wcresults, analysisCount = wc(wcList)
	# wcresults, analysisCount = wc(['vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr', 'vgs_drv'])
	# wcresults, analysisCount = wc(['cmrr'])
	
	print(wc.formatResults())
	print(wc.analysisCount)
	
	# Finalize cOS parallel environment
	cOS.finalize()

# Result	
#       cmrr >    8.79270e+01 o goal=   9.00000e+01 d=   2.99559e+00 neval= 373 3 OK
#       gain >    7.06658e+01   goal=   6.00000e+01 d=   3.00000e+00 neval= 122 1 OK
#       isup <    2.75457e-04   goal=   1.00000e-03 d=   3.00000e+00 neval= 115 1 OK
#   overshdn <    2.82146e-04   goal=   1.00000e-01 d=   2.95777e+00 neval= 274 2 OK
#   overshup <    5.95255e-04   goal=   1.00000e-01 d=   2.82991e+00 neval= 392 3 OK
#         pm >    9.95396e+01   goal=   5.00000e+01 d=   3.00000e+00 neval= 185 2 OK
#   psrr_vdd >    7.69887e+01   goal=   6.00000e+01 d=   3.00000e+00 neval= 249 2 OK
#   psrr_vss >    8.14929e+01   goal=   6.00000e+01 d=   2.99210e+00 neval= 423 2 OK
#     slewdn >    2.06531e+06   goal=   2.00000e+06 d=   3.00000e+00 neval= 123 1 OK
#     slewup >    2.03711e+06   goal=   2.00000e+06 d=   3.00000e+00 neval= 115 1 OK
#      swing >    1.27513e+00   goal=   1.00000e+00 d=   3.00000e+00 neval= 124 1 OK
#     tsetdn <    5.07399e-07   goal=   1.00000e-06 d=   3.00000e+00 neval= 201 2 OK
#     tsetup <    4.67823e-07   goal=   1.00000e-06 d=   3.00000e+00 neval= 126 1 OK
#       ugbw >    9.75395e+06 o goal=   1.00000e+07 d=   3.00000e+00 neval= 133 1 OK
# vds_drv[0] >    5.66790e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 119 1 OK
# vds_drv[1] >    4.93471e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 113 1 OK
# vds_drv[2] >    2.49341e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 113 1 OK
# vds_drv[3] >    8.51297e-02   goal=   0.00000e+00 d=   3.00000e+00 neval= 108 1 OK
# vds_drv[4] >    6.73498e-01   goal=   0.00000e+00 d=   2.95035e+00 neval= 239 2 OK
# vds_drv[5] >    2.98249e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 115 1 OK
# vds_drv[6] >    1.03859e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 116 1 OK
# vds_drv[7] >    7.47541e-01   goal=   0.00000e+00 d=   2.98891e+00 neval= 233 2 OK
# vgs_drv[0] >    2.41545e-02   goal=   0.00000e+00 d=   3.00000e+00 neval= 168 2 OK
# vgs_drv[1] >    2.29218e-02   goal=   0.00000e+00 d=   3.00000e+00 neval= 166 2 OK
# vgs_drv[2] >    1.11631e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 121 1 OK
# vgs_drv[3] >    1.25030e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 124 1 OK
# vgs_drv[4] >    1.11561e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 148 1 OK
# vgs_drv[5] >    1.34001e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 108 1 OK
# vgs_drv[6] >    1.34001e-01   goal=   0.00000e+00 d=   3.00000e+00 neval= 108 1 OK
# vgs_drv[7] >    3.84150e-02   goal=   0.00000e+00 d=   3.00000e+00 neval= 113 1 OK

