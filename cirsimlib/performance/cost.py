# Cost evaluation module

from ..optimizer.base import OptReporter, OptTrigger
from misc import *
from numpy import array, where, zeros, sum
import sys

__all__ = [ 'MNbase', 'MNabove', 'MNbelow', 'CSlinear2', 'CCexcluded', 'CCworst', 'CCmean', 'CostEvaluator', 
			'OptStopWhenAllSatisfied', 'OptReportCostCorners', 'OptCostAnnotator' ]

import pdb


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
				self.norm=self.goal/10.0
				if self.norm==0:
					self.norm=1.0
			else:
				self.norm=self.goal/10.0
				self.norm[where(self.goal==0.0)]=1.0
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
	
	def report(self, name):
		if self.goal.size!=1:
			return "%*s  >  %-*s" % (12, name, 12, 'vector')
		else:
			return "%*s  >  %-*.*e" % (12, name, 12, 3, self.goal)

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
			return corners[values.argmin(0)]
		else:
			return corners.ravel()[values.argmin()]
		
	def __call__(self, value):
		return (value-self.goal)/self.norm
	
	def report(self, name):
		if self.goal.size!=1:
			return "%*s  <  %-*s" % (12, name, 12, 'vector')
		else:
			return "%*s  <  %-*.*e" % (12, name, 12, 3, self.goal)

# Normalization for targets of the form goal<value<goalHigh. 
class MNbetween(MNbase):
	def __init__(self, goal, goalHigh, norm=None, failure=None):
		MNbase.__init__(self, goal, norm, failure)
		
		self.goalHigh=array(goalHigh)
		
		if (self.goal>self.goalHigh).any():
			raise Exception, "Lower bound is above upper bound."
			
		if norm is None:
			if self.goal.size==1:
				self.norm=(self.goalHigh-self.goal)/10.0
				if self.norm==0:
					self.norm=1.0
			else:
				self.norm=(self.goalHigh-self.goal)/10.0
				self.norm[where(self.goal==0.0)]=1.0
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
	
	def report(self, name):
		if self.goal.size!=1:
			return "%*s < > %-*s" % (12, name, 12, 'vector', 12, '')
		else:
			return "%*s < > %-*.*e" % (12, name, 12, 3, (self.goal+self.goalHigh)/2)
			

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
		
		# Results of the cost evaluation
		self.results=None
		
		# Compile for faster evaluation
		if self.debug:
			print "Compiling cost objects."
			
		self.compile()
	
	# Compile stuff for faster evaluation
	def compile(self):
		# Defaults, compilation
		self.compiled={}
		for (measureName, contrib) in self.costDefinition.iteritems(): 
			if self.debug:
				print "  processing "+str(measureName)
				
			self.compiled[measureName]={}
			self.compiled[measureName]['goal']=eval(contrib['goal'])
			
			# Goal has no default
			self.compiled[measureName]['goal']=eval(contrib['goal'])
			
			# Shape default
			if 'shape' in contrib:
				self.compiled[measureName]['shape']=eval(contrib['shape'])
			else:
				self.compiled[measureName]['shape']=CSlinear2(1.0, 0.0)
			
			# Corner reduction default
			if 'reduce' in contrib:
				self.compiled[measureName]['reduce']=eval(contrib['reduce'])
			else:
				self.compiled[measureName]['reduce']=CCworst()
				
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
			print "Evaluating cost."
		
		# Create parameter dictionary
		params=parameterDictionary(self.inputOrder, paramVector)
		
		# Evaluate performance
		performances=self.perfEval(params)
		
		# Evaluate cost function
		results={}
		cf=0;
		
		# Loop through all components of the cost function
		for (measureName, component) in self.costDefinition.iteritems():
			# Compiled expressions
			compiled=self.compiled[measureName]
			
			# Get performance across corners
			performance=performances[measureName]
			
			# Measure ifno from measures dictionary of the performance evaluator
			measure=self.perfEval.measures[measureName]
			cornerList=measure['corners']
			
			if self.debug:
				print "  processing "+str(measureName)
				
			# If measure is a vector with m elements, it behaves as m independent measurements
			# The worst_vector value of a measure across corners is a vector of worst values of  
			# individual vector components across corners. It is a scalar for scalar measures. 
			# The worst value is the worst value in the the vector_worst. 
			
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
			
			# If measure is a vector (numpy array) resultVector is a list of n-d arrays
			# They must all be of same size. Joining them means we obtain another array
			# with n+1 dimensions (the first dimension is the corner index and
			# the remaining dimensions are measure vector indices).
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
			results[measureName]=thisResult
			
			cf+=cfPart
			
		self.results=results
		
		return cf
		
	def allFulfilled(self):
		for (measureName, result) in self.results.iteritems():
			if not result['fulfilled']:
				return False
		
		return True
	
	def allBelowOrAtZero(self):
		for (measureName, result) in self.results.iteritems():
			if result['contribution']>0:
				return False
		
		return True
			
	def formatResults(self, outputOrder=None):
		# List of measurement names
		if outputOrder is None:
			# Default is sorted by name
			nameList=[]
			for (measureName, component) in self.costDefinition.iteritems():
				nameList.append(measureName)
			nameList.sort()
		else:
			nameList=outputOrder
		
		# Format output
		output=""
		
		for measureName in nameList: 
			measure=self.perfEval.measures[measureName]
			component=self.costDefinition[measureName]
			result=self.results[measureName]
			
			# Format measurement target
			targetSpec=self.compiled[measureName]['goal'].report(measureName)
			
			# Format worst value text
			cornerCount=len(measure['corners'])
			if result['worst'] is None:
				failedCount=len(result['worst_corner_vector'])
				statusText=self.compiled[measureName]['reduce'].flagFailure()
				worstText="%-*s" % (12, ("%d/%d" % ((cornerCount-failedCount), cornerCount)))
				cornerText="%*s" % (6, " ")
			else:
				failedCount=0
				statusText=self.compiled[measureName]['reduce'].flagSuccess(result['fulfilled'])
				worstText="%*.*e" % (12, 3, result['worst'])
				cornerText="%*s" % (6, measure['corners'][result['worst_corner']])
				
			# Format contribution text
			contribText="%.*g" % (4, result['contribution'])
			
			output+=targetSpec+" | "+statusText+" "+worstText+" "+cornerText+" : "+contribText+"\n"
		
		return output

# Stopper that stops the algorithm when all requirements are satisfied
class OptStopWhenAllSatisfied(OptTrigger):		
	"Stop when all design requirements are satisfied"
	
	def __init__(self, costEvaluator): 
		OptTrigger.__init__(self)
		
		self.costEvaluator=costEvaluator
		
	def __call__(self, x, f, opt, annotation=None): 
		if annotation is None: 
			opt.stop=opt.stop or self.costEvaluator.allBelowOrAtZero()

		return opt.stop

# Reporter for reporting the results of cost evaluation
# Reports details of every best-yet cf improvement
# One report per iterSpacing iterations without best-yet cf improvement
class OptReportCostCorners(OptReporter):
	"Report worst performance measures and cost"
	
	def __init__(self, costEvaluator, outputOrder=None, reportParameters=True, iterSpacing=1):
		OptReporter.__init__(self)
		
		self.costEvaluator=costEvaluator
		self.reportParameters=reportParameters
		self.iterSpacing=iterSpacing
		self.lastPrintout=None
		self.outputOrder=outputOrder
	
	def __call__(self, x, f, opt, annotation=None):
		details=False
		basic=False
		
		# Set first cf value
		# This must be printed in detail and annotated so that
		# reporting in master-slave algorithms works. 
		if self.fbest is None:
			self.xbest=x
			self.fbest=f
			# Report basic information and details of first result
			details=True
			basic=True
			# Remember last printout iteration
			self.lastPrintout=opt.niter
		
		# If best-yet cf is improved 
		if self.fbest>f:
			self.xbest=x
			self.fbest=f
			# Report basic information and details of new best-yet result
			details=True
			basic=True
		
		# Force basic information printout if iterSpacing iterations passed with no printout
		if opt.niter-self.lastPrintout>=self.iterSpacing: 
			basic=True
		
		# Print basic information
		if basic:
			OptReporter.__call__(self, x, f, opt, annotation)
			# Remember when the last printout happened
			self.lastPrintout=opt.niter
		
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
		if details:
			# Report details
			
			# Print parameters
			if self.reportParameters:
				for index in range(0, len(self.costEvaluator.inputOrder)):
					print '%15s: %*.*e' % (self.costEvaluator.inputOrder[index], 15, 6, x[index])
				print ''
		
			msg=self.costEvaluator.formatResults(self.outputOrder)
			print msg
			
		return annotation

# Default annotator for cost evaluator
class OptCostAnnotator(OptTrigger):
	def __init__(self, ce):
		self.ce=ce
	
	def __call__(self, x, f, opt, annotation=None):
		if annotation is None:
			return self.ce.results.copy()
		else:
			self.ce.results=annotation
