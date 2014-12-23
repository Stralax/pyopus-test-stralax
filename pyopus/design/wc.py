"""
.. inheritance-diagram:: pyopus.design.wc
    :parts: 1

**Worst case analysis (PyOPUS subsystem name: WC)**

Computes the worst case performance of a circuit. Statistical parameters are 
assumed to be independent with zero mean and standard deviation equal to 1. 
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
		str="iter=%d perf=%e " % (opt.niter, perf)
		if self.nsph>0:
			str+="dist=%e " % (dist) 
		if self.hworst is not None:
			str+="hworst=%e " % (self.hworst)
		str+="worst=%e " % (self.worst)
		if 'step' in opt.__dict__:
			str+="%e " % (opt.step) 
		str+=self.wcName
		DbgMsgOut("WC", str)
		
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
		
class wcStopper(Plugin):
	"""
	Stops the algorithm when the angle between -x and the gradient of f 
	becomes smaller than a threshold given by relative tolerance 
	*angleTol* and the constraint function is close enough to *beta* 
	within relative tolerance *ctol*. 
	
	*n* is the number of statistical parameters
	
	*beta0* is the projected distance of statistical parameters 
	that are not being optimized. 
	
	*beta* is the constraint distance. 
	"""
	def __init__(self, constrTol, angleTol, maxStep, name, n, beta, beta0=0.0, debug=0):
		Plugin.__init__(self)
		self.constrTol=constrTol
		self.angleTol=angleTol
		self.maxStep=maxStep
		self.debug=debug
		self.name=name
		self.n=n
		self.beta=beta
		self.beta0=beta0
		
	def reset(self):
		self.it=None
		
	def __call__(self, x, ft, opt, annotation=None):
		angle=None
		stop=False
		try:
			if (
				self.constrTol is not None and self.angleTol is not None and 
				opt.xgo is not None and opt.modg is not None and opt.modH is not None and self.n>0
			):
				cdelta=np.abs(np.array([(x[:self.n]**2).sum()+self.beta0**2])**0.5-self.beta)
				cabstol=self.beta*self.constrTol
				g=(opt.modg.reshape(x.size)+np.dot(opt.modH, (x-opt.xgo).reshape((x.size,1))).reshape(x.size))[:self.n]
				xv=-x[:self.n]
				angle=np.arccos((g*xv).sum()/(g**2).sum()**0.5/(xv**2).sum()**0.5)*180/np.pi
				if angle<self.angleTol and cdelta<cabstol and opt.step<=self.maxStep:
					stop=True
					self.it=opt.niter
					self.x=x
				
				if self.debug:
					DbgMsgOut("STOP", "h=%.8e angle=%f %s" % (cdelta, angle, self.name))
					if stop:
						DbgMsgOut("STOP", "Stopping %s at %d" % (self.name, opt.niter))
				
		except:
			raise
		
		
		opt.stop=opt.stop or stop
		
		# Return annotation
		return None
		
		

class WorstCase(JobDispatcher):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, debug=0, 
		beta=3.0, initialWorstOp=True, linearWc=True, screening=True, screenedLinearWc=False, 
		wcStepTol=0.01, stepTol=0.0001, constrTol=0.01, angleTol=10, 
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
		
		*beta* is the maximal distance from the origin in the space 
		of statistical parameters. If it is a vector or a list the worst 
		cases corresponding to all values are computed. 
		
		*initialWorstOp* - compute initial worst operating parameters
		
		If *linearWc* is set to ``True`` the initial point for 
		statistical parameters is chosen using linear worst case 
		analysis. Otherwise the initial point is at the origin. 
		
		If *screening* is set to ``True`` the parameters are screened 
		before the actual worst case computation takes place. 
		
		If *screenedLinearWc* is ``True`` the screened out statistical 
		parameters are set to linear worst case values. 
		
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
		
		*stepTol* is the step tolerance for stopping the algorithm. 
		
		*constrTol* is the constraint violation tolerance for stopping 
		the algorithm. 
		
		*angleTol* is the gradient angle tolerance in degrees for 
		stopping the algorithm. 
		
		
		The results are returned as a list of dictionaries with the
		following members:
		
		* ``name`` - name of the performance measure
		* ``beta`` - targeted distance of statistical parameters
		* ``type`` - ``lower`` or ``upper``
		* ``nominal`` - nominal performance
		* ``nominal_wcop`` - performance at nominal statistical 
		  parameters and initial worst case op parameters
		* ``scr_stat`` - list of statistical parameters (screened)
		* ``scr_op`` - list of op parameters (screened)
		* ``linwc`` - performance at linearized worst case
		* ``wc`` - worst case performance
		* ``op`` - operating parameter values at worst case
		* ``stat`` - statistica parameter values at worst case
		* ``dist`` - distance of solution from origin 
		  (statistical parameters)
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
		self.beta=beta
		self.initialWorstOp=initialWorstOp
		self.linearWc=linearWc
		self.evaluatorOptions=evaluatorOptions
		self.ppeOptions=ppeOptions
		self.screening=screening
		self.screenedLinearWc=screenedLinearWc
		self.sensOptions=sensOptions
		self.screenOptions=screenOptions
		self.opOptimizerOptions=opOptimizerOptions
		self.optimizerOptions=optimizerOptions
		self.wcStepTol=wcStepTol
		self.stepTol=stepTol
		self.constrTol=constrTol
		self.angleTol=angleTol
		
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
		
		isList=False
		try:
			nbeta=len(self.beta)
			isList=True
		except:
			nbeta=1
		
		ii=0
		for jj in range(nbeta):
			if not isList:
				jj=None
			for wcName in self.names:
				# A job is (wcIndex, betaIndex, name, isLower)
				if 'upper'in self.measures[wcName]:
					self.jobs.append((ii, jj, wcName, False))
					ii+=1
				if 'lower'in self.measures[wcName]:
					self.jobs.append((ii, jj, wcName, True))
					ii+=1
			if not isList:
				break
		
		self.jobs.reverse()
		self.results=[None]*len(self.jobs)
	
	def nextJob(self):
		if len(self.jobs)>0:
			return self.jobs.pop()
		else:
			return None
			
	def processJob(self, descriptor):
		index, betaIndex, name, lower = descriptor
		if betaIndex is None:
			beta=self.beta
		else:
			beta=self.beta[betaIndex]
			
		return self.compute(beta, name, lower)
	
	def processResult(self, descriptor, result):
		index, betaIndex, name, lower = descriptor
		self.results[index]=result
		if self.debug>1:
			DbgMsgOut("WC", self.formatResults())
	
	def __call__(self, wcNameList=None):
		self.names=wcNameList
		if self.names is None:
			names=self.measures.keys()
		self.run()
		return self.results
	
	def compute(self, beta, wcName, lower=True):
		stepScaling=16
		perturbationScaling=5 # 8 # 5
		screenThreshold=0.01 # 0.0005
		maximalStopperStep=0.1
		if self.debug:
			if lower:
				str="lower"
			else:
				str="upper"
			DbgMsgOut("WC", "Running %s, %s at beta=%e" % (wcName, str, beta))
		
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
		if self.initialWorstOp:
			# Nominal + 2n extreme variations
			if self.debug:
				DbgMsgOut("WC", "  Evaluating extreme op variations and nominal point")
			
			pset=np.zeros((2*len(opNames)+1,len(opNames)))
			for ii in range(len(opNames)):
				# Positive variation
				pset[1+2*ii][:]=opList["init"]
				pset[1+2*ii][ii]=opList["hi"][ii]
				# Negative variation
				pset[2+2*ii][:]=opList["init"]
				pset[2+2*ii][ii]=opList["lo"][ii]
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
		opt=optimizerClass("ParallelPointEvaluator")(
			fun, [GenPointSet(pset)], **self.ppeOptions
		)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(0, ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(opList["init"])
		opt.run()
		nevals+=opt.niter
		
		# Extract nominal 
		nomPerf=collector.history[0]
		
		if self.initialWorstOp:
			# Construct worst corner
			if self.debug:
				DbgMsgOut("WC", "  Constructing worst op parameters.")
				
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
				DbgMsgOut("WC", "  Confirming worst op parameters.")
				
			optimizerDefaults={
				# 'stepBase': 2, 'meshBase': 16, 'initialMeshDensity': 8.0,
				## 'stepBase': 2, 'meshBase': 4, 'initialMeshDensity': 32, 
				## 'maxStep': 1, 'stopStep': 0.1,
				'stepBase': 4, 'meshBase': 16, 'initialMeshDensity': 16384, 
				'maxStep': 1, 'stopStep': self.wcStepTol, 
				'protoset': 0, # minimal=0, maximal=1
				'unifmat': 5, # 5=nxn Sobol
				'generator': 2, # UniMADS
				'rounding': 0, 'modelOrdering': True, 
				'roundOnFinestMeshEntry': True, 
				'speculativePollSearch': True, 'speculativeModelSearch': False, 
				'model': True, 
				'HinitialDiag': 0.0, 
				'boundSnap': True, 'boundSlide': True, 
				'qpFeasibilityRestoration': False, 
				'stepCutAffectsUpdate': True, 'speculativeStepAffectsUpdate': True, 
				'rho':16, 'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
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
			# opt=QPMADS(
			opt=optimizerClass("QPMADS")(
				fun, opLo, opHi, 
				scaling=(opHi-opLo)/stepScaling, debug=0,  # 4
				**optimizerDefaults
			)
			collector=evalCollector(ev, wcName)
			if self.debug>1:
				opt.installPlugin(optReporter(0, ev, wcName, lower))
			opt.installPlugin(collector)
			opt.reset(worstOpx)
			opt.run()
			nevals+=opt.niter
			
			# Extract worst op parameters
			worstOpx=opt.x
			worstOp=paramDict(worstOpx, opNames)
			
			# Extract performance at worst op parameters
			nomPerfWc=collector.history[opt.bestIter-1]
			
			# Starting point for main optimization
			atOpx=worstOpx
			atOp=worstOp
		else:
			# No initial worst op parameter computation
			worstOpx=None
			worstOp=None
			nomPerfWc=None
			
			# Starting point for main optimization
			atOpx=opList["init"]
			atOp=paramDict(atOpx, opNames)
		
		# Screening
		statList=listParamDesc(self.statParamDesc, statNames)
		nStat=len(self.statParamDesc)
		
		# Sensitivity computation
		if self.screening or self.linearWc:
			if self.debug:
				DbgMsgOut("WC", "  Computing sensitivity")
			
			absPerturb=np.hstack((
				(statHi-statLo)/perturbationScaling, # 20% of stat hi-lo
				# np.ones(len(statNames))*beta*0.1, # 20% of beta
				(opHi-opLo)/perturbationScaling # 10% of op hi-lo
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
					"initial": atOpx
				}, 
				opNames
			)
			
			sens=Sensitivity(
				ev, [self.statParamDesc, worstOpParamDesc], sensNames, fixedParams=[self.fixedParams],  
				**sensDefaults
			)
			propDiff,delta=sens(np.hstack((np.zeros(nStat), atOpx)))
			propDiff=propDiff[wcName]
			nevals+=sens.neval
			norm=np.abs(beta*((propDiff/delta)[:nStat]**2).sum()**0.5)
			if norm==0.0:
				norm=1.0
		else:
			norm=1.0
		
		# Screen
		if self.screening:
			if self.debug:
				DbgMsgOut("WC", "  Screening")
			
			screenDefaults={
				'contribThreshold': screenThreshold # 0.01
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
		if self.linearWc and len(inNdxStat)>0: 
			sens=(propDiff/delta)
			ssens=sens[:nStat]
			if not self.screenedLinearWc:
				ssens[outNdxStat]=0.0
			iniStat=beta*ssens/(ssens**2).sum()**0.5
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
			paramDict(atOpx, opNames, outNdxOp)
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
			iniStat[inNdxStat]*(1.0-1e-7), paramList(atOp, opNames, inNdxOp)
		))
		
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/stepScaling # 4
		# Update scaling for statistical parameters
		# scale[:nScrStat]=beta/2
		
		fun=Function(paramNames, ev, wcName, goal=nomPerf, norm=norm, maximize=not lower, fixedParams=fixedParams)
		
		# Constraint
		con=StatConstr(nScrStat, beta, betaProj)
		
		# Prepare constraint Jacobian
		cJ=StatConstrJac(nScrStat, beta, betaProj)
		
		sd=0.01
		# Prepare optimizer
		optimizerDefaults={
			#'stepBase': 8.0, 'meshBase': 32.0, 'initialMeshDensity': 32.0, 
			#'maxStep': 1.0, 'stopStep': 0.01, 
			'stepBase': 4.0, 'meshBase': 16.0, 'initialMeshDensity': 16384.0,
			'maxStep': 1.0, 'stopStep': self.stepTol,
			'protoset': 0, # minimal=0, maximal=1
			'unifmat': 5, # 5 = nxn Sobol
			'generator': 2, # UniMADS
			'rounding': 0, 'modelOrdering': True, 'lastDirectionOrdering': True, 
			'roundOnFinestMeshEntry': True, 
			'speculativePollSearch': True, 'speculativeModelSearch': False, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'qpFeasibilityRestoration': False, 
			'stepCutAffectsUpdate': True, 'speculativeStepAffectsUpdate': True, 
			'rho':16, 'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': True, 'simplicalUpdate': True, 'powellUpdate': False, 
			'boundStepMirroring': False, 
			'linearUpdateExtend': False, 
			'forceRegression': True, 
			'secondOrderCorrection': False, # 'debug': 2, 
			'maxiter': None, 'hmax': 100.0, 
			'cache': True, 
			# 'sufficientDescent': sd
		}
		optimizerDefaults.update(self.optimizerOptions)
		
		# opt=QPMADS(
		opt=optimizerClass("QPMADS")(
			fun, paramLo, paramHi, 
			constraints=con, clo=np.array([-np.inf]), chi=np.array([0.0]), cJ=cJ, scaling=scale, 
			**optimizerDefaults
		)
		collector.reset()
		
		# Install plugins
		if self.debug>1:
			opt.installPlugin(optReporter(nScrStat, ev, wcName, lower, betaProj))
		opt.installPlugin(collector)
		# stopper=wcStopper(self.constrTol, self.angleTol, nScrStat, beta, betaProj)
		stopper=wcStopper(
			constrTol=self.constrTol, angleTol=self.angleTol, maxStep=maximalStopperStep, 
			name=wcName, n=nScrStat, beta=beta, beta0=betaProj, debug=self.debug
		)
		
		opt.installPlugin(stopper)
		
		opt.reset(paramIni)
		opt.run()
		
		# Use stopper's iteration
		if stopper is not None and stopper.it is not None:
			it=stopper.it
			x=stopper.x
		else:
			it=opt.bestIter
			x=opt.x
			
		# Extract statistical parameters
		solStat=paramDict(x[:nScrStat], screenedStatNames)
		solStat.update(paramDict(iniStat, statNames, outNdxStat))
		
		# Extract operating parameters
		solOp=paramDict(x[nScrStat:], screenedOpNames)
		solOp.update(paramDict(atOpx, opNames, outNdxOp))
		
		# Extract worst case 
		worstPerf=collector.history[it-1]
		linPerf=collector.history[0]
		nevals+=opt.niter
		
		result={
			'name': wcName, 
			'beta': beta, 
			'scr_stat': screenedStatNames,
			'scr_op': screenedOpNames, 
			'nominal': nomPerf, 
			'nominal_wcop': nomPerfWc, 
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
			if res is None:
				continue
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