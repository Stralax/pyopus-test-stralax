# Cost evaluation module

from ..optimizer.base import Reporter, Stopper, Plugin
from ..misc.debug import DbgMsgOut, DbgMsg
from misc import *
from numpy import concatenate, array, ndarray, where, zeros, sum, abs
import sys

__all__ = [ 'formatParameters', 'parameterDictionary', 'parameterVector', 'parameterSetup', 
	'MNbase', 'MNabove', 'MNbelow', 'CSlinear2', 'CCexcluded', 'CCworst', 'CCmean', 'CostEvaluator' ] 

import pdb

# Format parameters dictionary. 
def formatParameters(param, inputOrder=None, nParamName=15, nNumber=15, nSig=6):
	output=''
	
	if inputOrder is None:
		inputOrder=param.keys()
		
	for paramName in inputOrder:
		output += '%*s: %*.*e\n' % (nParamName, paramName, nNumber, nSig, param[paramName])
	
	return output

# Return a dictionary of float values from input parameter order and parameter vector. 
# If parameter vector is an array it is first converted to a list. 
def parameterDictionary(inputOrder, parameterVector): 
	if type(parameterVector) is ndarray:
		pv=list(parameterVector)
	elif type(parameterVector) is list: 
		pv=parameterVector
	else:
		raise Exception, DbgMsgOut("MI", "Parameter vector is not a vector.")
	
	params={}
	for index in range(0, len(pv)):
		params[inputOrder[index]]=pv[index]
		
	return params

# Return list of float values in the order of inputOrder
def parameterVector(inputOrder, paramDict):
	x=[]
	for paramName in inputOrder: 
		x.append(paramDict[paramName])
	return x

# Return lists of float values for initial, minimal, maximal, and step value
# for optimization parameters in order specified by inputOrder. 
def parameterSetup(inputOrder, costInput): 
	initVec=[]
	loVec=[]
	hiVec=[]
	stepVec=[]
	for paramName in inputOrder: 
		initVec.append(costInput[paramName]['init'])
		loVec.append(costInput[paramName]['lo'])
		hiVec.append(costInput[paramName]['hi'])
		stepVec.append(costInput[paramName]['step'])
	
	return (initVec, loVec, hiVec, stepVec)
	
	
# Normalization
# These functions produce a value >0 if goal is violated
# The value is <=0 if goal is satisfied. 
# The greater the satisfactions, the smaller the value. 

# Base class for normalization. 
# Default norm is 1/10 of goal or 1 if goal==0. 
# Default failure penalization is 10000. This value is used by CostEvaluator.__call__(). 
class MNbase:
	# If goal is a vector, norm must be a scalar or a vector of the same size
	def __init__(self, goal, norm=None, failure=None):
		self.goal=array(goal)

		if norm is None:
			if self.goal.size==1:
				self.norm=abs(self.goal)/10.0
				if self.norm==0:
					self.norm=1.0
			else:
				self.norm=abs(self.goal)/10.0
				self.norm[where(self.norm==0.0)]=1.0
		else:
			self.norm=norm

		if failure is None:
			self.failure=10000.0
		else:
			self.failure=failure

# Normalization for targets of the form value>goal. 
class MNabove(MNbase):
	def __init__(self, goal, norm=None, failure=None):
		MNbase.__init__(self, goal, norm, failure)

	# First index is the corner index, others are vector indices. 
	# Total means that we are searching the worst value across the 
	# whole array, not just along the first axis.
	def worst(self, values, total=False):
		if not total:
			return values.min(0)
		else:
			return values.min()
		
	# If total is False we are searching along the first axis
	# of an n-D array values. We return an (n-1)-D array with
	# corner indices taken from 1-D array corners that
	# lists the corners corresponding to the first axis. 
	# If total is True we are searching the whole values array. 
	# and return the corresponding element of corners array which
	# must be of the same shape as values.
	def worstCornerIndex(self, values, corners, total=False):
		if not total:
			return corners[values.argmin(0)]
		else:
			return corners.ravel()[values.argmin()]
	
	def __call__(self, value):
		return (self.goal-value)/self.norm
	
	def report(self, name, nName=12, nGoal=12, nSigGoal=3):
		if self.goal.size!=1:
			return "%*s  >  %-*s" % (nName, name, nGoal, 'vector')
		else:
			return "%*s  >  %-*.*e" % (nName, name, nGoal, nSigGoal, self.goal)

# Normalization for targets of the form value<goal. 
class MNbelow(MNbase):
	def __init__(self, goal, norm=None, failure=None):
		MNbase.__init__(self, goal, norm, failure)
		
	# See above
	def worst(self, values, total=False):
		if not total:
			return values.max(0)
		else:
			return values.max()
	
	# See above
	def worstCornerIndex(self, values, corners, total=False):
		if not total:
			return corners[values.argmax(0)]
		else:
			return corners.ravel()[values.argmax()]
		
	def __call__(self, value):
		return (value-self.goal)/self.norm
	
	def report(self, name, nName=12, nGoal=12, nSigGoal=3):
		if self.goal.size!=1:
			return "%*s  <  %-*s" % (nName, name, nGoal, 'vector')
		else:
			return "%*s  <  %-*.*e" % (nName, name,nGoal, nSigGoal, self.goal)

# Normalization for targets of the form goal<value<goalHigh. 
class MNbetween(MNbase):
	def __init__(self, goal, goalHigh, norm=None, failure=None):
		MNbase.__init__(self, goal, norm, failure)
		
		self.goalHigh=array(goalHigh)
		
		if (self.goal>self.goalHigh).any():
			raise Exception, DbgMsg("CE", "Lower bound is above upper bound.")
			
		if norm is None:
			if self.goal.size==1:
				self.norm=abs(self.goalHigh-self.goal)/10.0
				if self.norm==0:
					self.norm=1.0
			else:
				self.norm=abs(self.goalHigh-self.goal)/10.0
				self.norm[where(self.norm==0.0)]=1.0
		else:
			self.norm=norm

	# First index is the corner index, others are vector indices. 
	# Total means that we are searching the worst value across the 
	# whole array, not just along the first axis.
	def worst(self, values, total=False):
		# Distance from center
		distance=abs(values-(self.goal+self.goalHigh)/2)
		
		if values.size==1:
			return values
		else:
			if not total:
				return values[distance.argmax(0)]
			else:
				return values[distance.argmax()]
		
	# If total is False we are searching along the first axis
	# of an n-D array values. We return an (n-1)-D array with
	# corner indices taken from 1-D array corners that
	# lists the corners corresponding to the first axis. 
	# If total is True we are searching the whole values array. 
	# and return the corresponding element of corners array which
	# must be of the same shape as values.
	def worstCornerIndex(self, values, corners, total=False):
		# Distance from center
		distance=abs(values-(self.goal+self.goalHigh)/2)
		
		if not total:
			return corners[distance.argmax(0)]
		else:
			return corners.ravel()[distance.argmax()]
	
	def __call__(self, value):
		center=(self.goal+self.goalHigh)/2
		return where(value<center, (self.goal-value)/self.norm, (value-self.goalHigh)/self.norm)
	
	def report(self, name, nName=12, nGoal=12, nSigGoal=3):
		if self.goal.size!=1:
			return "%*s < > %-*s" % (nName, name, nGoal, 'vector')
		else:
			return "%*s < > %-*.*e" % (nName, name, nGoal, nSigGoal, (self.goal+self.goalHigh)/2)
			

# Cost shaping
# These functions transform the normalized performance. 
			
# Linear cost shape - 2 segments
# for normalizedValue>=0 scales with w
# for normalizedValue<0 scales with tw
# Discontinuous in 1st derivative at normalizedValue=0. 
class CSlinear2:
	def __init__(self, w=1.0, tw=0.0):
		self.w=w
		self.tw=tw
	
	def __call__(self, normMeasure):
		goodI=where(normMeasure<=0)
		badI=where(normMeasure>0)
		
		shapedMeasure=normMeasure.copy()
		
		shapedMeasure[goodI]*=self.tw
		shapedMeasure[badI]*=self.w
		
		return shapedMeasure
		

# Reducing cost contributions from multiple corners to one. 
# The corners are the first dimension of the input array. 

# Excludes cost contribution, i.e. always returns 0
class CCexcluded:
	def __init__(self):
		None
	def __call__(self, shapedMeasure):
		return array(0.0)
	
	# Returns a characters for output. 
	# ' ' if fulfilled is true, '.' if fulfilled is false. 
	def flagSuccess(self, fulfilled):
		if fulfilled:
			return ' '
		else:
			return '.'
	
	# Returns a character for failure ('x'). 
	def flagFailure(self):
		return 'x'

# Returns largest contribution across corners. 
class CCworst:
	def __init__(self):
		None
	
	# Reduce along first axis (corners)
	def __call__(self, shapedMeasure):
		return shapedMeasure.max(0)
	
	# Returns a characters for output. 
	# ' ' if fulfilled is true, 'o' if fulfilled is false. 
	def flagSuccess(self, fulfilled):
		if fulfilled:
			return ' '
		else:
			return 'o'
	
	# Returns a character for failure ('x'). 
	def flagFailure(self):
		return 'X'

# Returns mean contribution. 
class CCmean:
	def __init__(self):
		None
	
	# Reduce along first axis (corners)
	def __call__(self, shapedMeasure):
		return shapedMeasure.mean(0)
	
	# Returns a characters for output. 
	# ' ' if fulfilled is true, '.' if fulfilled is false. 
	def flagSuccess(self, fulfilled):
		if fulfilled:
			return ' '
		else:
			return 'o'
	
	# Returns a character for failure ('x'). 
	def flagFailure(self):
		return 'X'
		

# Cost evaluator class
class CostEvaluator:
	# Constructor
	def __init__(self, perfEval, inputOrder, costDefinition, debug=0):
		# Performance evaluator
		self.perfEval=perfEval
		
		# Debug mode flag
		self.debug=debug
		
		# Problem definition
		self.inputOrder=inputOrder
		self.costDefinition=costDefinition
		
		# Input parameters
		self.paramVector=None
		
		# Results of the cost evaluation
		self.results=None
		
		# Compile for faster evaluation
		if self.debug:
			DbgMsgOut("CE", "Compiling.")
		
		self.compile()
	
	# Compile stuff for faster evaluation
	def compile(self):
		# Defaults, compilation
		self.compiled=[]
		for contrib in self.costDefinition: 
			measureName=contrib['measure']
			if self.debug:
				DbgMsgOut("CE", "  processing "+str(measureName))
				
			compiledContrib={}
			
			# Goal has no default
			compiledContrib['goal']=eval(contrib['goal'])
			
			# Shape default
			if 'shape' in contrib:
				compiledContrib['shape']=eval(contrib['shape'])
			else:
				compiledContrib['shape']=CSlinear2(1.0, 0.0)
			
			# Corner reduction default
			if 'reduce' in contrib:
				compiledContrib['reduce']=eval(contrib['reduce'])
			else:
				compiledContrib['reduce']=CCworst()
			
			self.compiled.append(compiledContrib)
			
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['compiled']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.compile()
		
	def __call__(self, paramVector):
		if self.debug:
			DbgMsgOut("CE", "Evaluation started.")
		
		# Store parameters
		self.paramVector=paramVector
		
		# Create parameter dictionary
		params=parameterDictionary(self.inputOrder, paramVector)
		
		if self.debug:
			DbgMsgOut("CE", "  Evaluating measures.")
		
		# Evaluate performance
		performances=self.perfEval(params)
		
		if self.debug:
			DbgMsgOut("CE", "  Processing")
		
		# Evaluate cost function
		results=[]
		cf=0;
		
		# Loop through all components of the cost function
		for component, compiled in zip(self.costDefinition, self.compiled): 
			measureName=component['measure']
			
			# Get performance across corners
			performance=performances[measureName]
			
			# Measure ifno from measures dictionary of the performance evaluator
			measure=self.perfEval.measures[measureName]
			cornerList=measure['corners']
			
			if self.debug:
				DbgMsgOut("CE", "    "+str(measureName))
				
			# If measure is a vector with m elements, it behaves as m independent measurements
			# The worst_vector value of a measure across corners is a vector of worst values of  
			# individual vector components across corners. It is a scalar for scalar measures. 
			# The worst value is the worst value in the the worst_vector. 
			
			# The worst_corner_vector is a vector of corner indices (based on the corner ordering 
			# of the particular measure in the measures dictionary of the performance evaluator)
			# where every index corresponds to one component of the worst_vector. 
			# If the worst value occurs in several corners at the same time the index of the corner
			# that appears first is stored in worst_corner_vector. 
			# The worst_corner is the name of the corner with the lowest index and most appearances
			# in the worst_corner_vector.  
			
			# Collect measure values vector across corners
			failedCorners=[]
			resultCorners=[]
			resultVector=[]
			normWorst=None
			normMean=0
			for index in range(0, len(cornerList)):
				cornerName=cornerList[index]
				value=performance[cornerName]
				if value is None:
					failedCorners.append(array([index]))
				else:
					# Check if a vector is allowed. If not, raise an exception.
					resultCorners.append(index)
					resultVector.append(array(value))
			
			# If measure is a vector (numpy array) resultVector is a list of n-d
			# arrays (they do not have to be of same size, if the size does not
			# match then the last element is multiplied until full size is reached).
			# Joining them means we obtain another array with n+1 dimensions (the
			# first dimension is the corner index and the remaining dimensions are
			# measure vector indices).
			max_dim = 0
			for index in range(len(resultVector)):
				if max_dim < resultVector[index].size:
					max_dim = resultVector[index].size
			for index in range(len(resultVector)):
				if max_dim > resultVector[index].size:
					tmp = zeros(max_dim - resultVector[index].size) + resultVector[index][-1]
					resultVector[index] = concatenate((resultVector[index], tmp))
			resultVector=array(resultVector)
			resultCorners=array(resultCorners)

			# Total number of corners
			nFailedCorners=len(failedCorners)
			nGoodCorners=len(resultCorners)
			nCorners=nFailedCorners+nGoodCorners

			# If a measure failed in some corner, the worstValueVector is simply None
			# and the worstCornerVector is the list of corners where failure occured.

			# Get worst value and corner(s)
			if len(failedCorners)>0:
				worstValueVector=None
				worstCornerVector=array(failedCorners)
				worstValue=None
				worstCorner=worstCornerVector[0]
			else:
				# Worst value vector (across corners)
				worstValueVector=compiled['goal'].worst(resultVector)
				
				# Worst corner vector
				worstCornerVector=compiled['goal'].worstCornerIndex(resultVector, resultCorners)
				
				# Worst value
				worstValue=compiled['goal'].worst(worstValueVector, True)
				
				# Worst corner
				worstCorner=compiled['goal'].worstCornerIndex(worstValueVector, worstCornerVector, True)
			
			# Warning... corners where measurements were successfull come first, followed
			# by corners where measurements failed. The ordering is not the same as in
			# measure['corners'].
			
			# Calculate normalized measure values
			normMeasureFailed=zeros(nFailedCorners)
			normMeasureGood=zeros(nGoodCorners)
			# Add failed corners
			normMeasureFailed[:]=compiled['goal'].failure
			# Add remaining corners (the ones where measure didn't fail)
			normMeasureGood=compiled['goal'](resultVector)
				
			# Check if the measure is fulfilled (in all corners)
			if len(failedCorners)<=0:
				if normMeasureGood.max()<=0:
					fulfilled=True
				else:
					fulfilled=False
			else:
				fulfilled=False
			
			# Shape normalized measure values
			shapedMeasureFailed=compiled['shape'](normMeasureFailed)
			shapedMeasureGood=compiled['shape'](normMeasureGood)
				
			# Reduce multiple corners to a single value
			# The failed part is just added up
			cfPartFailed=shapedMeasureFailed.sum()
			# This is still a vector if the measure is a vector
			if nGoodCorners>0:
				reduced=compiled['reduce'](shapedMeasureGood)
				if reduced.size>1:
					cfPartGood=reduced.sum()
				else:
					cfPartGood=reduced
			else:
				cfPartGood=0.0
			
			# Add up the shaped part and the failed part
			cfPart=cfPartGood+cfPartFailed

			# Put it in results structure
			thisResult={}
			thisResult['worst']=worstValue
			thisResult['worst_corner']=worstCorner
			thisResult['worst_vector']=worstValueVector
			thisResult['worst_corner_vector']=worstCornerVector
			thisResult['contribution']=cfPart
			thisResult['fulfilled']=fulfilled
			results.append(thisResult)
			
			cf+=cfPart
			
		self.results=results
		
		return cf
		
	def allFulfilled(self):
		for result in self.results:
			if not result['fulfilled']:
				return False
		
		return True
	
	def allBelowOrAtZero(self):
		for result in self.results:
			if result['contribution']>0:
				return False
		
		return True
			
	def formatResults(self, nTargetSpec=29, nMeasureName=12, nNumber=12, nSig=3, nCornerName=6):
		# Format output
		output=""
		
		for component, compiled, result in zip(self.costDefinition, self.compiled, self.results):
			measureName=component['measure']
			measure=self.perfEval.measures[measureName]
			
			# Format measurement target
			targetSpec=compiled['goal'].report(measureName, nMeasureName, nNumber, nSig)
			
			# Format worst value text
			cornerCount=len(measure['corners'])
			if result['worst'] is None:
				failedCount=len(result['worst_corner_vector'])
				statusText=compiled['reduce'].flagFailure()
				worstText="%-*s" % (nNumber, ("%d/%d" % ((cornerCount-failedCount), cornerCount)))
				cornerText="%*s" % (nCornerName, " ")
			else:
				failedCount=0
				statusText=compiled['reduce'].flagSuccess(result['fulfilled'])
				worstText="%*.*e" % (nNumber, nSig, result['worst'])
				cornerText="%*s" % (nCornerName, measure['corners'][result['worst_corner']])
				
			# Format contribution text
			contribText="%.*g" % (nSig, result['contribution'])
			
			if len(targetSpec)>nTargetSpec:
				output+=targetSpec+"\n"+("%*s | " % (nTargetSpec, ""))+statusText+" "+worstText+" "+cornerText+" : "+contribText+"\n"
			else:
				output+=targetSpec+" | "+statusText+" "+worstText+" "+cornerText+" : "+contribText+"\n"
		
		return output
	
	def formatParameters(self, x=None, nParamName=15, nNumber=15, nSig=6):
		output=''
		
		if x is None:
			paramVec=self.paramVector
		else:
			paramVec=x
			
		return formatParameters(parameterDictionary(self.inputOrder, paramVec), self.inputOrder, nParamName, nNumber, nSig)
	
	# Return annotator plugin. 
	def getAnnotator(self):
		return CostAnnotator(self)
	
	# Return collector plugin. 
	def getCollector(self, initialSize=None):
		return CostCollector(self, initialSize)
		
	# Return stopper plugin that stops optimization when all requirements are satisfied. 
	def getStopWhenAllSatisfied(self):
		return StopWhenAllSatisfied(self)
		
	# Return reporter plugin. 
	def getReporter(self, reportParameters=True):
		return ReportCostCorners(self, reportParameters)
		
		
# Stopper that stops the algorithm when all requirements are satisfied
class StopWhenAllSatisfied(Stopper):		
	"Stop when all design requirements are satisfied"
	
	def __init__(self, costEvaluator): 
		Stopper.__init__(self)
		
		self.costEvaluator=costEvaluator
		
	def __call__(self, x, f, opt, annotation=None): 
		if annotation is None: 
			opt.stop=opt.stop or self.costEvaluator.allBelowOrAtZero()
		else:
			opt.stop=opt.stop or annotation
		
		return opt.stop

# Reporter for reporting the results of cost evaluation
# Reports details of every best-yet cf improvement
# One report per iterSpacing iterations without best-yet cf improvement
class ReportCostCorners(Reporter):
	"Report worst performance measures and cost"
	
	def __init__(self, costEvaluator, reportParameters=True):
		Reporter.__init__(self)
		
		self.costEvaluator=costEvaluator
		self.reportParameters=reportParameters
		
	def __call__(self, x, f, opt, annotation=None):
		# Print basic information for every iteration
		Reporter.__call__(self, x, f, opt, annotation)
		
		# Print details for first iteration and for every improvement
		details=(opt.f is None) or (opt.niter==opt.bestIter)
		
		# If annotation was given, use it
		if annotation is not None:
			self.costEvaluator.results=annotation
		else:
			# Produce annotation, but only if details are going to be reported. 
			# We can save a lot on communication here. 
			if details:
				annotation=self.costEvaluator.results
			else:
				annotation=None
		
		# Print details. This requires an annotation either to be received or created. 
		if details and not self.quiet:
			# Report details
			
			# Print parameters
			msg=self.costEvaluator.formatParameters(x)
			print(msg)
			
			# Print performance
			msg=self.costEvaluator.formatResults()
			print(msg)
			
		return annotation
	
# Default annotator for cost evaluator
class CostAnnotator(Plugin):
	def __init__(self, ce):
		self.ce=ce
	
	def __call__(self, x, f, opt, annotation=None):
		if annotation is None:
			return self.ce.results.copy()
		else:
			self.ce.results=annotation

#  Cost values collector
class CostCollector(Plugin):
	"Collect cost values"
	
	def __init__(self, n=None): #n - v memorji se rezervira dolzino n, ko memorje zmanjka se ponovno rezervira dolzino n
		OptTrigger.__init__(self)
		
		#colletion of parameter vectors
		self.xval=None
		#collection of function values
		self.fval=None
		#n define the length of different blocks (xval, fval) to alcoate in memory
		self.n = n
		#memLen hold the length of blocks that are alcoated in memory
		self.memLen = n
		
	def __call__(self, x, f, opt, annotation=None):
		
		if self.xval is None:
			#allocate space in memory
			self.xval = zeros([self.n,len(x)])
			self.fval = zeros([self.n])
			self.count = zeros([self.n])
			self.localindex = 0 # localindex is used when trigger is not called by ppe
		
		if 'index' in opt.__dict__:
			#triger called by ppe - opt.index keep the sequence index 
			index = opt.index 
		else:
			#triger called by other opt not ppe
			index = self.localindex
			self.localindex += 1
							
		#check if the index is inside the already allocated space -> if not allocate new space in memory
		while index > self.memLen-1: #index go from 0,1,2,3,.. memLen is 3 spaces (0,1,2)
			self.xval = concatenate((self.xval, zeros([self.n,len(x)])), axis=0)
			self.fval = concatenate((self.fval, zeros([self.n])), axis=0)
			self.count = concatenate((self.count, zeros([self.n])), axis=0)
			self.memLen += self.n
				
		#write data
		self.xval[index] = x
		self.fval[index] = f
		self.count[index] += 1 
					
		return index

	def finalize(self): #data postprocesing
		#from xval, fval and count remove all spaces where count=0
		nonZeroIndex = self.count.nonzero()
		self.xval = self.xval[nonZeroIndex]
		self.fval = self.fval[nonZeroIndex]
		self.count = self.count[nonZeroIndex]

	def clear(self):
		#clear xval, fval, count and reset memLen
		self.xval = None
		self.fval = None
		self.count = None
		self.memLen = self.n
