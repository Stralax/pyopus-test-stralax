"""
.. inheritance-diagram:: pyopus.design.wcd
    :parts: 1

**Worst case distance analysis (PyOPUS subsystem name: WCD)**

Computes the worst case distances circuit's performances. Statistical 
parameters are assumed to be independent with zero mean and standard 
deviation equal to 1. 
""" 

# from qpmads import QPMADS
from wc import WorstCase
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
	def __init__(self, n, beta0=0.0):
		"""
		Function - distance from origin. 
		
		First *n* parameters are statistical parameters. 
		"""
		self.n=n 
		self.beta0=beta0
		
	def __call__(self, x):
		return np.array((x[:self.n]**2).sum())+self.beta0**2
	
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
	def __init__(self, nsph, evaluator, beta0, wcdSign, wcName, goal, lower):
		Reporter.__init__(self)
		self.nsph=nsph
		self.evaluator=evaluator
		self.beta0=beta0
		self.wcdSign=wcdSign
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
		dist=self.wcdSign*(x[:self.nsph]**2+self.beta0**2).sum()**0.5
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

class wcdStopper(Plugin):
	"""
	Stops the algorithm when the angle between x and the gradient of c 
	becomes smaller than a threshold given by relative tolerance 
	*angleTol* and the constraint function is close enough to 0
	within tolerance *constrTol*. 
	
	*n* is the number of statistical parameters
	"""
	def __init__(self, constrTol, angleTol, maxStep, name, n, wcdSign, debug=0):
		Plugin.__init__(self)
		self.constrTol=constrTol
		self.angleTol=angleTol
		self.n=n
		self.wcdSign=wcdSign
		self.maxStep=maxStep
		self.debug=debug
		self.name=name
		
	def reset(self):
		self.it=None
	
	def optimality(self, x, ct, opt):
		if (
			self.constrTol is not None and self.angleTol is not None and 
			opt.xgo is not None and opt.modJ is not None and self.n>0
		):
			cdelta=np.abs(ct)
			g=(opt.modJ.reshape(x.size))[:self.n]
			xv=x[:self.n]
			angle=np.arccos(self.wcdSign*(g*xv).sum()/(g**2).sum()**0.5/(xv**2).sum()**0.5)*180/np.pi
			return cdelta, angle 
		else:
			return None, None
	
	def __call__(self, x, ft, opt, annotation=None):
		stop=False
		
		# Check origin
		cdelta, angle = self.optimality(opt.xgo, opt.co, opt)
		if cdelta is not None and opt.step<=self.maxStep and cdelta<self.constrTol and angle<self.angleTol:
			stop=True
			self.it=opt.ito
			self.x=opt.xgo
		if self.debug and cdelta is not None:
			DbgMsgOut("STOP origin", "h=%.8e angle=%f %s" % (cdelta, angle, self.name))
			if stop:
				DbgMsgOut("STOP", "Stopping %s at %d" % (self.name, opt.niter))
				
		opt.stop=opt.stop or stop
		return None

class WorstCaseDistance(WorstCase):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, debug=0, 
		linearWc=True, alternating=True, 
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
		WorstCase.__init__(
			self, heads=heads, analyses=analyses, measures=measures, 
			statParamDesc=statParamDesc, opParamDesc=opParamDesc, fixedParams=fixedParams, debug=debug, 
			linearWc=linearWc, alternating=alternating, 
			maxPass=maxPass, wcStepTol=wcStepTol, stepTol=stepTol, 
			constrTol=constrTol, angleTol=angleTol, 
			stepScaling=stepScaling, perturbationScaling=perturbationScaling, 
			screenThreshold=screenThreshold, maximalStopperStep=maximalStopperStep, 
			evaluatorOptions=evaluatorOptions, ppeOptions=ppeOptions, 
			sensOptions=sensOptions, screenOptions=screenOptions, 
			opOptimizerOptions=opOptimizerOptions, optimizerOptions=optimizerOptions, 
			vm=vm, maxSlaves=maxSlaves, minSlaves=minSlaves
		)
		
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
		
		try:
			return self.compute(name, target, lower)
		except:
			DbgMsgOut("WCD", "Job failed")
			raise
			return None
	
	def processResult(self, descriptor, result):
		index, name, lower = descriptor
		self.results[index]=result
		if self.debug>1:
			DbgMsgOut("WCD", self.formatResults())
	
	def __call__(self, wcNameList=None):
		self.names=wcNameList
		if self.names is None:
			self.names=self.measures.keys()
		self.run()
		return self.results
	
	def wcdOptimization(self, atStatx, atOpx, lastStep, inNdxStat, inNdxOp, outNdxStat, outNdxOp, ev, beta0, wcdSign, target, norm, wcName, lower=True):
		# Linear worst case distance
		linDist=(atStatx**2).sum()**0.5
		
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
				
		# Join statistical and op parameters as initial point
		paramIni=np.hstack((
			atStatx[inNdxStat], atOpx[inNdxOp]
		))
		
		# Param scaling for op parameters
		scale=(paramHi-paramLo)/self.stepScaling
		
		# Function (distance)
		fun=Function(nScrStat)
		
		# Prepare gradient and Hessian
		gH=Function_gH(nScrStat)
		
		# Constraint
		con=Constraint(paramNames, ev, wcName, target, norm=norm, lower=lower, fixedParams=fixedParams)
		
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
		
		# Constraint depends on the wcd type
		if wcdSign>0:
			clo=np.array([0])
			chi=np.array([np.Inf])
		else:
			clo=np.array([-np.Inf])
			chi=np.array([0])
			
		opt=optimizerClass("QPMADS")(
			fun, paramLo, paramHi, fgH=gH, 
			constraints=con, clo=clo, chi=chi, scaling=scale, debug=0, 
			**optimizerDefaults
		)
		collector=evalCollector(ev, wcName)
		
		# Install plugins
		if self.debug>1:
			opt.installPlugin(wcdReporter(nScrStat, ev, beta0, wcdSign, wcName, target, lower))
		opt.installPlugin(collector)
		# 5%, 5 deg tol
		stopper=wcdStopper(
			constrTol=self.constrTol, angleTol=self.angleTol, maxStep=self.maximalStopperStep, 
			name=wcName, n=nScrStat, wcdSign=wcdSign, debug=self.debug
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
			'dist': wcdSign*(atStatx**2).sum()**0.5, 
			'stat': solStat, 
			'op': solOp, 
		}
		if self.linearWc:
			result['linwc']=linPerf
			result['lindist']=linDist
		
		return result, atStatx, atOpx, opt.step, nevals
	
	def compute(self, wcName, target, lower=True):
		if self.debug:
			if lower:
				str="lower"
			else:
				str="upper"
			DbgMsgOut("WCD", "Running %s, %s" % (wcName, str))
		
		# Construct evaluator
		ev=self.constructEvaluator(wcName, lower)
		
		# Intial statistical parameters
		atStatx=np.zeros(self.nStat)
		
		# Evaluations counter
		nevals=[]
		
		# Worst op parameters
		result, atOpx, nev = self.opWorstCase(ev, wcName, lower=lower)
		nevals.append(nev)
		
		# Initial worst performance
		atWorstCase=result['nominal_wcop']
		
		# Determine the type of the WCD problem
		alternating=self.alternating
		if (lower and atWorstCase>=target) or (not lower and atWorstCase<=target):
			wcdSign=1
		else:
			wcdSign=-1
			# Do not optimize alternating op and stat parameters when wcd is negative
			alternating=False
		if self.debug:
			if wcdSign>0:
				DbgMsgOut("WCD", "Positive wcd expected for %s, %s" % (wcName, str))
			else:
				DbgMsgOut("WCD", "Negative wcd expected for %s, %s" % (wcName, str))
		
		atPass=0
		inNdxStat=[]
		inNdxOp=[]
		lastStep=0.25
		while True:
			# Assume op parameters did not change
			opChanged=False
			
			# Confirm op parameters
			if alternating and atPass>0:
				# Start with small step
				result1, newAtOpx, nev = self.opWorstCase(ev, wcName, startStep=1.0/4**2, atStatx=atStatx, lower=lower)
				nevals.append(nev)
				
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
						DbgMsgOut("WCD", "  OP parameters changed")
					else:
						DbgMsgOut("WCD", "  OP parameters unchanged")
				
			# Sensitivity and screening
			if self.debug:
				DbgMsgOut("WCD", "  Computing sensitivity, %s, pass %d" % (wcName, atPass+1))
			
			if wcdSign>0:
				useType=lower
			else:
				useType=not lower
				
			incremental=False # False # (atPass==0)
			
			# Skip op sensitivity when alternating
			propDiff, delta, nev, inStat, inOp = self.sensitivityAndScreening(ev, atStatx, atOpx, wcName, useType, incremental=incremental, skipOp=alternating)
			nevals.append(nev)
			screenChanged=not (set(inStat).issubset(set(inNdxStat)) and set(inOp).issubset(set(inNdxOp)))
			
			# Set of screened parameters unchanged and op parameters values unchanged ... stop
			if not screenChanged and not opChanged:
				if self.debug:
					DbgMsgOut("WCD", "  Stopping")
				result['status']="OK"
				break
			
			# New parameter set - accumulate
			newNdxStat=set(inNdxStat).union(inStat)
			newNdxOp=set(inNdxOp).union(inOp)
			# New parameter set - replace
			# newNdxStat=set(inStat)
			# newNdxOp=set(inOp)
			
			# Report
			if self.debug:
				DbgMsgOut("WCD", "  Parameter set (%d)" % (len(newNdxStat)+len(newNdxOp)))
				for ii in newNdxStat:
					flag=" "
					if ii in inStat and ii not in inNdxStat:
						flag="*"
					DbgMsgOut("WCD", "    "+flag+self.statNames[ii])
				for ii in newNdxOp:
					flag=" "
					if ii in inOp and ii not in inNdxOp:
						flag="*"
					DbgMsgOut("WCD", "    "+flag+self.opNames[ii])
				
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
			
			# Use beta=3.0 for norm computation
			norm=np.abs(3.0*((propDiff/delta)[:self.nStat]**2).sum()**0.5)
			if norm==0.0:
				norm=1.0
			
			# Compute linear worst case distance point
			# if atPass==0 and self.linearWc and len(inNdxStat)>0:
			if self.linearWc and len(inNdxStat)>0: 
				# Sensitivities to statistical parameters
				sens=(propDiff/delta)
				ssens=sens[:self.nStat]
				# Consider only screened parameters
				ssens[outNdxStat]=0.0
				# Compute sensitivity norm
				snorm=(ssens**2).sum()**0.5
				# Compute linear step length
				dl=(target-atWorstCase)/snorm
				# Limit step length to 10
				if dl>10.0:
					dl=10.0
				if dl<-10.0:
					dl=-10.0
				# Compute step
				atStatdxLin=dl*ssens/snorm
				atStatxLin=atStatx+atStatdxLin
				# Slide along boundary
				atStatxLin=np.where(atStatxLin>self.statHi, self.statHi, atStatxLin)
				atStatxLin=np.where(atStatxLin<self.statLo, self.statLo, atStatxLin)
				# Move
				atStatx=atStatxLin
			
			# Compute beta0 corresponding to screened out statistical parameters
			beta0=(np.array(atStatx)[outNdxStat]**2).sum()**0.5
			
			# Main optimization
			if self.debug:
				DbgMsgOut("WCD", "  Optimization, %s, pass %d" % (wcName, atPass+1))
			
			result1, atStatx, atOpx, lastStep, nev = self.wcdOptimization(atStatx, atOpx, lastStep*4, inNdxStat, inNdxOp, outNdxStat, outNdxOp, ev, beta0, wcdSign, target, norm, wcName, lower)
			nevals.append(nev)
			
			# Get new worst case
			atWorstCase=result1['wc']
			
			# Ignore linear wc result for all but the first pass
			if atPass>0 or not self.linearWc:
				del result1['linwc']
				del result1['lindist']
			result.update(result1)
		
			# Increase pass count
			atPass+=1
			
			if atPass>=self.maxPass:
				if self.debug:
					DbgMsgOut("WCD", "  Maximum number of passes reached, stopping (%s)" % wcName)
				result['status']="FAILED"
				break
			
			print wcName, atPass, ":", nevals, " ..", np.array(nevals).sum()
			
		result['name']=wcName
		result['target']=target
		result['passes']=atPass
		if lower:
			result['type']="lower"
		else:
			result['type']="upper"
		result['evals']=np.array(nevals).sum()
		print nevals
		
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
			txt+="%*.*e" % (nResult, nPrec, res['target'])
			txt+=" nom=%*.*e" % (nResult, nPrec, res['nominal'])
			txt+=" wcop=%*.*e" % (nResult, nPrec, res['nominal_wcop'])
			if self.linearWc:
				txt+=" lin_wcd=%*.*e" % (nResult, nPrec, res['lindist'])
			txt+=" wc=%*.*e wcd=%*.*e neval=%*d" % (nResult, nPrec, res['wc'], nResult, nPrec, res['dist'], nEvalPrec, res['evals'])
			txt+=" %d" % res['passes']
			txt+=" "+res['status']+"\n"
		
		return txt
	