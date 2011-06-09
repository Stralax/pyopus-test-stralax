# Load results summary, plot function value history for given function, 
# population size, and run. 

import os
from numpy import array, zeros, arange
from cPickle import dump, load
import pyopus.wxmplplot as pyopl

if __name__=='__main__':
	f=open("fsummary.pck", "rb")
	summary=load(f)
	f.close()
	
	print summary
	
	findex=1
	popsize=40
	runindex=0
	
	f=open("fhist_f%d_p%d_r%d.pck" % (findex, popsize, runindex), "rb")
	fhist=load(f)
	f.close()
	
	pyopl.init()
	pyopl.figure()
	pyopl.subplot(1,1,1)
	pyopl.semilogy(arange(len(fhist))/popsize, fhist)
	pyopl.xlabel('generation')
	pyopl.ylabel('f')
	pyopl.title('Progress of differential evolution')
	pyopl.grid()
	