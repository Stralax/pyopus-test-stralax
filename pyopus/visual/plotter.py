from ..optimizer.base import Reporter

import re
import sys

__all__ = [ 'ResponsePlotter' ] 

		
class ResponsePlotter(Reporter):
	def __init__(self, plotter):
		OptReporter.__init__(self)
		self.plotter=plotter
				
	def __call__(self, x, f, opt, annotation=None):
		# Update best no matter what the annotation is 
		if opt.f is None or opt.niter==opt.bestIter: 
			
			# Write annotation
			if annotation is not None:
				self.plotter.performanceEvaluator().results=annotation
				
			# Report (plot)
			if not self.quiet:
				self.plotter('iter='+str(opt.niter), 'f='+str(f))
		
		# Return annotation
		return self.plotter.performanceEvaluator().results
			
