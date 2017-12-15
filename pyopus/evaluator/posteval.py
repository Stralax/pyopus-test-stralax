
from .performance import PerformanceEvaluator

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

class PostEvaluator:
	def __init__(
		self, 
		files, measures={}, traces={}, 
		activeMeasures=None, 
		activeTraces=None, 
		cornerOrder=None, 
		resultsFolder=None, 
	):
		self.files=files
		self.measures=measures
		self.traces=traces
		self.activeMeasures=activeMeasures
		self.activeTraces=activeTraces
		self.cornerOrder=cornerOrder
		self.resultsFolder=resultsFolder
		
		if self.activeMesures is None:
			self.activeMeasures=list(self.measures.keys())
		
		if self.activeTraces is None:
			self.activeTraces=list(self.traces.keys())
		
		self._compile()
	
	def _compile(self):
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
	
		# List of analyses (not None) that need to be loaded (if available) for measure evaluations
		loadAnalyses=set()
		# List of measures that must be evaluated in an analysis
		measuresForAnalysis={}
		for measureName in self.activeMeasures:
			if measureName not in self.measures:
				raise Exception("Measure '"+measureName+"' is not defined.")
			
			measure=self.measures[measureName]
			
			analysis=measure['analysis']
			
			if analysis not in measuresForAnalysis:
				measuresForAnalysis[analysis]=set()
			
			if analysis is not None:
				# Independent measure
				loadAnalyses.add(analysis)
				measuresForAnalysis[analysis].add(measureName)
			else:
				# Dependent measure
				if 'depends' in measure:
					for depMeasName in measure['depends']:
						depMeas=self.measures[depMeasName]
						depAn=depMeas['analysis']
						if depAn is None:
							raise Exception("Dependent measure '"+measureName+"' depends on another dependent measure '"+depMeasName+"'.")
							
						if depAn not in measuresForAnalysis:
							measuresForAnalysis[depAn]=set()
						
						loadAnalyses.add(depAn)
						measuresForAnalysis[depAn].add(depMeas)
		
		self.loadAnalyses=loadAnalyses
		self.measuresForAnalysis=measuresForAnalysis
		
		# Build list of analyses (not None) that need to be loaded for a corner
		# Put only those corners in here that are actually needed
		keysForCorner={}
		# Build list of measures for keys that are loaded
		measuresForKey={}
		# Build a list of keys for None analysis
		keysForNone=set()
		for key in self.files.keys():
			corner, analysis = key
			
			if analysis is None:
				keysForNone.add(key)
				
			if analysis in loadAnalyses:
				if corner not in keysForCorner:
					keysForCorner[corner]=set()
				keysForCorner[corner].add(key)
				
				if key not in measuresForKey:
					measuresForKey[key]=set()
				
				measuresForKey[key].update(measuresForAnalysis[analysis])
		
		self.keysForCorner=keysForCorner
		self.measuresForKey=measuresForKey
		self.keysForNone=keysForNone
		
		# Build a list of dependent measures for None analysis keys
		for measureName in self.activeMeasures:
			measure=self.measures[measureName]
			
			if measure['analysis'] is not None:
				continue
			
			# List of analyses on which this measure depends
			depMeas=measure['depends'] if 'depends' in measure else []
			depAn=[ self.measures[dm]['analysis'] for dm in depMeas ]
			
			# Sweep all corners
			for key in self.keysForNone:
				corner, _ = key
				
				# Check if all dependent analyses are available
				foundAll=True
				for an in depAn:
					if (corner,depAn) not in keysForCorner[corner]:
						foundAll=False
						break
				
				# If all analyses available, add to list of measures for key
				if foundAll:
					self.measuresForKey[key].add(measure)
	
	def evaluateMeasures(self):
		# Loop through all corners
		for corner, keys in self.keysForCorner.items():
			# Loop through all analyses except None
			for key in keys:
				_, analysis = key
				
				# Load results
				
				# Go through all measures for this key
				for measureName in measuresForKey(key):
					# Prepare environment 
					
					# Evaluate
					
					# Postprocess
					
					# Store
					
					pass
				
		# Handle None analysis - loop through all available corners
		for key in self.keysForNone:
			corner, _ = key
			
			# Load results
			for measureName in measuresForKey(key):
				# Prepare environment
				
				# Evaluate
				
				# Postprocess
				
				# Store
				
				pass
		
		
		
		#   Loop through all analyses except None
		#     compute independent measures
		#     compute simple traces with analysis specified
		#   Load None analysis
		#     compute dependent measures, post measures override stored results
		#     compute traces with None analysis
		#   gather all analyses, construct environment for grouping = corner
		#     evaluate traces that require results of other analyses
		# gather all corners
		# construct environment for grouping = all
		# loop through all corners
		#   evaluate traces that require other corners
		
		
