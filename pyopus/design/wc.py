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

def fmtF(f, nResult=14, nPrec=5):
	if f is None:
		return "%*s" % (nResult, "-")
	else:
		return "%*.*e" % (nResult, nPrec, f)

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
		# print x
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
	
	def optimality(self, x, ft, opt):
		if (
			self.constrTol is not None and self.angleTol is not None and 
			opt.xgo is not None and opt.modg is not None and opt.modH is not None and self.n>0
		):
			cdelta=np.abs(np.array([(x[:self.n]**2).sum()+self.beta0**2])**0.5-self.beta)
			cabstol=self.beta*self.constrTol
			g=(opt.modg.reshape(x.size)+np.dot(opt.modH, (x-opt.xgo).reshape((x.size,1))).reshape(x.size))[:self.n]
			# Use best point
			xv=-x[:self.n]
			angle=np.arccos((g*xv).sum()/(g**2).sum()**0.5/(xv**2).sum()**0.5)*180/np.pi
			return cdelta, angle 
		else:
			return None, None
		
	def __call__(self, x, ft, opt, annotation=None):
		# Tolerance
		cabstol=self.beta*self.constrTol
		
		stop=False
		
		# Check best point
		#cdelta, angle = self.optimality(opt.x, opt.f, opt)
		#if cdelta is not None and opt.step<=self.maxStep and cdelta<cabstol and angle<self.angleTol:
			#stop=True
			#self.it=opt.bestIter
			#self.x=opt.x
		#if self.debug and cdelta is not None:
			#DbgMsgOut("STOP best", "h=%.8e angle=%f %s" % (cdelta, angle, self.name))
			#if stop:
				#DbgMsgOut("STOP", "Stopping %s at %d" % (self.name, opt.niter))
		#if stop:
			#opt.stop=opt.stop or stop
			#return None
			
		# Check current point
		#cdelta, angle = self.optimality(x, ft, opt)
		#if cdelta is not None and opt.step<=self.maxStep and cdelta<cabstol and angle<self.angleTol:
			#stop=True
			#self.it=opt.niter
			#self.x=x
		#if self.debug and cdelta is not None:
			#DbgMsgOut("STOP current", "h=%.8e angle=%f %s" % (cdelta, angle, self.name))
			#if stop:
				#DbgMsgOut("STOP", "Stopping %s at %d" % (self.name, opt.niter))
		
		# Check origin
		cdelta, angle = self.optimality(opt.xgo, opt.fo, opt)
		if cdelta is not None and opt.step<=self.maxStep and cdelta<cabstol and angle<self.angleTol:
			stop=True
			self.it=opt.ito
			self.x=opt.xgo
		if self.debug and cdelta is not None:
			DbgMsgOut("STOP origin", "h=%.8e angle=%f %s" % (cdelta, angle, self.name))
			if stop:
				DbgMsgOut("STOP", "Stopping %s at %d" % (self.name, opt.niter))
				
		opt.stop=opt.stop or stop
		return None
	
class WorstCase(JobDispatcher):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, debug=0, 
		beta=3.0, linearWc=True, alternating=True, 
		maxPass=20, wcStepTol=0.01, stepTol=0.01, constrTol=0.01, angleTol=15, 
		stepScaling=4, perturbationScaling=64, screenThreshold=0.01, maximalStopperStep=0.5, 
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
		
		If *linearWc* is set to ``True`` the initial point for 
		statistical parameters is chosen using linear worst case 
		analysis. Otherwise the initial point is at the origin. 
		
		*maxPass* is the maximum number of main optimization runs. 
		
		*stepTol* is the step tolerance for stopping the algorithm. 
		
		*constrTol* is the constraint violation tolerance for stopping 
		the algorithm. 
		
		*angleTol* is the gradient angle tolerance in degrees for 
		stopping the algorithm. 
		
		*stepScaling* is the divider of the lo-hi range for computing 
		the problem scaling. 
		
		*perturbationScaling* is the divider for the lo-hi range for 
		computing the perturbation used in sensitivity computation. 
		
		*screenThreshold* is the threshold for parameter screening. 
		
		*maximalStopperStep* is the maximal step for which the main 
		optimization stopper is invoked to check the alignment of 
		gradients. 
		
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
		
		This is a callable object with at most oen argument. If given 
		the argument is a list of entries. Every entry is 
		
		* tuple of the form (name,type), where name is the measure name
		  and type is ``lower`` or ``upper``
		* string specifying the measure name. In this case the type 
		  of comuted worst case is given by the presence of the 
		  ``lower`` and the ``upper`` entries in the measure's 
		  description. 
		
		The results are returned as a list of dictionaries with the
		following members:
		
		* ``name`` - name of the performance measure
		* ``beta`` - targeted distance of statistical parameters
		* ``type`` - ``lower`` or ``upper``
		* ``passes`` - number of algorithm passes
		* ``evals`` - number of evaluations
		* ``status`` - ``OK`` or ``EVAL FAIL``
		* ``nominal`` - nominal performance
		* ``nominal_wcop`` - performance at nominal statistical 
		  parameters and initial worst case op parameters
		* ``linwc`` - performance at linearized worst case
		* ``wc`` - worst case performance
		* ``op`` - operating parameter values at worst case
		* ``stat`` - statistica parameter values at worst case
		* ``dist`` - distance of solution from origin 
		  (statistical parameters)
		"""
		JobDispatcher.__init__(self, vm=vm, maxSlaves=maxSlaves, minSlaves=minSlaves, debug=0)
		
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.statParamDesc=statParamDesc
		self.opParamDesc=opParamDesc
		self.debug=debug
		self.beta=beta
		self.linearWc=linearWc
		self.alternating=alternating
		self.evaluatorOptions=evaluatorOptions
		self.ppeOptions=ppeOptions
		self.sensOptions=sensOptions
		self.screenOptions=screenOptions
		self.opOptimizerOptions=opOptimizerOptions
		self.optimizerOptions=optimizerOptions
		self.maxPass=maxPass
		self.wcStepTol=wcStepTol
		self.stepTol=stepTol
		self.constrTol=constrTol
		self.angleTol=angleTol
		self.stepScaling=stepScaling # 16
		self.perturbationScaling=perturbationScaling # 64 # 5 # 8 # 5
		self.screenThreshold=screenThreshold # 0.01 # 0.01 # 0.0005
		self.maximalStopperStep=maximalStopperStep # 0.5 # 0.1 # 0.1
		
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
		
		# Parameter ranges
		self.opLo=np.array(listParamDesc(self.opParamDesc, self.opNames, "lo"))
		self.opHi=np.array(listParamDesc(self.opParamDesc, self.opNames, "hi"))
		self.statLo=np.array(listParamDesc(self.statParamDesc, self.statNames, "lo"))
		self.statHi=np.array(listParamDesc(self.statParamDesc, self.statNames, "hi"))
		
		# Nominal values
		self.opNom=np.array(listParamDesc(self.opParamDesc, self.opNames, "init"))
		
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
			for wcSpec in self.wcSpecs:
				# wcSpec is a tuple
				if type(wcSpec) is tuple:
					wcName, wcType = wcSpec
					self.jobs.append((ii, jj, wcName, wcType))
					ii+=1
				else:
					# Not a tuple, do those wc specs that are given in measures
					wcName=wcSpec
					# A job is (wcIndex, betaIndex, name, isLower)
					if 'upper'in self.measures[wcName]:
						self.jobs.append((ii, jj, wcName, "upper"))
						ii+=1
					if 'lower'in self.measures[wcName]:
						self.jobs.append((ii, jj, wcName, "lower"))
						ii+=1
			if not isList:
				break
		
		self.jobs.reverse()
		self.results=[None]*len(self.jobs)
	
	# Job management for parallel compotation
	def nextJob(self):
		if len(self.jobs)>0:
			return self.jobs.pop()
		else:
			return None
			
	def processJob(self, descriptor):
		index, betaIndex, wcName, wcType = descriptor
		if betaIndex is None:
			beta=self.beta
		else:
			beta=self.beta[betaIndex]
			
		return self.compute(beta, wcName, wcType=="lower")
	
	def processResult(self, descriptor, result):
		index, betaIndex, wcName, wcType = descriptor
		self.results[index]=result
		if self.debug>1:
			DbgMsgOut("WC", self.formatResults())
	
	def __call__(self, wcSpecs=None):
		self.wcSpecs=wcSpecs
		if self.wcSpecs is None:
			self.wcSpecs=self.measures.keys()
		self.run()
		return self.results
	
	# Evaluator
	def constructEvaluator(self, wcName, lower=True):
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
			DbgMsgOut("WC", "  Constructing evaluator, %s" % wcName)
			
		# Construct evaluator
		ev=Evaluator(self.heads, self.analyses, tmpMeasures, **self.evaluatorOptions)
		
		return ev
	
	# Worst case across op parameters
	def opWorstCase(self, ev, wcName, startStep=1.0, atStatx=None, lower=True):
		# Initial point for operating parameters
		fixedParams={}
		
		# Prepare list of fixed parameters
		fixedParams.update(self.fixedParams)
		
		# Add statistical parameters if given
		if atStatx is not None:
			fixedParams.update(
				paramDict(atStatx, self.statNames)
			)
		else:
			# Set statistical parameters to 0 if not given
			fixedParams.update(
				paramDict(np.zeros(self.nStat), self.statNames)
			)
		
		# Prepare function
		fun=Function(self.opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
					
		# No op starting point, do corners first
		
		# Evaluate extremes
		if self.debug:
			DbgMsgOut("WC", "  Evaluating extreme op variations and nominal point, %s" % wcName)
		
		pset=np.zeros((2*self.nOp+1,self.nOp))
		for ii in range(self.nOp):
			# Positive variation
			pset[1+2*ii][:]=self.opNom
			pset[1+2*ii][ii]=self.opHi[ii]
			# Negative variation
			pset[2+2*ii][:]=self.opNom
			pset[2+2*ii][ii]=self.opLo[ii]
		
		# Add nominal
		pset[0][:]=self.opNom
			
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(
			fun, [GenPointSet(pset)], **self.ppeOptions
		)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(0, ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(self.opNom)
		opt.run()
		nevals=opt.niter
		
		# Extract nominal 
		nomPerf=collector.history[0]
		result={'nominal': nomPerf}
		
		# Are there any op parameters
		if self.nOp==0:
			# No op parameters, stop
			if self.debug:
				DbgMsgOut("WC", "  No op parameters.")
			
			result['nominal_wcop']=nomPerf
			return result, np.array([]), nevals
		
		# Extract norm
		norm=np.array(collector.history).max()-np.array(collector.history).min()
		if norm==0.0:
			norm=1.0
		# print "norm", norm
		
		# Construct worst corner (starting point for op param optimization)
		if self.debug:
			DbgMsgOut("WC", "  Constructing worst op parameters, %s" % wcName)
			
		worstOpx=self.opNom.copy()
		for ii in range(self.nOp):
			pos=collector.history[1+2*ii]
			neg=collector.history[2+2*ii]
			if lower:
				if pos<nomPerf and pos<neg:
					worstOpx[ii]=self.opHi[ii]
				elif neg<nomPerf and neg<pos:
					worstOpx[ii]=self.opLo[ii]
			else:
				if pos>nomPerf and pos>neg:
					worstOpx[ii]=self.opHi[ii]
				elif neg>nomPerf and neg>pos:
					worstOpx[ii]=self.opLo[ii]
		
		# print "initial", worstOpx
		
		# Confirm by optimization
		if self.debug:
			DbgMsgOut("WC", "  Confirming worst op parameters, %s" % wcName)
			
		# Prepare function
		fun=Function(self.opNames, ev, wcName, norm, maximize=not lower, fixedParams=fixedParams)
					
		optimizerDefaults={
			# 'stepBase': 2, 'meshBase': 16, 'initialMeshDensity': 8.0,
			## 'stepBase': 2, 'meshBase': 4, 'initialMeshDensity': 32, 
			## 'maxStep': 1, 'stopStep': 0.1,
			'startStep': startStep, 
			'stepBase': 4, 'meshBase': 16, 'initialMeshDensity': 2.0**20, # 16384, 
			'maxStep': 1.0, 'stopStep': self.wcStepTol, 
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
			fun, self.opLo, self.opHi, 
			scaling=(self.opHi-self.opLo)/self.stepScaling, debug=0,  # 4
			**optimizerDefaults
		)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(0, ev, wcName, lower))
		opt.installPlugin(collector)
		opt.reset(worstOpx)
		opt.run()
		nevals+=opt.niter
		
		# Extract performance at worst op parameters
		result['nominal_wcop']=collector.history[opt.bestIter-1]
		
		return result, opt.x, nevals
	
	# Sensitivity computation
	def sensitivityAndScreening(self, ev, atStatx, atOpx, wcName, lower, incremental=False, skipOp=False):
		sensNames=self.statNames
		if not skipOp:
			sensNames=sensNames+self.opNames
		
		absPerturb=np.array((self.statHi-self.statLo)/self.perturbationScaling)
		if not skipOp:
			absPerturb=np.hstack((
				absPerturb, 
				(self.opHi-self.opLo)/self.perturbationScaling 
			))
			
		sensDefaults={
			"diffType": 1, 
			'absPerturb': absPerturb
		}
		sensDefaults.update(self.sensOptions)
		
		# Set init to atOpx and atStatx
		opParamDesc=dictParamDesc(
			{
				"lo": self.opLo, 
				"hi": self.opHi, 
				"initial": atOpx
			}, 
			self.opNames
		)
		statParamDesc=dictParamDesc(
			{
				"lo": self.statLo, 
				"hi": self.statHi, 
				"initial": atStatx
			}, 
			self.statNames
		)
			
		if incremental:
			incrementalMeasure=wcName
			incrementalMinimize=lower
		else:
			incrementalMeasure=None
			incrementalMinimize=True
		
		if not skipOp:
			sens=Sensitivity(
				ev, [statParamDesc, opParamDesc], sensNames, fixedParams=[self.fixedParams],  
				incrementalMeasure=incrementalMeasure, incrementalMinimize=incrementalMinimize, 
				**sensDefaults
			)
			propDiff,delta=sens(np.hstack((atStatx, atOpx)))
		else:
			sens=Sensitivity(
				ev, [statParamDesc], sensNames, fixedParams=[self.fixedParams, self.opParamDesc], 
				incrementalMeasure=incrementalMeasure, incrementalMinimize=incrementalMinimize, 
				**sensDefaults
			)
			propDiff,delta=sens(atStatx)
			
		propDiff=propDiff[wcName]
		nevals=sens.neval
		
		if self.debug:
			DbgMsgOut("WC", "  Screening, %s" % wcName)
		
		screenDefaults={
			'contribThreshold': self.screenThreshold # 0.01
		}
		screenDefaults.update(self.screenOptions)
		ilist=sens.screen(**screenDefaults)
		inNdx=ilist[wcName]["in"]
		outNdx=ilist[wcName]["out"]	
		
		inNdxStat=list(set(inNdx).intersection(range(self.nStat)))
		inNdxStat.sort()
		inNdxOp=list(np.array(list(set(inNdx).intersection(range(self.nStat,self.nStat+self.nOp))))-self.nStat)
		inNdxOp.sort()
		
		outNdxStat=list(set(outNdx).intersection(range(self.nStat)))
		outNdxStat.sort()
		outNdxOp=list(np.array(list(set(outNdx).intersection(range(self.nStat,self.nStat+self.nOp))))-self.nStat)
		outNdxOp.sort()
		
		if self.debug:
			DbgMsgOut("WCD", "  Keeping %d parameters" % len(inNdx))
			for ii in inNdx:
				DbgMsgOut("WC", "    "+sensNames[ii])
		
		return propDiff, delta, nevals, inNdxStat, inNdxOp
	
	def wcOptimization(self, atStatx, atOpx, lastStep, inNdxStat, inNdxOp, outNdxStat, outNdxOp, ev, beta, beta0, nomPerf, norm, wcName, lower=True):
		# Prepare fixed parameters
		fixedParams={}
		# Copy fixed parameters
		fixedParams.update(self.fixedParams)
		# Screened out statistical parameters initial point
		fixedParams.update(
			paramDict(atStatx, self.statNames, outNdxStat)
		)
		# Screened out op parameters initial point
		fixedParams.update(
			paramDict(atOpx, self.opNames, outNdxOp)
		)
		
		# Prepare optimization parameter names, bounds
		screenedStatNames=[]
		screenedOpNames=[]
		nScrStat=len(inNdxStat)
		for ii in inNdxStat:
			screenedStatNames.append(self.statNames[ii])
		for ii in inNdxOp:
			screenedOpNames.append(self.opNames[ii])
		paramNames=screenedStatNames+screenedOpNames
		
		# Prepare bounds
		paramLo=np.hstack((self.statLo[inNdxStat], self.opLo[inNdxOp]))
		paramHi=np.hstack((self.statHi[inNdxStat], self.opHi[inNdxOp]))
		
		# Join worst statistical and worst op parameters as initial point
		paramIni=np.hstack((
			atStatx[inNdxStat], atOpx[inNdxOp]
		))
		
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/self.stepScaling
		
		# Function
		fun=Function(paramNames, ev, wcName, goal=nomPerf, norm=norm, maximize=not lower, fixedParams=fixedParams)
		
		# Constraint
		con=StatConstr(nScrStat, beta, beta0)
		
		# Constraint Jacobian
		cJ=StatConstrJac(nScrStat, beta, beta0)
		
		# Prepare optimizer
		optimizerDefaults={
			#'stepBase': 8.0, 'meshBase': 32.0, 'initialMeshDensity': 32.0, 
			#'maxStep': 1.0, 'stopStep': 0.01, 
			'startStep': lastStep, 
			'stepBase': 4.0, 'meshBase': 16.0, 'initialMeshDensity': 2.0*20, # 16384.0,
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
		}
		optimizerDefaults.update(self.optimizerOptions)
		
		# opt=QPMADS(
		opt=optimizerClass("QPMADS")(
			fun, paramLo, paramHi, 
			constraints=con, clo=np.array([-np.inf]), chi=np.array([0.0]), cJ=cJ, scaling=scale, 
			**optimizerDefaults
		)
		collector=evalCollector(ev, wcName)
		
		# Install plugins
		if self.debug>1:
			opt.installPlugin(optReporter(nScrStat, ev, wcName, lower, beta0))
		opt.installPlugin(collector)
		
		stopper=wcStopper(
			constrTol=self.constrTol, angleTol=self.angleTol, maxStep=self.maximalStopperStep, 
			name=wcName, n=nScrStat, beta=beta, beta0=beta0, debug=self.debug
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
		solStat.update(paramDict(atStatx, self.statNames, outNdxStat))
		atStatx=np.array(paramList(solStat, self.statNames))
		
		# Extract operating parameters
		solOp=paramDict(x[nScrStat:], screenedOpNames)
		solOp.update(paramDict(atOpx, self.opNames, outNdxOp))
		atOpx=np.array(paramList(solOp, self.opNames))
		
		# Extract worst case 
		worstPerf=collector.history[it-1]
		linPerf=collector.history[0]
		nevals=opt.niter
		
		result={
			'wc': worstPerf, 
			'stat': solStat, 
			'op': solOp, 
			'dist': (atStatx**2).sum()**0.5, 
		}
		if self.linearWc:
			result['linwc']=linPerf
		
		return result, atStatx, atOpx, opt.step, nevals
	
	def compute(self, beta, wcName, lower=True):
		# Blank result structure
		result={
			'name': wcName, 
			'beta': beta, 
			'type': 'lower' if lower else 'upper', 
			'passes': 0, 
			'evals': 0, 
			'status': None, 
			'nominal': None, 
			'nominal_wcop': None, 
			'linwc': None, 
			'wc': None, 
			'op': None, 
			'stat': None, 
			'dist': None
		}
		
		if self.debug:
			DbgMsgOut("WC", "Running %s, %s at beta=%e" % (wcName, result['type'], beta))
		
		# Construct evaluator
		ev=self.constructEvaluator(wcName, lower)
		
		# Intial statistical parameters
		atStatx=np.zeros(self.nStat)
		
		# Evaluations counter
		nevals=[]
		
		# Worst op parameters
		result1, atOpx, nev = self.opWorstCase(ev, wcName, lower=lower)
		nevals.append(nev)
		result.update(result1)
		
		# Initial worst performance
		atWorstCase=result['nominal_wcop']
		# print "initial", atWorstCase, atOpx
		
		atPass=0
		inNdxStat=[]
		inNdxOp=[]
		lastStep=0.25
		while True:
			# Assume op parameters did not change
			opChanged=False
			
			# Confirm op parameters
			if self.alternating and atPass>0:
				# print "before", atWorstCase, atOpx
			
				# Start with small step
				result1, newAtOpx, nev = self.opWorstCase(ev, wcName, startStep=1.0/4**2, atStatx=atStatx, lower=lower)
				nevals.append(nev)
				# print "after", atWorstCase, atOpx
				
				# Get new worst case
				newWorstCase=result1['nominal_wcop']
				
				if (
						((lower and newWorstCase<atWorstCase) or (not lower and newWorstCase>atWorstCase)) and 
						(np.abs(newWorstCase-atWorstCase)/np.abs(result['nominal']-atWorstCase)>=self.constrTol)
				): 
					opChanged=True
					atOpx=newAtOpx
					atWorstCase=newWorstCase
				
				if self.debug:
					# print atOpx
					# print newAtOpx
					if opChanged:
						DbgMsgOut("WC", "  OP parameters changed")
					else:
						DbgMsgOut("WC", "  OP parameters unchanged")
			
			# Do we have stat parameters
			if self.nStat==0:
				# No stat parameters, stop
				if self.debug:
					DbgMsgOut("WC", "  No stat parameters.")
			
				result['status']="OK"
				result['passes']=1
				result['evals']=np.array(nevals).sum()
				result['stat']=np.array([])
				result['op']=paramDict(atOpx, self.opNames)
				result['wc']=result['nominal_wcop']
				return result
				
			# Sensitivity and screening
			if self.debug:
				DbgMsgOut("WC", "  Computing sensitivity, %s, pass %d" % (wcName, atPass+1))
			
			incremental=False # (atPass==0)
			propDiff, delta, nev, inStat, inOp = self.sensitivityAndScreening(ev, atStatx, atOpx, wcName, lower, incremental=incremental, skipOp=self.alternating)
			nevals.append(nev)
			screenChanged=not (set(inStat).issubset(set(inNdxStat)) and set(inOp).issubset(set(inNdxOp)))
			
			# Is the set of screened parameters unchanged
			if not screenChanged and not opChanged:
				if self.debug:
					DbgMsgOut("WC", "  Stopping")
				result['status']="OK"
				break
						
			# New parameters set - accumulate
			newNdxStat=set(inNdxStat).union(inStat)
			newNdxOp=set(inNdxOp).union(inOp)
			
			# Report
			if self.debug:
				DbgMsgOut("WC", "  Parameter set (%d)" % (len(newNdxStat)+len(newNdxOp)))
				for ii in newNdxStat:
					flag=" "
					if ii in inStat and ii not in inNdxStat:
						flag="*"
					DbgMsgOut("WC", "    "+flag+self.statNames[ii])
				for ii in newNdxOp:
					flag=" "
					if ii in inOp and ii not in inNdxOp:
						flag="*"
					DbgMsgOut("WC", "    "+flag+self.opNames[ii])
				
			# Update
			inNdxStat=newNdxStat
			inNdxOp=newNdxOp
			
			# Complement
			outNdxStat=list(set(range(self.nStat)).difference(inNdxStat))
			outNdxOp=list(set(range(self.nOp)).difference(inNdxOp))
			
			# Make it a list and sort it
			inNdxStat=list(inNdxStat)
			inNdxOp=list(inNdxOp)
			inNdxStat.sort()
			inNdxOp.sort()
			
			# Compute the norm of the performance measure 
			norm=np.abs(beta*((propDiff/delta)[:self.nStat]**2).sum()**0.5)
			if norm==0.0:
				norm=1.0
			
			# Compute linear worst case for statistical parameters, use it as initial point in first pass
			# if atPass==0 and self.linearWc and len(inNdxStat)>0:
			if self.linearWc and len(inNdxStat)>0: 
				# Sensitivities to statistical parameters
				sens=(propDiff/delta)
				ssens=sens[:self.nStat]
				# beta0
				# beta0=(np.array(atStatx)[outNdxStat]**2).sum()**0.5
				# Consider only screened parameters
				ssens[outNdxStat]=0.0
				# Compute linear worst case of statistical parameters
				# Multiply by 1-1e-7 to make sure initial point is feasible
				# atStatxLin=(1.0-1e-7)*((beta**2-beta0**2)**0.5)*ssens/(ssens**2).sum()**0.5
				atStatxLin=(1.0-1e-7)*beta*ssens/(ssens**2).sum()**0.5
				if lower:
					atStatxLin=-atStatxLin
				# atStatx[inNdxStat]=atStatxLin[inNdxStat]
				atStatx=atStatxLin
				
			# Compute beta0 corresponding to screened out statistical parameters
			beta0=(np.array(atStatx)[outNdxStat]**2).sum()**0.5
			
			# Main optimization
			if self.debug:
				DbgMsgOut("WC", "  Optimization, %s, pass %d" % (wcName, atPass+1))
			
			result1, atStatx, atOpx, lastStep, nev = self.wcOptimization(atStatx, atOpx, lastStep*4, inNdxStat, inNdxOp, outNdxStat, outNdxOp, ev, beta, beta0, result['nominal'], norm, wcName, lower)
			nevals.append(nev)
			
			# Get new worst case
			atWorstCase=result1['wc']
			
			# Ignore linear wc result for all but the first pass
			if atPass>0 or not self.linearWc:
				del result1['linwc']
			result.update(result1)
		
			# Increase pass count
			atPass+=1
			
			if atPass>=self.maxPass:
				if self.debug:
					DbgMsgOut("WC", "  Maximum number of passes reached, stopping (%s)" % wcName)
				result['status']="FAILED"
				break
			
			print wcName, atPass, ":", nevals, " ..", np.array(nevals).sum()
			
		result['passes']=atPass
		result['evals']=np.array(nevals).sum()
		# print nevals
		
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
			txt+=" < " if res['type']=='upper' else " > "
			txt+=fmtF(res["wc"], nResult, nPrec)
			txt+=" nom="+fmtF(res["nominal"], nResult, nPrec)
			txt+=" lin="+fmtF(res["linwc"], nResult, nPrec)
			txt+=" beta="+fmtF(res["dist"], nResult, nPrec)
			txt+=" neval=%*d" % (nEvalPrec, res['evals'])
			txt+=" %d" % res['passes']
			txt+=" "+res['status']+"\n"
		
		return txt
	