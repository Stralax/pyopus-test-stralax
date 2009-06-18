# Abstract siumulator interface

from os import getpid, remove
from socket import gethostname, gethostbyname, gethostbyname_ex
from dircache import listdir

__all__ = [ 'Simulator' ]

# Unoptimized list of jobs has one job per analysis in a corner. 
# A job has following members:
	# - job name (string)
	# - definition (dict)	... a file or library section where the subcircuits subject to optimization are defined
	# - topology (dict)		... a file or library section where the testbench circuit is defined
	# - model (dict)		... a file or library section where the models are defined
	# - params including temp (dict)
	# - options (dict)
	# - analysis (list with one entry per analysis)
	  # - name (string)
	  # - saves (list of strings created by sv(), si(), and sd())
	  # - command (string that gets evaluated and produces the command for the simulator)

# During job optimization definition/topology/model can move to analysis level. 
# Optimized job description has some/all of (params, options) moved to analysis level. 
# Analysis list can contain more than one analysis after optimization
# compiledSaves member is added to every analysis with lists of actual saves

# This class is picklable so nothing special must be done to make pickling possible. 

class Simulator(object):
	# Class variable that counts simulator instances
	instanceNumber=0
	
	# Unique identifier of this simulator
	simulatorID=None
	
	# Define instance variables and initialize instance
	def __init__(self, binary, args=[], debug=0):
		# Simulator binary and command line arguments
		self.binary=binary
		self.cmdline=args
		
		# Debug mode fkag
		self.debug=debug
		
		# Results of the simulation
		self.results={}
		self.activeResult=None
		
		# Create a unique simulator identifier
		# Get process ID (Windows, Unix)
		pid=getpid()
		
		# Get host ID (IP and hostname), works only for IPv4
		(myName, myAliases, myIPs)=gethostbyname_ex(gethostname())
		myHostId=myName
		
		# Build a unique ID for this simulator
		self.simulatorID="sim_"+myHostId+"_"+str(pid)+"_"+str(Simulator.instanceNumber)
		
		# Increase simulator instance number
		Simulator.instanceNumber+=1
	
	# Clean up all files generated for this simulator
	def cleanup(self):
		# Get directory
		dirEntries=listdir('.')
		
		# Find all directory entries starting with simulatorID and delete them
		for entry in dirEntries:
			if entry.find(self.simulatorID)==0:
				if self.debug:
					print "SI: removing", entry
				try:
					remove(entry)
				except:
					pass
	
	# In interactive simulators
	def simulatorRunning(self):
		pass
	
	def startSimulator(self):
		pass
	
	def stopSimulator(self):
		pass
	
	# Get functions for retrieving results and building paths
	def getGenerator(self, name):
		pass
	
	# Reset results
	def resetResults(self):
		self.results={}
		self.activeResult=None
	
	# Activate one result
	def activateResult(self, name):
		self.activeResult=self.results[name]
		return self.activeResult

	# Job grouping criterion
	# Returns True if jobs are compatible (can be joined)
	# Should be overriden by derived class. 
	def jobsCompatible(self, job1, job2):
		return False
	
	# Called before grouping
	# Move members that can be modified by the simulator to analysis level. 
	# Should be overriden by derived class
	def preGroup(self, jobList):
		pass

	# Called after grouping
	# Should be overriden by derived class
	def postGroup(self, jobList):
		pass
		
	# Compare two dictionary members that are themselvec dictionaries
	# A missing member is equivalent to empty dictionary
	def memberDictEqual(self, job1, job2, member):
		if member in job1:
			member1=job1[member]
		else:
			member1={}
		
		if member in job2:
			member2=job2[member]
		else:
			member2={}
		
		return member1 == member2
	
	# Moves a member dictionary to analysis level (into analyses with indices listed by indices)
	# If an analysis has a member with the same name it will be overwritten. 
	def dictDown(self, job, dictName):
		if dictName in job and 'analyses' in job:
			for index in range(len(job['analyses'])):
				job['analyses'][index][dictName]={}
				job['analyses'][index][dictName].update(job[dictName])
			del job[dictName]
	
	# Moves a member from a member dictionary to analysis level (into analyses with listed indices) 
	# If an analysis dictionary has a member with the same name it will be overwritten. 
	def dictMemberDown(self, job, dictName, name):
		if dictName in job and name in job[dictName] and 'analyses' in job:
			for index in range(len(job['analyses'])):
				if dictName not in job['analyses'][index]:
					job['analyses'][index][dictName]={}
				job['analyses'][index][dictName][name]=job[dictName][name]
			del job[dictName][name]
			if len(job[dictName])==0:
				del job[dictName]
		
	# Merges job2 into job1. Jobs are assumed to be compatible. 
	# Analyses from job2 are moved to job1. 
	# If job1 is None, job2 is modified and returned. 
	# Returns resulting merged job. 
	def mergeJobs(self, job1, job2):
		if job1 is None:
			job1=job2
		else:
			job1['analyses'].append(job2['analyses'][0])
			del job2['analyses'][0]
		
		return job1

	# Grouping
	def group(self, jobList):
		# No groups yet. 
		jobGroups=[]
		# While there are some jobs left
		while len(jobList)>0:
			# Create a group by taking the first job from the list
			job1=jobList[0]
			
			# Compare to remaining jobs, group indices 
			indexGroup=[0]
			for jobIndex in range(1, len(jobList)):
				job2=jobList[jobIndex]
				# Compare job1 and job2
				if self.jobsCompatible(job1, job2):
					# Jobs match, add job2 to group
					indexGroup.append(jobIndex)
			
			# Reverse indexGroup, indices are now in decreasing order
			indexGroup.reverse()
			
			# Collect all entries corresponding to indexGroup
			group=[]
			for jobIndex in indexGroup:
				group.append(jobList.pop(jobIndex))
			
			# Add group to list of groups
			jobGroups.append(group)
		
		# Ok, now go through groups and merge jobs
		# jobList should be empty because we popped all members. 
		for group in jobGroups:
			mergedJob=None
			for job in group:
				mergedJob=self.mergeJobs(mergedJob, job)
			jobList.append(mergedJob)
			# Name the merged job by its number
			mergedJob['name']='job'+str(len(jobList))
	
	# Moves entries from member dictionary at analysis level back to job level
	# if they match across all analyses in a job. 
	def dictUp(self, job, dictName):
		# No analyses, stop
		if len(job['analyses'])==0:
			return
		
		# Reference analysis (first one)		
		refAnalysis=job['analyses'][0]
		
		# Is the dictionary present in the reference analysis?
		if dictName not in refAnalysis:
			# Not present, nothing to do
			return
		
		# Get reference analysis' dictionay keys
		refNames=refAnalysis[dictName].keys()
		
		# Go through all members of the given dictionary in reference analysis
		for name in refNames: 
			value=refAnalysis[dictName][name]
			# Go through all remaining analyses and compare option
			equal=True
			for analysis in job['analyses'][1:]:
				if 'options' in analysis:
					cmp=analysis[dictName]
				else:
					cmp={}
				if name not in cmp or value != cmp[name]:
					equal=False
					break
			# If option is equal in all analyses, move it to job level
			if equal:
				# Create dictionary at job level
				if dictName not in job:
					job[dictName]={}
				job[dictName][name]=value
				for analysis in job['analyses']: 
					del analysis[dictName][name]
		
		# Remove empty dictionaries
		for an in job['analyses']: 
			if dictName in an and len(an[dictName])==0:
				del an[dictName]
	
	# Optimize job list generated by a PerformanceEvaluator. 
	# Warning. Rearranges input argument's contents. 
	def optimizeJobList(self, jobList):
		# We assume that there are no params nor options at analysis level. 
		# We assume there are no duplicate jobs.
		
		if self.debug>0:
			print "SI: optimizing jobs"
			
		# Pre grouping step (move modifiable things down to analysis level)
		self.preGroup(jobList)
		
		# Grouping (join jobs that can be joined)
		self.group(jobList)
		
		# Post grouping step (move things that need not be changed back to job level)
		self.postGroup(jobList)
		
		return jobList
		