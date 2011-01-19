# Parallel SADE

from base import BoxConstrainedOptimizer
from ..parallel.model import EventDrivenMS, MsgSlaveStarted, MsgStartup, MsgIdle
from ..parallel.base import Msg, MsgTaskExit

from numpy import array, concatenate, arange, zeros, random, isfinite, log, exp, tan, pi
from numpy.random import permutation, rand
from time import sleep, time

# Messages hold normalized points
class MsgEvaluatePoint(Msg):
	def __init__(self, x):
		Msg.__init__(self)
		self.x=x

class MsgResult(Msg):
	def __init__(self, x, f, annotations=None):
		Msg.__init__(self)
		self.x=x
		self.f=f
		self.annotations=annotations

class MsgEvaluateGlobal(Msg):
	def __init__(self, xip, xi1, delta1, delta2, R, w, px):
		Msg.__init__(self)
		self.xip=xip
		self.xi1=xi1
		self.delta1=delta1
		self.delta2=delta2
		self.R=R
		self.w=w
		self.px=px

class MsgEvaluateLocal(Msg):
	def __init__(self, xa, fa, delta):
		Msg.__init__(self)
		self.xa=xa
		self.fa=fa
		self.delta=delta

class MsgGlobalResult(MsgResult):
	def __init__(self, x, f, annotations=None):
		Msg.__init__(self)
		self.x=x
		self.f=f
		self.annotations=annotations
		
class MsgLocalResult(Msg):
	def __init__(self, x, f, annotations=None):
		Msg.__init__(self)
		self.x=x
		self.f=f
		self.annotations=annotations		


class ParallelSADE(BoxConstrainedOptimizer, EventDrivenMS):
	def __init__(self, function, xlo, xhi, popSize=20, initPop=None, vm=None, maxSlaves=10000, minSlaves=0, debug=0):
		
		BoxConstrainedOptimizer.__init__(self, function, xlo, xhi, debug)
		
		if debug>1:
			debugEvt=1
		else:
			debugEvt=0
			
		# This will call the fillHandlerTable() method of ParallelSADE. 
		EventDrivenMS.__init__(self, maxSlaves, minSlaves, vm, debugEvt)

		# VM manager
		self.vm=vm
		
		# This will emulate slaveIdle messages for idle slaves
		self.slaveIdleMessages=True
		
		# This will emulate localIdle messages (local run)
		self.localIdleMessages=True
		
		# Number of variables is the number of dimensions
		
		# Pupulation size
		self.Np=popSize
		
		# Local step probability
		self.pLocal=0.01
		
		# Minimal temperature
		self.Tmin=1e-10
		
		# Minimal range
		self.Rmin=1e-10
		
		# Maximal range
		self.Rmax=1.0
		
		# Differential operator weight bounds
		self.wmin=0.5
		self.wmax=1.5
		
		# Crossover probability bounds
		self.pxmin=0.1
		self.pxmax=0.9
		
		# Population
		# TODO: verify if shape of initPop matches (self.Np, self.ndim)
		self.population=initPop
		self.fpopulation=None
		
		# Temperatures and ranges
		self.T=None
		self.R=None
		
		# Differential operator weights and 
		# Crossover probabilities
		self.w=None
		self.px=None
		
		# Indices of temperatures corresponding to population members
		self.indices=None
				
		# Stats
		self.accBetter=None
		self.accWorst=None
		self.rej=None
		self.localAcc=None
		self.localRej=None
		self.parentCount=None
		
		# Point status (set of points to be evaluated and points being evaluated)
		self.pointsForEvaluation=set()
		self.pointsBeingEvaluated=set()
		
		# Which population point to send out next. This is for master's use. 
		self.ip=None
	
	# Initial population 
	def initialPopulation(self):
		# Initialise population if not defined in __init__()
		if self.population == None:
			# Random permutations of Np subintervals for every variable
			# One column is one variable (it has Np rows)
			perm=zeros([self.Np, self.ndim])
			for i in range(self.ndim):
				perm[:,i]=(permutation(self.Np))

			# Initial population (one row is one individual)
			self.population=zeros([self.Np, self.ndim])

			# Random relative interval coordinates (0,1)
			randNum=rand(self.Np, self.ndim)

			# Build Np points from random subintervals
			self.population=(perm+randNum)/self.Np

		# Build function values vector
		self.fpopulation=zeros(self.Np)
		
		# Build indices
		self.indices=permutation(self.Np)
		
	# Initial temperatures and ranges (assume population is evaluated)
	def initialTempRange(self):
		# Maximal temperature
		Tmax=-(self.fpopulation.max()-self.fpopulation.min())/log(0.9)
		
		# Exponential constants
		cT=1.0/(self.Np-1)*log(Tmax/self.Tmin)
		cR=1.0/(self.Np-1)*log(self.Rmax/self.Rmin)
		cw=1.0/(self.Np-1)*log(self.wmax/self.wmin)
		cpx=1.0/(self.Np-1)*log(self.pxmax/self.pxmin)
		
		# Temperatures
		self.T=Tmax*exp(-cT*arange(self.Np))
		
		# Ranges
		self.R=self.Rmax*exp(-cR*arange(self.Np))
		
		# Differential operator weights
		self.w=self.wmax*exp(-cw*arange(self.Np))
		
		# Crossover probabilities
		self.px=self.pxmax*exp(-cpx*arange(self.Np))
		
		# tmp=self.fpopulation.copy()
		# tmp.sort()
		# print "pop", tmp
		# print "Tini", self.T 
		# print "wini", self.w
		# print "pxini", self.px
		
		# Stats
		self.accBetter=zeros(self.Np)
		self.accWorse=zeros(self.Np)
		self.rej=zeros(self.Np)
		self.localAcc=0
		self.localRej=0
		self.parentCount=zeros(self.Np)
		
	# Contest for better T and R
	def contest(self, ip):
		# Select two random points
		rp=permutation(self.Np)
		i1=ip
		i2=rp[0]
		if i2==i1:
			i2=rp[1]
		
		# Function values
		f1=self.fpopulation[i1]
		f2=self.fpopulation[i2]
		
		# Temperature indices
		it1=self.indices[i1]
		it2=self.indices[i2]
		
		# Temperatures
		T1=self.T[it1]
		T2=self.T[it2]

		# Calculate PT
		PT=min(1, exp((f1-f2)*(1/T1-1/T2)))
		
		# Random number, is it lower than PT
		if rand(1)[0]<PT:
			# Yes, swap T, R, w, and px by swapping the indices
			self.indices[i1]=it2
			self.indices[i2]=it1
			
	# Select control parameters
	def selectControlParameters(self):
		# Sort cost function values (lowest first) - get indices
		ndx=self.fpopulation.argsort()
		
		# Selection probabilities
		rank=zeros(self.Np)
		rank[ndx]=arange(self.Np)
		probs=exp(-rank)
		probs/=probs.sum()
		
		# Cumulative probability
		cumprobs=probs.cumsum()
		cumprobs=concatenate((array([0.0]),cumprobs))
		
		# Select random number
		nr=rand(1)[0]
		
		# Find the interval to which it belongs
		inInterval=(cumprobs[:-1]<=nr) & (nr<cumprobs[1:])
		iR=inInterval.nonzero()[0][0]
		
		# Find the corresponding temperature index
		itR=self.indices[iR]
		
		return itR
	
	# Generate trial point prerequisites
	def generateTrialPrerequisites(self):
		# Generate random permutation
		rp=permutation(self.Np)
		i1=rp[0]
		i2=rp[1]
		i3=rp[2]
		i4=rp[3]
		i5=rp[4]
		
		# Points
		xi1=self.population[i1,:]
		xi2=self.population[i2,:]
		xi3=self.population[i3,:]
		xi4=self.population[i4,:]
		xi5=self.population[i5,:]
		
		return (xi1, xi2-xi3, xi4-xi5)
		
	# Generate trial point
	def generateTrial(self, xip, xi1, delta1, delta2, R, w, px):
		# Mutated point
		xm=xi1+delta1*w*rand(1)[0]+delta2*w*rand(1)[0]
		
		# Crossover
		mask=(rand(self.ndim)<px)
		indices=mask.nonzero()[0]
		xt=xip.copy()
		xt[indices]=xm[indices]
		
		# Random step (Cauchy)
		xt=xt+R*tan(pi*(rand(self.ndim)-0.5))
		
		# Lower bound violated, fix it
		mask=xt<0.0
		indices=mask.nonzero()[0]
		if len(indices)>0:
			xt[indices]=xip[indices]+rand(len(indices))*(0.0-xip[indices])
		
		# Upper bound violated, fix it
		mask=xt>1.0
		indices=mask.nonzero()[0]
		if len(indices)>0:
			xt[indices]=xip[indices]+rand(len(indices))*(1.0-xip[indices])
		
		return xt
		
	# Point acceptance
	def accept(self, xt, ft, ip, itR):
		# Acceptance probability (Metropolis)
		fp=self.fpopulation[ip]
		PM=min(1.0, exp(-(ft-fp)/self.T[itR]))
		
		# Is ip the best point in the population
		ipIsBest=(self.fpopulation[ip]==self.fpopulation.min())
					
		# Test acceptance
		if rand(1)[0]<PM:
			# Are we trying to replace best point with a worse one
			if ft>=fp and ipIsBest:
				# Yes, but won't do it
				pass
			else:
				# Replace parent
				self.population[ip,:]=xt
				self.fpopulation[ip]=ft
				
				# Stats
				if ft<fp:
					self.accBetter[itR]+=1
				else:
					self.accWorse[itR]+=1
				
				return True, ipIsBest
		
		# Stats
		self.rej[itR]+=1
				
		return False, ipIsBest
	
	# Local step
	def localStep(self, xa, fa, d):
		# Relative position of xb and xb
		db=rand(1)[0]
		xb=xa+d*db
		
		# Force xb inside bounds
		count=0
		while (xb<0.0).any() or (xb>1.0).any():
			db/=2.0
			xb=xa+d*db
			if count>10:
				return None
			count+=1
		
		# Evaluate f(xb), store annotations
		fb=self.fun(self.denormalize(xb))
		ab=self.annotations
		
		# Direction of decrease
		if fb<fa:
			# Origin in xb
			doffs=db
			dc=2*rand(1)[0]*db
		else:
			# Origin in xa
			doffs=0
			dc=-2*rand(1)[0]*db
		
		# Third point
		xc=xa+d*(doffs+dc)
		
		# Force xc inside bounds
		count=0
		while (xc<0.0).any() or (xc>1.0).any():
			dc/=2.0
			xc=xa+d*(doffs+dc)
			if count>10:
				# Giving up
				return ((xb, ), array([fb]), (ab, ))
			count+=1
		
		# Fix dc so that the origin is in xa
		dc=dc+doffs
		
		# Evaluate f(xc)
		fc=self.fun(self.denormalize(xc))
		ac=self.annotations
		
		# Quadratic model
		# dd:  0  db dc
		# f:   fa fb fc
		# f(dd) = coefA * dd^2 + coefB * dd + coefC
		if db==0 or dc==0 or db==dc:
			# Can't calculate model, giving up
			f=zeros(2)
			f[0]=fb
			f[1]=fc
			return ((xb, xc), f, (ab, ac))
			
		coefC=fa
		coefA=((fb-fa)/db-(fc-fa)/dc)/(db-dc)
		coefB=((fb-fa)/db*dc-(fc-fa)/dc*db)/(dc-db)
		
		# Is the model convex
		if coefA>0:
			# Minimum
			dmin=-coefB/(2*coefA)
			xd=xa+d*dmin
		
			# Is minimum inside bounds?
			if (xd<0.0).any() or (xd>1.0).any():
				# Minimum outside bounds
				# Force xd inside bounds
				count=0
				while (xd<0.0).any() or (xd>1.0).any():
					dmin/=2.0
					xd=xa+d*dmin
					if count>10:
						# Giving up
						f=zeros(2)
						f[0]=fb
						f[1]=fc
						return ((xb, xc), f, (ab, ac))
					count+=1
			
			# Evaluate f(xd)
			fd=self.fun(self.denormalize(xd))
			ad=self.annotations
			
			# Return evaluated points
			f=zeros(3)
			f[0]=fb
			f[1]=fc
			f[2]=fd
			return ((xb, xc, xd), f, (ab, ac, ad))
		else:
			# Return evaluated points
			f=zeros(2)
			f[0]=fb
			f[1]=fc
			return ((xb, xc), f, (ab, ac))
	
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['handler']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.handler={}
		self.fillHandlerTable()
		
	# Initialize response table
	def fillHandlerTable(self):
		# Parent class' messages
		EventDrivenMS.fillHandlerTable(self)
		
		# Idle message is listed in EventDrivenMS.fillHandlerTable()
		# Here we only override its handler. 
		
		# Other messages (master), allow only from started tasks
		self.addHandler(MsgResult, self.handleResult, self.allowStarted)
		self.addHandler(MsgGlobalResult, self.handleGlobalResult, self.allowStarted)
		self.addHandler(MsgLocalResult, self.handleLocalResult, self.allowStarted)
				
		# Slave's messages, allow only from all (default)
		self.addHandler(MsgEvaluatePoint, self.handleEvaluatePoint)
		self.addHandler(MsgEvaluateGlobal, self.handleEvaluateGlobal)
		self.addHandler(MsgEvaluateLocal, self.handleEvaluateLocal)
	
	# Message handlers
	# ----
	# Message handler for SlaveStarted (override default handler)
	# This message is received by the master from a freshly started slave. 
	# It is generated and sent in the beginning of the slave event loop. 
	def handleSlaveStarted(self, source, message): 
		# Debug message
		if self.debug:
			print "PSADE: task="+self.vm.ID2str(source)+" at host="+self.vm.HID2str(self.taskHostID[source])+" is up." 
		
		# Call parent's method
		return EventDrivenMS.handleSlaveStarted(self, source, message)
	
	# A slave is down. 
	# Must take care of the stuff it was working on so the work will 
	# continue at some later point. 
	def handleTaskExit(self, source, message):
		# Get ID
		id=message.taskID
		
		# Are we evaluating the initial population
		if len(self.pointsForEvaluation)+len(self.pointsBeingEvaluated)>0:
			# Mark point as unevaluated, remove it from the set of points being evaluated
			taskStorage=self.taskStorage(id)
			if 'ip' in taskStorage: 
				ip=taskStorage['ip']
				self.pointsBeingEvaluated.discard(ip)
				self.pointsForEvaluation.add(ip)
			
			# Debug message
			if self.debug:
				print "PSADE: task="+self.vm.ID2str(id)+" down while evaluating initial population. Reassigned point "+str(ip)
			
		# Call parent's method that will remove the task's structures
		EventDrivenMS.handleTaskExit(self, source, message)
	
	# Message handler for startup (override default handler)
	# This message is received by a freshly started master/slave.
	# It is generated in the beginning of the event loop. 
	# Message source is the slave or None. 
	def handleStartup(self, source, message): 
		# Are we the master
		if message.taskID is None:
			# Master
			# Initialize sets
			self.pointsForEvaluation=set(range(self.Np))
			self.pointsBeingEvaluated=set()
			
			# Initialize population
			self.initialPopulation()
			
			if self.debug:
				print "PSADE: master started"
		else:
			# Slave
			# Make triggers quiet - we are the worker, we only forward stuff to the master
			for trigger in self.triggers:
				trigger.setQuiet(True)
			
			# Debug message
			if self.debug:
				print "PSADE: slave started"
		
		# Call parent's method
		return EventDrivenMS.handleStartup(self, source, message)
	
	# Generate a new point for the source slave (NewPoint message). 
	# This is the handler for Idle messages. Used by master. 
	def handleIdle(self, source, message):
		# Are we in initial mode
		if len(self.pointsForEvaluation)+len(self.pointsBeingEvaluated)>0:
			# Evaluating initial population
			
			# Find an unevaluated point (status 0=unevaluated, 1=in evaluation, 2=evaluated)
			if len(self.pointsForEvaluation)>0:
				# Points available, pop one
				ip=self.pointsForEvaluation.pop()
				
				# Mark it being evaluated
				self.pointsBeingEvaluated.add(ip)
				
				# Note that slave is processing point 'ip'
				self.taskStorage(message.taskID)['ip']=ip
				
				# Take the point
				x=self.population[ip,:]
				
				# Debug message
				if self.debug:
					print "PSADE: sending initial population point "+str(ip)+" to "+self.vm.ID2str(message.taskID)
				
				# Prepare EvaluatePoint message
				return [(message.taskID, MsgEvaluatePoint(x))]
		else:
			# Algorithm running, request a global search point evaluation
			
			# Contest for better temperature and range parameters
			self.contest(self.ip)
			
			# Choose control parameters
			itR = self.selectControlParameters()
						
			# Get parent point
			xip=self.population[self.ip,:]
			
			# Remember control parameters index and parent index
			taskStorage=self.taskStorage(message.taskID)
			taskStorage['itR']=itR
			taskStorage['ip']=self.ip
			
			# Generate trial point prerequisites
			(xi1, delta1, delta2) = self.generateTrialPrerequisites()
			
			# Go to next parent
			self.ip = (self.ip + 1) % self.Np
			
			# Debug message
			if self.debug:
				print "PSADE: sending global search point to "+self.vm.ID2str(message.taskID)
			
			# Generate a point and send it to worker
			return [(message.taskID, MsgEvaluateGlobal(xip, xi1, delta1, delta2, self.R[itR], self.w[itR], self.px[itR]))]
			
		
	# Evaluate a point. 
	# Response to EvaluatePoint message. Used by slave. 
	# Generates a Result message and sends it back to the source (master). 
	def handleEvaluatePoint(self, source, message):
		# Evaluate
		x=message.x
		f=self.fun(self.denormalize(x))
		return [(source, MsgResult(x, f, self.annotations))]
	
	# Evaluate a global search point. 
	# Response to EvaluateLocal message. Used by slave. 
	# Generates a Result message and sends it back to the source (master). 
	def handleEvaluateGlobal(self, source, message):
		# Generate global search point
		xt=self.generateTrial(message.xip, message.xi1, message.delta1, message.delta2, message.R, message.w, message.px)
		
		# Evaluate
		ft=self.fun(self.denormalize(xt))
		return [(source, MsgGlobalResult(xt, ft, self.annotations))]
		
	# Evaluate a local search point. 
	# Response to EvaluateLocal message. Used by slave. 
	# Generates a Result message and sends it back to the source (master). 
	def handleEvaluateLocal(self, source, message):
		# Do local search
		xa=message.xa
		fa=message.fa
		delta=message.delta
		
		# Do local step (perform evaluations)
		localResults=self.localStep(xa, fa, delta)
		
		# Send result message
		if localResults is not None:
			return [(source, MsgLocalResult(*localResults))]
		else:
			return [(source, MsgLocalResult(None, None, None))]
	
	# Handle result of a simple point evaluation. 
	# Response to a Result message. Used by master. 
	# No response is generated. 
	def handleResult(self, source, message): 
		x=message.x
		f=message.f
		annotations=message.annotations
		
		ip=self.taskStorage(source)['ip']
			
		if self.debug:
			print "PSADE: received initial population point "+str(ip)+" from task="+self.vm.ID2str(source)
			
		# If the message was sent from None (local mode) this stuff got handled in self.fun()
		if source is not None:
			# Handle new result
			self.newResult(self.denormalize(x), f, annotations)
		
		# Put the result in fpopulation
		self.fpopulation[ip]=f
		
		# Remove point from the set of points being evaluated
		self.pointsBeingEvaluated.discard(ip)
		
		# Are we done with the initial population
		if len(self.pointsForEvaluation)+len(self.pointsBeingEvaluated)==0:
			# Yes, set the parent point index to 0
			self.ip=0
			
			# Initialize temperatures and range parameters
			self.initialTempRange()
			
		# Mark slave as idle - end message chain
		self.markSlaveIdle(source, True)
		
		# No response to this message
		return []
	
	# Handle result of a simple point evaluation. 
	# Response to a GlobalResult message. Used by master. 
	# No response is generated. 
	def handleGlobalResult(self, source, message): 
		x=message.x
		f=message.f
		annotations=message.annotations
		
		# Debug message
		if self.debug:
			print "PSADE: received global search point from task="+self.vm.ID2str(source)
		
		# Get parent, temperature, wS, and pS
		taskStorage=self.taskStorage(source)
		ip=taskStorage['ip']
		itR=taskStorage['itR']
			
		# If the message was sent from None (local mode) this stuff got handled in self.fun()
		if source is not None:
			# Handle new result
			self.newResult(self.denormalize(x), f, annotations)
		
		# Accept point
		(accepted, ipIsBest)=self.accept(x, f, ip, itR)
		
		self.parentCount[ip]+=1
		
		# Debug message
		if self.debug and accepted:
			print "PSADE: global search point accepted"
		
		# Exit loop if stopping condition satisfied
		if self.stop:
			self.exitLoop=True
		
		# Do we want local search
		if accepted or ipIsBest or rand(1)[0]<self.pLocal:
			# Local search
			
			# Debug message
			if self.debug: 
				print "PSADE: starting local search"
			
			# Choose two random points
			rp=permutation(self.Np)
			i1=rp[0]
			i2=rp[1]
			
			# Points
			xi1=self.population[i1,:]
			xi2=self.population[i2,:]
			
			# Difference vector
			delta=(xi1-xi2)
			
			# Origin
			xa=self.population[ip,:]
			fa=self.fpopulation[ip]
			
			# Send message
			return [(source, MsgEvaluateLocal(xa, fa, delta))]
		else:
			# No local search
			
			# Mark slave as idle - end message chain
			self.markSlaveIdle(source, True)
			
			# No response to this message
			return []
	
	# Handle result of a local evaluation. 
	# Response to a LocalResult message. Used by master. 
	# No response is generated. 
	def handleLocalResult(self, source, message): 
		f=message.f
		x=message.x
		annotations=message.annotations
		
		# Was local step successfull
		if f is None:
			# Local step failed
			
			# Debug message
			if self.debug:
				print "PSADE: local step failed, task="+self.vm.ID2str(source)
		else:
			# Handle results
				
			# Debug message
			if self.debug:
				print "PSADE: received local search points from task="+self.vm.ID2str(source)
			
			# Get parent
			ip=self.taskStorage(source)['ip']
			xip=self.population[ip,:]
			fip=self.fpopulation[ip]
		
			# Sort function values (lowest f last), get indices
			ndx=(f.argsort())[-1::-1]
		
			# If the message was sent from None (local mode) this stuff got handled in self.fun()
			if source is not None:
				for i in ndx:
					# Handle new result
					self.newResult(self.denormalize(x[i]), f[i], annotations[i])
			
			# Is the best point better than parent
			ibest=ndx[-1]
			if f[ibest]<fip:
				# Yes, replace parent
				self.population[ip,:]=x[ibest]
				self.fpopulation[ip]=f[ibest]
				
				self.localAcc+=1
				
				# Debug message
				if self.debug:
					print "PSADE: replacing parent with local step result" 
			else:
				self.localRej+=1
			
		# Mark slave as idle - end message chain
		self.markSlaveIdle(source, True)
		
		# Exit loop if stopping condition satisfied
		if self.stop:
			self.exitLoop=True
			
		# No response to this message
		return []
		
		
	# Checks
	def check(self):
		BoxConstrainedOptimizer.check(self)
		
		# We require box constraints
		if (self.xlo is None):
			raise Exception, "Lower bound is not defined."
		
		if (self.xhi is None):
			raise Exception, "Upper bound is not defined."
		
		# Check if constraints are finite
		if (~isfinite(self.xlo)).any() or (~isfinite(self.xhi)).any():
			raise Exception, "Bounds must be finite."
	
	# Use BoxConstrainedOptimizer's reset method
	def reset(self, x):
		BoxConstrainedOptimizer.reset(self, x)
		
	# Start optimization
	def run(self):
		# Reset stop flag of the Optimizer class
		self.stop=False
		
		# Start master event loop
		EventDrivenMS.masterEventLoop(self)

		# Return final population
		return self.population
