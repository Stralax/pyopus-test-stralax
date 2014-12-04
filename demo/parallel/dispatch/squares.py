from pyopus.parallel.jobdispatch import JobDispatcher

__all__=[ "Squares" ]

class Squares(JobDispatcher):
	def __init__(self, values, vm=None, maxSlaves=None, minSlaves=0, debug=0):
		JobDispatcher.__init__(self, vm, maxSlaves, minSlaves, debug)
		
		self.jobList=values
	
	def reset(self):
		self.atJob=0
		self.results={}
		
	def nextJob(self):
		if self.atJob<len(self.jobList):
			job=self.jobList[self.atJob]
			self.atJob+=1
			return job
		
	def processJob(self, job):
		return job**2
	
	def processResult(self, job, result):
		# print job, result
		self.results[job]=result
		