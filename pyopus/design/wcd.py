"""
.. inheritance-diagram:: pyopus.design.wcd
    :parts: 1

**Worst case distance analysis (PyOPUS subsystem name: WCD)**

Computes the worst case distances circuit's performances. Statistical 
parameters are assumed to be independent with zero mean and standard 
deviation equal to 1. 
""" 

# from qpmads import QPMADS
from ..optimizer.qpmads import QPMADS
from ..optimizer import optimizerClass
from ..optimizer.ppe import GenPointSet
from ..optimizer.base import Plugin, Reporter
from ..misc.debug import DbgMsgOut, DbgMsg
from evaluate import Evaluator
from sensitivity import Sensitivity
from ..evaluator.performance import PerformanceEvaluator
from ..evaluator.auxfunc import listParamDesc, paramDict, paramList, dictParamDesc
from ..parallel.jobdispatch import JobDispatcher
import numpy as np

import matplotlib.pyplot as plt


# TODO: handle negative WCD

__all__ = [ 'WorstCaseDistance' ] 

class PerfFunction(object):
	def __init__(self, paramNames, evaluator, name, goal=0.0, norm=1.0, failedValue=1e6, maximize=False, fixedParams=None):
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
		self.goal=goal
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
				return -(ev[self.name]-self.goal)/self.norm
			else:
				return (ev[self.name]-self.goal)/self.norm
			
class Function(object):
	def __init__(self, n):
		"""
		Function - distance from origin. 
		
		First *n* parameters are statistical parameters. 
		"""
		self.n=n 
		
	def __call__(self, x):
		return np.array((x[:self.n]**2).sum())
	
class Function_gH(object):
	def __init__(self, n):
		"""
		Returns the gradient and the Hessian of the distance from 
		the origin. 
		
		First *n* parameters are statistical parameters. 
		"""
		self.n=n 
	
	def __call__(self, x):
		g=2*x
		g[self.n:]=0.0	# Derivatives wrt operating parameters are 0
		Hdiag=x.copy()
		Hdiag[:self.n]=2.0
		Hdiag[self.n:]=0.0 # Derivatives wrt operating parameters are 0
		
		return g, np.diag(Hdiag)

class Constraint(object):
	def __init__(self, paramNames, evaluator, name, target, norm=1.0, lower=False, fixedParams=None):
		"""
		Wrapper for computing the constraint of the WCD problem. 
		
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
		self.target=target
		self.norm=norm
		self.lower=lower
		self.fixedParams=fixedParams
		
	def __call__(self, x):
		params={}
		if self.fixedParams is not None:
			params.update(self.fixedParams)
		params.update(paramDict(x, self.paramNames))
		ev=self.evaluator(parameters=params)
		perf=ev[self.name]
		
		# print ev[self.name]
		if ev[self.name] is None:
			return self.failedValue
		else:
			if self.lower:
				return np.array([-(perf-self.target)/self.norm])
			else:
				return np.array([(perf-self.target)/self.norm])

class optReporter(Reporter):
	def __init__(self, evaluator, wcName, lower):
		Reporter.__init__(self)
		self.evaluator=evaluator
		self.wcName=wcName
		self.worst=None
		self.hworst=None
		self.lower=lower
		
	def reset(self):
		self.worst=None
		self.hworst=None
		
	def __call__(self, x, ft, opt, annot):
		perf=self.evaluator.results[self.wcName]
		if opt.niter==opt.bestIter:
			self.worst=perf
			if type(ft) is tuple:
				self.hworst=opt.aggregateConstraintViolation(ft[1])
		str="iter=%d perf=%e " % (opt.niter, perf)
		if self.hworst is not None:
			str+=" hworst=%e" % (self.hworst)
		str+=" worst=%e" % (self.worst)
		str+=" "+self.wcName
		if 'step' in opt.__dict__:
			str+=" step=%e" % (opt.step)
		DbgMsgOut("WCD", str)
		
class wcdReporter(Reporter):
	def __init__(self, nsph, evaluator, wcName, goal, lower):
		Reporter.__init__(self)
		self.nsph=nsph
		self.evaluator=evaluator
		self.wcName=wcName
		self.goal=goal
		self.wcd=None
		self.wcdperf=None
		self.hworst=None
		self.lower=lower
		
	def reset(self):
		self.worst=None
		self.hworst=None
		
	def __call__(self, x, ft, opt, annot):
		dist=(x[:self.nsph]**2).sum()**0.5
		perf=self.evaluator.results[self.wcName]
		if type(ft) is tuple:
			h=opt.aggregateConstraintViolation(ft[1])
		else:
			h=None
		if opt.niter==opt.bestIter:
			self.wcd=dist
			self.hworst=h
			self.wcdperf=perf	
		str="iter=%d dist=%.4f h=%e h_worst=%e wcd=%.4f" % (opt.niter, dist, h, self.hworst, self.wcd)
		if 'step' in opt.__dict__:
			str+=" step=%e" % (opt.step)
		str+=" "+self.wcName
		DbgMsgOut("WCD", str)
		
class evalCollector(Plugin):
	"""
	Collects the values of the performance across iterations. 
	
	The values are stored in the ``history`` member. 
	"""
	def __init__(self, evaluator, wcName):
		Plugin.__init__(self)
		self.evaluator=evaluator
		self.wcName=wcName
		self.history=[]
	       
	def __call__(self, x, ft, opt, annotation=None):
		self.history.append(self.evaluator.results[self.wcName])
	
	def reset(self):
		self.history=[]

class WorstCaseDistance(JobDispatcher):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, debug=0, 
		linearWc=True, screening=True, 
		evaluatorOptions={}, ppeOptions={}, sensOptions={}, screenOptions={}, 
		opOptimizerOptions={}, optimizerOptions={}, 
		vm=None, maxSlaves=None, minSlaves=0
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
		
		If *linearWc* is set to ``True`` the initial point for 
		statistical parameters is chosen using linear worst case 
		analysis. Otherwise the initial point is at the origin. 
		
		If *screening* is set to ``True`` the parameters are screened 
		before the actual worst case computation takes place. 
		
		*evaluatorOptions* specifies the option overrides for the 
		circuit evaluator. 
		
		*ppeOptions* specifies the option overrides for the point 
		evaluator. 
		
		*sensOptions* specifies the option overrides for the 
		sensitivity analysis. 
		
		*screenOptions* specifies the option overrides for the 
		screening. 
		
		*opOptimizerOptions* specifies the option overrides for the 
		optimizer used for finding initial op parameters. 
		
		*optimizerOptions* specifies the option overrides for the 
		optimizer. 
		
		
		The results are returned as a list of dictionaries with the
		following members:
		
		* ``name`` - name of the performance measure
		* ``type`` - ``lower`` or ``upper``
		* ``nominal`` - nominal performance
		* ``nominal_wcop`` - performance at nominal statistical 
		  parameters and initial worst case op parameters
		* ``linwc`` - performance at linearized worst case 
		  distance point
		* ``wc`` - performance at worst case point
		* ``scr_stat`` - list of statistical parameters (screened)
		* ``scr_op`` - list of op parameters (screened)
		* ``lindist`` - linearized worst case distance
		* ``dist`` - worst case distance
		* ``op`` - operating parameter values at the worst case 
		  distance point
		* ``stat`` - statistical parameter values at worst case 
		  distance point
		* ``evals`` - number of evaluations
		* ``status`` - ``OK`` or ``EVAL FAIL``
		"""
		JobDispatcher.__init__(self, vm=vm, maxSlaves=maxSlaves, minSlaves=minSlaves, debug=0)
		
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.statParamDesc=statParamDesc
		self.opParamDesc=opParamDesc
		self.debug=debug
		self.linearWc=linearWc
		self.evaluatorOptions=evaluatorOptions
		self.ppeOptions=ppeOptions
		self.screening=screening
		self.sensOptions=sensOptions
		self.screenOptions=screenOptions
		self.opOptimizerOptions=optimizerOptions
		self.optimizerOptions=optimizerOptions
		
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
	
	def reset(self):
		self.jobs=[]
		ii=0
		for wcName in self.names:
			if 'upper'in self.measures[wcName]:
				self.jobs.append((ii, wcName, False))
				ii+=1
			if 'lower'in self.measures[wcName]:
				self.jobs.append((ii, wcName, True))
				ii+=1
		self.jobs.reverse()
		self.results=[None]*len(self.jobs)
	
	def nextJob(self):
		if len(self.jobs)>0:
			return self.jobs.pop()
		else:
			return None
			
	def processJob(self, descriptor):
		index, name, lower = descriptor
		if lower:
			target=self.measures[name]["lower"]
		else:
			target=self.measures[name]["upper"]
			
		return self.compute(name, target, lower)
	
	def processResult(self, descriptor, result):
		index, name, lower = descriptor
		self.results[index]=result
		if self.debug>1:
			DbgMsgOut("WCD", self.formatResults())
	
	def __call__(self, wcNameList=None):
		self.names=wcNameList
		if self.names is None:
			names=self.measures.keys()
		self.run()
		return self.results
		
	def compute(self, wcName, target, lower=True):
		if self.debug:
			if lower:
				str="lower"
			else:
				str="upper"
			DbgMsgOut("WCD", "Running %s, %s" % (wcName, str))
		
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
		
		if self.debug:
			DbgMsgOut("WCD", "  Constructing evaluator")
			
		# Construct evaluator
		ev=Evaluator(self.heads, self.analyses, tmpMeasures, **self.evaluatorOptions)
		
		# Reset evaluation counter
		nevals=0
		
		# Parameter names
		opNames=self.opParamDesc.keys()
		opNames.sort()
		nOp=len(opNames)
		statNames=self.statParamDesc.keys()
		statNames.sort()
		nStat=len(statNames)
		
		# Ranges
		opLo=np.array(listParamDesc(self.opParamDesc, opNames, "lo"))
		opHi=np.array(listParamDesc(self.opParamDesc, opNames, "hi"))
		statLo=np.array(listParamDesc(self.statParamDesc, statNames, "lo"))
		statHi=np.array(listParamDesc(self.statParamDesc, statNames, "hi"))
		
		# Initial point for operating parameters
		opList=listParamDesc(self.opParamDesc, opNames)
		fixedParams={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Set statistical parameters to 0
		fixedParams.update(
			paramDict(np.zeros(len(self.statParamDesc)), statNames)
		)
		
		# Always search for worst op parameters
		if self.debug:
			DbgMsgOut("WCD", "  Evaluating extreme op variations and nominal point")
		
		# Nominal + 2n extreme variations
		pset=np.zeros((2*len(opNames)+1,len(opNames)))
		for ii in range(len(opNames)):
			# Positive variation
			pset[1+2*ii][:]=opList["init"]
			pset[1+2*ii][ii]=opList["hi"][ii]
			# Negative variation
			pset[2+2*ii][:]=opList["init"]
			pset[2+2*ii][ii]=opList["lo"][ii]
		
		# Add nominal (as first point)
		pset[0][:]=np.array(opList["init"])
		
		# Prepare function
		fun=PerfFunction(opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
		
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(
			fun, [GenPointSet(pset)], **self.ppeOptions
		)
		
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(opList["init"])
		opt.run()
		nevals+=opt.niter
		
		# Extract performance at nominal op parameters
		nomPerf=collector.history[0]
		
		
		# Construct worst corner
		if self.debug:
			DbgMsgOut("WCD", "  Constructing worst op parameters.")
		
		worstOpx=np.array(opList["init"]).copy()
		nom=collector.history[0]
		for ii in range(len(opNames)):
			pos=collector.history[1+2*ii]
			neg=collector.history[2+2*ii]
			if lower:
				if pos<nom and pos<neg:
					worstOpx[ii]=opList["hi"][ii]
				elif neg<nom and neg<pos:
					worstOpx[ii]=opList["lo"][ii]
			else:
				if pos>nom and pos>neg:
					worstOpx[ii]=opList["hi"][ii]
				elif neg>nom and neg>pos:
					worstOpx[ii]=opList["lo"][ii]
		
		# Confirm by optimization
		if self.debug:
			DbgMsgOut("WCD", "  Confirming worst op parameters.")
			
		optimizerDefaults={
			# 'stepBase': 2, 'meshBase': 16, 'initialMeshDensity': 8.0,
			## 'stepBase': 2, 'meshBase': 4, 'initialMeshDensity': 32, 
			## 'maxStep': 1, 'stopStep': 0.1,
			'stepBase': 2, 'meshBase': 4, 'initialMeshDensity': 32, 
			'maxStep': 1, 'stopStep': 0.1, 
			'protoset': 0, # minimal=0, maximal=1
			'unifmat': 0, # 5=nxn Sobol
			'generator': 2, # UniMADS
			'rounding': 0, 'modelOrdering': True, 
			'roundOnFinestMeshEntry': True, 
			'speculativePollSearch': True, 'speculativeModelSearch': False, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'qpFeasibilityRestoration': False, 
			'stepCutAffectsUpdate': True, 'speculativeStepAffectsUpdate': True, 
			'rho':4, 'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': True, 'simplicalUpdate': True, 'powellUpdate': False, 
			'boundStepMirroring': False, 
			'linearUpdateExtend': False, 
			'forceRegression': True, 
			'secondOrderCorrection': False, 
			'maxiter': None, # 'hmax': 100.0, 
			'cache': True, 
			# 'sufficientDescent': sd
		}
		optimizerDefaults.update(self.opOptimizerOptions)
		opt=QPMADS(
			fun, opLo, opHi, 
			scaling=(opHi-opLo)/4, debug=0, 
			**optimizerDefaults
		)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(worstOpx)
		opt.run()
		nevals+=opt.niter
		
		# Extract worst op parameters
		worstOpx=opt.x
		worstOp=paramDict(worstOpx, opNames)
		
		# Extract performance at worst op parameters
		nomPerfWc=collector.history[opt.bestIter-1]
		
		
		# Screening
		statList=listParamDesc(self.statParamDesc, statNames)
		nStat=len(self.statParamDesc)
		
		# Sensitivity computation
		if self.screening or self.linearWc:
			if self.debug:
				DbgMsgOut("WCD", "  Computing sesitivity")
			
			absPerturb=np.hstack((
				(statHi-statLo)*0.1, # 10% of stat hi-lo
				(opHi-opLo)*0.1 # 10% of op hi-lo
			))
			sensDefaults={
				"diffType": 1, 
				# "relPerturb": 0.01
				'absPerturb': absPerturb
			}
			sensDefaults.update(self.sensOptions)
			sensNames=statNames+opNames
			
			# Construct operating parameters dictionary with worst values for 'init'
			worstOpParamDesc=dictParamDesc(
				{
					"lo": opLo, 
					"hi": opHi, 
					"initial": worstOpx
				}, 
				opNames
			)
			
			sens=Sensitivity(
				ev, [self.statParamDesc, worstOpParamDesc], sensNames, fixedParams=[self.fixedParams],  
				**sensDefaults
			)
			propDiff,delta=sens(np.hstack((np.zeros(nStat), worstOpx)))
			propDiff=propDiff[wcName]
			nevals+=sens.neval
			# Use beta=3.0 for norm computation
			norm=np.abs(3.0*((propDiff/delta)[:nStat]**2).sum()**0.5)
			if norm==0.0:
				norm=1.0
		else:
			norm=1.0
		
		# Screen
		if self.screening:
			if self.debug:
				DbgMsgOut("WCD", "  Screening")
			
			screenDefaults={
				'contribThreshold': 0.01
			}
			screenDefaults.update(self.screenOptions)
			ilist=sens.screen(**screenDefaults)
			inNdx=ilist[wcName]["in"]
			outNdx=ilist[wcName]["out"]	
			
			inNdxStat=list(set(inNdx).intersection(range(nStat)))
			inNdxStat.sort()
			inNdxOp=list(np.array(list(set(inNdx).intersection(range(nStat,nStat+nOp))))-nStat)
			inNdxOp.sort()
			
			outNdxStat=list(set(outNdx).intersection(range(nStat)))
			outNdxStat.sort()
			outNdxOp=list(np.array(list(set(outNdx).intersection(range(nStat,nStat+nOp))))-nStat)
			outNdxOp.sort()
			
			if self.debug:
				DbgMsgOut("WCD", "  Keeping %d parameters" % len(inNdx))
				for ii in inNdx:
					DbgMsgOut("WCD", "    "+sensNames[ii])
		else:
			inNdxStat=np.arange(len(statNames))
			outNdxStat=np.array([])
			inNdxOp=np.arange(len(opNames))
			outNdxOp=np.array([])
		
		# Compute linear worst case distance point, use it as initial point
		if self.linearWc and len(inNdxStat)>0:
			sens=(propDiff/delta)
			ssens=sens[inNdxStat]
			snorm=(ssens**2).sum()**0.5
			dl=(target-nomPerfWc)/snorm
			linDist=np.abs(dl)
			if dl>6.0:
				dl=6.0
			if dl<-6.0:
				dl=-6.0
			iniStat=dl*ssens/snorm
		else:
			iniStat=np.zeros(len(inNdxStat))
				
		if self.debug:
			DbgMsgOut("WCD", "  Optimization")
		
		# Prepare fixed parameters
		fixedParameter={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Screened out statistical parameters set to 0
		fixedParams.update(
			paramDict(np.zeros(nStat), statNames, outNdxStat)
		)
		# Screened out op parameters initial point equal to worst values
		fixedParams.update(
			paramDict(worstOpx, opNames, outNdxOp)
		)
		
		# Prepare optimization parameter names
		screenedStatNames=[]
		screenedOpNames=[]
		nScrStat=len(inNdxStat)
		for ii in inNdxStat:
			screenedStatNames.append(statNames[ii])
		for ii in inNdxOp:
			screenedOpNames.append(opNames[ii])
		paramNames=screenedStatNames+screenedOpNames
		
		# Prepare bounds
		paramLo=np.array(
			listParamDesc(self.statParamDesc, statNames, "lo", inNdxStat)
			+listParamDesc(self.opParamDesc, opNames, "lo", inNdxOp)
		)
		paramHi=np.array(
			listParamDesc(self.statParamDesc, statNames, "hi", inNdxStat)
			+listParamDesc(self.opParamDesc, opNames, "hi", inNdxOp)
		)
		
		# Join initial statistical and worst op parameters as initial point
		paramIni=np.hstack((
			iniStat, paramList(worstOp, opNames, inNdxOp) 
		))
		
		# Param scaling for op and stat parameters
		scale=(paramHi-paramLo)/(4*1)
		scale[:nScrStat]=3.0/(2*1)
				
		# Function (distance)
		fun=Function(nScrStat)
		
		# Prepare gradient and Hessian
		gH=Function_gH(nScrStat)
		
		# Constraint
		con=Constraint(paramNames, ev, wcName, target, norm=norm, lower=lower, fixedParams=fixedParams)
		
		sd=0.01
		
		# Prepare optimizer
		optimizerDefaults={
			# 'stepBase': 2, 'meshBase': 16, 'initialMeshDensity': 8.0,
			## 'stepBase': 2, 'meshBase': 4, 'initialMeshDensity': 32, 
			## 'maxStep': 1, 'stopStep': 0.1,
			'stepBase': 2, 'meshBase': 4, 'initialMeshDensity': 32, 
			'maxStep': 1, 'stopStep': 0.1, 
			'protoset': 0, # minimal=0, maximal=1
			'unifmat': 0, # 5=nxn Sobol
			'generator': 2, # UniMADS
			'rounding': 0, 'modelOrdering': True, 
			'roundOnFinestMeshEntry': True, 
			'speculativePollSearch': True, 'speculativeModelSearch': False, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'qpFeasibilityRestoration': False, 
			'stepCutAffectsUpdate': True, 'speculativeStepAffectsUpdate': True, 
			'rho':4, 'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': True, 'simplicalUpdate': True, 'powellUpdate': False, 
			'boundStepMirroring': False, 
			'linearUpdateExtend': False, 
			'forceRegression': True, 
			'secondOrderCorrection': False, 
			'maxiter': None, 'hmax': 100.0, 
			'cache': True, 
			# 'sufficientDescent': sd
		}
		optimizerDefaults.update(self.optimizerOptions)
		
		# opt=optimizerClass("QPMADS")(
		opt=QPMADS(
			fun, paramLo, paramHi, fgH=gH, 
			constraints=con, clo=np.array([0]), chi=np.array([np.Inf]), scaling=scale, debug=0, 
			**optimizerDefaults
		)
		collector.reset()
		# Install plugins
		if self.debug>1:
			opt.installPlugin(wcdReporter(nScrStat, ev, wcName, target, lower))
		opt.installPlugin(collector)
		opt.reset(paramIni)
		opt.run()
		
		# Extract statistical parameters
		solStat=paramDict(np.zeros(nStat), statNames)
		solStat.update(
			paramDict(opt.x[:nScrStat], screenedStatNames)
		)
		
		# Extract operating parameters
		solOp={}
		solOp.update(paramDict(worstOpx, opNames, outNdxOp))
		solOp.update(paramDict(opt.x[nScrStat:], screenedOpNames))
		
		# Extract worst case 
		it=opt.bestIter
		worstPerf=collector.history[it-1]
		linPerf=collector.history[0]
		nevals+=opt.niter
		
		result={
			'name': wcName, 
			'target': target, 
			'scr_stat': screenedStatNames,
			'scr_op': screenedOpNames, 
			'nominal': nomPerf, 
			'nominal_wcop': nomPerfWc, 
			'wc': worstPerf, 
			'dist': (opt.x[:nScrStat]**2).sum()**0.5, 
			'evals': nevals, 
			'stat': solStat, 
			'op': solOp, 
			'status': "OK"
		}
		if self.linearWc:
			result['linwc']=linPerf
			result['lindist']=linDist
		if lower:
			result['type']="lower"
		else:
			result['type']="upper"
		
		#f,h=opt.filt.orderedPoints()
		#plt.plot(np.array(h), np.array(f)**0.5, 'ro')
		#plt.show()
		
		return result
	
	def formatResults(self, nMeasureName=10, nResult=14, nPrec=5, nEvalPrec=4):
		"""
		Formats the results as a string. 
		
		*nMeasureName* specifies the formatting width for the 
		performance measure name. 
		
		*nResult* and *nPrec* specify the formatting width and the 
		number of significant digits for the performance measure 
		values. 
		
		*nEvalPrec* is the number of spaces reserved for the 
		evaluations count. 
		"""
		txt=""
		for res in self.results:
			if res is None:
				continue
			txt+="%*s" % (nMeasureName, res['name'])
			if res['type']=="upper":
				txt+=" < "
			else:
				txt+=" > "
			txt+="%*.*e" % (nResult, nPrec, res['target'])
			if self.linearWc:
				txt+=" lin_wcd=%*.*e" % (nResult, nPrec, res['lindist'])
			txt+=" wc=%*.*e wcd=%*.*e neval=%*d" % (nResult, nPrec, res['wc'], nResult, nPrec, res['dist'], nEvalPrec, res['evals'])
			txt+=" "+res['status']+"\n"
		
		return txt
	