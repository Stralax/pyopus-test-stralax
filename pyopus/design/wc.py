"""
.. inheritance-diagram:: pyopus.design.wc
    :parts: 1

**Worst case analysis (PyOPUS subsystem name: WC)**

Computes the worst case performance of a circuit. Statistical parameters are 
assumed to be independent with zero mean and standard deviation equal to 1. 
""" 

from ..optimizer import optimizerClass
from ..optimizer.ppe import GenPointSet
from ..optimizer.base import Plugin, Reporter
from ..misc.debug import DbgMsgOut, DbgMsg
from evaluate import Evaluator
from sensitivity import Sensitivity
from ..evaluator.performance import PerformanceEvaluator
from ..evaluator.auxfunc import listParamDesc, paramDict
import numpy as np


__all__ = [ 'WorstCase' ] 

class StatConstr(object):
	def __init__(self, n, beta):
		"""
		Constraint on statistical parameter distance (below beta). 
		
		First *n* parameters are statistical parameters. 
		"""
		self.n=n 
		self.beta=beta
		
	def __call__(self, x):
		return np.array([(x[:self.n]**2).sum()-self.beta**2])

class Function(object):
	def __init__(self, paramNames, evaluator, name, norm=1.0, failedValue=1e6, maximize=False, fixedParams=None):
		"""
		Wrapper for computing the function subject to optimization. 
		
		*paramNames* is the list of parameter names corresponding to 
		vector components. 
		
		*evaluator* is the :class:`Evaluator` object that evaluates 
		the circuit's performance. 
		
		*name* is the name of the performance measure. 
		
		The peformance is normalized by *norm*. 
		
		*failedValue* is the value of the function when evaluation 
		fails. 
		
		If *maximize* is set to ``True`` the negative of the function 
		is computed (used for maximization). 
		
		The fixed parameter values are listed in the *fixedParams* 
		dictionary. 
		"""
		self.paramNames=paramNames
		self.evaluator=evaluator
		self.name=name
		self.norm=norm
		self.failedValue=failedValue
		self.maximize=maximize
		self.fixedParams=fixedParams
		
	def __call__(self, x):
		params={}
		if self.fixedParams is not None:
			params.update(self.fixedParams)
		params.update(paramDict(x, self.paramNames))
		ev=self.evaluator(parameters=params)
		# print ev[self.name]
		if ev[self.name] is None:
			return self.failedValue
		else:
			if self.maximize:
				return -ev[self.name]/self.norm
			else:
				return ev[self.name]/self.norm

class evalCollector(Plugin):
	def __init__(self, evaluator):
		Plugin.__init__(self)
		self.evaluator=evaluator
		self.history=[]
	       
	def __call__(self, x, ft, opt, annotation=None):
		self.history.append(self.evaluator.results)
	
	def reset(self):
		self.history=[]

class WorstCase(object):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, wcNameList=None, debug=0, 
		beta=3.0, opCorners=True, linearWc=True, screening=True, 
		sensOptions={}, screenOptions={}
	):
		"""
		See :class:`Evaluator` for details on *heads*, *analyses*, and 
		*measures*. 
		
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
		
		*wcNameList* specifies the names of the performance measures  
		for which the worst case is to be computed. If it is not 
		specified the worst cases of all performance measures are 
		computed. 
		
		*beta* is the maximad distance from the origin in the space 
		of statistical parameters. 
		
		*opCorners* - evaluate performance at all corners of operating 
		parameters before screening.
		
		If *linearWc* is set to ``True`` the initial point for 
		statistical parameters is chosen using linear worst case 
		analysis. Otherwise the initial point is at the origin. 
		
		If *screening* is set to ``True`` the parameters are screened 
		before the actual worst case computation takes place. 
		
		*sensOptions* specifies the option overrides for the 
		sensitivity analysis. 
		
		*screenOptions* specifies the option overrides for the 
		screening. 
		
		The results are returned as a dictionary with performance 
		measure name posfixed by ``_upper`` or ``_lower`` as key. 
		The values in this doctionaary are dictionaries with the 
		following members:
		
		* ``nominal`` - nominal performance
		* ``screened_stat`` - list of statistical parameters (screened)
		* ``screened_op`` - list of operating parameters (screened)
		* ``linearWc`` - performance at linearized worst case
		* ``wc`` - worst case performance
		* ``opParams`` - operating parameter values at worst case
		* ``statParams`` - statistica parameter values at worst case
		* ``evals`` - number of evaluations
		"""
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.statParamDesc=statParamDesc
		self.opParamDesc=opParamDesc
		self.wcNameList=wcNameList
		self.debug=debug
		self.beta=beta
		self.opCorners=opCorners
		self.linearWc=linearWc
		self.screening=screening
		self.sensOptions=sensOptions
		self.screenOptions=screenOptions
		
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
	
	def __call__(self):
		# Go through all measures
		pass
	
	def compute(self, wcName, lower=True):
		# Construct measures structure
		tmpMeasures={
			wcName: {}
		}
		tmpMeasures[wcName].update(self.measures[wcName])
		if lower:
			goal=tmpMeasures[wcName]['lower']
		else:
			goal=tmpMeasures[wcName]['upper']
		# Pull in dependent measures
		if 'depends' in tmpMeasures[wcName]:
			for depName in tmpMeasures[wcName]['depends']:
				tmpMeasures[depName]={}
				tmpMeasures[depName].update(self.measures[depName])
		
		# Construct evaluator
		ev=Evaluator(self.heads, self.analyses, self.measures, debug=self.debug)
		
		
		# Evaluate nominal performance - to be removed
		# nomPerf=ev(parameters=[self.statParamDesc, self.opParamDesc, self.fixedParams])[wcName]
		# print "nom", nomPerf
		
		nevals=0
		
		# Initial point for operating parameters
		opNames=self.opParamDesc.keys()
		opList=listParamDesc(self.opParamDesc, opNames)
		fixedParams={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Set statistical parameters to 0
		fixedParams.update(
			paramDict(np.zeros(len(self.statParamDesc)), self.statParamDesc.keys())
		)
		if self.opCorners:
			# Exhaustive corner search
			pset=np.zeros((2**len(opNames)+1,len(opNames)))
			for ii in range(2**len(opNames)):
				# Convert integer to binary representation
				for jj in range(len(opNames)):
					if ii&(2**jj):
						# Hi value
						pset[ii][jj]=opList["hi"][jj]
					else:
						# Lo value
						pset[ii][jj]=opList["lo"][jj]
		else:
			# Nominal only
			pset=np.zeros((1,len(opNames)))
		
		# Add nominal
		pset[-1][:]=np.array(opList["init"])
		# print pset
			
		# Prepare function
		fun=Function(opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
		
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(fun, [GenPointSet(pset)])
		collector=evalCollector(ev)
		opt.installPlugin(collector)
		opt.reset(opList["init"])
		opt.run()
		
		nevals+=opt.niter
		
		# Extract nominal 
		nomPerf=collector.history[-1][wcName]
		
		# Extract worst op parameters
		worstOp=opt.x
		
		#print "nom", nomPerf
		#print "worst op", worstOp
		
		
		# Screening
		statNames=self.statParamDesc.keys()
		statList=listParamDesc(self.statParamDesc, statNames)
		nStat=len(self.statParamDesc)
		
		# Sensitivity computation
		if self.screening or self.linearWc:
			sensDefaults={
				"diffType": 1, 
				"relPerturb": 0.01
			}
			sensDefaults.update(self.sensOptions)
			sens=Sensitivity(
				ev, self.statParamDesc, statNames, fixedParams=[self.opParamDesc, self.fixedParams], debug=self.debug, 
				**sensDefaults
			)
			propDiff,delta=sens(np.zeros(nStat))
			propDiff=propDiff[wcName]
			nevals+=sens.neval
		
		# Screen
		if self.screening:
			# Build list of names
			screenDefaults={}
			screenDefaults.update(self.screenOptions)
			ilist=sens.screen(**screenDefaults)
			inStatNdx=ilist[wcName]["in"]
			outStatNdx=ilist[wcName]["out"]	
		else:
			inStatNdx=np.arange(len(statNames))
			outStatNdx=np.array([])
		
		# Compute linear worst case for statistical parameters, use it as initial point
		if self.linearWc:
			sens=(propDiff/delta)[inStatNdx]
			# Multiply linear worst case by 0.9999 to make sure it is feasible
			iniStat=self.beta*sens/(sens**2).sum()**0.5
			if lower:
				iniStat=-iniStat	
		else:
			iniStat=np.zeros(len(inStatNdx))
			
		# Prepare fixed parameters
		fixedParameter={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Set removed statistical parameters
		fixedParams.update(
			paramDict(np.zeros(nStat), statNames, outStatNdx)
		)
		
		# Prepare optimization parameters
		paramNames=[]
		screenedStatNames=[]
		nScrStat=len(inStatNdx)
		for ii in inStatNdx:
			paramNames.append(statNames[ii])
			screenedStatNames.append(statNames[ii])
		paramNames=paramNames+opNames
		paramLo=listParamDesc(self.statParamDesc, statNames, "lo", inStatNdx)
		paramLo=np.array(paramLo+listParamDesc(self.opParamDesc, opNames, "lo"))
		paramHi=listParamDesc(self.statParamDesc, statNames, "hi", inStatNdx)
		paramHi=np.array(paramHi+listParamDesc(self.opParamDesc, opNames, "hi"))
		paramIni=np.hstack((
			iniStat,
			np.array(listParamDesc(self.opParamDesc, opNames, "init"))
		))
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/4
		# Update scaling for statistical parameters
		scale[:nScrStat]=self.beta/2
		
		# print paramNames
		# print paramLo
		# print paramHi
		# print paramIni
		
		# Function
		norm=np.abs(nomPerf)
		if norm==0.0:
			norm=1.0
		fun=Function(paramNames, ev, wcName, norm, maximize=not lower, fixedParams=fixedParams)
		
		# Constraint
		con=StatConstr(nScrStat, self.beta)
		
		# Prepare optimizer
		opt=optimizerClass("QPMADS")(
			fun, paramLo, paramHi, 
			constraints=con, clo=np.array([-np.inf]), chi=np.array([0.0]), 
			stepBase=4, meshBase=16, maxStep=1.0, stopStep=0.02, scaling=scale, model=True, 
			roundOnFinestMeshEntry=True, # Not default
			HinitialDiag=0.0, # Not default
			boundSnap=True, 
			boundSlide=True, # Not default
			rhoNeg=1.0, 
			modelSearchStepLimit=1, # 8, 
			modelSearchShrinkFactor=2.0, 
			protoset=0, # minimal=0, maximal=1
			rounding=0, modelOrdering=True, 
			debug=self.debug, maxiter=None, hmax=1.0, 
			# linearUpdate=True, simplicalUpdate=True, powellUpdate=False
			linearUpdate=False, simplicalUpdate=False, powellUpdate=True, 
			secondOrderCorrection=True
		)
		collector.reset()
		# Install reporter plugin
		opt.installPlugin(Reporter())
		opt.installPlugin(collector)
		opt.reset(paramIni)
		opt.run()
		
		# Extract statisticsl parameters
		solStat=paramDict(np.zeros(nStat), statNames)
		solStat.update(
			paramDict(opt.x[:nScrStat], screenedStatNames)
		)
		
		# Extract operating parameters
		solOp=paramDict(opt.x[nScrStat:], opNames)
		
		# Extract worst case 
		it=opt.bestIter
		worstPerf=collector.history[it-1][wcName]
		linPerf=collector.history[0][wcName]
		nevals+=opt.niter
		
		# TODO: names in dict, debug mode, loop through measures, printout
		result={
			'nominal': nomPerf, 
			'linear_wc': linPerf, 
			'worst': worstPerf, 
			'evals': nevals, 
			'stat': solStat, 
			'op': solOp
			
		}
		
		return result
	