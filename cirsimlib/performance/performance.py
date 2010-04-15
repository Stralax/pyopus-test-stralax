# Performance evaluation module

from ..optimizer.base import OptTrigger
from numpy import array, ndarray
from sys import exc_info
from traceback import format_exception, format_exception_only

# Measurements
import measure as m
from numpy import *
import sys

__all__ = [ 'PerformanceEvaluator', 'OptPerformanceAnnotator', 'OptPerformanceCollector' ]


import pdb


class PerformanceEvaluator:
	# Constructor
	def __init__(self, simulator, circuit, analyses, corners, measures, debug=0):
		# Simulator
		self.simulator=simulator
		
		# Debug mode flag
		self.debug=debug
		
		# Store problem
		self.circuit=circuit;
		self.analyses=analyses;
		self.corners=corners;
		self.measures=measures
		
		# Results of the performance evaluation
		self.results=None
		
		# Compile
		if self.debug:
			print "PE: Compiling."
			
		self.compile()
		
		if self.debug:
			print "PE: jobs count: "+str(len(self.jobList))+", analyses count: "+str(len(self.measureList))
	
	def compile(self):
		# Local dictionary for measurement evaluation
		self.measureLocals={
			'v': self.simulator.getGenerator('v'), 
			'i': self.simulator.getGenerator('i'), 
			'p': self.simulator.getGenerator('p'), 
			'scale': self.simulator.getGenerator('scale'), 
			'ipath': self.simulator.getGenerator('ipath'), 
			'param': {}
		}
		
		# Local dictionary for dependent measurement evaluation
		self.dependentMeasureLocals={
			'ipath': self.simulator.getGenerator('ipath'), 
			'param': {}, 
			'result': None, 
			'thisCorner': None
		}
				
		# A map with keys of the form (cornerName, analysisName) containing 
		# lists of measurements corresponding to keys
		self.measureList=None
		self.dependentMeasureList=None
		
		# Generate map with (corner, analysis) pairs as keys for a map containing lists of measurements
		# Ommit measures for which analysis is not specified or None. 
		# These are added to a special list. 
		measureList={}
		dependentMeasureList=[]
		for (measureName, measure) in self.measures.iteritems():
			if 'analysis' not in measure:
				measure['analysis']=None
			if measure['analysis'] is None:
				# Measure with no analysis (based on other measures)
				dependentMeasureList.append(measureName)
			else:
				# Ordinary measure (based on analysis results)
				for cornerName in measure['corners']:
					# Check if there is a corner named cornerName
					if cornerName not in self.corners:
						raise Exception, "Corner '"+cornerName+"' of measure '"+measureName+"' is not defined in the corners structure." 
					# Check if there is an analysis named maesure['analysis']
					if measure['analysis'] not in self.analyses:
						raise Exception, "Analysis requred by measure '"+measureName+"' is not defined in the analyses structure." 
					# Build a 2-tuple key (cornerName, analysisName)
					key=(cornerName, measure['analysis'])
					if key in measureList:
						measureList[key].append(measureName)
					else:
						measureList[key]=[measureName]
		
		# Store measure list map
		self.measureList=measureList
		self.dependentMeasureList=dependentMeasureList
		
		# Job list for the simulator. It is generated when the problem is set
		# and optimized. 
		self.jobList=None
		
		# One job per (corner, analysis) corresponding to multiple measures
		jobList=[]
		count=0
		for key in measureList.iterkeys():
			(cornerName, analysisName)=key
			
			corner=self.corners[cornerName]
			analysis=self.analyses[analysisName]
			
			job={}
			name='C'+cornerName+'A'+analysisName
			job['name']='job_'+name
			job['definition']=self.circuit['definition']
			job['topology']=analysis['topology']
			job['model']=corner['model']
			# Merge circuit, corner, and analysis params
			job['params']={}
			if 'params' in self.circuit:
				job['params'].update(self.circuit['params'])
			if 'params' in corner:
				job['params'].update(corner['params'])
			if 'params' in analysis:
				job['params'].update(analysis['params'])
			# Merge circuit, corner, and analysis options
			job['options']={}
			if 'options' in self.circuit:
				job['options'].update(self.circuit['options'])
			if 'options' in corner:
				job['options'].update(corner['options'])
			if 'options' in analysis:
				job['options'].update(analysis['options'])
			job['analyses']=[ {
				'name': name, 
				'origin': (cornerName, analysisName), 
				'saves': analysis['saves'], 
				'command': analysis['command']
			} ]
			
			jobList.append(job)
			
		# Verify uniqueness of analysis names
		analNameList=[]
		for job in jobList:
			analNameList.append(job['analyses'][0]['name'])
		s=set(analNameList)
		if len(analNameList)!=len(set(analNameList)):
			raise Exception, "PE: names. Make sure you don't use 'C' or 'A' in corner/analysis names."
		
		# Optimize job list
		jobList=self.simulator.optimizeJobList(jobList)
		
		# Store jobList
		self.jobList=jobList
	
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['measureLocals']
		del state['dependentMeasureLocals']
		del state['measureList']
		del state['dependentMeasureList']
		del state['jobList']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.compile()
	
	def postprocessMeasure(self, measureValue, isVector):
		# None indicates a failure, nothing further to do. 
		if measureValue is not None:
			# Pack it in an array
			if type(measureValue) is not ndarray: 
				# This will convert lists and tuples to arrays
				try:
					measureValue=array(measureValue)
				except KeyboardInterrupt:
					print "PE : keyboard interrupt"
					raise
				except:
					if self.debug:
						print "PE:         Result can't be converted to an array."
					measureValue=None
			
			# Was conversion successfull? 
			if measureValue is not None: 
				# It is an array
				# Check if it is complex
				if iscomplex(measureValue).any():
					# Bad. Complex value not allowed.
					if self.debug:
						print "PE:         Measurement produced a complex array."
					measureValue=None
				elif measureValue.dtype is not dtype('float64'):
					# Not complex. Convert it to float64. 
					# On conversion failure we get an exception and a failed measurement. 
					try:
						measureValue=measureValue.astype(dtype('float64'))
					except KeyboardInterrupt:
						print "PE : keyboard interrupt"
						raise
					except:
						if self.debug:
							print "PE:         Failed to convert result into a real array."
						measureValue=None
				
				# Check if it is empty
				if measureValue.size==0:
					# It is empty, this is bad
					if self.debug:
						print "PE:         Measurement produced an empty array."
					measureValue=None
				
				# Scalarize if measurement is scalar
				if (measureValue is not None) and (not isVector):
					# We are expecting a scalar.
					if measureValue.size==1:
						# Scalarize it
						measureValue=measureValue.ravel()[0]
					else:
						# But we have a vector, bad
						if self.debug:
							print "PE:         Scalar measurement produced a vector."
						measureValue=None
		
		return measureValue
		
	def __call__(self, params):
		# Get simulator
		simulator=self.simulator
		
		# Reset results (measures)
		self.results={}
		for (measureName, measure) in self.measures.iteritems():
			# Only empty dictionaries, do not create entries for corners.
			# Actually there should be no corners missing in the results structure
			# because whenever an analysis in some corner fails all measureemnts are 
			# set to None for that corner. If a measurement fails it is set to None. 
			self.results[measureName]={}
		
		if self.debug:
			print "PE: Evaluation started."
			
		# Run analyses in one job
		for job in self.jobList:
			# Reset results (simulator)
			simulator.resetResults()
			
			if self.debug:
				print "PE:   Job '"+str(job['name'])+"'"
			
			# Run job. It should always succeed. Failure is detected through missing results. 
			simulator.runJobList(params, [job])
				
			# Go through all analyses in a job
			for analysis in job['analyses']:
				# Get analysis origin (cornerName, original analysisName)
				origin=analysis['origin']
				
				# Prepare params dictionary for local namespace
				# Parameters are retrieved from the job structure where they were put in the preprocessign stage. 
				# Some parameters may be in the job while others may be in the analysis sub-dictionary. 
				self.measureLocals['param'].clear()
				if 'params' in job:
					self.measureLocals['param'].update(job['params'])
				if 'params' in analysis:
					self.measureLocals['param'].update(analysis['params'])
				# Update with params passed to the __call__ method 
				self.measureLocals['param'].update(params)
				
				# Get corner name
				cornerName=origin[0]
				
				if self.debug:
					print "PE:     Analysis '"+analysis['name']+"'"
				
				# Now if we don't have a result, assume that the analysis failed along with all corresponding measurements. 
				if simulator.activateResult(analysis['name']) is None:
					# Set corresponding measurements to None
					for measureName in self.measureList[origin]:
						# Store result
						self.results[measureName][cornerName]=None
						
					if self.debug:
						print "PE:     Analysis failed. All related measurement treated as failed."
					
					# Continue with next analysis
					continue
				
				# Go through all measures that must be performed for a (cornerName, analysisName) pair
				for measureName in self.measureList[origin]:
					measure=self.measures[measureName]
					
					if self.debug:
						print "PE:       Measurement '"+str(measureName)+"'"
						
					# Are we expecting a vector?
					if 'vector' in measure:
						isVector=bool(measure['vector'])
					else:
						isVector=False
					
					# TODO: maybe compile it and run it in a function so it has its own namespace
					# Evaluate measure, catch exception that occurs during evaluation. 
					try: 
						if 'expression' in measure:
							measureValue=eval(measure['expression'], globals(), self.measureLocals)
							
						elif 'script' in measure:
							tmpLocals={}
							tmpLocals.update(self.measureLocals)
							exec measure['script'] in globals(), tmpLocals
							measureValue=tmpLocals['__result']
						else:
							raise Exception, "No expression or script."
					except KeyboardInterrupt:
						print "PE : keyboard interrupt"
						raise
					except:
						measureValue=None
						if self.debug:
							ei=exc_info()
							if self.debug>1:
								for line in format_exception(ei[0], ei[1], ei[2]):
									print "PE:         "+line, 
							else:
								for line in format_exception_only(ei[0], ei[1]):
									print "PE:         "+line, 
					
					# Store result
					self.results[measureName][cornerName]=self.postprocessMeasure(measureValue, isVector)
		
		# Handle measures that depend on other measures (analysis is None)
		self.dependentMeasureLocals['result']=self.results.copy()
		if self.debug:
			print "PE:   Dependent measures"
		# Go through all such measures
		for measureName in self.dependentMeasureList:
			# Get measure
			measure=self.measures[measureName]
			
			if self.debug:
				print "PE:     Measurement '"+str(measureName)+"'"
				
			# Prepare empty dictionary
			self.results[measureName]={}
			# Go through all corners of a measure
			for cornerName in measure['corners']:
				# Get corner
				corner=self.corners[cornerName]
				
				if self.debug:
					print "PE:       Corner '"+str(cornerName)+"'"
				
				# Prepare parameters (circuit, corner)
				self.dependentMeasureLocals['param'].clear()
				if 'params' in self.circuit:
					self.dependentMeasureLocals['param'].update(self.circuit['params'])
				if 'params' in analysis:
					self.dependentMeasureLocals['param'].update(corner['params'])
				# Update with params passed to the __call__ method 
				self.dependentMeasureLocals['param'].update(params)
				self.dependentMeasureLocals['thisCorner']=cornerName
				
				# Are we expecting a vector?
				if 'vector' in measure:
					isVector=bool(measure['vector'])
				else:
					isVector=False
				
				# Evaluate measure
				try: 
					if 'expression' in measure:
						measureValue=eval(measure['expression'], globals(), self.dependentMeasureLocals)
					elif 'script' in measure:
						tmpLocals={}
						tmpLocals.update(self.measureLocals)
						exec measure['script'] in globals(), tmpLocals
						measureValue=tmpLocals['__result']
					else:
						raise Exception, "No expression or script."
				except KeyboardInterrupt:
					print "PE : keyboard interrupt"
					raise
				except:
					measureValue=None
					if self.debug:
						ei=exc_info()
						for line in format_exception_only(ei[0], ei[1]):
							print "PE:         "+line, 
				
				# Store result
				self.results[measureName][cornerName]=self.postprocessMeasure(measureValue, isVector)
		
		return self.results
		
	def formatResults(self, outputOrder=None, nMeasureName=10, nCornerName=6, nResult=12, nPrec=3):
		# List of measurement names
		if outputOrder is None:
			# Default is sorted by name
			nameList=[]
			for (measureName, measure) in self.measures.iteritems():
				nameList.append(measureName)
			nameList.sort()
		else:
			nameList=outputOrder

		# Format output
		outStr=""
		for measureName in nameList: 
			measure=self.measures[measureName]
			# Format measurement values
			first=True
			for cornerName in measure['corners']: 
				# First header
				if first:
					header="%*s | " % (nMeasureName, measureName)

				# Result in one corner
				if self.results[measureName][cornerName] is None:
					textVal='%*s: %-*s' % (nCornerName, cornerName, nResult, 'FAILED')
				else:
					if self.results[measureName][cornerName].size==1:
						textVal="%*s: %*.*e" % (nCornerName, cornerName, nResult, nPrec, self.results[measureName][cornerName])
					else:
						textVal="%*s: " % (nCornerName, cornerName) + str(self.results[measureName][cornerName])
				
				# Append
				outStr+=header+textVal+"\n"

				# Remaining headers
				if first:
					first=False
					header="%*s | " % (nMeasureName, '')
				
		return outStr
	
# Default annotator for performance evaluator
class OptPerformanceAnnotator(OptTrigger):
	def __init__(self, pe):
		self.pe=pe
	
	def __call__(self, x, f, opt, annotation=None):
		if annotation is None:
			return pe.results.copy()
		else:
			pe.results=annotation
					
# Performance record collector
class OptPerformanceCollector(OptTrigger):
	"Collect performance records"
	
	def __init__(self, performanceEvaluator):
		OptTrigger.__init__(self)
		
		# Performance evaluator object
		self.performanceEvaluator=performanceEvaluator
		
		# Colletion of performance records
		self.performance=[]
		
		# Local index - used when opt does not impose iteration ordering with an index member
		self.localIndex=0
				
	def __call__(self, x, f, opt, annotation=None):
		if 'index' in opt.__dict__:
			# Iteration ordering imposed by opt
			index = opt.index 
		else:
			# No iteration ordering
			index = self.localIndex
			self.localIndex += 1
							
		# Check if the index is inside the already allocated space -> if not allocate new space in memory
		while index >= len(self.performance): 
			newelems=len(self.performance)-index+1
			self.performance.extend([None]*newelems)
				
		# write data
		self.performance[index]=self.performanceEvaluator.results
		
		if not self.quiet:
			print "Storing performance #" + str(index)
					
		return index
