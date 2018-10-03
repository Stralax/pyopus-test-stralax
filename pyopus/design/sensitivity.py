"""
.. inheritance-diagram:: pyopus.design.sensitivity
    :parts: 1

**Sensitivity analysis (PyOPUS subsystem name: SENS)**

Uses finite differences to estimate the sensitivities of performance 
measures to input parameters. 
""" 

from ..misc.debug import DbgMsgOut, DbgMsg
from ..evaluator.performance import PerformanceEvaluator, updateAnalysisCount
from ..evaluator.auxfunc import listParamDesc, paramDict
from ..parallel.cooperative import cOS
from .. import PyOpusError
import numpy as np


__all__ = [ 'Sensitivity', 'screen' ] 

class Sensitivity(object):
	"""
	Callable object that computes sensitivities. 
	
	See :class:`~pyopus.evaluator.performance.PerformanceEvaluator` 
	for details on *evaluator*. 
	
	The parameters are given by a dictionary *paramDesc* where 
	parameter name is the key. One entry in this dictionary 
	corresponds to one parameter. Every entry is a dictionary 
	with the following members 
	
	  * lo .. lower bound
	  * hi .. upper bound
	
	*paramDesc* can be a list in which case the complete set of 
	parameters is the union of parameters specified by list 
	memebers. 
	
	*paramNames* specifies the order of parameters in the 
	sensitivity vector. 
	
	Setting *debug* to a value greater than 0 turns on debug messages. 
	The verbosity is proportional to the specified number. 
	
	*diffType* is the finite difference type 
	(0=central, 1=forward, 2=backward)
	
	*relPerturb* specifies the relative perturbation with respet 
	to the allowed parameter span given by lo and hi. 
	
	*absPerturb* overrides *relPerturb*. It specifies the absolute
	perturbation of the parameters. 
	
	If *relPerturb* (or *absPerturb*) is scalar the same 
	perturbation is applied to all parameters. If it is a vector 
	its components specify the perturbations of individual 
	parameters in the order given by *paramNames*. 
	
	If *spawnerLevel* is not greater than 1 the evaluations of 
	perturbed points are dispatched to available computing nodes. 
	
	The number of circuit evaluations is stored in the neval member. 
	
	Calling convention: obj(x0) where *x0* is a vector of parameters
	specifying the point where the sensitivity should be computed. 
	The components represent parameters in the order specified by
	*paramNames*. The sensitivities are computed at *x0*. 
	
	Returns a tuple with performance deltas as the first member, 
	the parameter perturbations as the second member, and the 
	*analysisCount* dictionary as the third member. 
	
	The performance deltas are returned in a double dictionary 
	where the first index is the performance measure name and the 
	second index is the corner name. 
	
	Every performance delta is a vector whose components correspond 
	to parameters in the order given by *paramNames*. The vector 
	holds the perturbations for one performance measure in one corner. 
	If the performance measure is a vector the first index is the 
	index of parameter and the remaining indices are indices of 
	performance measure's component. 
	
	If the computation of a performance delta for some parameter 
	perturbation fails (i.e. any of the points required for computing the 
	performance delta fail to produce a valid result) the corresponding 
	component of the vector is ``NaN``. 
	
	If the computation of a particular performance measure fails for all 
	perturbations the size of the performance measure vector is unknown. 
	In this	case the performance delta entry has zero size. 
	
	Dividing performance deltas by parameter perturbations 
	results in the sesitivities. This holds regardless of the type of 
	perturbation specified with *diffType*. 
	
	The performance deltas are stored in the *results* member. 
	The parameter perturbations are stored in the *delta* member. 
	
	Objects of this type store the number of analyses performed 
	during the last call to the object in the *analysisCount* 
	member. 
	"""
	def __init__(self, evaluator, paramDesc, paramNames, debug=0, 
	        absPerturb=None, relPerturbHiLo=None, relPerturbValue=None, diffType=0, 
		spawnerLevel=1
	):
		self.diffType=diffType	# 0=central difference, 1=forward difference, 2=backward difference
		self.absPerturb=absPerturb
		self.relPerturbHiLo=relPerturbHiLo
		self.relPerturbValue=relPerturbValue
		
		self.evaluator=evaluator
		self.paramNames=paramNames
		self.debug=debug
		
		self.spawnerLevel=spawnerLevel
		
		# Build the list of parameters by merging dictionaries
		if type(paramDesc) is list or type(paramDesc) is tuple:
			self.paramDesc={}
			for entry in paramDesc:
				self.paramDesc.update(entry)
		else:
			self.paramDesc=paramDesc
	
	def preparePerturbations(self, x0):
		self.val=[]
		self.delta=[]
		self.ptype=[]
		allCentral=True
		for name in self.paramNames:
			par=self.paramDesc[name]
			val=x0[name]
			lo=par['lo'] if 'lo' in par else -np.inf
			hi=par['hi'] if 'hi' in par else np.inf
			
			self.val.append(val)
			
			# Check wrt range
			if val<lo or val>hi:
				raise PyOpusError(DbgMsg("SENS", "Parameter value '%s' outside bounds." % (name)))
			
			# Compute perturbation
			hlrange=hi-lo
			if self.absPerturb is not None and type(self.absPerturb) is not dict:
				# use abs perturb, global
				delta=self.absPerturb
			elif self.absPerturb is not None and name in self.absPerturb:
				# use abs perturb, local
				delta=self.absPerturb[name]
			elif (
				self.relPerturbHiLo is not None and np.isfinite(hlrange) and
				type(self.relPerturbHiLo) is not dict
			):
				delta=hlrange*self.relPerturbHiLo
			elif (
				self.relPerturbHiLo is not None and np.isfinite(hlrange) and 
				name in self.relPerturbHiLo
			):
				delta=hlrange*self.relPerturbHiLo[name]
			elif (
				self.relPerturbValue is not None and val!=0 and
				type(self.relPerturbValue) is not dict
			):
				delta=val*self.relPerturbValue
			elif (
				self.relPerturbValue is not None and val!=0 and
				name in self.relPerturbValue
			):
				delta=val*self.relPerturbValue[name]
			else:
				raise PyOpusError(DbgMsg("SENS", "Cannot determine perturbation for parameter '%s'." % (name)))
			
			self.delta.append(delta)
			
			# Compute points
			ptype=self.diffType
			if ptype==0 and val+delta/2>hi:
				# Switch to backward
				ptype=2
				if self.debug:
					DbgMsgOut("SENS", "Switching from central to backward difference for parameter '%s'." % (name))
			if ptype==0 and val-delta/2<lo:
				# Switch to forward
				ptype=1
				if self.debug:
					DbgMsgOut("SENS", "Switching from central to forward difference for parameter '%s'." % (name))
			if ptype==1 and val+delta>hi:
				# Switch to backward
				ptype=2
				if self.debug:
					DbgMsgOut("SENS", "Switching from forward to backward difference for parameter '%s'." % (name))
			if ptype==2 and val-delta<lo:
				# Switch to forward
				ptype=1
				if self.debug:
					DbgMsgOut("SENS", "Switching from backward to forward difference for parameter '%s'." % (name))
			if ptype==1 and val+delta>hi:
				# Give up
				raise PyOpusError(DbgMsg("SENS", "All perturbations of parameter '%s' are outside bounds." % (name)))
			if ptype==2 and val-delta<lo:
				# Give up
				raise PyOpusError(DbgMsg("SENS", "All perturbations of parameter '%s' are outside bounds." % (name)))
			
			self.ptype.append(ptype)
			if ptype!=0:
				allCentral=False
		
		# Compute perturbations
		self.ndxp=[]
		self.ndxn=[]
		self.pval=[]
		self.pndx=[]
		self.psign=[]
		atndx=0
		
		if not allCentral:
			# Need origin
			self.pval.append(None)
			self.psign.append(0)
			self.pndx.append(None)
			atndx+=1
		
		for ii in range(len(self.paramNames)):
			if ptype==0:
				self.pval.append(self.val[ii]+self.delta[ii]/2)
				self.pval.append(self.val[ii]-self.delta[ii]/2)
				self.psign.extend([1,-1])
				self.pndx.extend([ii,ii])
				self.ndxp.append(atndx)
				self.ndxn.append(atndx+1)
				atndx+=2
			elif ptype==1:
				self.pval.append(self.val[ii]+self.delta[ii])
				self.psign.append(1)
				self.pndx.append(ii)
				self.ndxp.append(atndx)
				self.ndxn.append(0)
				atndx+=1
			else:
				self.pval.append(self.val[ii]-self.delta[ii])
				self.psign.append(-1)
				self.pndx.append(ii)
				self.ndxn.append(atndx)
				self.ndxp.append(0)
				atndx+=1
				
	def jobGenerator(self, x0):
		for ii in range(len(self.pval)):
			pndx=self.pndx[ii]
			if pndx is None:
				yield (self.jobProcessor, [self.evaluator, x0, {}])
			else:
				yield (self.jobProcessor, [self.evaluator, x0, {self.paramNames[pndx]: self.pval[ii]}])
	
	@staticmethod
	def jobProcessor(ev, x0, dx):
		x0.update(dx)
		result, anCount = ev(x0)
		return result, anCount
	
	def jobCollector(self, results, analysisCount):
		while True:
			index, job, retval = (yield)
			result, anCount = retval
			
			if self.debug>1:
				if self.psign[index]==0:
					DbgMsgOut("SENS", "Computed performace at origin")
				elif self.psign[index]>0:
					DbgMsgOut("SENS", "Computed positive perturbation of parameter '%s'." % (self.paramNames[self.pndx[index]]))
				else:
					DbgMsgOut("SENS", "Computed negative perturbation of parameter '%s'." % (self.paramNames[self.pndx[index]]))
				
			updateAnalysisCount(analysisCount, anCount)
			results[index]=result
	
	def __call__(self, x0=None):
		if x0 is None:
			x0={ name: desc['init'] for name, desc in self.paramDesc.items() }
		
		# Reset analysis count
		analysisCount={}
		
		self.preparePerturbations(x0)
		evresults=[None]*len(self.pval)
		
		# Evaluate
		cOS.dispatch(
			jobList=self.jobGenerator(x0), 
			collector=self.jobCollector(evresults, analysisCount), 
			remote=self.spawnerLevel<=1
		)
		
		# Blank results, indexed by measure, corner, parameter index
		diffs={}
		
		# Compute deltas
		for ii in range(len(self.paramNames)):
			ndxp=self.ndxp[ii]
			ndxn=self.ndxn[ii]
			
			resp=evresults[ndxp]
			resn=evresults[ndxn]
			
			# All measures are always present
			for measureName, dat in resp.items():
				if measureName not in diffs:
					diffs[measureName]={}
				
				# All corners are always present
				for cornerName, valp in dat.items():
					if cornerName not in diffs[measureName]:
						diffs[measureName][cornerName]=[]
						
					valn=resn[measureName][cornerName]
					
					# Do we have both? 
					if valp is not None and valn is not None:
						diffs[measureName][cornerName].append(valp-valn)
					else:
						diffs[measureName][cornerName].append(None)
					
		self.results=diffs
		self.analysisCount=analysisCount
		self.neval=len(self.pval)
		self.delta=np.array(self.delta)
		
		return diffs, self.delta, self.analysisCount
	
	def diffVector(self, measureName, cornerName):
		diffs=self.results[measureName][cornerName]
		
		# Scan all deltas, get vector length
		shp=None
		for diff in diffs:
			if diff is not None:
				shp=diff.shape
		
		# Failed for all deltas
		if shp is None:
			return np.array([])
		
		# Collect vector
		vec=[]
		for diff in diffs:
			if diff is None:
				# Failed for this delta
				blank=np.zeros(shp)
				blank.fill(np.nan)
				vec.append(blank)
			else:
				vec.append(diff)
		
		# Array, first index is parameter, the rest are performance measure components
		return np.array(vec)
	
def screen(diffVector, delta, paramNames=None, contribThreshold=0.01, cumulativeThreshold=0.25, useSens=False, squared=True, debug=0):
	"""
	Performs parameter screening. Returns two lists of inidices 
	corresponding to parameters whose influence is below threshold 
	and parameters whose influsence is above threshold. 
	The indices are ordered by absolute sensitivity from the smallest 
	to the largest. 
	
	*diffVector* is the vector of performance differences corresponding 
	to perturbations of parameters specified by *paramNames*. Only scalar 
	performances can be screened (i.e. this must be a 1-D vector). 
	
	If *paramNames* is not specified parameters indices starting with 0 
	are used in the debug output. 
	
	*delta* is the vector of parameter perturbations. 
	
	A parameter is considered to have low influence if its relative 
	contribution is below *contribThreshold*. The relative cumulative 
	contribution of the set of parameters with low influence may 
	not exceed *cumulativeThreshold*. 
	
	If *useSens* is set to ``True`` the performance measure 
	sensitivities are used instead of deltas. This makes sense only 
	if all parameters are expressed in the same units. 
	
	If *squared* is set to ``False`` the absolute sensitivities are 
	used instead of squared sensitivities in the computation of the 
	relative influence. 
	"""
	# Default parameter names
	if paramNames is None:
		paramNames=[ ("%d" % ii) for ii in range(delta.size) ]
	
	if diffVector is None or diffVector.size==0 or diffVector.size!=delta.size:
		inIndex=np.array(range(pSensOrd.size))
		outIndex=np.array([])
		
		if debug:
			DbgMsgOut("SENS", "Bad sensitivity data, all parameters are significant.")
		
		return outIndex, inIndex
	
	# Collect sensitivity data
	evSens=diffVector
	if useSens:
		evSens=evSens/delta
	# Use absolute values
	pSens=np.abs(evSens)
	
	# Are all sensitivities finite?
	if not np.isfinite(pSens).all():
		# No, no parameter is marked as insignificant
		if debug:
			DbgMsgOut("SENS", "Infinite or NaN sensitivity, all parameters are significant.")
		outIndex=np.array([])
		inIndex=range(len(paramNames))
		return outIndex, inIndex
		
	# Order sensitivities from smallest to largest
	ii=np.argsort(pSens)
	pSensOrd=pSens[ii]
	
	# Is largest absolute sensitivity zero?
	if pSensOrd.max()<=0.0:
		if debug:
			DbgMsgOut("SENS", "Zero sensitivity, all parameters are significant.")
		inIndex=np.array(range(pSensOrd.size))
		outIndex=np.array([])
		return outIndex, inIndex
		
	# Square
	if squared:
		pSensOrd=pSensOrd**2
	# Compute normalized cumulative sum (relative)
	pSensCS=pSensOrd.cumsum()
	pSensCS/=pSensCS[-1]
	# Compute relative contributions
	pSensRel=pSensOrd/pSensOrd.sum()
	# Find threshold 
	thri=np.where((pSensCS>cumulativeThreshold)|(pSensRel>contribThreshold))[0]
	# Extract indices
	if len(thri)<=0:
		# Crossing not found
		outIndex=np.array([])
		inIndex=ii
	else:
		# Crossing found
		outIndex=ii[:thri[0]]
		inIndex=ii[thri[0]:]
	
	if debug:
		DbgMsgOut("SENS", "Screening report")
		DbgMsgOut("SENS", "Parameter with lowest influence above screening threshold: "+str(paramNames[ii[thri[0]]]))
		DbgMsgOut("SENS", "%30s %12s %12s %12s" % ("name", "sens", "rel", "cum"))
		for jj in range(len(paramNames)):
			DbgMsgOut("SENS", "%30s %12.2e %12.2e %12.2e" % (
					paramNames[ii[jj]],
					evSens[ii[jj]],
					pSensRel[jj],
					pSensCS[jj]
				)
			)

	return outIndex, inIndex
	
