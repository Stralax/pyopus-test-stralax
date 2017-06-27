# Sizing across corners

from definitions import *
from pyopus.evaluator.auxfunc import listParamDesc, paramDict
from pyopus.design.cbd import CornerBasedDesign, generateCorners
from pyopus.evaluator.aggregate import formatParameters
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS
import numpy as np


if __name__=='__main__':
	# Prepare statistical parameters dictionary with nominal values (0)
	nominalStat=paramDict(np.zeros(len(statParams)), list(statParams.keys()))
	
	# Prepare nominal design parameters dictionaries
	names=list(designParams.keys())
	nominalDesign=paramDict(listParamDesc(designParams, names, "init"), names)
	loDesign=paramDict(listParamDesc(designParams, names, "lo"), names)
	
	# Prepare one corner, module 'tm', nominal op parameters
	corners, names = generateCorners(
		specs=[
			(
				'model', 'mos', 
				['tm', 'wp', 'ws', 'wo', 'wz'], 
				['tm', 'wp', 'ws', 'wo', 'wz']
			), 
			(
				'param', 'vdd', 
				[1.7, 1.8, 2.0], 
				['vl', 'vn', 'vh'], 
			), 
			(
				'param', 'temperature', 
				[0.0, 25.0, 100.0], 
				['tl', 'tn', 'th'], 
			), 
			
		], 
		heads=[ 'opus' ], 
	)
	# Add nominal corner
	nominalCorner={
		'nom': {
			'heads': [ 'opus' ], 
			'modules': [ 'tm' ], 
			'params': {
				'vdd': 1.8, 
				'temperature': 25
			}, 
		}
	}
	corners.update(nominalCorner)
	
	# Are should be evauated only in corner 'nom'
	measures['area']['corners']=[ 'nom' ]
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}, persistentStorage=False))
	
	# Design it, nominal statistical parameters are treated as fixed parameters
	cbd=CornerBasedDesign(
		designParams, heads, analyses, measures, corners, 
		fixedParams=[nominalStat], variables=variables, norms={ 'area': 100e-12 }, 
		# tradeoff=1e-6, 
		# stepTol=1e-4, 
		initial=loDesign, 
		method='global', 
		incrementalCorners=True, 
		evaluatorOptions={'debug': 0}, 
		debug=1
	)
	atDesign, aggregator, analysisCount = cbd()
	print(formatParameters(atDesign))
	print(aggregator.formatResults())
	
	# Finalize cOS parallel environment
	cOS.finalize()
	