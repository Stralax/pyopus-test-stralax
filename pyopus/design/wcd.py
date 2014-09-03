"""
.. inheritance-diagram:: pyopus.design.wcd
    :parts: 1

**Worst case distance analysis (PyOPUS subsystem name: WCD)**

Computes the worst case distances circuit's performances. Statistical 
parameters are assumed to be independent with zero mean and standard 
deviation equal to 1. 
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
		print "iter=", opt.niter, 
		print "perf=", perf, 
		if self.hworst is not None:
			print "hworst=", self.hworst, 
		print "worst=", self.worst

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
		print "iter=", opt.niter, 
		print "dist=", dist, 
		print "h=", h, 
		print "h_worst=", self.hworst, 
		print "wcd=", self.wcd, 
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

class WorstCaseDistance(object):
	def __init__(
		self, heads, analyses, measures, 
		statParamDesc, opParamDesc, fixedParams=None, debug=0, 
		opCorners=True, linearWc=True, screening=True, 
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
		
		The results are returned as a list of dictionaries with the
		following members:
		
		* ``name`` - name of the performance measure
		* ``type`` - ``lower`` or ``upper``
		* ``nominal`` - nominal performance
		* ``linwcd_perf`` - performance at linearized worst case 
		  distance point
		* ``wcd_perf`` - performance at worst case distance point
		* ``scr_stat`` - list of statistical parameters (screened)
		* ``lindist`` - linearized worst case distance
		* ``dist`` - worst case distance
		* ``op`` - operating parameter values at the worst case 
		  distance point
		* ``stat`` - statistica parameter values at worst case 
		  distance point
		* ``evals`` - number of evaluations
		* ``status`` - ``OK`` or ``EVAL FAIL``
		"""
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.statParamDesc=statParamDesc
		self.opParamDesc=opParamDesc
		self.debug=debug
		self.opCorners=opCorners
		self.linearWc=linearWc
		self.evaluatorOptions=evaluatorOptions
		self.ppeOptions=ppeOptions
		self.screening=screening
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
		Computes the worst case distances. 
		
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
					DbgMsgOut("WCD", "Computing worst case distance of "+wcName+" upper")
				res=self.compute(wcName, self.measures[wcName]["upper"], False)
				self.results.append(res)
				if self.debug>1:
					print self.formatResults()
			if 'lower'in self.measures[wcName]:
				if self.debug:
					DbgMsgOut("WCD", "Computing worst case distance of "+wcName+" lower")
				res=self.compute(wcName, self.measures[wcName]["lower"], True)
				self.results.append(res)
				if self.debug>1:
					print self.formatResults()
			
		return self.results
		
	def compute(self, wcName, target, lower=True):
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
		if self.opCorners:
			# Exhaustive corner search
			if self.debug:
				DbgMsgOut("WCD", "  Evaluating op corners and nominal point")
			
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
				DbgMsgOut("WCD", "  Evaluating nominal point")
			
			# Nominal only
			pset=np.zeros((1,len(opNames)))
		
		# Add nominal (as first point)
		pset[0][:]=np.array(opList["init"])
			
		# Prepare function
		fun=PerfFunction(opNames, ev, wcName, 1.0, maximize=not lower, fixedParams=fixedParams)
		
		# Prepare point evaluator
		opt=optimizerClass("ParallelPointEvaluator")(fun, [GenPointSet(pset)], **self.ppeOptions)
		collector=evalCollector(ev, wcName)
		if self.debug>1:
			opt.installPlugin(optReporter(ev, wcName, lower))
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
				DbgMsgOut("WCD", "  Computing sesitivity")
			
			absPerturb=np.hstack((
				(statHi-statLo)*0.1, # 10% of hi-lo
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
		if self.linearWc:
			sens=(propDiff/delta)
			ssens=sens[inNdxStat]
			snorm=(ssens**2).sum()**0.5
			dl=(target-nomPerf)/snorm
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
		scale=(paramHi-paramLo)/4
		scale[:nScrStat]=3.0/2
				
		# Function (distance)
		fun=Function(nScrStat)
		
		# Prepare gradient and Hessian
		gH=Function_gH(nScrStat)
		
		# Constraint
		con=Constraint(paramNames, ev, wcName, target, norm=norm, lower=lower, fixedParams=fixedParams)
		
		sd=0.01
		
		# Prepare optimizer
		optimizerDefaults={
			'stepBase': 2, 'meshBase': 16, 'initialMeshDensity': 8.0, 
			'maxStep': 1.0, 'stopStep': 0.1, 
			'protoset': 0, # minimal=0, maximal=1
			'rounding': 0, 'modelOrdering': True, 
			'roundOnFinestMeshEntry': True, 
			'model': True, 
			'HinitialDiag': 0.0, 
			'boundSnap': True, 'boundSlide': True, 
			'rhoNeg': 1.0, 'modelSearchStepLimit': 1, 'modelSearchShrinkFactor': 2.0, 
			'linearUpdate': False, 'simplicalUpdate': False, 'powellUpdate': True, 
			'forceRegression': True, 
			'secondOrderCorrection': True, 
			'maxiter': None, 'hmax': 100.0, 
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
			'nominal': nomPerf, 
			'wcd_perf': worstPerf, 
			'dist': (opt.x[:nScrStat]**2).sum()**0.5, 
			'evals': nevals, 
			'stat': solStat, 
			'op': solOp, 
			'status': "OK"
		}
		if self.linearWc:
			result['linwcd_perf']=linPerf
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
			txt+="%*s" % (nMeasureName, res['name'])
			if res['type']=="upper":
				txt+=" < "
			else:
				txt+=" > "
			txt+="%*.*e" % (nResult, nPrec, res['target'])
			if self.linearWc:
				txt+=" lin_wcd=%*.*e" % (nResult, nPrec, res['lindist'])
			txt+=" wc=%*.*e wcd=%*.*e neval=%*d" % (nResult, nPrec, res['wcd_perf'], nResult, nPrec, res['dist'], nEvalPrec, res['evals'])
			txt+=" "+res['status']+"\n"
		
		return txt
	