# Worst case distance

from definitions import *
from pyopus.design.wcd import WorstCaseDistance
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

# Result	
#       cmrr >    9.00000e+01 wc=   8.84199e+01 wcd=   1.63763e+00 neval= 476 2 OK
#       gain >    6.00000e+01 wc=   5.99994e+01 wcd=   4.88391e+00 neval= 163 1 OK
#       isup <    1.00000e-03 wc=   2.99142e-04 wcd=   2.23180e+01 neval= 182 1 SENS+
#   overshdn <    1.00000e-01 wc=   2.94300e-04 wcd=   1.24431e+01 neval= 284 2 SENS+
#   overshup <    1.00000e-01 wc=   2.16080e-02 wcd=   2.27121e+01 neval= 275 2 OUTSIDE+
#         pm >    5.00000e+01 wc=   7.06340e+01 wcd=   2.23051e+01 neval= 233 2 OUTSIDE+
#   psrr_vdd >    6.00000e+01 wc=   6.00016e+01 wcd=   1.04089e+01 neval= 210 1 SENS+
#   psrr_vss >    6.00000e+01 wc=   6.01161e+01 wcd=   7.42576e+00 neval= 295 2 OK
#     slewdn >    2.00000e+06 wc=   1.99998e+06 wcd=   5.92481e+00 neval= 138 1 OK
#     slewup >    2.00000e+06 wc=   2.00001e+06 wcd=   4.89800e+00 neval= 187 1 OK
#      swing >    1.00000e+00 wc=   1.00002e+00 wcd=   1.24763e+01 neval= 343 1 SENS+
#     tsetdn <    1.00000e-06 wc=   6.82551e-07 wcd=   2.96994e+01 neval= 267 1 SENS+
#     tsetup <    1.00000e-06 wc=   1.00009e-06 wcd=   1.83755e+01 neval= 589 2 OK
#       ugbw >    1.00000e+07 wc=   1.00140e+07 wcd=   2.51584e+00 neval= 146 1 OK
# vds_drv[0] >    0.00000e+00 wc=   1.10373e-06 wcd=   1.72266e+01 neval= 167 1 OK
# vds_drv[1] >    0.00000e+00 wc=  -5.83138e-05 wcd=   1.59295e+01 neval= 145 1 OK
# vds_drv[2] >    0.00000e+00 wc=   6.24548e-02 wcd=   1.00000e+01 neval= 125 1 OUTSIDE+
# vds_drv[3] >    0.00000e+00 wc=   9.62151e-05 wcd=   6.80637e+00 neval= 119 1 OK
# vds_drv[4] >    0.00000e+00 wc=   5.91172e-01 wcd=   2.97777e+01 neval= 232 2 SENS+
# vds_drv[5] >    0.00000e+00 wc=   6.24603e-02 wcd=   1.00000e+01 neval= 116 1 OUTSIDE+
# vds_drv[6] >    0.00000e+00 wc=   2.33751e-07 wcd=   6.06809e+00 neval= 129 1 OK
# vds_drv[7] >    0.00000e+00 wc=   6.69083e-01 wcd=   1.91524e+01 neval= 240 1 SENS+
# vgs_drv[0] >    0.00000e+00 wc=   1.00876e-03 wcd=   2.35027e+01 neval= 329 3 OUTSIDE+
# vgs_drv[1] >    0.00000e+00 wc=   5.34997e-03 wcd=   1.62792e+01 neval= 201 2 OUTSIDE+
# vgs_drv[2] >    0.00000e+00 wc=   9.17452e-02 wcd=   1.29526e+01 neval= 139 1 OUTSIDE+
# vgs_drv[3] >    0.00000e+00 wc=   9.37770e-02 wcd=   1.87132e+01 neval= 263 1 OUTSIDE+
# vgs_drv[4] >    0.00000e+00 wc=   8.78819e-02 wcd=   1.51526e+01 neval= 274 2 OUTSIDE+
# vgs_drv[5] >    0.00000e+00 wc=   1.07491e-01 wcd=   1.41441e+01 neval= 170 2 SENS+
# vgs_drv[6] >    0.00000e+00 wc=   1.07542e-01 wcd=   1.41424e+01 neval= 167 2 SENS+
# vgs_drv[7] >    0.00000e+00 wc=   1.80004e-02 wcd=   1.00000e+01 neval= 111 1 OUTSIDE+
