# Master-slave parallel execution model

from cirsimlib.optimizer.base import OptTrigger
from numpy import abs
from time import time

class OpusGUIresultsWriter(OptTrigger):
	"results.txt output module"
	
	def __init__(self, filename, performanceEvaluator, costEvaluator, abstol=0, reltol=0):
		OptTrigger.__init__(self)
		
		self.pe=performanceEvaluator
		self.ce=costEvaluator
		self.fname=filename
		self.abstol=abstol
		self.reltol=reltol
		
		self.pbest=None
		self.cbest=None
		self.fbest=None
		self.xbest=None
		self.ibest=None
	
	def __call__(self, x, f, opt, annotation=None): 
		# Use annotation
		if annotation is not None:
			self.pe.results=annotation[0]
			self.ce.results=annotation[1]
		
		# Must be quiet, write notning to results file
		if self.quiet:
			return (self.pe.results, self.ce.results)
			
		# Open file, write header
		if self.fbest is None:
			fp=file(self.fname, "w")
			fp.write("***** results summary ("+str(time())+")\n\n")
		else:
			fp=open(self.fname, "a+")
			
		# See if we are allowed to write details
		if self.fbest is not None:
			tol=abs(self.fbest)*self.reltol+self.abstol
			df=self.fbest-f
			if df>=tol:
				details=True
			else:
				details=False
		else:
			# First iteration
			details=True
			
		# See if there was any improvement
		if opt.f is None or opt.niter==opt.bestIter:
			improved=True
			self.fbest=f
			self.xbest=x
			self.ibest=opt.niter
			self.pbest=self.pe.results
			self.cbest=self.ce.results
		else:
			improved=False
			
		# Write general part
		fp.write("***** results at iteration "+str(opt.niter)+"\n")
		fp.write("cost="+str(f)+"\n")
		
		# Details
		if details:
			fp.write("***** optimisation parameters\n")
			i=0;
			for name in self.ce.inputOrder:
				# Increment not printed, only xxx instead of @subcirc[xxx] is printed
				fp.write(name+" low="+str(opt.xlo[i])+" high="+str(opt.xhi[i])+" value="+str(x[i])+"\n")
				i=i+1;
			
			# Not printed
			# ***** devices
			
			fp.write("***** property values\n")
			vdscount=0
			vgscount=0
			# Go through all measures in the same order as they are listed in costDefinition
			for component, result in zip(self.ce.costDefinition, self.ce.results):
				name=component['measure']
				if name.find("__internal_vds")==0:
					vdscount+=1
					continue
				
				if name.find("__internal_vgs")==0:
					vgscount+=1
					continue
					
				corners=self.pe.measures[name]['corners']
				fp.write(name)
				if result['worst'] is not None:
					fp.write("("+str(corners[result['worst_corner']])+"): ")
				else:
					# Print empty () for measures that failed in at least one corner
					fp.write("(): ")
				
				# Go through all corners for that measure
				for corner in corners:
					fp.write(corner+"=")
					if self.pe.results[name][corner] is not None:
						fp.write(str(self.pe.results[name][corner])+" ")
					else:
						fp.write("failed ")
				fp.write("\n")
			
			fp.write("***** operating point region\n")
			fp.write("condition 1 (vgs - vth):\n")
			i=0
			for component, result in zip(self.ce.costDefinition, self.ce.results):
				name=component['measure']
				if name.find("__internal_vgs")==0:
					i+=1
					corners=self.pe.measures[name]['corners']
					fp.write(str(i)+": ")
					for corner in corners:
						fp.write(corner+"=")
						if self.pe.results[name][corner] is not None:
							fp.write(str(self.pe.results[name][corner])+" ")
						else:
							fp.write("failed ")
					fp.write("\n")
			fp.write("condition 2 (vds - vdsat):\n")
			i=0
			for component, result in zip(self.ce.costDefinition, self.ce.results):
				name=component['measure']
				if name.find("__internal_vds")==0:
					i+=1
					corners=self.pe.measures[name]['corners']
					fp.write(str(i)+": ")
					for corner in corners:
						fp.write(corner+"=")
						if self.pe.results[name][corner] is not None:
							fp.write(str(self.pe.results[name][corner])+" ")
						else:
							fp.write("failed ")
					fp.write("\n")
			
		# One line space between results
		fp.write("\n")
		
		# Close file
		fp.close()
		
		return (self.pe.results, self.ce.results)
	
	def finalize(self):
		fp=open(self.fname, "a+")
		fp.write("***** final results\n")
		fp.write("cost="+str(self.fbest)+"\n")
		fp.write("iteration="+str(self.ibest)+"\n")
		fp.write("***** end\n")
		fp.close()
	