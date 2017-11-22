# Test performance evaluator

from definitions import *
from pyopus.evaluator.auxfunc import listParamDesc, paramDict
from pyopus.evaluator.performance import PerformanceEvaluator
# If MPI is imported an application not using MPI will behave correctly
# (i.e. only slot 0 will run the program) even when started with mpirun/mpiexec
from pyopus.parallel.mpi import MPI
from pyopus.parallel.cooperative import cOS
import numpy as np
from pprint import pprint

# TODO: fails if MPI is supported and PARALLEL_MIRRORED_STORAGE is not defined

if __name__=='__main__':
	# Prepare statistical parameters dictionary with nominal values (0)
	nominalStat=paramDict(np.zeros(len(statParams)), list(statParams.keys()))
	
	# Prepare operating parameters dictionary with nominal values
	names=list(opParams.keys())
	nominalOp=paramDict(listParamDesc(opParams, names, "init"), names)
	
	# Prepare nominal design parameters dictionaries
	names=list(designParams.keys())
	nominalDesign=paramDict(listParamDesc(designParams, names, "init"), names)
	
	# Prepare one corner, module 'tm', nominal op parameters
	corners={
		'nom': {
			'heads': [ 'opus' ], 
			'params': nominalOp, 
			'modules': ['tm']
		}
	}
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# Measures have no corners listed - they are evaluated across all specified corners
	# Temporary result files are stored in system TMP folder (resultsFolder=None)
	pe=PerformanceEvaluator(
		heads, analyses, measures, corners, variables=variables, 
		storeResults=True, resultsFolder=None, resultsPrefix="restemp_", 
		debug=2
	)
	results, anCount = pe([nominalDesign, nominalStat])
	print(pe.formatResults(nMeasureName=10, nCornerName=15))
	
	# Print the temporary pickled result files across hosts
	# Dictionary key is (host, (corner, analysis))
	print("\nResult files across hosts")
	pprint(pe.resFiles)
	
	s=set()
	for h, k in pe.resFiles.keys():
		s.add(h)
	print("Set of hosts where results are stored:", s)
	
	# Move temporary pickled result files to the host where pe() was called
	files={}
	files=pe.collectResultFiles(destination=".", prefix="res_", move=True)
	# pe.deleteResultFiles()
	
	# Print names of pickled result files on the host where pe() was called
	# Dictionary key is (corner, analysis)
	print("\nCollected result files")
	pprint(files)
	
	# Cleanup temporary files
	pe.finalize()
	
	# Finalize cOS parallel environment
	cOS.finalize()
	
