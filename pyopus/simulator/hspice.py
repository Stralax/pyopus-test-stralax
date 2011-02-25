# HSPICE simulator interface

# Benchmark result on opamp, HSPICE, Windows XP 32bit
#	131 iterations, best in 113, final cost -0.0692397737822
#	53.236s/57.737s = 92.2% time spent in simulator

# Benchmark result on opamp, HSPICE, Linux AMD64 2CPU
#	131 iterations, best in 113, final cost -0.0692719531626
#	16.046s/18.014s = 89.1% time spent in simulator

# Benchmark result on opamp, HSPICE, Linux AMD64 1CPU
#	131 iterations, best in 113, final cost -0.0692719531626
#	16.046s/18.014s = 89.1% time spent in simulator

from ..misc.debug import DbgMsgOut, DbgMsg
import subprocess
from base import Simulator
from hspicefile import hspice_read
import os
import platform
from sys import exc_info
from traceback import format_exception, format_exception_only
from ..misc.env import environ

__all__ = [ 'HSpice' ] 

import pdb

# Instance path management
# Hierarchy can be a string or a list of strings
# input can be a list -> return value is a list
#         or a string -> return value is a string
def ipath(input, outerHierarchy=None, innerHierarchy=None, objectType='inst'):
	# Object type does not matter (all objects are handled in the same manner in HSPICE)
	
	# Create outer and inner path
	
	# Outer hierarchy is represented by a prefix
	if outerHierarchy is None:
		suffStr=''
	else:
		if type(outerHierarchy ) is str:
			prefStr=outerHierarchy+'.'
		else:
			# Reverse outer hierarchy
			prefStr='.'.join(outerHierarchy[::-1])+'.'
	
	# Inner hierarchy is represented by a suffix
	if innerHierarchy is None:
		suffStr=''
	else:
		if type(innerHierarchy) is str:
			suffStr='.'+innerHierarchy
		else:
			 # Reverse inner hierarchy
			suffStr='.'+'.'.join(innerHierarchy[::-1])
	
	# Build results	
	if type(input) is not list:
		return prefStr+input+suffStr
	else:
		result=[]
		for inst in input:
			result.append(prefStr+inst+suffStr)
	
		return result

# Save directive generators
def save_all():
	return [ 'all' ]
	
def save_voltage(what):
	compiledList=[]
	
	if type(what) is list:
		input=what
	else:
		input=[what]
		
	for name in input:
		compiledList.append('v('+name+')')
	
	return compiledList
	
def save_current(what):
	compiledList=[]
	
	if type(what) is list:
		input=what
	else:
		input=[what]
	
	for name in input:
		compiledList.append('i('+name+')')
	
	return compiledList

def save_property(devices, params, indices=None):
	compiledList=[]
	
	if type(devices) is list:
		inputDevices=devices
	else:
		inputDevices=[devices]
	
	if type(params) is list:
		inputParams=params
	else:
		inputParams=[params]
		
	if indices is None:
		for name in inputDevices:
			for param in inputParams:
				compiledList.append(name+':'+param)
	else:
		raise Exception, "HSPICE does not support properties with indices."
	
	return compiledList

# Analysis commands
# Return a tuple
# First element is the analysis type (dc, ac, tran, noise)
# Second element is the analysis results file ending (sw, ac, tr)
# Third element is the analysis directive text
def an_op():
	# Sweep a dummy parameter dummy___, one point where dummy___=0
	return ('dc', 'sw', '.dc dummy___ poi 1 0')

def an_dc(start, stop, sweep, points, name, parameter, index=None):
	if index is None:
		if name is None:
			if parameter=='temperature':
				devStr='temp'
			else:
				devstr=str(parameter)
		else:
			if name[0].lower()!='v' and name[0].lower()!='i':
				raise Exception, "HSPICE can't sweep elements other than independent sources"
			if parameter is not None and parameter.lower()!='dc':
				raise Exception, "HSPICE can sweep only the dc parameter of independent sources"
			devStr=str(name)
	else:
		raise Exception, "HSPICE does not support vector parameter sweep"
	
	if sweep == 'lin':
		anstr='.dc '+devStr+' lin '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'dec':
		anstr='.dc '+devStr+' dec '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'oct':
		anstr='.dc '+devStr+' oct '+str(points)+' '+str(start)+' '+str(stop)
	else:
		raise Exception, "Bad sweep type."
	
	return ('dc', 'sw', anstr)

def an_ac(start, stop, sweep, points):
	if sweep == 'lin':
		anstr='.ac lin '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'dec':
		anstr='.ac dec '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'oct':
		anstr='.ac oct '+str(points)+' '+str(start)+' '+str(stop)
	else:
		raise Exception, "Bad sweep type."
	
	return ('ac', 'ac', anstr)

# HSPICE does not support maxstep. Ignore it.		
def an_tran(step, stop, start=0.0, maxStep=None, uic=False):
	if uic:
		anstr='.tran '+str(step)+' '+str(stop)+' start='+str(start)+' uic'
	else:
		anstr='.tran '+str(step)+' '+str(stop)+' start='+str(start)
	
	return ('tran', 'tr', anstr)

# Pts per summary is supported in HSPICE, but the results go in the text file. We don't want 
# to process them anyway so the results are noise spectra only and we ignore ptsSum. 
# A noise analysis is bundled with an ac analysis.
def an_noise(start, stop, sweep, points, input, outp, outn=None, ptsSum=1):
	if outn is None:
		outspec="v("+str(outp)+")"
	else:
		outspec="v("+str(outp)+","+str(outn)+")"
	if sweep=='lin':
		anstr='.ac '+' lin '+str(points)+" "+str(start)+" "+str(stop)
	elif sweep=='dec':
		anstr='.ac '+' dec '+str(points)+" "+str(start)+" "+str(stop)
	elif sweep=='oct':
		anstr='.ac '+' oct '+str(points)+" "+str(start)+" "+str(stop)
	else:
		raise Exception, "Bad sweep type."
	
	return ('noise', 'ac', anstr+'\n.noise '+outspec+' '+input)

class HSpice(Simulator):
	# Constructor
	def __init__(self, binary=None, args=[], debug=0):
		Simulator.__init__(self, binary, args, debug)
		
		self.compile()
	
	# Compile
	def compile(self):
		# Local namespace for save directive evaluation
		self.saveLocals={
			'all': save_all,
			'v': save_voltage,
			'i': save_current, 
			'p': save_property, 
			'ipath': ipath
		}
		
		# Local namespace for analysis evaluation
		self.analysisLocals={
			'op': an_op, 
			'dc': an_dc, 
			'ac': an_ac, 
			'tran': an_tran, 
			'noise': an_noise, 
			'ipath': ipath, 
			'param': {}
		}
		
		# Default binary based on HSPICE_BINARY and platform
		if self.binary is None:
			if 'HSPICE_BINARY' in environ:
				hspicebinary=environ['HSPICE_BINARY']
			else:
				if platform.system()=='Windows':
					hspicebinary='hspice.exe'
				else:
					hspicebinary='hspice'
			
			self.binary=hspicebinary
	
	# Get generator
	def getGenerators(self):
		return {
			'v': self.res_voltage, 
			'i': self.res_current, 
			'p': self.res_property, 
			'ns': self.res_noise, 
			'scale': self.res_scale, 
			'ipath': ipath
		}
	
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['saveLocals']
		del state['analysisLocals']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.compile()
		
	# Create save list
	def createSaves(self, saveDirectives):
		compiledList=[]
		
		for saveDirective in saveDirectives:
			# A directive must be a string that evaluates to a list of strings
			saveList=eval(saveDirective, globals(), self.saveLocals)

			if type(saveList) is not list: 
				raise Exception, "Save directives must evaluate to a list of strings."
				
			for save in saveList:
				if type(save) is not str:
					raise Exception, "Save directives must evaluate to a list of strings."
			
			compiledList+=saveList
			
		# Make list memebers unique
		compiledSet=set(compiledList)
		
		# Find 'all' in set, make it the first element of the unique saves list
		if 'all' in compiledSet:
			compiledSet.remove('all')
			haveAll=True
			return ['all']+list(compiledSet)
		else:
			return list(compiledSet)
	
	# Access to active results
	# We assume no sweep was performed
	# Selectors: [0] to take the first and only plot (resIndex)
	#            [0] to take the tuple containing sweeps
	#            [2] to take the list of data per sweep points
	#            [0] to take the first and only dictionary (no sweep)
	# resIndex plays no role as one file always contains only one plot
	def res_voltage(self, node1, node2=None, resIndex=0):
		if node2 is None:
			return self.activeResult[resIndex][0][2][0][node1]
		else:
			return self.activeResult[resIndex][0][2][0][node1]-self.activeResult[resIndex][0][2][0][node2]
	
	def res_current(self, name, resIndex=0):
		return self.activeResult[resIndex][0][2][0]['i('+name]
		
	def res_property(self, name, parameter, index=None, resIndex=0):
		if index is None:
			return self.activeResult[resIndex][0][2][0][parameter+'('+name]
		else:
			raise Exception, "HSPICE does not support properties with indices"
	
	def res_noise(self, reference, name=None, contrib=None, resIndex=0):
		if name is None:
			# Input/output noise spectrum
			if reference=='input':
				spec=self.activeResult[resIndex][0][2][0]['innoise']
			elif reference=='output':
				spec=self.activeResult[resIndex][0][2][0]['outnoise']
			else:
				raise Exception, "Bad noise reference."
		else:
			# Partial spectrum
			if reference=='input':
				A=self.activeResult[resIndex][0][2][0]['innoise']/self.activeResult[resIndex][0][2][0]['outnoise']
			elif reference=='output':
				A=1.0
			else:
				raise Exception, "Bad noise reference."
			
			spec=self.activeResult[resIndex][0][2][0][str(contrib)+'('+str(name)]*A
	
		return spec
		
	def res_scale(self, resIndex=0):
		scaleName=self.activeResult[resIndex][1]
		return self.activeResult[resIndex][0][2][0][scaleName]
		
	# Prepare files
	# .sp is the main file
	# ...topology.lib is generated when a job is started and contains 
	#   the topologies named top0, top1, ...
	# ...analysis.lib is generated for every job run independently and contains 
	#	the analyses named an.., an.., ...
	# Prepare simulator input file for running a job group with index i. 
	# Creates an analyses library file and a main input file. 
	# Topologies library file is created once for every job list.  
	def writeFile(self, i):
		# Because the user is always presented with only one job group, 
		# raise exception if i is not 0. 
		if i!=0:
			raise Exception, DbgMsg("HSSI", "Bad job group index (not 0).")
		
		# Write analysis file
		analysisFileName=self.simulatorID+'_analysis.lib'
		
		if self.debug>0:
			DbgMsgOut("HSSI", "Writing analyses to '"+analysisFileName+"'.") 
		
		f=open(analysisFileName, 'w')
		f.write('* HSPICE analysis library\n\n')
		
		# Prepare file ending counter
		anCodeCount={}
		
		# Prepare file ending list for jobs. 
		self.jobIndex2fileEnding=[""]*len(self.jobList)
		
		# Traverse all jobs in flas job sequence. 
		for jobIndex in self.flatJobSequence: 
			# Get job. 
			job=self.jobList[jobIndex]
			
			if self.debug>0:
				DbgMsgOut("HSSI", "  '"+str(job['name'])+"'")
				
			# Prepare analysis params - used for evauating analysis expression. 
			# Case: input parameters get overriden by job parameters - default
			analysisParams={}
			analysisParams.update(self.inputParameters)
			if 'params' in job:
				analysisParams.update(job['params'])
				
			# Case: job parameters get overriden by input parameters - unimplemented
			
			# Prepare parameters dictionary for local namespace
			self.analysisLocals['param'].clear()
			self.analysisLocals['param'].update(analysisParams)
			
			# Evaluate analysis statement
			(anType, anCode, anCommand)=eval(job['command'], globals(), self.analysisLocals)
			
			# File ending
			if anCode not in anCodeCount:
				anCodeCount[anCode]=0
			else:
				anCodeCount[anCode]+=1
			fileEnding=anCode+str(anCodeCount[anCode])
			
			# Store file ending
			self.jobIndex2fileEnding[jobIndex]=fileEnding 
						
			f.write('* Analysis: '+job['name']+'\n')
			f.write('.lib an'+fileEnding+'\n')
			
			# Write options
			if 'options' in job:
				for (option, value) in job['options'].iteritems():
					if value is True:
						f.write('.options '+str(option)+'=1\n')
					elif value is False:
						f.write('.options '+str(option)+'=0\n')
					else:
						f.write('.options '+str(option)+'='+str(value)+'\n')
			
			# Force writing the results to binary files
			f.write('.options post=1\n')
			
			# Write parameters
			for (name, value) in analysisParams.iteritems():
				if name=='temperature':
					f.write('.temp '+str(value)+'\n')
				else:
					f.write('.param '+name+'='+str(value)+'\n')
			
			# Generate saves 
			if 'saves' in job:
				savesList=self.createSaves(job['saves'])
		
			# Write saves
			# Assume that 'all' is first in compiled saves list
			if len(savesList)>0: 
				# Force storing only saves if 'all' is missing
				if savesList[0]!='all' and anType!='ac': 
					# Save only those quantities that are listed under .probe
					# This can't be done for AC analysis because probe saves only real values
					f.write('.options probe=1\n')
					saves=savesList
				elif anType=='ac':
					# In case of AC analysis ignore saves, save everything
					saves=[]
				else:
					# Skip 'all'
					saves=savesList[1:]
				
				# Are there any saves left
				if len(saves)>0:
					# Write 8 saves at a time
					count=0
					for save in saves:
						if count == 0:
							f.write('.probe '+anType)
						f.write(' '+save)
						count+=1
						if count == 8:
							count=0
							f.write('\n')
					f.write('\n')
			
			# Write analysis
			f.write(anCommand+'\n')
			
			f.write('.endl an'+fileEnding+'\n\n')
			
		f.close()

		# Write main file
		fileName=self.simulatorID+'.sp'
		
		if self.debug>0:
			DbgMsgOut("HSSI", "Writing top level file to '"+fileName+"'.")
		
		f=open(fileName, 'w')
		
		# First line
		f.write('* HSPICE simulator input file.\n\n')
		
		# Add dummy parameter for operating point calculation
		f.write('.param dummy___=0\n\n')
		
		# Add analyses
		first=True
		for jobIndex in self.flatJobSequence:
			# Get job. 
			job=self.jobList[jobIndex]
			
			if self.debug>0:
				DbgMsgOut("HSSI", "  '"+str(job['name'])+"'")
			
			# Set alter or title
			f.write('* Analysis: '+job['name']+'\n')
			if first:
				f.write('.title '+job['name']+'\n')
				
			else:
				f.write('.alter '+job['name']+'\n')
			
			# Write topology
			if first or self.jobIndex2topologyIndex[jobIndex]!=topologyIndex:
				if not first:
					# For any topology change, delete the old topology
					f.write('.del lib \''+self.simulatorID+'_topology.lib\' top'+str(topologyIndex)+'\n')
				topologyIndex=self.jobIndex2topologyIndex[jobIndex]
				f.write('.lib \''+self.simulatorID+'_topology.lib\' top'+str(topologyIndex)+'\n')
			
			# Write analysis
			if not first:
				f.write('.del lib \''+self.simulatorID+'_analysis.lib\' an'+fileEnding+'\n')
			fileEnding=self.jobIndex2fileEnding[jobIndex]
			f.write('.lib \''+self.simulatorID+'_analysis.lib\' an'+fileEnding+'\n\n')
			
			# Handled first analysis
			if first:
				first=False
		
		# Write .end
		f.write('.end\n')
		
		f.close()

		return fileName

	# Write topology file, one topology per one jobgroup. 
	def writeTopology(self):
		# Write the topology file, store topology section names in job
		fileName=self.simulatorID+'_topology.lib'
		
		if self.debug>0:
			DbgMsgOut("HSSI", "Writing topology file to '"+fileName+"'.")
		
		f=open(fileName, 'w')
		f.write('* HSPICE topology library\n\n')
		
		# Prepare topology index list for jobs. 
		self.jobIndex2topologyIndex=[0]*len(self.jobList)
		
		# Traverse all job groups
		topologyIndex=0
		for jobGroup in self.jobSequence:
			# Get representative job (first in job group)
			jobIndex=jobGroup[0]
			job=self.jobList[jobIndex] 
			
			f.write('.lib top'+str(topologyIndex)+'\n')
			
			# Go through all definitions
			for definition in job['definitions']:
				if 'section' in definition:
					f.write('.lib \''+definition['file']+'\' '+definition['section']+'\n')
				else:
					f.write('.include \''+definition['file']+'\'\n')
			
			# Store topology index for all jobs in this group. 
			for jobIndex in jobGroup:
				self.jobIndex2topologyIndex[jobIndex]=topologyIndex
			
			f.write('.endl top'+str(topologyIndex)+'\n\n')
			
			# Next topology index
			topologyIndex+=1
		
		f.close()
		
	# Cleanup result files for job group with index i. 
	def cleanupResults(self, i): 
		# Because the user is always presented with only one job group, 
		# raise exception if i is not 0. 
		if i!=0:
			raise Exception, DbgMsg("HSSI", "Bad job group index (not 0).")
		
		if self.debug>0:
			DbgMsgOut("HSSI", "Cleaning up.")
		
		# Remove old results files
		for jobIndex in self.flatJobSequence:
			fileEnding=self.jobIndex2fileEnding[jobIndex]
			try:
				os.remove(self.simulatorID+'.'+fileEnding)
			except KeyboardInterrupt:
				DbgMsgOut("HSSI", "Keyboard interrupt.")
				raise
			except:
				None
			
		
	# Run simulator and return status.
	def runFile(self, fileName):
		if self.debug>0:
			DbgMsgOut("HSSI", "Running file '"+fileName+"'.") 
				
		# Run the file
		spawnOK=True
		p=None
		try:
			# Start simulator, input file is fileName, output file is fileName less last 3 chars (.sp)
			if platform.system()=='Windows':
				# The HSPICE window should not appear
				info = subprocess.STARTUPINFO()
				info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
				info.wShowWindow = subprocess.SW_HIDE
				
				p=subprocess.Popen(
					[self.binary]+self.cmdline+['-i', fileName, '-o', fileName[:-3]], 
					startupinfo=info
				)
			else:
				p=subprocess.Popen(
					[self.binary]+self.cmdline+['-i', fileName, '-o', fileName[:-3]], 
					universal_newlines=True, 
					stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.PIPE
				)
				
				# Collect output
				self.messages=p.stdout.read()
			
			# Now wait for the process to finish. If we don't wait p might get garbage-collected before the
			# actual process finishes which can result in a crash of the interpreter. 
			retcode=p.wait()
			
			# In windows nothing goes to stdout so we must read the .lis file
			if platform.system()=='Windows':
				# We read the .lis file only in debug mode
				if self.debug>1:
					f=open(fileName[:-3]+'.lis', 'r')
					self.messages=f.read()
					f.close()
				else:
					self.messages=''
			
			if self.debug>2:
				DbgMsgOut("HSSI", self.messages)
			elif self.debug>1:
				DbgMsgOut("HSSI", self.messages[-400:])
			
			# Check return code. Nonzero return code means that something has gone bad. 
			# At least the simulator says so. 
			if retcode!=0:
				spawnOK=False
				
				if self.debug>0:
					DbgMsgOut("HSSI", "Spawn process FAILED.") 
					
		except KeyboardInterrupt:
			DbgMsgOut("HSSI", "Keyboard interrupt.") 
			
			# Will raise an exception if process exits before kill() is called.
			try:
				p.kill()
			except:
				pass
			
			raise KeyboardInterrupt
		except:
			if self.debug>0:
				ei=exc_info()
				if self.debug>1:
					for line in format_exception(ei[0], ei[1], ei[2]):
						DbgMsgOut("HSSI", "Exception: "+line) 
				else:
					for line in format_exception_only(ei[0], ei[1]):
						DbgMsgOut("HSSI", "Exception: "+line) 

			spawnOK=False
		
		if not spawnOK and self.debug>0:
			DbgMsgOut("HSSI", "  run FAILED")
		
		return spawnOK
	
	# Collect results of jobs with given indices. Results are stored in a dictionary. 
	# If runOK is not given, the status of last run is used. 
	# If runOK is False, 'None' results are created. 
	def collectResults(self, indices, runOK=None):
		if runOK is None:
			runOK=self.lastRunStatus
		
		if runOK:
			# Collect results
			count=0
			countOK=0
			if self.debug>1: 
				DbgMsgOut("HSSI", "Reading results")
				
			for jobIndex in indices:
				job=self.jobList[jobIndex]
				fileEnding=self.jobIndex2fileEnding[jobIndex]
			
				if self.debug>1: 
					DbgMsgOut("HSSI", "  from '"+self.simulatorID+'.'+fileEnding+"' for job '"+job["name"]+"'.")
				
				self.results[jobIndex]=hspice_read(self.simulatorID+'.'+fileEnding)
				if self.results[jobIndex] is not None:
					countOK+=1
				count+=1
			
			if self.debug>0:
				DbgMsgOut("HSSI", "  "+str(countOK)+"/"+str(count)+" analyses OK")
		else:
			# Simulator failed, no results
			for jobIndex in indices:
				self.results[jobIndex]=None
			
	# Return the number of job groups. 
	def jobGroupCount(self):
		return 1
	
	# Return job indices list of a jobGroup with index i. 
	def jobGroup(self, i):
		# Because the user is always presented with only one job group, 
		# raise exception if i is not 0. 
		if i!=0:
			raise Exception, DbgMsg("HSSI", "Bad job group index (not 0).")
		
		return self.flatJobSequence

	# Run jobs in job group. 
	# Return (jobIndices, status). 
	def runJobGroup(self, i):
		# Because the user is always presented with only one job group, 
		# raise exception if i is not 0. 
		if i!=0:
			raise Exception, DbgMsg("HSSI", "Bad job group index (not 0).")
		
		# If job list is fresh, write topology file. Mark job list as not freash. 
		if self.jobListFresh:
			self.writeTopology()
			self.jobListFresh=False
		
		# Write file for job group. 
		filename=self.writeFile(i)
		
		# Delete old results. 
		self.cleanupResults(i)
		
		# Run file
		self.lastRunStatus=self.runFile(filename)
		
		# Get job indices for jobs in this job group. 
		jobIndices=self.jobGroup(i)
		
		return (jobIndices, self.lastRunStatus)

	#
	# Job optimization
	#
	
	# At job optimization (if requested) HSPICE groups jobs by definitions list. 
	# At runtime, however, only one job group is presented to the caller. 
	# This job group contains jobs from merged jobs groups. 
	
	# Construct unoptimized job sequence. 
	# Original job sequence is simply a list of lists with one member - consecutive job number. 
	# e.g. [[0], [1], [2], ...]
	# Jobs are not grouped, every job requires its own topology section in topologies file. 
	def unoptimizedJobSequence(self):
		seq=[[0]]*len(self.jobList)
		for i in range(len(self.jobList)):
			seq[i]=[i];
		
		# Store flat job sequence, so we don't have to rebuild it every time. 
		self.flatJobSequence=self.jobList
		
		return seq
	
	# Construct optimized job sequence. 
	def optimizedJobSequence(self):
		# Count jobs
		jobCount=len(self.jobList)
		
		# Construct a list of job indices
		candidates=set(range(jobCount))
		
		# Empty job sequence
		seq=[]
		
		# Repeat while we have a nonempty indices list. 
		while len(candidates)>0:
			# Take one job
			i1=candidates.pop()
			
			# Start a new job group
			jobGroup=[i1]
			
			# Compare i1-th job with all other jobs
			peerCandidates=list(candidates)
			for i2 in peerCandidates:
				# Check if i1 and i2 can be joined together
				# Compare jobs, join them if the definitions are identical.  
				if (self.jobList[i1]['definitions']==self.jobList[i2]['definitions']):
					# Job i2 can be joined with job i1, add it to jobGroup
					jobGroup.append(i2)
					# Remove i2 from candidates
					candidates.remove(i2)
			
			# Sort jobGroup
			jobGroup.sort()
			
			# Append it to job sequence
			seq.append(jobGroup)
		
		# Store flat job sequence, so we don't have to rebuild it every time. 
		self.flatJobSequence=[]
		for jobGroup in seq:
			self.flatJobSequence.extend(jobGroup)
				
		return seq
