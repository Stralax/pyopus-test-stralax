from .. import PyOpusError
from .performance import PerformanceEvaluator
from ..misc.debug import DbgMsgOut

import os, pickle

from pprint import pprint

# files, key = (corner, analysis), analysis None - holds a NoneSimulatorResults object
#   - file name
#
# measures (see performance evaluator), key = measure name
#   - analysis - analysis name or None
#   - expression
#   - vector - boolean
#   - depends - list of measures this measure depends on, ignored when analysis is not None
#
# traces: key = trace name
#   - analysis: analysis name or None
#   - expression
#   - scale
#   - other analyses
#   - other corners

class QPPostEvalError(PyOpusError):
	def __init__(self, message, *args):
		super(QPPostEvalError, self).__init__(message, *args)


class PostEvaluator:
	def __init__(
		self, 
		files, measures={}, traces={}, 
		cornerOrder=None, 
		resultsFolder=None, 
		debug=2
	):
		self.files=files
		self.measures=measures
		self.traces=traces
		self.cornerOrder=cornerOrder
		self.resultsFolder=resultsFolder
		self.debug=debug
		
		self.componentNames={}
		
	def _compile_measures(self):
		# Scan all file keys, build
		#   - set of available corners for every analysis
		#   - set of available analyses for every corner
		analysis2corners={}
		corner2analyses={}
		corners=set()
		for corner, analysis in self.files.keys():
			if corner not in corner2analyses:
				corner2analyses[corner]=set()
			if analysis not in analysis2corners:
				analysis2corners[analysis]=set()
			corner2analyses[corner].add(analysis)
			analysis2corners[analysis].add(corner)
			corners.add(corner)
		
		self.analysis2corners=analysis2corners
		self.corner2analyses=corner2analyses
		self.corners=corners
	
		# List of analyses that need to be loaded for measure evaluations
		loadAnalyses=set()
		# List of measures that must be evaluated in an analysis
		measuresForAnalysis={}
		# Both of these include None analysis
		for measureName in self.activeMeasures:
			if measureName not in self.measures:
				raise QPPostEvalError("Measure '"+measureName+"' is not defined.")
			
			measure=self.measures[measureName]
			analysis=measure['analysis']
			
			if analysis not in measuresForAnalysis:
				measuresForAnalysis[analysis]=set()
			measuresForAnalysis[analysis].add(measureName)
			
			loadAnalyses.add(analysis)
			
			# Dependent measure
			if analysis is None and 'depends' in measure:
				for depMeasName in measure['depends']:
					depMeas=self.measures[depMeasName]
					depAn=depMeas['analysis']
					if depAn is None:
						raise QPPostEvalError("Dependent measure '"+measureName+"' depends on another dependent measure '"+depMeasName+"'.")
						
					if depAn not in measuresForAnalysis:
						measuresForAnalysis[depAn]=set()
					measuresForAnalysis[depAn].add(depMeasName)
					
					loadAnalyses.add(depAn)
					
		self.loadAnalyses=loadAnalyses
		self.measuresForAnalysis=measuresForAnalysis
		
		# Build list of corner,analysis pairs (excluding None analysis) 
		# that can be loaded for a corner. 
		keysForCorner={}
		# Build a list of keys that can be loaded for None analysis
		keysForNone=set()
		# Build list of measures to compute for keys that can be loaded
		measuresForKey={}
		for key in self.files.keys():
			corner, analysis = key
			
			if analysis is None:
				keysForNone.add(key)
			else:
				if corner not in keysForCorner:
					keysForCorner[corner]=set()
				keysForCorner[corner].add(key)
				
				# Add measures to measuresForKey (for all but None analysis)
				if analysis in loadAnalyses:
					if key not in measuresForKey:
						measuresForKey[key]=set()
					measuresForKey[key].update(measuresForAnalysis[analysis])
		
		# Add dependent measures to measuresForKey if all dependencies are available
		for measureName in self.activeMeasures:
			measure=self.measures[measureName]
			
			if measure['analysis'] is not None:
				continue
			
			# List of analyses on which this measure depends
			depMeas=measure['depends'] if 'depends' in measure else []
			depAn=[ self.measures[dm]['analysis'] for dm in depMeas ]
			
			# Sweep all corners
			for key in keysForNone:
				corner, _ = key
				
				# Check if all dependent analyses are available
				foundAll=True
				for an in depAn:
					if (corner,an) not in keysForCorner[corner]:
						foundAll=False
						break
				
				# If all analyses available, add to list of measures for key
				if foundAll:
					if key not in measuresForKey:
						measuresForKey[key]=set()
					measuresForKey[key].add(measureName)
		
		self.keysForCorner=keysForCorner
		self.keysForNone=keysForNone
		self.measuresForKey=measuresForKey
		
		# Build isScript flags
		self.isScript={}
		for measureName, measure in self.measures.items():
			c, isScript = PerformanceEvaluator.compileMeasure(
				measureName, measure, self.debug
			)
			self.isScript[measureName]=isScript
	
	def evaluateMeasures(self, activeMeasures=None):
		# List of active measures
		self.activeMeasures=activeMeasures
		if self.activeMeasures is None:
			self.activeMeasures=list(self.measures.keys())
		
		# Prepare ordering
		self._compile_measures()
		
		# Measure results storage
		results={}
		
		# Loop through all corners
		for cornerName, keys in self.keysForCorner.items():
			# Loop through all corner,analysis pairs
			for key in keys:
				_, analysis = key
				
				# Skip pairs with None analysis
				if analysis is None:
					continue
				
				# Do we have any measures to evaluate
				if key not in self.measuresForKey or len(self.measuresForKey[key])<=0:
					continue
				
				# Load results
				fileName=os.path.join(self.resultsFolder, self.files[key])
				
				try:
					with open(fileName, "rb") as f:
						res=pickle.load(f)
				except:
					res=None
				
				if res is not None:
					DbgMsgOut("POST", "Loaded (%s,%s) : %s" % (cornerName, analysis, fileName))
				else:
					DbgMsgOut("POST", "Failed to load (%s,%s) : %s" % (cornerName, analysis, fileName))
				
				# Go through all measures for this key
				for measureName in self.measuresForKey[key]:
					measure=self.measures[measureName]
					
					# Prepare measure storage (first evaluation corner)
					if measureName not in results:
						results[measureName]={}
						
					if res is None:
						# Store None for result
						val=None
						DbgMsgOut("POST", "  %s skipped" % (measureName))
					else:
						# Build component names 
						if 'components' in measure and measure['vector'] and measureName not in self.componentNames:
							self.componentNames[measureName]=PerformanceEvaluator.evaluateComponentNames(
								measureName, measure, res.var()
							)
						
						# Prepare environment 
						evalEnvironment=res.evalEnvironment()
						
						# Evaluate
						measureValue=PerformanceEvaluator.evaluateMeasure(
							evalEnvironment, measureName, measure, 
							self.isScript, self.debug
						)
						
						# Are we expecting a vector?
						isVector=bool(measure['vector']) if 'vector' in measure else False
						
						# Postprocess
						val=PerformanceEvaluator._postprocessMeasure(
							measureValue, isVector, self.debug
						)
						
					# Store
					results[measureName][cornerName]=val
		
		# Prepare independent measure results
		indepResults={}
		indepResults.update(results)
		
		# Handle None analysis - loop through all available corners
		for key in self.keysForNone:
			cornerName, _ = key
			
			# Do we have any measures to evaluate
			if key not in self.measuresForKey or len(self.measuresForKey[key])<=0:
				continue
			
			# Load results
			fileName=os.path.join(self.resultsFolder, self.files[key])
			
			try:
				with open(fileName, "rb") as f:
					res=pickle.load(f)
			except:
				res=None
			
			if res is not None:
				DbgMsgOut("POST", "Loaded (%s,<>) : %s" % (cornerName, fileName))
			else:
				DbgMsgOut("POST", "Failed to load (%s,<>) : %s" % (cornerName, fileName))
			
			# Go through all measures for this key
			for measureName in self.measuresForKey[key]:
				measure=self.measures[measureName]
				
				# Prepare measure storage (first evaluation corner)
				if measureName not in results:
					results[measureName]={}	
					
				
				if res is None:
					# Store None for result
					val=None
					DbgMsgOut("POST", "  %s skipped" % (measureName))
				else:
					# Build component names 
					if 'components' in measure and measure['vector'] and measureName not in self.componentNames:
						self.componentNames[measureName]=PerformanceEvaluator.evaluateComponentNames(
							measureName, measure, res.var()
						)
					
					# Prepare environment 
					evalEnvironment=res.evalEnvironment()
					
					# Update result member
					allResults={}
					allResults.update(evalEnvironment['result'])
					allResults.update(indepResults)
					evalEnvironment['result']=allResults
					
					# Add corner name
					evalEnvironment['cornerName']=cornerName
					
					# Evaluate
					measureValue=PerformanceEvaluator.evaluateMeasure(
						evalEnvironment, measureName, measure, 
						self.isScript, self.debug
					)
					
					# Are we expecting a vector?
					isVector=bool(measure['vector']) if 'vector' in measure else False
					
					# Postprocess
					val=PerformanceEvaluator._postprocessMeasure(
						measureValue, isVector, self.debug
					)
				
				# Store
				results[measureName][cornerName]=val
					
		self.results=results		
		
		
		#   gather all analyses, construct environment for grouping = corner
		#     evaluate traces that require results of other analyses
		# gather all corners
		# construct environment for grouping = all
		# loop through all corners
		#   evaluate traces that require other corners
		
		
