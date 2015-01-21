"""
.. inheritance-diagram:: pyopus.design.sensitivity
    :parts: 1

**Sensitivity analysis (PyOPUS subsystem name: SENS)**

Uses finite differences to estimate the sensitivities of performance 
measures to input parameters. 
""" 

from ..misc.debug import DbgMsgOut, DbgMsg
from ..evaluator.performance import PerformanceEvaluator
from ..evaluator.auxfunc import listParamDesc, paramDict
import numpy as np


__all__ = [ 'Sensitivity' ] 

class Sensitivity(object):
	def __init__(self, evaluator, paramDesc, paramNames, fixedParams=None, debug=0, 
		diffType=0, relPerturb=0.1, absPerturb=None, incrementalMeasure=None, incrementalMinimize=True
	):
		"""
		See :class:`PerformanceEvaluator` for details on *evaluator*. 
		
		The parameters are given by a dictionary *paramDesc* where 
		parameter name is the key. One entry in this dictionary 
		corresponds to one parameter. Every entry is a dictionary 
		with the following members 
		
		  * lo .. lower bound
		  * hi .. upper bound
		
		*paramNames* specifies the order of parameters in the 
		sensitivity vector. 
		
		*fixedParams* specifies the parameters that are not subject to 
		sensitivity computation. They can be given either as a 
		dictionary of key-value pairs or key-dictionary pairs. In 
		the latter case the ``init`` member of the dictionary is used
		as the parameter's value. 
		
		*paramDesc* and *fixedParams* can be a list in which case 
		the complete set of parameters is the union of parameters 
		specified by list memebers.  
		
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
		
		The number of evaluations is stored in the neval member. 
		"""
		self.diffType=diffType	# 0=central difference, 1=forward difference, 2=backward difference
		self.relPerturb=relPerturb	# Relative to lo-hi range of a parameter
		self.absPerturb=absPerturb	# Absolute perturbation, overrides relPerturb
		
		self.evaluator=evaluator
		self.paramNames=paramNames
		self.debug=debug
		
		self.incrementalMeasure=incrementalMeasure
		self.incrementalMinimize=incrementalMinimize
		
		# Build the list of parameters by merging dictionaries
		if type(paramDesc) is list or type(paramDesc) is tuple:
			self.paramDescDict={}
			for entry in paramDesc:
				self.paramDescDict.update(entry)
		else:
			self.paramDescDict=paramDesc
		
		# Construct the list of fixed parameters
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
		
	def __call__(self, x0):
		"""
		Compute sensitivities at x0. Stores the performance deltas 
		in a double dictionary where the first index is the performance 
		measure name and the second index is the corner name. 
		
		Performance deltas are stored as vectors where the order of 
		parameters corresponding to vector members is given by 
		paramNames. If a performance delta is equal to None, the 
		sensitivity analysis failed for that particular measure, 
		corner, and parameter. 
		
		The parameter perturbations are stored as a vector (deltas). 
		Parameter ordering is given by paramNames. 
		
		Dividing performance deltas by parameter perturbations 
		results in the sesitivities. 
		
		Returns the performance deltas and the parameter perturbations. 
		"""
		# Construct a performance evaluator
		self.neval=0
		
		# List of parameter names, extract lo, hi, and nominal vector
		pVal=listParamDesc(self.paramDescDict, self.paramNames)
		vnom=np.array(x0)
		vhi=np.array(pVal["hi"])
		vlo=np.array(pVal["lo"])
		
		# Incremental origin mode
		incremental=(self.incrementalMeasure is not None) and (self.diffType is not 0)
		
		if self.absPerturb is None:
			# Relative
			delta=(np.array(pVal["hi"])-np.array(pVal["lo"]))*np.array(self.relPerturb)
		else:
			# Absolute
			delta=np.zeros(len(self.paramNames))+np.array(self.absPerturb)
		
		vplus=vnom+delta
		vminus=vnom-delta
		
		if (vnom>vhi).any() or (vnom<vlo).any():
			raise Exception, DbgMsg("SENS", "Initial point violates bounds")
		
		if ((vplus>vhi)&(vminus<vlo)).any():
			raise Exception, DbgMsg("SENS", "Perturbation too large")
		
		useDiffType=np.zeros(len(self.paramNames))-1
		if self.diffType==0:
			# Central difference
			useDiffType=np.where((vplus<=vhi)&(vminus>=vlo), 0, useDiffType)
			# Switch to backward difference
			if ((vplus>vhi)&(vminus>=vlo)).any():
				if self.debug:
					DbgMsgOut("SENS", "Switching from central to backward difference for some parameters.")
				useDiffType=np.where((vplus>vhi)&(vminus>=vlo), 2, useDiffType)
			# Switch to forward difference
			if ((vminus<vlo)&(vplus<=vhi)).any():
				if self.debug:
					DbgMsgOut("SENS", "Switching from central to forward difference for some parameters.")
				useDiffType=np.where((vminus<vlo)&(vplus<=vhi), 1, useDiffType)
		elif self.diffType==1:
			# Forward difference
			useDiffType=np.where((vplus<=vhi), 1, useDiffType)
			# Switch to backward difference
			if ((vplus>vhi)&(vminus>=vlo)).any():
				if self.debug:
					DbgMsgOut("SENS", "Switching from forward to backward difference for some parameters.")
				useDiffType=np.where((vplus>vhi)&(vminus>=vlo), 2, useDiffType)
		else:
			# Backward difference
			useDiffType=np.where((vminus>=vlo), 2, useDiffType)
			# Switch to forward difference
			if ((vminus<vlo)&(vplus<=vhi)).any():
				if self.debug:
					DbgMsgOut("SENS", "Switching from backward to forward difference for some parameters.")
				useDiffType=np.where((vminus<vlo)&(vplus<=vhi), 1, useDiffType)
		
		if (useDiffType!=0).any():
			# Need nominal values
			if self.debug:
				DbgMsgOut("SENS", "Evaluating nominal performance")
			nomPerf=self.evaluator([paramDict(vnom, self.paramNames),self.fixedParams])
			self.neval+=1
		
		# Set origin and origin performance
		originPerf=nomPerf
		originVec=vnom.copy()
		
		# Prepare results structure entries for measures
		results={}
		for measureName in self.evaluator.getActiveMeasures():
			results[measureName]={}
		
		# Go through all parameters
		for ii in range(len(self.paramNames)):
			if self.debug:
				DbgMsgOut("SENS", "Perturbing parameter "+str(ii)+" ("+str(self.paramNames[ii])+")")
			
			# Plus perturbation
			plusPerf=None
			if useDiffType[ii]==0 or useDiffType[ii]==1:
				if self.debug:
					DbgMsgOut("SENS", "  positive perturbation")
				par=originVec.copy()
				par[ii]=vplus[ii]
				plusPerf=self.evaluator([paramDict(par, self.paramNames),self.fixedParams])
				self.neval+=1
				
			# Minus perturbation
			minusPerf=None
			if useDiffType[ii]==0 or useDiffType[ii]==2:
				if self.debug:
					DbgMsgOut("SENS", "  negative perturbation")
				par=originVec.copy()
				par[ii]=vminus[ii]
				minusPerf=self.evaluator([paramDict(par, self.paramNames),self.fixedParams])
				self.neval+=1
			
			# Go through all measures
			newOriginPerf=None
			for measureName in self.evaluator.getActiveMeasures():
				measure=self.evaluator.measures[measureName]
				
				# Get corner names
				if plusPerf is not None:
					cornerNames=plusPerf[measureName].keys()
				else:
					cornerNames=minusPerf[measureName].keys()
				
				# Go through all corners
				for cornerName in cornerNames:
					# Prepare results entry, NaN means failed sensitivity
					if cornerName not in results[measureName]:
						results[measureName][cornerName]=np.zeros(len(self.paramNames))
						results[measureName][cornerName].fill(np.NaN)
			
					if self.debug:
						DbgMsgOut("SENS", "  computing sensitivity of '%s' in corner '%s'." % (measureName, cornerName))
						
					if (
						useDiffType[ii]==0 and
						plusPerf[measureName] is not None and
						minusPerf[measureName] is not None 
					):
						# Central
						results[measureName][cornerName][ii]=(plusPerf[measureName][cornerName]-minusPerf[measureName][cornerName])/2
					elif (
						useDiffType[ii]==1 and
						plusPerf[measureName] is not None and
						originPerf[measureName] is not None 
					):
						# Forward
						results[measureName][cornerName][ii]=(plusPerf[measureName][cornerName]-originPerf[measureName][cornerName])
						# Do we need to move origin
						if (
							incremental and measureName==self.incrementalMeasure and 
							(
								(self.incrementalMinimize and plusPerf[measureName][cornerName]<originPerf[measureName][cornerName]) or
								(not self.incrementalMinimize and plusPerf[measureName][cornerName]>originPerf[measureName][cornerName])
							)
						):
							# Replace origin
							newOriginPerf=plusPerf
							newOriginVec=originVec.copy()
							newOriginVec[ii]=vplus[ii]
							if self.debug:
								DbgMsgOut("SENS", "  positive replaced origin")
					elif (
						useDiffType[ii]==2 and
						minusPerf[measureName] is not None and
						originPerf[measureName] is not None 
					):
						# Backward
						results[measureName][cornerName][ii]=(originPerf[measureName][cornerName]-minusPerf[measureName][cornerName])
						# Do we need to move origin
						if (
							incremental and measureName==self.incrementalMeasure and 
							(
								(self.incrementalMinimize and minusPerf[measureName][cornerName]<originPerf[measureName][cornerName]) or
								(not self.incrementalMinimize and minusPerf[measureName][cornerName]>originPerf[measureName][cornerName])
							)
						):
							# Replace origin
							newOriginPerf=minusPerf
							newOriginVec=originVec.copy()
							newOriginVec[ii]=vminus[ii]
							if self.debug:
								DbgMsgOut("SENS", "  negative replaced origin")
					
					if self.debug: 
						if np.isnan(results[measureName][cornerName][ii]):
							DbgMsgOut("SENS", "    FAILED")
						else:
							DbgMsgOut("SENS", "    OK")
			
			if newOriginPerf is not None:
				originPerf=newOriginPerf
				originVec=newOriginVec
		
		# Return deltas and perturbations
		self.results=results
		self.delta=delta
		
		return results, delta
	
	def screen(self, contribThreshold=0.01, cumulativeThreshold=0.25, useSens=False, squared=True):
		"""
		Performs parameter screening. Returns a double dictionary with 
		performance measure name as first index and corner name as 
		second index. Every entry is dictionary containing two vectors of 
		indices. The first vector (named out) lists the indices of 
		parameters with small influence. The second one (named in) lists 
		the remaining indices. The indices are ordered by 
		absolute sensitivity from the smallest to the largest. 
		
		A parameter is considered to have low influence if its relative 
		contribution is below *contribThreshold*. The relative cuLowest influence parameter: mulative 
		contribution of the set of parameters with low influence may 
		not exceed *cumulativeThreshold*. 
		
		If *useSens* is set to ``True`` the performance measure 
		semnsitivities are used instead of deltas. This makes sense only 
		if all parameters are expressed in the same units. 
		
		If *squared* is set to ``False`` the absolute sensitivities are 
		used instead of squared sensitivities in the computation of the 
		relative influence. 
		"""
		# Go through all measures / corners
		indices={}
		for measureName in self.evaluator.getActiveMeasures():
			measure=self.evaluator.measures[measureName]
			
			# Prepare indices structure entry
			indices[measureName]={}
			
			# Go through all corners
			for cornerName in self.results[measureName].keys():
				# Prepare indices structure entry
				indices[measureName][cornerName]=None
				
				# Collect sensitivity data
				evSens=self.results[measureName][cornerName]
				if useSens:
					evSens=evSens/self.delta
				# Use absolute values
				pSens=np.abs(evSens)
				# Are all sensitivities finite?
				if not np.isfinite(pSens).all():
					# No, no parameter is marked as insignificant
					outIndex=np.array([])
					inIndex=range(len(self.paramNames))
					if self.debug:
						DbgMsgOut("SENS", "All parameters are significant.")
				else:
					# Yes
					# Order sensitivities from smallest to largest
					ii=np.argsort(pSens)
					pSensOrd=pSens[ii]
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
					
					# Mismatch pairs
					#for jj in range(len(inIndex)-1):
						#i1=inIndex[jj]
						#i2=inIndex[jj+1]
						#s1=evSens[i1]
						#s2=evSens[i2]
						#maxs=np.max((np.abs(s1),np.abs(s2)))
						#if (
							#((s1<0 and s2>0) or (s1>0 and s2<0)) and
							#(maxs>0 and np.abs(np.abs(s1)-np.abs(s2))/maxs<0.2)
						#):
							#print "Pair:", jj, self.paramNames[i1], jj+1, self.paramNames[i2]
							
					if self.debug:
						DbgMsgOut("SENS", "Screening report for '%s' in corner '%s'" % (measureName, cornerName))
						DbgMsgOut("SENS", "Unscreened parameter with lowest influence: "+str(self.paramNames[ii[thri[0]]]))
						DbgMsgOut("SENS", "%30s %12s %12s %12s" % ("name", "sens", "rel", "cum"))
						for jj in range(len(self.paramNames)):
							DbgMsgOut("SENS", "%30s %12.2e %12.2e %12.2e" % (
									self.paramNames[ii[jj]],
									evSens[ii[jj]],
									pSensRel[jj],
									pSensCS[jj]
								)
							)
							
					indices[measureName][cornerName]={
						'out': outIndex, 
						'in': inIndex
					}
		
		return indices
	