"""
.. inheritance-diagram:: pyopus.design.wc
    :parts: 1

**Worst case analysis (PyOPUS subsystem name: WC)**

Computes the worst case performance of a circuit. Statistical parameters are 
assumed to be independent with zero mean and standard deviation equal to 1. 
""" 

from qpmads import QPMADS
from ..optimizer import optimizerClass
from ..optimizer.ppe import GenPointSet
from ..optimizer.base import Plugin, Reporter
from ..misc.debug import DbgMsgOut, DbgMsg
from evaluate import Evaluator
from sensitivity import Sensitivity
from ..evaluator.performance import PerformanceEvaluator
from ..evaluator.auxfunc import listParamDesc, paramDict, paramList
import numpy as np

from pprint import pprint

__all__ = [ 'WorstCase' ] 

class StatConstr(object):
	def __init__(self, n, beta, beta0=0.0):
		"""
		Constraint on statistical parameter distance (below beta). 
		
		First *n* parameters are statistical parameters. 
		
		*beta0* is the projected distance of statistical parameters 
		that are not being optimized. 
		"""
		self.n=n 
		self.beta=beta
		self.beta0=beta0
		
	def __call__(self, x):
		return np.array([(x[:self.n]**2).sum()+self.beta0**2-self.beta**2])

class StatConstrJac(object):
	def __init__(self, n, beta, beta0=0.0):
		"""
		Jacobian of statistical parameter constraint. 
		
		First *n* parameters are statistical parameters. 
		
		*beta0* is the projected distance of statistical parameters 
		that are not being optimized. 
		"""
		self.n=n 
		self.beta=beta
		self.beta0=beta0
	
	def __call__(self, x):
		J=2*x
		J[self.n:]=0
		J=J.reshape((1,x.size))
		return J
	
class Function(object):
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

class optReporter(Reporter):
	def __init__(self, nsph, evaluator, wcName, lower, beta0=0.0):
		Reporter.__init__(self)
		self.nsph=nsph
		self.evaluator=evaluator
		self.wcName=wcName
		self.worst=None
		self.hworst=None
		self.lower=lower
		self.beta0=beta0
		
	def reset(self):
		self.worst=None
		self.hworst=None
		
	def __call__(self, x, ft, opt, annot):
		if self.nsph>0:
			dist=((x[:self.nsph]**2).sum()+self.beta0**2)**0.5
		perf=self.evaluator.results[self.wcName]
		if opt.niter==opt.bestIter:
			self.worst=perf
			if type(ft) is tuple:
				self.hworst=opt.aggregateConstraintViolation(ft[1])
		print "iter=", opt.niter, 
		if self.nsph>0:
			print "dist=", dist, 
		print "perf=", perf, 
		if self.hworst is not None:
			print "hworst=", self.hworst, 
		print "worst=", self.worst, 
		if 'step' in opt.__dict__:
			print opt.step
		else:
			print
		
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

class WorstCase(object):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, debug=0, 
		beta=3.0, opCorners=True, linearWc=True, screening=True, screenedLinearWc=False, 
		evaluatorOptions={}, ppeOptions={}, sensOptions={}, screenOptions={}, optimizerOptions={}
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
		
		*beta* is the maximad distance from the origin in the space 
		of statistical parameters. 
		
		*opCorners* - evaluate performance at all corners of operating 
		parameters before screening.
		
		If *linearWc* is set to ``True`` the initial point for 
		statistical parameters is chosen using linear worst case 
		analysis. Otherwise the initial point is at the origin. 
		
		If *screening* is set to ``True`` the parameters are screened 
		before the actual worst case computation takes place. 
		
		If *screenedLinearWc* is ``True`` the screened out statistical 
		parameters are set to linear worst case values. 
		
		*sensOptions* specifies the option overrides for the 
		sensitivity analysis. 
		
		*screenOptions* specifies the option overrides for the 
		screening. 
		
		*optimizerOptions* specifies the option overrides for the 
		optimizer. 
		
		The results are returned as a list of dictionaries with the
		following members:
		
		* ``name`` - name of the performance measure
		* ``beta`` - targeted distance of statistical parameters
		* ``type`` - ``lower`` or ``upper``
		* ``nominal`` - nominal performance
		* ``scr_stat`` - list of statistical parameters (screened)
		* ``linwc`` - performance at linearized worst case
		* ``wc`` - worst case performance
		* ``op`` - operating parameter values at worst case
		* ``stat`` - statistica parameter values at worst case
		* ``dist`` - distance of solution from origin 
		  (statistical parameters)
		* ``evals`` - number of evaluations
		* ``status`` - ``OK`` or ``EVAL FAIL``
		"""
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.statParamDesc=statParamDesc
		self.opParamDesc=opParamDesc
		self.debug=debug
		self.beta=beta
		self.opCorners=opCorners
		self.linearWc=linearWc
		self.evaluatorOptions=evaluatorOptions
		self.ppeOptions=ppeOptions
		self.screening=screening
		self.screenedLinearWc=screenedLinearWc
		self.sensOptions=sensOptions
		self.screenOptions=screenOptions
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
	
	def __call__(self, wcNameList=None):
		"""
		Computes the worst case performances. 
		
		*wcNameList* specifies the names of the performance measures  
		for which the worst case is to be computed. If it is not 
		specified the worst cases of all performance measures are 
		computed. 
		"""
		# Go through all measures
		self.results=[]
		if wcNameList is None:
			names=self.measures.keys()
		else:
			names=wcNameList
		for wcName in names:
			if 'upper'in self.measures[wcName]:
				if self.debug:
					DbgMsgOut("WC", "Computing worst case of "+wcName+" upper")
				res=self.compute(wcName, False)
				self.results.append(res)
				if self.debug>1:
					print self.formatResults()
			
			if 'lower'in self.measures[wcName]:
				if self.debug:
					DbgMsgOut("WC", "Computing worst case of "+wcName+" lower")
				res=self.compute(wcName, True)
				self.results.append(res)
				if self.debug>1:
					print self.formatResults()
			
		return self.results
		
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
		
		if self.debug:
			DbgMsgOut("WC", "  Constructing evaluator")
			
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
		if self.opCorners:
			# Exhaustive corner search
			if self.debug:
				DbgMsgOut("WC", "  Evaluating op corners and nominal point")
			
			pset=np.zeros((2**len(opNames)+1,len(opNames)))
			for ii in range(2**len(opNames)):
				# Convert integer to binary representation
				for jj in range(len(opNames)):
					if ii&(2**jj):
						# Hi value
						pset[ii+1][jj]=opList["hi"][jj]
					else:
						# Lo value
						pset[ii+1][jj]=opList["lo"][jj]
		else:
			if self.debug:
				DbgMsgOut("WC", "  Evaluating nominal point")
			
			# Nominal only
			pset=np.zeros((1,len(opNames)))
		
		# Add nominal
		pset[0][:]=np.array(opList["init"])
			
		# Prepare function
		fun=Function(opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
		
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(fun, [GenPointSet(pset)], **self.ppeOptions)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(0, ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(opList["init"])
		opt.run()
		
		nevals+=opt.niter
		
		# Extract nominal 
		nomPerf=collector.history[-1]
		
		# Extract worst op parameters
		worstOp=paramDict(opt.x, opNames)
		worstOpx=opt.x
		
		# Screening
		statList=listParamDesc(self.statParamDesc, statNames)
		nStat=len(self.statParamDesc)
		
		# Sensitivity computation
		if self.screening or self.linearWc:
			if self.debug:
				DbgMsgOut("WC", "  Computing sensitivity")
			
			absPerturb=np.hstack((
				np.ones(len(statNames))*self.beta*0.1, # 10% of beta
				(opHi-opLo)*0.1 # 10% of op hi-lo
			))
			sensDefaults={
				"diffType": 1, 
				# "relPerturb": 0.01
				'absPerturb': absPerturb
			}
			sensDefaults.update(self.sensOptions)
			sensNames=statNames+opNames
			sens=Sensitivity(
				ev, [self.statParamDesc, self.opParamDesc], sensNames, fixedParams=[self.fixedParams],  
				**sensDefaults
			)
			propDiff,delta=sens(np.hstack((np.zeros(nStat), worstOpx)))
			propDiff=propDiff[wcName]
			nevals+=sens.neval
			norm=np.abs(self.beta*((propDiff/delta)[:nStat]**2).sum()**0.5)
			if norm==0.0:
				norm=1.0
		else:
			norm=1.0
		
		# Screen
		if self.screening:
			if self.debug:
				DbgMsgOut("WC", "  Screening")
			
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
					DbgMsgOut("WC", "    "+sensNames[ii])
		else:
			inNdxStat=np.arange(len(statNames))
			outNdxStat=np.array([])
			inNdxOp=np.arange(len(opNames))
			outNdxOp=np.array([])
			
			
		# Compute linear worst case for statistical parameters, use it as initial point
		if self.linearWc:
			sens=(propDiff/delta)
			ssens=sens[:nStat]
			if not self.screenedLinearWc:
				ssens[outNdxStat]=0.0
			iniStat=self.beta*ssens/(ssens**2).sum()**0.5
			if lower:
				iniStat=-iniStat
		else:
			iniStat=np.zeros(nStat)
		
		if self.debug:
			DbgMsgOut("WC", "  Optimization")
		
		# Prepare fixed parameters
		fixedParams={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Screened out statistical parameters initial point
		fixedParams.update(
			paramDict(iniStat, statNames, outNdxStat)
		)
		# Compute projected distance of screened out statistical parameters
		betaProj=(iniStat[outNdxStat]**2).sum()**0.5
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
		
		# Join worst statistical and worst op parameters as initial point
		# Multiply by 1-1e-7 to make sure initial point is feasible
		paramIni=np.hstack((
			iniStat[inNdxStat]*(1.0-1e-7), paramList(worstOp, opNames, inNdxOp)
		))
		
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/4
		# Update scaling for statistical parameters
		scale[:nScrStat]=self.beta/2
		
		# FunctionparamDict(worstOpx, opNames, outNdxOp)
		fun=Function(paramNames, ev, wcName, goal=nomPerf, norm=norm, maximize=not lower, fixedParams=fixedParams)
		
		# Constraint
		con=StatConstr(nScrStat, self.beta, betaProj)
		
		# Prepare constraint Jacobian
		cJ=StatConstrJac(nScrStat, self.beta, betaProj)
		
		sd=0.01
		# Prepare optimizer
		optimizerDefaults={
			'stepBase': 4.0, 'meshBase': 32.0, 'initialMeshDensity': 32.0, 
			'maxStep': 1.0, 'stopStep': 0.01, 
			'protoset': 0, # minimal=0, maximal=1
			'rounding': 0, 'modelOrdering': True, 
			'roundOnFinestMeshEntry': True, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': False, 'simplicalUpdate': False, 'powellUpdate': True, 
			'forceRegression': True, 
			'secondOrderCorrection': True, # 'debug': 2, 
			# 'qpFeasibilityRestoration': False, 
			'maxiter': None, 'hmax': 1.0, 
			# 'sufficientDescent': sd
		}
		optimizerDefaults.update(self.optimizerOptions)
		
		#opt=optimizerClass("QPMADS")(
		opt=QPMADS(
			fun, paramLo, paramHi, 
			constraints=con, clo=np.array([-np.inf]), chi=np.array([0.0]), cJ=cJ, scaling=scale, 
			**optimizerDefaults
		)
		collector.reset()
		# Install plugins
		if self.debug>1:
			opt.installPlugin(optReporter(nScrStat, ev, wcName, lower, betaProj))
		opt.installPlugin(collector)
		opt.reset(paramIni)
		opt.run()
		
		# Extract statistical parameters
		solStat=paramDict(opt.x[:nScrStat], screenedStatNames)
		solStat.update(paramDict(iniStat, statNames, outNdxStat))
		
		# Extract operating parameters
		solOp=paramDict(opt.x[nScrStat:], screenedOpNames)
		solOp.update(paramDict(worstOpx, opNames, outNdxOp))
		
		# Extract worst case 
		it=opt.bestIter
		worstPerf=collector.history[it-1]
		linPerf=collector.history[0]
		nevals+=opt.niter
		
		result={
			'name': wcName, 
			'beta': self.beta, 
			'scr_stat': screenedStatNames, 
			'nominal': nomPerf, 
			'wc': worstPerf, 
			'evals': nevals, 
			'stat': solStat, 
			'op': solOp, 
			'dist': (np.array(paramList(solStat, statNames))**2).sum()**0.5, 
			'status': "OK"
		}
		if self.linearWc:
			result['linwc']=linPerf
		if lower:
			result['type']="lower"
		else:
			result['type']="upper"
		
		# TODO: verify final point by evaluation
		# print ev([solStat, solOp])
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
			txt+="%*s" % (nMeasureName, res['name'])
			if res['type']=="upper":
				txt+=" < "
			else:
				txt+=" > "
			txt+="%*.*e nom=%*.*e" % (nResult, nPrec, res['wc'], nResult, nPrec, res['nominal'])
			if self.linearWc:
				txt+=" lin=%*.*e" % (nResult, nPrec, res['linwc'])
			txt+=" beta=%*.*e neval=%*d" % (nResult, nPrec, res['dist'], nEvalPrec, res['evals'])
			txt+=" "+res['status']+"\n"
		
		return txt
	

	def compute1(self, wcName, lower=True):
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
			DbgMsgOut("WC", "  Constructing evaluator")
			
		# Construct evaluator
		ev=Evaluator(self.heads, self.analyses, tmpMeasures, **self.evaluatorOptions)
		
		# Reset evaluation counter
		nevals=0
		
		# Parameter names
		opNames=self.opParamDesc.keys()
		opNames.sort()
		statNames=self.statParamDesc.keys()
		statNames.sort()
		
		# Initial point for operating parameters
		opList=listParamDesc(self.opParamDesc, opNames)
		fixedParams={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Set statistical parameters to 0
		fixedParams.update(
			paramDict(np.zeros(len(self.statParamDesc)), statNames)
		)
		if self.opCorners:
			# Exhaustive corner search
			if self.debug:
				DbgMsgOut("WC", "  Evaluating op corners and nominal point")
			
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
			if self.debug:
				DbgMsgOut("WC", "  Evaluating nominal point")
			
			# Nominal only
			pset=np.zeros((1,len(opNames)))
		
		# Add nominal
		pset[-1][:]=np.array(opList["init"])
			
		# Prepare function
		fun=Function(opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
		
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(fun, [GenPointSet(pset)], **self.ppeOptions)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(0, ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(opList["init"])
		opt.run()
		
		nevals+=opt.niter
		
		# Extract nominal 
		nomPerf=collector.history[-1]
		
		# Extract worst op parameters
		worstOp=paramDict(opt.x, opNames)
		
		# Screening
		statList=listParamDesc(self.statParamDesc, statNames)
		nStat=len(self.statParamDesc)
		
		# Sensitivity computation
		if self.screening or self.linearWc:
			if self.debug:
				DbgMsgOut("WC", "  Computing sensitivity")
			
			sensDefaults={
				"diffType": 1, 
				"relPerturb": 0.01
			}
			sensDefaults.update(self.sensOptions)
			sens=Sensitivity(
				ev, self.statParamDesc, statNames, fixedParams=[self.fixedParams, worstOp],  
				**sensDefaults
			)
			propDiff,delta=sens(np.zeros(nStat))
			propDiff=propDiff[wcName]
			nevals+=sens.neval
			norm=np.abs(self.beta*((propDiff/delta)**2).sum()**0.5)
		else:
			norm=1.0
		
		# Screen
		if self.screening:
			if self.debug:
				DbgMsgOut("WC", "  Screening")
		
			# Build list of names
			screenDefaults={}
			screenDefaults.update(self.screenOptions)
			ilist=sens.screen(**screenDefaults)
			inStatNdx=ilist[wcName]["in"]
			outStatNdx=ilist[wcName]["out"]	
			if self.debug:
				for ii in inStatNdx:
					DbgMsgOut("WC", "    "+statNames[ii])
		else:
			inStatNdx=np.arange(len(statNames))
			outStatNdx=np.array([])
		
		# Compute linear worst case for statistical parameters, use it as initial point
		if self.linearWc:
			sens=(propDiff/delta)[inStatNdx]
			# Multiply linear worst case by 0.9999 to make sure it is feasible
			iniStat=0.9999*self.beta*sens/(sens**2).sum()**0.5
			if lower:
				iniStat=-iniStat	
		else:
			iniStat=np.zeros(len(inStatNdx))
		
		if self.debug:
			DbgMsgOut("WC", "  Optimization")
		
		# Prepare fixed parameters
		fixedParameter={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Set statistical parameters that were removed by screening to 0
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
		# Join worst statistical and worst op parameters as initial point
		paramIni=np.hstack((
			iniStat,
			np.array(paramList(worstOp, opNames))
		))
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/4
		# Update scaling for statistical parameters
		scale[:nScrStat]=self.beta/2
		
		# Function
		fun=Function(paramNames, ev, wcName, goal=nomPerf, norm=norm, maximize=not lower, fixedParams=fixedParams)
		
		# Constraint
		con=StatConstr(nScrStat, self.beta)
		
		sd=0.01
		# Prepare optimizer
		optimizerDefaults={
			'stepBase': 4, 'meshBase': 16, 
			'maxStep': 1.0, 'stopStep': 0.02, 
			'protoset': 0, # minimal=0, maximal=1
			'rounding': 0, 'modelOrdering': True, 
			'roundOnFinestMeshEntry': True, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': False, 'simplicalUpdate': False, 'powellUpdate': True, 
			'secondOrderCorrection': True, 
			'maxiter': None, 'hmax': 1.0, 
			# 'sufficientDescent': sd
		}
		optimizerDefaults.update(self.optimizerOptions)
		
		opt=optimizerClass("QPMADS")(
			fun, paramLo, paramHi, 
			constraints=con, clo=np.array([-np.inf]), chi=np.array([0.0]), scaling=scale, 
			**optimizerDefaults
		)
		collector.reset()
		# Install plugins
		if self.debug>1:
			opt.installPlugin(optReporter(nScrStat, ev, wcName, lower))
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
		worstPerf=collector.history[it-1]
		linPerf=collector.history[0]
		nevals+=opt.niter
		
		result={
			'name': wcName, 
			'beta': self.beta, 
			'scr_stat': screenedStatNames, 
			'nominal': nomPerf, 
			'wc': worstPerf, 
			'evals': nevals, 
			'stat': solStat, 
			'op': solOp, 
			'dist': (opt.x[:nScrStat]**2).sum()**0.5, 
			'status': "OK"
		}
		if self.linearWc:
			result['linwc']=linPerf
		if lower:
			result['type']="lower"
		else:
			result['type']="upper"
		
		return result
	
	def compute2(self, wcName, lower=True):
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
			DbgMsgOut("WC", "  Constructing evaluator")
			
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
		if self.opCorners:
			# Exhaustive corner search
			if self.debug:
				DbgMsgOut("WC", "  Evaluating op corners and nominal point")
			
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
			if self.debug:
				DbgMsgOut("WC", "  Evaluating nominal point")
			
			# Nominal only
			pset=np.zeros((1,len(opNames)))
		
		# Add nominal
		pset[-1][:]=np.array(opList["init"])
			
		# Prepare function
		fun=Function(opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
		
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(fun, [GenPointSet(pset)], **self.ppeOptions)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(0, ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(opList["init"])
		opt.run()
		
		nevals+=opt.niter
		
		# Extract nominal 
		nomPerf=collector.history[-1]
		
		# Extract worst op parameters
		worstOp=paramDict(opt.x, opNames)
		worstOpx=opt.x
		
		# Screening
		statList=listParamDesc(self.statParamDesc, statNames)
		nStat=len(self.statParamDesc)
		
		# Sensitivity computation
		if self.screening or self.linearWc:
			if self.debug:
				DbgMsgOut("WC", "  Computing sensitivity")
			
			absPerturb=np.hstack((
				np.ones(len(statNames))*self.beta*0.1, # 10% of beta
				(opHi-opLo)*0.1 # 10% of op hi-lo
			))
			sensDefaults={
				"diffType": 1, 
				# "relPerturb": 0.01
				'absPerturb': absPerturb
			}
			sensDefaults.update(self.sensOptions)
			sensNames=statNames+opNames
			sens=Sensitivity(
				ev, [self.statParamDesc, self.opParamDesc], sensNames, fixedParams=[self.fixedParams],  
				**sensDefaults
			)
			propDiff,delta=sens(np.hstack((np.zeros(nStat), worstOpx)))
			propDiff=propDiff[wcName]
			nevals+=sens.neval
			norm=np.abs(self.beta*((propDiff/delta)[:nStat]**2).sum()**0.5)
		else:
			norm=1.0
		
		# Screen
		if self.screening:
			if self.debug:
				DbgMsgOut("WC", "  Screening")
			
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
				for ii in inNdx:
					DbgMsgOut("WC", "    "+sensNames[ii])
		else:
			inNdxStat=np.arange(len(statNames))
			outNdxStat=np.array([])
			inNdxOp=np.arange(len(opNames))
			outNdxOp=np.array([])
			
			
		# Compute linear worst case for statistical parameters, use it as initial point
		if self.linearWc:
			sens=(propDiff/delta)[inNdxStat]
			# Multiply linear worst case by 0.9999 to make sure it is feasible
			iniStat=0.9999*self.beta*sens/(sens**2).sum()**0.5
			if lower:
				iniStat=-iniStat	
		else:
			iniStat=np.zeros(len(inNdxStat))
			
		# Compute initial op parameters
		iniOp=paramList(worstOp, opNames, inNdxOp)
		
		if self.debug:
			DbgMsgOut("WC", "  Optimization")
		
		# Prepare fixed parameters
		fixedParameter={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Set statistical parameters that were removed by screening to 0
		fixedParams.update(
			paramDict(np.zeros(nStat), statNames, outNdxStat)
		)
		# Set screened out op parameters to worst values
		fixedParams.update(
			paramDict(worstOpx, opNames, outNdxOp)
		)
		
		# Prepare optimization parameters
		screenedStatNames=[]
		screenedOpNames=[]
		nScrStat=len(inNdxStat)
		for ii in inNdxStat:
			screenedStatNames.append(statNames[ii])
		for ii in inNdxOp:
			screenedOpNames.append(opNames[ii])
		paramNames=screenedStatNames+screenedOpNames
		
		paramLo=listParamDesc(self.statParamDesc, statNames, "lo", inNdxStat)
		paramLo=np.array(paramLo+listParamDesc(self.opParamDesc, opNames, "lo", inNdxOp))
		paramHi=listParamDesc(self.statParamDesc, statNames, "hi", inNdxStat)
		paramHi=np.array(paramHi+listParamDesc(self.opParamDesc, opNames, "hi", inNdxOp))
		# Join worst statistical and worst op parameters as initial point
		paramIni=np.hstack((
			iniStat, iniOp
		))
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/4
		# Update scaling for statistical parameters
		scale[:nScrStat]=self.beta/2
		
		# FunctionparamDict(worstOpx, opNames, outNdxOp)
		fun=Function(paramNames, ev, wcName, goal=nomPerf, norm=norm, maximize=not lower, fixedParams=fixedParams)
		
		# Constraint
		con=StatConstr(nScrStat, self.beta)
		
		sd=0.01
		# Prepare optimizer
		optimizerDefaults={
			'stepBase': 4.0, 'meshBase': 32.0, 'initialMeshDensity': 32.0, 
			'maxStep': 1.0, 'stopStep': 0.01, 
			'protoset': 0, # minimal=0, maximal=1
			'rounding': 0, 'modelOrdering': True, 
			'roundOnFinestMeshEntry': False, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': False, 'simplicalUpdate': False, 'powellUpdate': True, 
			'secondOrderCorrection': True, 
			'maxiter': None, 'hmax': 1.0, 
			# 'sufficientDescent': sd
		}
		optimizerDefaults.update(self.optimizerOptions)
		
		opt=optimizerClass("QPMADS")(
			fun, paramLo, paramHi, 
			constraints=con, clo=np.array([-np.inf]), chi=np.array([0.0]), scaling=scale, 
			**optimizerDefaults
		)
		collector.reset()
		# Install plugins
		if self.debug>1:
			opt.installPlugin(optReporter(nScrStat, ev, wcName, lower))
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
			'beta': self.beta, 
			'scr_stat': screenedStatNames, 
			'nominal': nomPerf, 
			'wc': worstPerf, 
			'evals': nevals, 
			'stat': solStat, 
			'op': solOp, 
			'dist': (opt.x[:nScrStat]**2).sum()**0.5, 
			'status': "OK"
		}
		if self.linearWc:
			result['linwc']=linPerf
		if lower:
			result['type']="lower"
		else:
			result['type']="upper"
		
		return result
	