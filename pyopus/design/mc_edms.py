"""
.. inheritance-diagram:: pyopus.design.mc
    :parts: 1

**Monte Carlo analysis (PyOPUS subsystem name: MC)**

Estimates yield taking into account operating and statistical parameters. 
Statistical parameters are assumed to be independent with zero mean and 
variance one. 
""" 

from wc import WorstCase
from ..evaluator.performance import updateAnalysisCount
from ..parallel.jobdispatch import JobDispatcher
from ..evaluator.auxfunc import paramDict, paramList
from ..misc.debug import DbgMsgOut, DbgMsg
import numpy as np

__all__ = [ 'MonteCarlo' ] 

	
class MonteCarlo(JobDispatcher):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams={}, variables={}, debug=0, 
		nSamples=1000, storeStatSamples=False, storeOpParams=False, 
		storeWcEvals=False, wcOptions={}, 
		vm=None, maxSlaves=None, minSlaves=0
	):
		"""
		See :class:`PerformanceEvaluator` for details on *heads*, 
		*analyses*, *measures*, and *variables*. 
		
		Statistical parameters and operating parameters are given by 
		dictionaries *statParamDesc* and *opParamDesc*. These 
		dictionaries have parameter name for key and parameter 
		property dictionary with *lo* and *hi* specifying the lower 
		and the upper bound. The nominal value is given by the 
		``init`` member. 
		
		Fixed parameters are given by *fixedParams* - a dictionary 
		with parameter name for key and parameter value for value. 
		Alternatively the value can be a dictionary in which case the 
		``init`` member specifies the parameter value. 
		
		If *fixedParams* is a list the members of this list must be 
		dictionaries describing parameters. The set of fixed parameters 
		is obtained by merging the information from these dictionaries. 
		
		*nSamples* is the number of Monte Carlo samples. 
		
		*storeStatSamples* turns on storing of the vector of statistical 
		parameters in the *statSamples* member. Parameters are ordered 
		according to the *statNames* list. 
		
		*storeOpParams* turns on storing of the worst operating 
		parameters in the results structure. 
		
		*storeWcEvals* turns on storing the number of performance 
		measure evaluations in the results structure. 
		
		*wcOptions* are passed to the worst case analysis. 
		
		
		This is a callable object with at most one argument. If given 
		the argument is a list of entries. Every entry is 
		
		* a tuple of the form (name,type), where name is the measure name
		  and type is ``lower`` or ``upper``
		* a string specifying the measure name. In this case the type 
		  of computed Monte-Carlo across the operating parameters is 
		  given by the presence of the ``lower`` and the ``upper`` 
		  entries in the measure's description. A separate yield is 
		  computer for ``lower`` and ``upper1``. 
		
		If no argument is specified, all yields corresponding to 
		lower/upper bounds of all *measures* are computed. 
		
		
		The results are returned as a dictionary. The key is a pair of 
		the form (name,type). A member is a dictionary with the 
		following members:
		
		* ``samples`` - a vector of peformance measure values
		* ``op`` - 2-dimensional array with worst operating 
		  parameter values. First index is the sample index. Second 
		  index is the parameter index. The parameters are ordered 
		  according to the *opNames* member of the object. 
		* ``evals`` - array with the number of performance measure 
		  evaluations corresponding to individual samples.  
		* ``feasible`` - number of feasible values
		* ``failed`` - number of failed samples
		* ``yield`` - yield
		
		Objects of this type store the number of analyses performed 
		during the last call to the object in the *analysisCount* 
		member. 
		"""
		JobDispatcher.__init__(self, vm=vm, maxSlaves=maxSlaves, minSlaves=minSlaves, debug=0)
		
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.variables=variables
		self.statParamDesc=statParamDesc
		self.opParamDesc=opParamDesc
		self.debug=debug
		self.nSamples=nSamples
		self.storeStatSamples=storeStatSamples
		self.storeOpParams=storeOpParams
		self.storeWcEvals=storeWcEvals
		self.wcOptions=wcOptions
		
		# Process fixed parameters
		self.fixedParams={}
		if fixedParams is not None:
			if type(fixedParams) is list or type(fixedParams) is tuple:
				lst=fixedParams
			else:
				lst=[fixedParams]
			for entry in lst:
				nameList=entry.keys()
				if len(nameList)>0 and type(entry[nameList[0]]) is dict:
					# Extract init
					self.fixedParams.update(
						paramDict(
							listParamDesc(entry, nameList, 'init'), 
							nameList
						)
					)
				else:
					self.fixedParams.update(entry)
		
		# Parameter names and counts
		self.opNames=self.opParamDesc.keys()
		self.opNames.sort()
		self.nOp=len(self.opNames)
		self.statNames=self.statParamDesc.keys()
		self.statNames.sort()
		self.nStat=len(self.statNames)
		
		# Random generator
		self.gen=None
		
	def reset(self):
		self.gen=np.random.RandomState(0)
		self.sampleCount=0
		if self.storeStatSamples:
			self.statSamples=np.zeros((self.nSamples, self.nStat))
		self.results={}
		self.analysisCount={}
		
	# Job management for parallel computation
	def nextJob(self):
		if self.sampleCount>=self.nSamples:
			return None
		
		# Generate a random vector
		xs=self.gen.normal(size=self.nStat)
		if self.storeStatSamples:
			self.statSamples[self.sampleCount,:]=xs[:]
		
		self.sampleCount+=1
		
		return (self.sampleCount-1, xs)
		
	def processJob(self, descriptor):
		index, atStatx = descriptor
		
		if self.debug:
			DbgMsgOut("MC", "Evaluating sample #%d" % (index+1))
		
		return self.compute(atStatx)
	
	def processResult(self, descriptor, result):
		index, atStatx = descriptor
		
		if self.debug:
			DbgMsgOut("MC", "Sample #%d evaluated" % (index+1))
		
		# Go through worst case results
		wcResult, analysisCount = result
		updateAnalysisCount(self.analysisCount, analysisCount)
		for res in wcResult:
			key=(res['name'], res['type'])
			
			# Construct performance measure vector if needed
			if key not in self.results:
				self.results[key]={
					'samples': np.zeros(self.nSamples)
				}
			
			# Store op parameter values
			if self.storeOpParams and self.nOp>0:
				if 'op' not in self.results[key]:
					self.results[key]['op']=np.zeros((self.nSamples, self.nOp))
				self.results[key]['op'][index][:]=np.array(paramList(res['op'], self.opNames))[:]
			
			# Store wc evaluations
			if self.storeWcEvals: 
				if 'evals' not in self.results[key]:
					self.results[key]['evals']=np.zeros(self.nSamples)
				self.results[key]['evals'][index]=res['evals']
				
			# Get WC
			self.results[key]['samples'][index]=res['wc'] if res['wc'] is not None else np.NaN
	
	# Postprocess the results
	def postProcess(self):
		# Cumulative check
		cumulativeCheck=None
		
		# Go through all collected results
		for key,resDict in self.results.iteritems():
			mcName, mcType = key
			vec=resDict["samples"]
			
			# Test condition
			if mcType in self.measures[mcName]:
				if self.debug:
					DbgMsgOut("MC", "Postprocessing %s" % str(key))
				
				if mcType=="lower":
					check=(vec>=self.measures[mcName][mcType])
				else:
					check=(vec<=self.measures[mcName][mcType])
			else:
				# No condition specified, skip
				if self.debug:
					DbgMsgOut("MC", "Skipped postprocessing of %s" % str(key))
				continue
			
			# Treat NaN as failed
			nanCheck=np.isnan(check)
			check=((~nanCheck) & check)
			
			# Count
			nSuccess=check.sum()
			self.results[key]['feasible']=nSuccess
			self.results[key]['failed']=nanCheck.sum()
			
			# Yield
			self.results[key]['yield']=nSuccess*1.0/self.nSamples
			
			# Update cumulative check
			if cumulativeCheck is None:
				cumulativeCheck=check
			else:
				cumulativeCheck=cumulativeCheck & check
		
		# Total yield
		self.totalCheck=cumulativeCheck
		self.totalYield=cumulativeCheck.sum()*1.0/self.nSamples
		
		return self.totalYield
	
	def __call__(self, mcSpecs=None):
		self.mcSpecs=mcSpecs
		if self.mcSpecs is None:
			self.mcSpecs=self.measures.keys()
		self.run()
		if self.debug>1:
			DbgMsgOut("MC", "Analysis count: %s" % str(self.analysisCount))
			DbgMsgOut("MC", "Results:")
			DbgMsgOut("MC", self.formatResults())
		return self.results
	
	# Evaluate a single point
	def compute(self, atStatx):
		# Construct a dictionary of statistical parameters
		fixedParams=paramDict(atStatx, self.statNames)
		
		# Merge with fixed parameters
		fixedParams.update(self.fixedParams)
		
		# Prepare options for worst case analysis
		wcOptions={}
		wcOptions.update(self.wcOptions)
		
		# Worst case analysis across op parameters
		wc=WorstCase(
			self.heads, self.analyses, self.measures, 
			statParamDesc={}, opParamDesc=self.opParamDesc, 
			fixedParams=fixedParams, variables=self.variables, 
			**wcOptions
		)
		results=wc(self.mcSpecs)
		
		return results, wc.analysisCount
	
	def formatResults(self, nMeasureName=10, nResult=14, nPrec=5, nSamplePrec=4):
		"""
		Formats the results as a string. 
		
		*nMeasureName* specifies the formatting width for the 
		performance measure name. 
		
		*nResult* and *nPrec* specify the formatting width and the 
		number of significant digits for the performance measure 
		values. 
		
		*nSamplePrec* specifies the 
		"""
		txt=""
		
		specs=[]
		for spec in self.mcSpecs:
			if type(spec) is tuple:
				specs.append(spec)
			else:
				if (spec, "upper") in self.results and "yield" in self.results[(spec,"upper")]:
					specs.append((spec,"upper"))
				if (spec, "lower") in self.results and "yield" in self.results[(spec,"lower")]:
					specs.append((spec,"lower"))
		for spec in specs:
			mcName, mcType = spec
			txt+="%*s" % (nMeasureName, mcName)
			txt+=" < " if mcType=="upper" else " > "
			txt+="%*.*e" % (nResult, nPrec, self.measures[mcName][mcType])
			txt+=" yield=%*.*e" % (nResult, nPrec, self.results[spec]["yield"])
			txt+=" = 1-%*.*e" % (nResult, nPrec, (1.0-self.results[spec]["yield"]))
			txt+=" feasible=%*d" % (nSamplePrec, self.results[spec]["feasible"])
			txt+=" failed=%*d" % (nSamplePrec, self.results[spec]["failed"])
			txt+="\n"
		
		txt+="\ntotal yield=%*.*e" % (nResult, nPrec, self.totalYield)
		txt+=" = 1-%*.*e" % (nResult, nPrec, (1.0-self.totalYield))
		txt+="\n"
		
		return txt
	