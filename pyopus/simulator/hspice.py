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

import subprocess
from base import Simulator
from hspicefile import hspice_read
import os
import platform
from sys import exc_info
from traceback import format_exception, format_exception_only
from ..misc.env import environ

__all__ = [ 'Hspice' ] 

import pdb

# Instance path management
# Hierarchy can be a string or a list of strings
# input can be a list -> return value is a list
#         or a string -> return value is a string
def ipath(objectType, input, outerHierarchy=None, innerHierarchy=None):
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

class Hspice(Simulator):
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
	#   the topologies named top1, top2, ...
	# ...analysis.lib is generated for every job run independently and contains 
	#	the analyses named an.., an.., ...
	def writeFile(self, inputParams, job):
		# Analyses listed
		analyses=job['analyses']
		
		# Write analysis file
		analysisFileName=self.simulatorID+'_analysis.lib'
		
		if self.debug>0:
			print "SI: Writing analyses for job '"+str(job['name'])+"' to '"+analysisFileName+"'"
		
		f=open(analysisFileName, 'w')
		f.write('* HSPICE analysis library\n\n')
		
		# Prepare file ending counter
		anCodeCount={}
		
		# Handle analyses
		for an in analyses:
			if self.debug>0:
				print "SI:   analysis '"+str(an['name'])+"'"
				
			# Prepare parameters dictionary for local namespace
			self.analysisLocals['param'].clear()
			self.analysisLocals['param'].update(an['params'])
			
			# Evaluate analysis statement
			(anType, anCode, anCommand)=eval(an['command'], globals(), self.analysisLocals)
			
			# File ending
			if anCode not in anCodeCount:
				anCodeCount[anCode]=0
			else:
				anCodeCount[anCode]+=1
			fileEnding=anCode+str(anCodeCount[anCode])
			
			# Store file ending
			an['fileEnding']=fileEnding
						
			# Generate saves 
			if 'saves' in an:
				if 'compiledSaves' not in an: 
					an['compiledSaves']=self.createSaves(an['saves'])
		
			f.write('* Analysis: '+an['name']+'\n')
			f.write('.lib an'+fileEnding+'\n')
			
			# Write options
			if 'options' in an:
				for (option, value) in an['options'].iteritems():
					if value is True:
						f.write('.options '+str(option)+'=1\n')
					elif value is False:
						f.write('.options '+str(option)+'=0\n')
					else:
						f.write('.options '+str(option)+'='+str(value)+'\n')
			
			# Force writing the results to binary files
			f.write('.options post=1\n')
			
			# Write parameters
			paramDict={}
			paramDict.update(inputParams)
			paramDict.update(an['params'])
			for (name, value) in paramDict.iteritems():
				if name=='temperature':
					f.write('.temp '+str(value)+'\n')
				else:
					f.write('.param '+name+'='+str(value)+'\n')
			
			# Write saves
			# Assume that 'all' is first in compiled saves list
			if len(an['compiledSaves'])>0: 
				# Force storing only saves if 'all' is missing
				if an['compiledSaves'][0]!='all' and anType!='ac': 
					# Save only those quantities that are listed under .probe
					# This can't be done for AC analysis because probe saves only real values
					f.write('.options probe=1\n')
					saves=an['compiledSaves']
				elif anType=='ac':
					# In case of AC analysis ignore saves, save everything
					saves=[]
				else:
					# Skip 'all'
					saves=an['compiledSaves'][1:]
				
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
			print "SI: Writing top level file for job '"+str(job['name'])+"' to '"+fileName+"'"
		
		f=open(fileName, 'w')
		
		# First line
		f.write('* Simulator input file for \''+str(job['name'])+'\'\n\n')
		
		# Add dummy parameter for operating point calculation
		f.write('.param dummy___=0\n\n')
		
		# Add analyses
		first=True
		for an in analyses:
			if self.debug>0:
				print "SI:   analysis '"+str(an['name'])+"'"
			
			# Set alter or title
			f.write('* Analysis: '+an['name']+'\n')
			if first:
				f.write('.title '+an['name']+'\n')
				
			else:
				f.write('.alter '+an['name']+'\n')
			
			# Write topology
			if first or an['topologyIndex']!=topologyIndex:
				if not first:
					# For any topology change, delete the old topology
					f.write('.del lib \''+self.simulatorID+'_topology.lib\' top'+str(topologyIndex)+'\n')
				topologyIndex=an['topologyIndex']
				f.write('.lib \''+self.simulatorID+'_topology.lib\' top'+str(topologyIndex)+'\n')
			
			# Write analysis
			if not first:
				f.write('.del lib \''+self.simulatorID+'_analysis.lib\' an'+fileEnding+'\n')
			fileEnding=an['fileEnding']
			f.write('.lib \''+self.simulatorID+'_analysis.lib\' an'+fileEnding+'\n\n')
			
			# Handled first analysis
			if first:
				first=False
		
		# Write .end
		f.write('.end\n')
		
		f.close()

		return fileName
		
	# Cleanup before a file is run TODO... this one works for spice opus
	def cleanupResults(self, job): 
		if self.debug>0:
			print "SI: Cleaning up"
		
		# Remove old results files
		for an in job['analyses']:
			try:
				os.remove(self.simulatorID+'.'+an['fileEnding'])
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
			
			if self.debug>1:
				print "SI:   messages: "+self.messages[-200:]
			elif self.debug>2:
				print "SI:   messages: "+self.messages
			
			# Check return code. Nonzero return code means that something has gone bad. 
			# At least the simulator says so. 
			if retcode!=0:
				spawnOK=False
				
				if self.debug>0:
					print "SI: Spawn process FAILED"
					
		except KeyboardInterrupt:
			print "SI: Keyboard interrupt"
			
			# This will work in 2.6. For now it raises an exception. 
			if p.poll() is None:
				p.kill()
			
			raise
		except:
			if self.debug>0:
				ei=exc_info()
				if self.debug>1:
					for line in format_exception(ei[0], ei[1], ei[2]):
						print "SI: exception: "+line, 
				else:
					for line in format_exception_only(ei[0], ei[1]):
						print "SI: exception: "+line, 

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
				if self.debug>1: 
					print "SI:   reading "+self.simulatorID+'.'+an['fileEnding']
				self.results[name]=hspice_read(self.simulatorID+'.'+an['fileEnding'])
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
	def jobsCompatible(self, job1, job2):
		return (self.memberDictEqual(job1, job2, 'definition') and
				self.memberDictEqual(job1, job2, 'topology') and
				self.memberDictEqual(job1, job2, 'model'))
	
	# Called before grouping
	# Move members that can be modified by the simulator to analysis level. 
	def preGroup(self, jobList):
		for job in jobList:
			self.dictDown(job, 'params')
			self.dictDown(job, 'options')
		

	# Called after grouping
	# Move members that can be modified by the simulator, but need not be modified
	# because they remain unchanged, to job level
	def postGroup(self, jobList):
		# HSPICE can also modify topology and model. We grouped the jobs so
		# that jobs with same topology and model become one job. 
		# Now we can further group them into one big job. In this job
		# all analyses will be ordered so that analyses with the same 
		# topology and model are listed in an uninterrupted sequence. 
		
		# Move definition, topology, and model to analysis level
		for job in jobList:
			self.dictDown(job, 'definition')
			self.dictDown(job, 'topology')
			self.dictDown(job, 'model')
		
		# Now everything is at analysis level. Group all jobs in one big job. 
		resultingJob={'name': 'hspicejob', 'analyses': []}
		for job in jobList[1:]:
			jobList[0]['analyses']+=job['analyses']
		jobList[0]['name']='hspicejob'
		
		# Get rid of all jobs except for the first one in the jobList
		while len(jobList)>1:
			del jobList[-1]

	# Write topology file
	def writeTopology(self, jobList):
		# Write the topology file, store topology section names in job
		fileName=self.simulatorID+'_topology.lib'
		
		if self.debug>0:
			print "SI: Writing topology file for job '"+str(jobList[0]['name'])+"' to '"+fileName+"'"
			
		f=open(fileName, 'w')
		f.write('* HSPICE topology library\n\n')
		analysis=jobList[0]['analyses'][0]
		currentSignature=()
		topologyIndex=0
		for analysis in jobList[0]['analyses']:
			signature=(analysis['definition'], analysis['topology'], analysis['model'])
			if signature!=currentSignature:
				topologyIndex+=1
				
				f.write('.lib top'+str(topologyIndex)+'\n')
				
				defs=analysis['definition']
				if 'section' in defs:
					f.write('.lib \''+str(defs['file'])+'\' '+str(defs['section'])+'\n')
				else:
					f.write('.include \''+str(defs['file'])+'\'\n')
					
				topo=analysis['topology']
				if 'section' in topo:
					f.write('.lib \''+str(topo['file'])+'\' '+str(topo['section'])+'\n')
				else:
					f.write('.include \''+str(topo['file'])+'\'\n')
				
				mod=analysis['model']
				if 'section' in mod:
					f.write('.lib \''+str(mod['file'])+'\' '+str(mod['section'])+'\n')
				else:
					f.write('.include \''+str(mod['file'])+'\'\n')

				f.write('.endl top'+str(topologyIndex)+'\n\n')
				
				currentSignature=signature
				
				analysis['topologyIndex']=topologyIndex
			else:
				analysis['topologyIndex']=topologyIndex
		f.close()
		
	#
	# Run jobs
	#
		
	def runJobList(self, params, jobList, indices=None):
		self.writeTopology(jobList)
		if indices is None:
			indices=range(len(jobList))
		for i in indices:
			job=jobList[i]
			self.cleanupResults(job)
			fileName=self.writeFile(params, job)
			st=self.runFile(fileName)
			self.collectResults(st, job)
								
	
