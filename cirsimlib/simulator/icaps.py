# Intusoft ICAP IsSpice4 simulator interface

from base import Simulator
import os
import platform
from ..misc.env import environ
import subprocess
from rawfile import raw_read

__all__ = [ 'ICAP_IsSpice4' ] 

# Instance path management
# Hierarchy can be a string or a list of strings
# input can be a list -> return value is a list
#         or a string -> return value is a string
# Outer hierarchy is the list of instances outside those listed in input.
# It is specified from inside toward outside. 
# Inner hierarchy is the list of instance inside those listed in input. 
# It is specified from the innermost instance toward that one in input. 
def ipath(objectType, input, outerHierarchy=None, innerHierarchy=None):
	# Object type does not matter (all objects are handled in the same manner in ICAP IsSpice4)
	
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
		raise Exception, "ICAP IsSpice4 does not support properties with indices"
	
	return compiledList

# Analysis commands
def an_op():
	return 'op'

def an_dc(start, stop, sweep, points, name, parameter, index=None):
	if index is None:
		if name is None:
			raise Exception, "ICAP IsSpice4 does not support circuit parameter sweep"
		else:
			if name[0].lower()!='v' and name[0].lower()!='i':
				raise Exception, "ICAP IsSpice4 cannot sweep elements other than independent sources"
			if parameter is not None and parameter.lower()!='dc':
				raise Exception, "ICAP IsSpice4 can sweep only the dc parameter of independent sources"
			devStr=str(name)
	else:
		raise Exception, "ICAP IsSpice4 does not support vector parameter sweep"

	if sweep is not None and sweep.lower()!='lin':
		raise Exception, "ICAP IsSpice4 supports only linear sweep"

	return 'dc '+devStr+' '+str(start)+' '+str(stop)+' '+str((stop-start)/points)

def an_ac(start, stop, sweep, points):
	if sweep == 'lin':
		return 'ac lin '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'dec':
		return 'ac dec '+str(points)+' '+str(start)+' '+str(stop)
	elif sweep == 'oct':
		return 'ac oct '+str(points)+' '+str(start)+' '+str(stop)
	else:
		raise Exception, "Bad sweep type"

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
		raise Exception, "Bad sweep type"
	
	return anstr+"\ndestroy"

class ICAP_IsSpice4(Simulator):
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

		# Default binary based on ICAPSHOME and platform
		if self.binary is None:
			if 'ICAPSHOME' in environ:
				icapspath=environ['ICAPSHOME']
			else:
				icapspath='.'

			if platform.system()=='Windows':
				icapsbinary=os.path.join(icapspath, '', 'icaps.exe')
			else:
				raise Exception, "ICAP IsSpice4 runs only on Windows system platform"

			self.binary=icapsbinary

	# Get generator
	def getGenerator(self, name):
		if name=='v':
			return self.res_voltage
		elif name=='i':
			return self.res_current
		elif name=='p':
			return self.res_property
		elif name=='scale':
			return self.res_scale
		elif name=='ipath':
			return ipath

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
				raise Exception, "Save directives must evaluate to a list of strings"

			for save in saveList:
				if type(save) is not str:
					raise Exception, "Save directives must evaluate to a list of strings"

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
			raise Exception, "ICAP IsSpice4 does not support properties with indices"

	def res_noise(self, reference, name=None, contrib=None, resIndex=0):
		if name is None:
			# Input/output noise spectrum
			if reference=='input':
				spec=self.activeResult[resIndex][0]['inoise_spectrum']
			elif reference=='output':
				spec=self.activeResult[resIndex][0]['onoise_spectrum']
			else:
				raise Exception, "Bad noise reference"
		else:
			# Partial spectrum
			if reference=='input':
				A=self.activeResult[resIndex][0]['inoise_spectrum']/self.activeResult[resIndex][0]['onoise_spectrum']
			elif reference=='output':
				A=1.0
			else:
				raise Exception, "Bad noise reference"

			spec=self.activeResult[resIndex][0]["onoise_"+str(name)+"_"+str(contrib)]*A

		return spec

	def res_scale(self, resIndex=0):
		scaleName=self.activeResult[resIndex][1]
		return self.activeResult[resIndex][0][scaleName]

	# Prepare file
	def writeFile(self, inputParams, job):
		analyses=job['analyses']

		fileName=self.simulatorID+"_"+str(job['name'])+'.cir'

		if self.debug>0:
			print "SI: Writing job '"+str(job['name'])+"' to file '"+fileName+"'"

		f=open(fileName, 'w')

		# First line
		f.write('* Simulator input file for \''+str(job['name'])+'\'\n\n')

		# Prepare params dictionary at job level
		jobParams={}
		jobParams.update(inputParams)
		if 'params' in job:
			jobParams.update(job['params'])

		# Write parameters
		for (param, value) in jobParams.iteritems():
			f.write('.param '+str(param)+'='+str(value)+'\n')

		# Include definition
		if 'definition' in job:
			defs=job['definition']
			if 'section' in defs:
				raise Exception, "ICAP IsSpice4 does not support library sections"
			else:
				f.write('*include '+str(defs['file'])+'\n')

		# Include topology
		if 'topology' in job:
			topo=job['topology']
			if 'section' in topo:
				raise Exception, "ICAP IsSpice4 does not support library sections"
			else:
				f.write('*include '+str(topo['file'])+'\n')

		# Include model
		if 'model' in job:
			mod=job['model']
			if mod != {}:
				raise Exception, "ICAP IsSpice4 does not support library sections"

		# Write options
		if 'options' in job:
			for (option, value) in job['options'].iteritems():
				if value is True:
					f.write('.options '+str(option)+'\n')
				else:
					f.write('.options '+str(option)+'='+str(value)+'\n')

		# Control block
		f.write('\n');
		f.write('.control\n')
		f.write('unset *\n')
		f.write('delete all\n\n')
		f.write('set filetype=ascii\n\n')

		# Set temperature from control block
		if 'temperature' in jobParams:
			f.write('set temp='+str(jobParams['temperature'])+'\n\n')

		# Handle analyses
		for an in analyses:
			if self.debug>0:
				print "SI:   analysis '"+str(an['name'])+"'"

			# Raise exception if definition, topology, or model is apecified 
			# at analsysis level
			if ('definition' in an) or ('topology' in an) or ('model' in an):
				raise Exception, "Topology cannot be changed interactively"

			# Prepare analysis params 
			analysisParams={}
			analysisParams.update(jobParams)

			# Raise exception if params at analysis level contains anything more than temperature
			if 'params' in an:
				if len(an['params'])==1 and 'temperature' in an['params']:
					f.write('set temp='+str(an['params']['temperature'])+'\n')
				else:
					raise Exception, "Parameters cannot be changed interactively"

				# Update analysis params with parameters at analysis level
				analysisParams.update(an['params'])

			# Analysis commands start here
			f.write('* '+str(an['name'])+'\n')

			# Delete old stuff
			# Do not unset everything
			# f.write('unset *\n')
			f.write('destroy all\n')
			f.write('delete all\n')

			# Write options for analysis
			if 'options' in an:
				for (option, value) in an['options'].iteritems():
					if value is True:
						f.write('set '+str(option)+'\n')
					elif value is False:
						f.write('unset '+str(option)+'\n')
					else:
						f.write('set '+str(option)+'='+str(value)+'\n')

			# Write saves for analysis
			if 'saves' in an:
				if 'compiledSaves' not in an: 
					an['compiledSaves']=self.createSaves(an['saves'])

				count=0
				for save in an['compiledSaves']:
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
			f.write('echo Running '+str(an['name'])+'\n')
			f.write(eval(an['command'], globals(), self.analysisLocals)+'\n')
			f.write('if $#plots gt 1\n  write '+self.simulatorID+"_"+str(an['name'])+'.raw\nelse\n echo '+str(an['name'])+' analysis failed.\nend\n\n')

		# End control block
		f.write('.endc\n')

		# End netlist
		f.write('.end\n')

		f.close()

		return fileName

	# Cleanup before a file is run
	def cleanupResults(self, job): 
		if self.debug>0:
			print "SI: Cleaning up"

		# Remove old .raw files
		for an in job['analyses']:
			try:
				os.remove(self.simulatorID+"_"+str(an['name'])+'.raw')
			except KeyboardInterrupt:
				print "SI: keyboard interrupt"
				raise
			except:
				None

	# Run simulator and return status.
	def runFile(self, fileName):
		if self.debug>0:
			print "SI: Running file '"+fileName+"'"

		# Run the file
		spawnOK=True
		p=None
		try:
			# Start simulator
			p=subprocess.Popen(
					[self.binary]+self.cmdline+[fileName], 
					universal_newlines=True, 
					stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.PIPE
				)

			# Collect output
			self.messages=p.stdout.read()

			# Now wait for the process to finish. If we don't wait p might get garbage-collected before the
			# actual process finishes which can result in a crash of the interpreter. 
			retcode=p.wait()

			# In ICAP IsSpice4 nothing goes to stdout so we must read the .err file
			# We read the .err file only in debug mode
			if self.debug>1:
				f=open(fileName[:-4]+'.err', 'r')
				self.messages=f.read()
				f.close()
			else:
				self.messages=''

			if self.debug>1:
				print "SI:   messages: "+self.messages[-200:]

			# Check return code. Nonzero return code means that something has gone bad. 
			# At least the simulator says so. 
			# ??? if retcode!=0:
			# ??? 	spawnOK=False

		except KeyboardInterrupt:
			print "SI: Keyboard interrupt"

			# This will work in 2.6. For now it raises an exception. 
			if p.poll() is None:
				p.kill()

			raise
		except:
			spawnOK=False

		return spawnOK
	
	# Collect results. Results are appended to current results.
	# If runOK is False, empty results are created. 
	def collectResults(self, runOK, job):
		analyses=job['analyses']

		if runOK:
			# Collect results
			count=0
			countOK=0
			for an in analyses:
				name=an['name']
				self.results[name]=raw_read(self.simulatorID+"_"+str(name)+'.raw')
				if self.results[name] is not None:
					countOK+=1
				count+=1

			if self.debug>0:
				print "SI:   "+str(countOK)+"/"+str(count)+" analyses OK"
		else:
			# Simulator failed, no results
			if self.debug>0:
				print "SI:   run FAILED"

			for an in analyses:
				name=an['name']
				self.results[name]=None

	#
	# Job optimization
	#

	# Job grouping criterion
	# Two jobs can be merged (are compatible) if the following things are equal
	#	definition
	#	topology
	#	model
	#	params
	def jobsCompatible(self, job1, job2):
		return (self.memberDictEqual(job1, job2, 'definition') and
				self.memberDictEqual(job1, job2, 'topology') and
				self.memberDictEqual(job1, job2, 'model') and
				self.memberDictEqual(job1, job2, 'params'))

	# Called before grouping
	# Move members that can be modified by the simulator to analysis level. 
	def preGroup(self, jobList):
		for job in jobList:
			self.dictDown(job, 'options')
			self.dictMemberDown(job, 'params', 'temperature')

	# Called after grouping
	# Move members that can be modified by the simulator, but need not be modified
	# because they remain unchanged, to job level
	def postGroup(self, jobList):
		for job in jobList:
			self.dictUp(job, 'options')
			self.dictUp(job, 'params')

	#
	# Run jobs
	#

	def runJobList(self, params, jobList, indices=None):
		if indices is None:
			indices=range(len(jobList))
		for i in indices:
			job=jobList[i]
			self.cleanupResults(job)
			fileName=self.writeFile(params, job)
			st=self.runFile(fileName)
			self.collectResults(st, job)
