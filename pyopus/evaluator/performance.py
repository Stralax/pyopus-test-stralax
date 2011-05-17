# Performance evaluation module
"""
System performance evaluation module

A **performance measure** is a scalar giving an aspect of the performance of some simulated system. 

A **corner** is a set of operating conditions under which the system is simulated. Typically a 
system is simulated across several corners. 


"""

from ..optimizer.base import Plugin
from numpy import array, ndarray
from sys import exc_info
from traceback import format_exception, format_exception_only
from ..simulator import simulators
from ..misc.debug import DbgMsgOut, DbgMsg

# Measurements
import measure as m
from numpy import *
import sys

__all__ = [ 'PerformanceEvaluator' ] 

import pdb

class PerformanceEvaluator:
	"""
	Hello world.
	"""
	# Constructor
	def __init__(self, heads, analyses, corners, measures, debug=0):
		# Debug mode flag
		self.debug=debug
		
		# Store problem
		self.heads=heads
		self.analyses=analyses;
		self.corners=corners;
		self.measures=measures
		
		# Results of the performance evaluation
		self.results=None
		
		# Compile
		if self.debug:
			DbgMsgOut("PE", "Compiling.")
			
		self.compile()
		
		if self.debug:
			DbgMsgOut("PE", "  Simulator objects (%d): " % len(self.jobListForHead))
			for (headName, jobList) in self.jobListForHead.iteritems(): 
				DbgMsgOut("PE", "    %s: %d analyses" % (headName, len(jobList)))
				if self.debug>1:
					for job in jobList:
						DbgMsgOut("PE", "      %s" % job['name'])
	
	def compile(self):
		# Check heads for sanity and fix them if possible. 
		for (name, head) in self.heads.iteritems():
			if 'simulator' not in head or len(head['simulator'])<1:
				raise Exception, DbgMsg("PE", "No simulator specified for head '%s'." % name)
			if 'settings' not in head:
				head['settings']={}
			if 'moddefs' not in head or len(head['moddefs'])<1:
				raise Exception, DbgMsg("PE", "No definitions specified for head '%s'." % name)
			if 'options' not in head:
				head['options']={}
			if 'params' not in head:
				head['params']={}
		
		# Build a dictionary with head name as key containing lists of analyses that use a particular head
		head2an={}
		for (name, an) in self.analyses.iteritems():
			headName=an['head']
			# Sanity check
			if headName not in self.heads:
				raise Exception, DbgMsg("PE", "Head '%s' used by analysis '%s' is not defined." % (headName, name))
			
			if headName not in head2an:
				head2an[headName]=[name]
			else:
				head2an[headName].append(name)

		# Store head2an
		self.head2an=head2an
		
		# Build a dictionary with analysis name as key containig lists of corners corresponding to individual analyses. 
		# Build a dictionary with (corner,analysis) as key containing corresponding measure name lists. 
		an2corners={}
		key2measures={}
		for (measureName, measure) in self.measures.iteritems():
			anName=measure['analysis']
			# Sanity check
			if anName is not None and anName not in self.analyses:
				raise Exception, DbgMsg("PE", "Analysis '%s' used by measure '%s' is not defined." % (anName, measureName))
			
			# Get corner name list.  
			cornerNames=measure['corners']
			# Make corner names unique
			cornerNames=list(set(cornerNames))
			# Add corners to an2corners. 
			if anName not in an2corners:
				an2corners[anName]=cornerNames
			else:
				an2corners[anName]+=cornerNames
			# Remove duplicates
			an2corners[anName]=list(set(an2corners[anName]))
				
			# Add measure to key2measures for all corners
			for cornerName in cornerNames:
				key=(cornerName, anName)
				if key not in key2measures:
					key2measures[key]=[measureName]
				else:
					key2measures[key].append(measureName)
		
		# Store an2corners and key2measures. 
		self.an2corners=an2corners
		self.key2measures=key2measures
		
		# Build joblists for all heads, remember key=(corner,analysis) for every job. 
		jobListForHead={}
		keyListForHead={}
		# Go through all heads
		for (headName, anList) in head2an.iteritems(): 
			head=self.heads[headName]
			# For every head go through all analyses
			jobList=[]
			keyList=[]
			for anName in anList:
				analysis=self.analyses[anName]
				# For every analysis go through all corners
				if anName in an2corners:
					for cornerName in an2corners[anName]:
						corner=self.corners[cornerName]
						# Create job for analysis in corner
						job={}
						key=(cornerName, anName) 
						
						job['name']="C"+cornerName+"A"+anName
						job['command']=analysis['command']
						if 'saves' in analysis:
							job['saves']=analysis['saves']
						else:
							job['saves']=[]
											
						# Create a list of modules by joining analysis and corner lists. 
						modules=[]
						if 'modules' in corner:
							modules.extend(corner['modules'])
						if 'modules' in analysis:
							modules.extend(analysis['modules'])
						# Search for duplicates. 
						if len(modules)!=len(set(modules)):
							raise Exception, DbgMsg("PE", "Duplicate modules in corner '%s', analysis '%s'." % (cornerName, anName))

						# Translate to actual module definitions using information in the head. 
						job['definitions']=[]
						for module in modules: 
							# Sanity check
							if module not in head['moddefs']:
								raise Exception, DbgMsg("PE", "Module '%s' used by '%s/%s' is not defined." % (module,anName, cornerName))
								
							job['definitions'].append(head['moddefs'][module])
						
						# Merge params from head, corner, and analysis. 
						params={}
						if 'params' in head:
							params.update(head['params'])
						if 'params' in corner:
							params.update(corner['params'])
						if 'params' in analysis:
							params.update(analysis['params'])
						job['params']=params
						
						# Merge options from head, corner, and analysis. 
						options={}
						if 'options' in head:
							options.update(head['options'])
						if 'options' in corner:
							options.update(corner['options'])
						if 'options' in analysis:
							options.update(analysis['options'])
						job['options']=params
						# Append to job list for this head. 
						jobList.append(job)
						keyList.append(key)
				
			# Store in jobListforHead. 
			jobListForHead[headName]=jobList
			keyListForHead[headName]=keyList
		
		# Store jobListForHead and keyListForHead.  
		self.jobListForHead=jobListForHead
		self.keyListForHead=keyListForHead
		
		# Build simulator objects, one for every head. 
		# Build Local variable dictionaries for measurement evaluation. 
		self.simulatorForHead={}
		self.measureLocals={}
		for (headName, head) in self.heads.iteritems():
			# Get simulator class
			try:
				objectName=head['simulator']
				SimulatorClass=__import__("pyopus.simulator."+simulators[objectName], globals(), locals(), [objectName]).__dict__[objectName]
			except:
				raise Exception, DbgMsg("PE", "Simulator '"+head['simulator']+"' not found.")
			
			# Create simulator
			simulator=SimulatorClass(**(head['settings']))
			simulator.setJobList(jobListForHead[headName]) 
			
			# Local variable dictionaries for measurement evaluation, one per simulator. 
			self.measureLocals[headName]={}
			self.measureLocals[headName].update(simulator.getGenerators())
			self.measureLocals[headName]['param']={}
			
			self.simulatorForHead[headName]=simulator
			
		# Local variable dictionary for dependent measurement evaluation. 
		self.dependentMeasureLocals={
			'param': {}, 
			'result': None, 
			'thisCorner': None
		}
	
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['measureLocals']
		del state['dependentMeasureLocals']
		del state['head2an']
		del state['an2corners']
		del state['key2measures']
		del state['jobListForHead']
		del state['keyListForHead']
		del state['simulatorForHead']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.compile()
		
	# Return simulators dictionary. 
	def simulators(self):
		return simulatorForHead
	
	# Cleanup simulator intermediate files and stop interactive simulators. 
	def finalize(self):
		for (headName, simulator) in self.simulatorForHead.iteritems():
			simulator.cleanup()
			simulator.stopSimulator()
	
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
		
	def __call__(self, inputParams):
		if self.debug: 
			DbgMsgOut("PE", "Evaluation started.") 
			
		# Go through all simulators
		for (headName, simulator) in self.simulatorForHead.iteritems():
			if self.debug: 
				DbgMsgOut("PE", "  Simulator/head %s" % headName)
			
			# Clear results.
			self.results={}
			
			# Get head.
			head=self.heads[headName]
			
			# Get job list. 
			jobList=self.jobListForHead[headName]
			
			# Get key list. 
			keyList=self.keyListForHead[headName]
			
			# Set input parameters. 
			simulator.setInputParameters(inputParams)
			
			# Count job groups. 
			ngroups=simulator.jobGroupCount()
			
			# Go through all job groups, write file, run it and collect results
			for i in range(ngroups):
				# Delete old loaded results (free memory). 
				simulator.resetResults()
				
				# Run jobs in job group and collect results. 
				(jobIndices, status)=simulator.runJobGroup(i)
				
				# Go through all job indices in i-th job group. 
				for j in jobIndices: 
					# Get (corner, analysis) key for j-th job. 
					key=keyList[j]
					(cornerName, anName)=key
					job=jobList[j]
					
					# Prepare dictionary of local variables for measurement evaluation
					locals=self.measureLocals[headName]
					locals['param'].clear()
					
					# Case: input parameters get overriden by job parameters - default
					# Update with input params
					locals['param'].update(inputParams)
					# Update with job params
					locals['param'].update(job['params'])
					
					# Case: job parameters get overriden by input parameters - unimplemented
					
					# Load result (one job at a time to save memory). 
					simulator.collectResults([j], status)
					
					# Do we have a result? 
					if simulator.activateResult(j) is None: 
						# No. 
						# Assume all measurements that depend on this analysis have failed
						if self.debug: 
							DbgMsgOut("PE", "    Corner: %s, analysis %s ... FAILED" % (cornerName, anName))
							
						# Set corresponding measurements to None
						for measureName in self.key2measures[key]:
							# Store result
							if measureName not in self.results:
								self.results[measureName]={}
							self.results[measureName][cornerName]=None
							
							if self.debug: 
								DbgMsgOut("PE", "      %s : FAILED" % measureName)
						
						# Continue with next analysis
						continue
					else:
						# Yes, we have a result. 
						if self.debug: 
							DbgMsgOut("PE", "    Corner: %s, analysis: %s ... OK" % (cornerName, anName))
						
						# Go through all measurements for this key. 
						for measureName in self.key2measures[key]:
							# Get measure. 
							measure=self.measures[measureName]
							
							# Are we expecting a vector?
							if 'vector' in measure:
								isVector=bool(measure['vector'])
							else:
								isVector=False
					
							# TODO: maybe compile it and run it in a function so it has its own namespace
							# Evaluate measure, catch exception that occurs during evaluation. 
							try: 
								if 'expression' in measure:
									measureValue=eval(measure['expression'], globals(), locals)	
								elif 'script' in measure:
									tmpLocals={}
									tmpLocals.update(locals)
									exec measure['script'] in globals(), locals
									measureValue=locals['__result']
								else:
									raise Exception, DbgMsg("PE", "No expression or script.")
								if self.debug: 
									DbgMsgOut("PE", "      %s OK" % measureName)
							except KeyboardInterrupt:
								DbgMsgOut("PE", "Keyboard interrupt.")
								raise
							except:
								measureValue=None
								if self.debug:
									DbgMsgOut("PE", "      %s FAILED" % measureName)
									ei=exc_info()
									if self.debug>1:
										for line in format_exception(ei[0], ei[1], ei[2]):
											DbgMsgOut("PE", "        "+line) 
									else:
										for line in format_exception_only(ei[0], ei[1]):
											DbgMsgOut("PE", "        "+line)
							
							# Store result
							if measureName not in self.results:
								self.results[measureName]={}
							self.results[measureName][cornerName]=self.postprocessMeasure(measureValue, isVector)

		# Handle measures that depend on other measures (analysis is None). 
		# Prepare a copy of results structure containing results for all measures
		# that are associated with an analysis. 
		self.dependentMeasureLocals['result']=self.results.copy()
		# Are there any? 
		if None in self.an2corners:
			# Go through all corners of anlysis None
			for cornerName in self.an2corners[None]:
				# Get corner. 
				corner=self.corners[cornerName]
				
				if self.debug: 
					DbgMsgOut("PE", "    Corner: %s, analysis: None" % cornerName)
							
				# Set thisCorner variable in local variable dictionary. 
				self.dependentMeasureLocals['thisCorner']=cornerName
				
				# Go through all measures for key (cornerName, None). 
				for measureName in self.key2measures[(cornerName, None)]:
					# Get measure. 
					measure=self.measures[measureName]
					
					# Are we expecting a vector?
					if 'vector' in measure:
						isVector=bool(measure['vector'])
					else:
						isVector=False
						
					# Prepare dictionary of local variables for measurement evaluation
					locals=self.dependentMeasureLocals 
					locals['param'].clear()
					
					# Case: input parameters get overriden by job parameters - default
					# Update with input params
					locals['param'].update(inputParams)
					# Update with corner params (job params not available since this 
					# measure is not associated with any analysis). 
					locals['param'].update(corner['params'])
					
					# Case: job parameters get overriden by input parameters - unimplemented

					# TODO: maybe compile it and run it in a function so it has its own namespace
					# Evaluate measure, catch exception that occurs during evaluation. 
					try: 
						if 'expression' in measure:
							measureValue=eval(measure['expression'], globals(), locals)	
						elif 'script' in measure:
							tmpLocals={}
							tmpLocals.update(locals)
							exec measure['script'] in globals(), locals
							measureValue=locals['__result']
						else:
							raise Exception, DbgMsg("PE", "No expression or script.")
						if self.debug: 
							DbgMsgOut("PE", "      %s OK" % measureName)
					except KeyboardInterrupt:
						DbgMsgOut("PE", "Keyboard interrupt.")
						raise
					except:
						measureValue=None
						if self.debug:
							DbgMsgOut("PE", "      %s FAILED" % measureName)
							ei=exc_info()
							if self.debug>1:
								for line in format_exception(ei[0], ei[1], ei[2]):
									DbgMsgOut("PE", "        "+line) 
							else:
								for line in format_exception_only(ei[0], ei[1]):
									DbgMsgOut("PE", "        "+line)
					
					# Store result
					if measureName not in self.results:
						self.results[measureName]={}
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
		
	# Return annotator plugin. 
	def getAnnotator(self):
		return PerformanceAnnotator(self)
	
	# Return collector plugin. 
	def getCollector(self):
		return PerformanceCollector(self)
		
	
# Default annotator for performance evaluator
class PerformanceAnnotator(Plugin):
	def __init__(self, pe):
		self.pe=pe
	
	def __call__(self, x, f, opt, annotation=None):
		if annotation is None:
			return pe.results.copy()
		else:
			pe.results=annotation
					
# Performance record collector
class PerformanceCollector(Plugin):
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
					
		return index
