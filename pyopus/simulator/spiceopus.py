# SPICE OPUS simulator interface

# Benchmark result on opamp, OPUS, Windows XP 32bit AMD64 farm
#	131 iterations, best in 129, final cost -0.106015891203
#	33.576s/36.315s = 89.9% time spent in simulator

# Benchmark result on opamp, OPUS, Windows XP 32bit
#	131 iterations, best in 129, final cost -0.106015891203
#	45.205s/50.302s = 89.9% time spent in simulator

# Benchmark result on opamp, OPUS interactive, Windows XP 32bit
#	131 iterations, best in 129, final cost -0.104213303008
#	(23.776s+13.819s)/41.856s = 89.8% time spent in simulator

# Benchmark result on opamp, OPUS, Linux AMD64
#	131 iterations, best in 129, final cost -0.106015891203
#	34.175s/36.411s = 93.9% time spent in simulator

# Benchmark result on opamp, OPUS interactive, Linux AMD64 farm
#	131 iterations, best in 129, final cost -0.104213303008
#	32.550s/34.411s = 94.6% time spent in simulator


# Comparison of restart and interactive mode in python
# py  100iter		34.978 (with cost evaluation)
# pyi 100iter		25.140s (with cost evaluation)
#
# restart mode spends 9.838s more time (39% extra wrt interactive)
#
# Comparison of interactive mode in nutmeg script (.control) and in python
# pyi 100iter		25.140s (with cost evaluation)
# spi 100iter		22.422s (no cost evaluation)
# 
# python spent 2.718s for its own things (cost evaluation included)
# that is 12% of pure spice time
#
# profile shows that 4.24s per 100iter are spent for cost evaluation

import subprocess
from base import Simulator
from rawfile import raw_read
import os
import platform
from ..misc.env import environ
from ..misc.debug import DbgMsgOut, DbgMsg

__all__ = [ 'SpiceOpus', 'SpiceOpusInteractive' ] 

import pdb


# Instance path management
# Hierarchy can be a string or a list of strings
# input can be a list -> return value is a list
#         or a string -> return value is a string
# Outer hierarchy is the list of instances outside those listed in input.
# It is specified from inside toward outside. 
# Inner hierarchy is the list of instance inside those listed in input. 
# It is specified from the innermost instance toward that one in input. 
def ipath(input, outerHierarchy=None, innerHierarchy=None, objectType='inst'):
	# Object type does not matter (all objects are handled in the same manner in SPICE OPUS)
	
	# Create outer and inner path
	
	# Outer hierarchy is represented by a suffix
	if outerHierarchy is None:
		suffStr=''
	else:
		if type(outerHierarchy ) is str:
			suffStr=':'+outerHierarchy
		else:
			suffStr=':'+':'.join(outerHierarchy)
	
	# Inner hierarchy is represented by a prefix
	if innerHierarchy is None:
		prefStr=''
	else:
		if type(innerHierarchy) is str:
			prefStr=innerHierarchy+':'
		else:
			prefStr=':'.join(innerHierarchy)+':'
	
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
				compiledList.append('@'+name+'['+param+']')
	else:
		if type(indices) is list:
			inputIndices=indices
		else:
			inputIndices=[indices]
	
		for name in inputDevices:
			for param in inputParams:
				for i in inputIndices:
					compiledList.append('@'+name+'['+param+']['+str(i)+']')
	
	return compiledList

# Analysis commands
def an_op():
	return 'op'

def an_dc(start, stop, sweep, points, name, parameter, index=None):
	if index is None:
		if name is None:
			if parameter=='temperature':
				devStr='@@@temp'
			else:
				raise Exception, DbgMsg("SI", "Bad sweep parameter.")
		else:
			devStr='@'+str(name)+'['+str(parameter)+']'
	else:
		devStr='@'+str(name)+'['+str(parameter)+']['+str(index)+']'
	
	if sweep == 'lin':
		return 'dc '+devStr+' '+str(start)+' '+str(stop)+' lin '+str(points)
	elif sweep == 'dec':
		return 'dc '+devStr+' '+str(start)+' '+str(stop)+' dec '+str(points)
	elif sweep == 'oct':
		return 'dc '+devStr+' '+str(start)+' '+str(stop)+' oct '+str(points)
	else:
		raise Exception, DbgMsg("SI", "Bad sweep type.")

def an_ac(start, stop, sweep, points):
	if sweep == 'lin':
		return 'ac lin '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'dec':
		return 'ac dec '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'oct':
		return 'ac oct '+str(points)+' '+str(start)+' '+str(stop)
	else:
		raise Exception, DbgMsg("SI", "Bad sweep type.")
		
def an_tran(step, stop, start=0.0, maxStep=None, uic=False):
	if uic:
		if maxStep is None:
			maxStep=step
		return 'tran '+str(step)+" "+str(stop)+" "+str(start)+" "+str(maxStep)+" uic"
	else:
		if maxStep is None:
			return 'tran '+str(step)+" "+str(stop)+" "+str(start)
		else:
			return 'tran '+str(step)+" "+str(stop)+" "+str(start)+" "+str(maxStep)

def an_noise(start, stop, sweep, points, input, outp, outn=None, ptsSum=1):
	if outn is None:
		outspec="v("+str(outp)+")"
	else:
		outspec="v("+str(outp)+","+str(outn)+")"
	if sweep=='lin':
		anstr='noise '+outspec+" "+str(input)+' lin '+str(points)+" "+str(start)+" "+str(stop)+" "+str(ptsSum)
	elif sweep=='dec':
		anstr='noise '+outspec+" "+str(input)+' dec '+str(points)+" "+str(start)+" "+str(stop)+" "+str(ptsSum)
	elif sweep=='oct':
		anstr='noise '+outspec+" "+str(input)+' oct '+str(points)+" "+str(start)+" "+str(stop)+" "+str(ptsSum)
	else:
		raise Exception, DbgMsg("SI", "Bad sweep type.")
	
	return anstr+"\nsetplot previous"

class SpiceOpus(Simulator):
	# Constructor
	def __init__(self, binary=None, args=[], debug=0):
		Simulator.__init__(self, binary, args, debug)
		
		self.compile()
	
	# Compile 
	#   - build dictionaries of functions for evaluating save directives and building analysis scripts, 
	#   - construct binary name for calling the simulator. If binary is explicitly given at construction
	#     use that binary. Otherwise if OPUSHOME environmental variable is defined the binary is looked
	#     up in OPUSHOME/bin. If OPUSHOME is not defined, the binary is looked up in the current working 
	#     directory. Binary name depends on the OS (Windows or Linux). 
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
		
		# Default binary based on OPUSHOME and platform
		if self.binary is None:
			if 'OPUSHOME' in environ:
				opuspath=os.path.join(environ['OPUSHOME'], 'bin') 
			else:
				opuspath='.'
			
			if platform.system()=='Windows':
				opusbinary=os.path.join(opuspath, 'spiceopus.exe')
			else:
				opusbinary=os.path.join(opuspath, 'spiceopus.bin')
				
			self.binary=opusbinary
	
	# Return a dictionary of functions for retrieving results and building hierarchical paths. 
	def getGenerators(self):
		return {
			'v': self.res_voltage, 
			'i': self.res_current, 
			'p': self.res_property, 
			'ns': self.res_noise, 
			'scale': self.res_scale, 
			'ipath': ipath
		}
	
	# For pickling - copy object's dictionary and remove members 
	# with references to member functions so that the object can be pickled. 
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['saveLocals']
		del state['analysisLocals']
		
		return state
	
	# For unpickling - update object's dictionary and rebuild members with references
	# to member functions. Also rebuild simulator binary name. 
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.compile()
		
	# Create save list for dumping in simulator input file. 
	def createSaves(self, saveDirectives):
		compiledList=[]
		
		for saveDirective in saveDirectives:
			# A directive must be a string that evaluates to a list of strings
			saveList=eval(saveDirective, globals(), self.saveLocals)

			if type(saveList) is not list: 
				raise Exception, DbgMsg("SI", "Save directives must evaluate to a list of strings.")
				
			for save in saveList:
				if type(save) is not str:
					raise Exception, DbgMsg("SI", "Save directives must evaluate to a list of strings.")
			
			compiledList+=saveList
			
		# Make list memebers unique
		return list(set(compiledList))
		
	# Access to active results
	def res_voltage(self, node1, node2=None, resIndex=0):
		if node2 is None:
			return self.activeResult[resIndex][0][node1]
		else:
			return self.activeResult[resIndex][0][node1]-self.activeResult[resIndex][0][node2]
	
	def res_current(self, name, resIndex=0):
		return self.activeResult[resIndex][0][name+'#branch']
		
	def res_property(self, name, parameter, index=None, resIndex=0):
		if index is None:
			return self.activeResult[resIndex][0]['@'+name+'['+parameter+']']
		else:
			return self.activeResult[resIndex][0]['@'+name+'['+parameter+']['+index+']']
	
	def res_noise(self, reference, name=None, contrib=None, resIndex=0):
		if name is None:
			# Input/output noise spectrum
			if reference=='input':
				spec=self.activeResult[resIndex][0]['inoise_spectrum']
			elif reference=='output':
				spec=self.activeResult[resIndex][0]['onoise_spectrum']
			else:
				raise Exception, "Bad noise reference."
		else:
			# Partial spectrum
			if reference=='input':
				A=self.activeResult[resIndex][0]['inoise_spectrum']/self.activeResult[resIndex][0]['onoise_spectrum']
			elif reference=='output':
				A=1.0
			else:
				raise Exception, "Bad noise reference."
			
			spec=self.activeResult[resIndex][0]["onoise_"+str(name)+"_"+str(contrb)]*A
	
		return spec
		
	def res_scale(self, resIndex=0):
		scaleName=self.activeResult[resIndex][1]
		return self.activeResult[resIndex][0][scaleName]
		
	# Prepare simulator input file for running a job group with index i. 
	def writeFile(self, i):
		# Build file name
		fileName=self.simulatorID+"_group"+str(i)+'.cir'
		
		if self.debug>0:
			DbgMsgOut("SI", "Writing job group '"+str(i)+"' to file '"+fileName+"'")
			
		f=open(fileName, 'w')
		
		# First line
		f.write('* Simulator input file for job group '+str(i)+'\n\n')
		
		# Job group
		jobGroup=self.jobGroup(i)
		
		# Representative job
		repJob=self.jobList[jobGroup[0]]

		# Include definitions
		for definition in repJob['definitions']:
			if 'section' in definition:
				f.write('.lib \''+definition['file']+'\' '+definition['section']+'\n')
			else:
				f.write('.include \''+definition['file']+'\'\n')
		
		# Write representative options (as .option directives)
		if 'options' in repJob:
			for (option, value) in repJob['options'].iteritems():
				if value is True:
					f.write('.option '+option+'\n')
				else:
					f.write('.option '+option+'='+str(value)+'\n')

		# Prepare representative parameters dictionary. 
		# Case: input parameters get overriden by job parameters - default
		params={}
		params.update(self.inputParameters)
		if 'params' in repJob:
			params.update(repJob['params'])
			
		# Case: job parameters get overriden by input parameters - unimplemented

		# Write representative parameters, handle temperature as simulator option. 
		for (param, value) in params.iteritems():
			if param!="temperature":
				f.write('.param '+param+'='+str(value)+'\n')
			else:
				f.write('.option temp='+str(value)+'\n')

		# Control block
		f.write('\n');
		f.write('.control\n')
		f.write('unset *\n')
		f.write('delete all\n\n')
		f.write('set filetype=binary\n\n')
		
		# Handle analyses
		for j in jobGroup:
			# Get job
			job=self.jobList[j]
			
			# Get job name
			if self.debug>0:
				DbgMsgOut("SI", "  job '"+job['name']+"'")
			
			# Prepare analysis params - used for evauating analysis expression. 
			# Case: input parameters get overriden by job parameters - default
			analysisParams={}
			analysisParams.update(self.inputParameters)
			if 'params' in job:
				analysisParams.update(job['params'])
				
			# Case: job parameters get overriden by input parameters - unimplemented
			
			# Analysis commands start here
			f.write('* '+job['name']+'\n')
			
			# Delete old results and save directives. 
			# Do not unset old options. 
			# f.write('unset *\n')
			f.write('destroy all\n')
			f.write('delete all\n')
			
			# Write options for analysis
			if 'options' in job:
				for (option, value) in job['options'].iteritems():
					if value is True:
						f.write('set '+option+'\n')
					elif value is False:
						f.write('unset '+option+'\n')
					else:
						f.write('set '+option+'='+str(value)+'\n')
			
			# Handle temperature parameter
			# Because job parameters 
			if 'temperature' in job['params']:
				f.write('set temp='+str(job['params']['temperature'])+'\n')
				
			# Write saves for analysis
			if 'saves' in job:
				saves=self.createSaves(job['saves'])
				
				count=0
				for save in saves:
					if count == 0:
						f.write('save ')
					f.write(save+' ')
					count+=1
					if count == 10:
						count=0
						f.write('\n')
				f.write('\n')
			
			# Prepare parameters dictionary for local namespace
			self.analysisLocals['param'].clear()
			self.analysisLocals['param'].update(analysisParams)
			
			# Write analysis
			f.write('echo Running '+str(job['name'])+'\n')
			f.write(eval(job['command'], globals(), self.analysisLocals)+'\n')
			f.write('if $(#plots) gt 1\n  set filetype=binary\n  write '+self.simulatorID+'_job'+str(j)+'_'+job['name']+'.raw\nelse\n echo '+str(job['name'])+' analysis failed.\nend\n\n')
			
		# Write quit - no need for it... it is sent to simulator's stdin
		# f.write('set noaskquit\nquit\n')

		# End control block
		f.write('.endc\n')
		
		# End netlist
		f.write('.end\n')
		
		f.close()
		
		return fileName
		
	# Cleanup result files for job group with index i. 
	def cleanupResults(self, i): 
		if self.debug>0:
			DbgMsgOut("SI", "Cleaning up result for job group "+str(i))
			
		jobGroup=self.jobGroup(i)
		
		# Remove old .raw files
		for j in jobGroup:
			job=self.jobList[j]
			try:
				os.remove(self.simulatorID+"_job"+str(j)+'_'+job['name']+'.raw')
			except KeyboardInterrupt:
				DbgMsgOut("SI", "Keyboard interrupt")
				raise
			except:
				None
		
	# Run simulator and return status.
	# Return (jobIndices, status). 
	def runFile(self, fileName):
		if self.debug>0:
			DbgMsgOut("SI", "Running file '"+fileName+"'")
				
		# Run the file
		spawnOK=True
		p=None
		try:
			# Start simulator
			p=subprocess.Popen(
					[self.binary, '-c']+self.cmdline+[fileName], 
					universal_newlines=True, 
					stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.PIPE
				)
			
			# Send quit command
			p.stdin.write('set noaskquit\nquit\n')
			# Collect output
			self.messages=p.stdout.read()
			
			if self.debug>2:
				DbgMsgOut("SI", self.messages)
			elif self.debug>1:
				DbgMsgOut("SI", self.messages[-400:])
			
			# Now wait for the process to finish. If we don't wait p might get garbage-collected before the
			# actual process finishes which can result in a crash of the interpreter. 
			retcode=p.wait()
			
			# Check return code. Nonzero return code means that something has gone bad. 
			# At least the simulator says so. 
			if retcode!=0:
				spawnOK=False
		except KeyboardInterrupt:
			DbgMsgOut("SI", "Keyboard interrupt")
			
			# This will work in 2.6. For now it raises an exception. 
			if p.poll() is None:
				p.kill()
			
			raise
		except:
			spawnOK=False
		
		if not spawnOK and self.debug>0:
			DbgMsgOut("SI", "  run FAILED")
			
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
			for i in indices:
				job=self.jobList[i]
				self.results[i]=raw_read(self.simulatorID+"_job"+str(i)+'_'+job['name']+'.raw')
				if self.results[i] is not None:
					countOK+=1
				count+=1
			
			if self.debug>0:
				DbgMsgOut("SI", "  "+str(countOK)+"/"+str(count)+" jobs OK")
		else:
			# Simulator failed, no results
			for i in indices: 
				self.results[i]=None
	
	# Return the number of job groups. 
	def jobGroupCount(self):
		return len(self.jobSequence)
	
	# Return job indices list of a jobGroup with index i. 
	def jobGroup(self, i):
		return self.jobSequence[i]

	# Run jobs in job group. 
	# Return (jobIndices, status). 
	def runJobGroup(self, i):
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
	
	# Job sequence is defined as a list of job groups. A job group is a list of job indices. 
	# Jobs in a job group have
	#   - identical circuit definition, 
	#   - identical simulator parameter values (excluding temperature which is actually a simulator option), 
	#   - identical simulator option list, but not neccessarily identical option values. 
	# In other words: job group members are job indices of jobs that differ only in simulator option values. 

	# Construct unoptimized job sequence. 
	# Original job sequence is simply a list of lists with one member - consecutive job number. 
	# e.g. [[0], [1], [2], ...]
	# Jobs are not grouped, every job requires one simulator startup. 
	def unoptimizedJobSequence(self):
		seq=[[0]]*len(self.jobList)
		for i in range(len(self.jobList)):
			seq[i]=[i];
		return seq
		
	# Construct optimized job sequence. 
	def optimizedJobSequence(self):
		# Move temperature to options. Raise an error if temp option is found. 
		# This way jobs that have different temperature but are otherwise joinable end up in the same group. 
		# Also add empty dictionaries for missing entries
		for job in self.jobList:
			for option in job['options'].keys():
				if option.lower()=='temp':
					raise Exception, DbgMsg("SI", "TEMP option is not allowed. Use temperature parameter.")
			if 'temperature' in job['params']: 
				job['options']['temp']=job['params']['temperature']
				del job['params']['temperature']
		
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
				# Compare jobs
				if (self.jobList[i1]['definitions']==self.jobList[i2]['definitions'] and
					self.jobList[i1]['params']==self.jobList[i2]['params'] and
					set(self.jobList[i1]['options'].keys())==set(self.jobList[i1]['options'].keys())):
					# Job i2 can be joined with job i1, add it to jobGroup
					jobGroup.append(i2)
					# Remove i2 from candidates
					candidates.remove(i2)
			
			# Sort jobGroup
			jobGroup.sort()
			
			# Append it to job sequence
			seq.append(jobGroup)
			
		# Move temp option to parameters
		for job in self.jobList:
			if 'temp' in job['options']: 
				job['params']['temperature']=job['options']['temp']
				del job['options']['temp']
		
		return seq

		
class SpiceOpusInteractive(SpiceOpus):
	def __init__(self, binary=None, args=[], restartPeriod=None, debug=0):
		SpiceOpus.__init__(self, binary, args, debug)
		
		self.restartPeriod=restartPeriod
		self.jobCounter=0
		self.process=None
		self.initialized=False
		self.terminator="---- - - ::"
		
		self.paramSet={}
		
		# self.f=open("scr.txt", "w")
	
	# Destructor - not allowed due to circular references
	# def __del__(self):
	# 	# Stop simulator
	# 	self.stopSimulator()
	# 	print "Deleting"
	
	#
	# Interactive mode test, startup, shutdown
	#
	
	def simulatorRunning(self):
		if self.process is None:
			if self.debug:
				print "SI: simulator not running, no process"
			return False
		elif self.process.poll() is not None:
			if self.debug:
				print "SI: simulator not running, process exit detected"
			return False
		else:
			return True
	
	def startSimulator(self):
		if self.simulatorRunning(): 
			return None
		else:
			self.process=subprocess.Popen(
					[self.binary, '-c']+self.cmdline, 
					bufsize=-1, 
					universal_newlines=True, 
					stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.PIPE
				)
			
			if self.process.poll() is not None:
				# Startup failed
				if self.debug:
					print "SI: simulator startup failed"
				self.process=None
				return None
			
			if self.debug:
				print "SI: simulator started"
				
			# Not initialized
			self.initialized=False
			
			# Set job counter to 0
			self.jobCounter=0
			
			# Set the prompt
			return self.sendScript('set prompt=\'\\> \'\necho * Commands are now accepted from a pipe...\n')
	
	def stopSimulator(self):
		if not self.simulatorRunning():
			return None
		else:
			txt=self.sendScript('set noaskquit\nquit\n')
			# self.process.stdin.close()
			self.process.wait()
			self.process=None
			if self.debug:
				print "SI: simulator stopped"
			return txt
			
	#
	# Interactive mode IO
	#
	
	def readUntilTerminator(self): 
		if not self.simulatorRunning():
			return None
		else:
			txt=''
			while True:
				line=self.process.stdout.readline()
				if line=='':
					# EOF
					break;
				elif line[-(len(self.terminator)+1):-1]==self.terminator:
					# Done
					break
				else:
					line=line.lstrip('> ')
					
					if self.debug>1:
						print "SI  : "+line, 
						
					txt+=line
				
			return txt
			
	def sendScript(self, script):
		if not self.simulatorRunning():
			return None
		else:
			if self.debug>2:
				print "SI  : SCRIPT\n"+script+"SI  : END SCRIPT\n"
			self.process.stdin.write(script+'\necho \''+self.terminator+'\'\n')
			self.process.stdin.flush()
			output=self.readUntilTerminator()
			# self.f.write(script)
			
			return output
	
	#
	# Job optimization
	#
	
	# Job grouping criterion
	# Two jobs can be merged (are compatible) if the following things are equal
	#	definition
	#	topology
	#	model
	def jobsCompatible(self, job1, job2):
		return (self.memberDictEqual(job1, job2, 'definition') and
				self.memberDictEqual(job1, job2, 'topology') and
				self.memberDictEqual(job1, job2, 'model'))
	
	# Called before grouping
	# Move members that can be modified by the simulator to analysis level. 
	def preGroup(self, jobList):
		for job in jobList:
			self.dictDown(job, 'options')
			self.dictDown(job, 'params')

	# Called after grouping
	# Move members that can be modified by the simulator, but need not be modified
	# because they remain unchanged, to job level
	def postGroup(self, jobList):
		for job in jobList:
			self.dictUp(job, 'options')
			self.dictUp(job, 'params')
		
		# Create a list of all parameters across all jobs
		paramset={}
		for job in jobList:
			if 'params' in jobList:
				paramset.update(jobList['params'])
			for an in job['analyses']:
				if 'params' in an:
					paramset.update(an['params'])
		
		# Remove 'temp' parameter because it is a simulator parameter and does not have to 
		# appear as a mparam
		if 'temp' in paramset:
			del paramset['temperature']
			
		# Store parameter set
		self.paramSet=paramset
		
		# Stop simulator if it is running because job optimization indicates that 
		# the set of jobs has changed and therefore the parameters might also have changed
		if self.simulatorRunning():
			self.stopSimulator()
		
		# Mark simulator as uninitialized
		self.initialized=False
	
	#
	# Simulator initialization
	#
	
	def initSimulator(self, jobList, inputParams):
		if self.debug:
			print "SI: initializing interactive simulator"
		
		# Build file
		fileName=self.simulatorID+"_interactive.cir"
		f=open(fileName, 'w')
		f.write('Interactive mode top-level file\n')
		
		f.write('\n')
		
		# Params (the list of all params is in paramSet member)
		params={}
		params.update(inputParams)
		params.update(self.paramSet)
		for (name, value) in params.iteritems():
			f.write('.mparam '+name+'='+str(value)+'\n')
		
		f.write('\n')
		
		# Definition (assumed to be equal for all jobs)
		if 'definition' in jobList[0]:
			defs=jobList[0]['definition']
			if 'section' in defs:
				f.write('.lib \''+str(defs['file'])+'\' '+str(defs['section'])+'\n')
			else:
				f.write('.include \''+str(defs['file'])+'\'\n')
		
		f.write('\n')
		
		# Model/topology netclasses
		for job in jobList:
			f.write('.netclass job '+job['name']+'\n')
			
			mod=job['model']
			if 'section' in mod:
				f.write('.lib \''+str(mod['file'])+'\' '+str(mod['section'])+'\n')
			else:
				f.write('.include \''+str(mod['file'])+'\'\n')
			
			topo=job['topology']
			if 'section' in topo:
				f.write('.lib \''+str(topo['file'])+'\' '+str(topo['section'])+'\n')
			else:
				f.write('.include \''+str(topo['file'])+'\'\n')
				
			f.write('.endn\n')
		
		f.write('\n')
		
		# Control block (set behavior)
		f.write('.control\n')
		f.write('set manualscktreparse\n')
		f.write('echo Initialization finished.\n')
		f.write('.endc\n')
		
		f.write('\n')
		
		# End
		f.write('.end\n')
		
		f.close()
		
		# Send it to the simulator
		return self.sendScript('source \''+fileName+'\'\n')
	
	#
	# Build a script for a job
	#
	
	def buildScript(self, inputParams, job):
		if self.debug:
			print "SI: building script for job '"+job['name']+"'"
		
		# Script starts here
		script='echo Preparing job: '+job['name']+'\n'
		
		# Select topology
		script+='netclass select job::'+job['name']+'\n'
		script+='netclass rebuild\n'
		
		# Prepare job parameters dictionary, update it with inputParams
		jobParams={}
		jobParams.update(inputParams)
		
		# Set job parameters, update job parameters dictionary with job params
		if 'params' in job:
			jobParams.update(job['params'])
		
		# Write job params
		for (name, value) in jobParams.iteritems():
			if name=='temperature':
				script+='set temp='+str(value)+'\n'
			else:
				script+='let @@topdef_['+name+']='+str(value)+'\n'
		
		# Set options
		if 'options' in job:
			for (option, value) in job['options'].iteritems():
				if value is True:
					script+='set '+str(option)+'\n'
				elif value is False:
					script+='unset '+str(option)+'\n'
				else:
					script+='set '+str(option)+'='+str(value)+'\n'
		
		# Handle analyses
		for an in job['analyses']:
			script+='echo Preparing: '+an['name']+'\n'
			
			# Prepare analysis params
			analysisParams={}
			analysisParams.update(jobParams)
			
			# Delete old stuff
			script+='destroy all\n'
			script+='delete all\n'
			
			# Analysis level parameters
			if 'params' in an:
				# Update analysis params with parameters at analysis level
				# These will be available to the user. 
				analysisParams.update(an['params'])
				
			# Set all parameters again. This is needed if a parameter does not appear in all
			# analyses and can be overriden by a job parameter. 
			for (name, value) in analysisParams.iteritems():
				if name=='temperature':
					script+='set temp='+str(value)+'\n'
				else:
					script+='let @@topdef_['+name+']='+str(value)+'\n'
			
			# Set analysis level options
			if 'options' in an:
				for (option, value) in an['options'].iteritems():
					if value is True:
						script+='set '+str(option)+'\n'
					elif value is False:
						script+='unset '+str(option)+'\n'
					else:
						script+='set '+str(option)+'='+str(value)+'\n'
		
			# Reparse top level circuit
			script+='scktreparse xtopinst_\n'
		
			# Set saves
			if 'saves' in an:
				if 'compiledSaves' not in an: 
					an['compiledSaves']=self.createSaves(an['saves'])
				
				count=0
				for save in an['compiledSaves']:
					if count == 0:
						script+='save '
					script+=save+' '
					count+=1
					if count == 10:
						count=0
						script+='\n'
				script+='\n'
					
			# Prepare parameters dictionary for local namespace
			self.analysisLocals['param'].clear()
			self.analysisLocals['param'].update(analysisParams)
			
			# Write analysis
			script+='echo Performing: '+str(an['name'])+'\n'
			script+=eval(an['command'], globals(), self.analysisLocals)+'\n'
			script+='if $(#plots) gt 1\n  set filetype=binary\n  write '+self.simulatorID+"_"+str(an['name'])+'.raw\nelse\n echo '+str(an['name'])+' analysis failed.\nend\n'

		# Script ends here
		script+='echo Finished: '+job['name']+'\n'
		
		return script
		
		
	#
	# Run jobs
	#
		
	def runJobList(self, params, jobList, indices=None):
		if self.restartPeriod is not None and self.jobCounter>=self.restartPeriod:
			self.stopSimulator()
			
		if not self.simulatorRunning():
			self.startSimulator(),
			
		if not self.initialized: 
			self.initSimulator(jobList, params),
			self.initialized=True
		
		if indices is None:
			for job in jobList:
				script=self.buildScript(params, job)
				self.sendScript(script)
				self.collectResults(True, job)
				self.jobCounter+=1
		else:
			for i in indices:
				job=jobList[i]
				script=self.buildScript(params, job)
				self.sendScript(script)
				self.collectResults(True, job)
				self.jobCounter+=1
	