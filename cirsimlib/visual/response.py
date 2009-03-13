from ..optimizer.base import OptReporter
from ..wxmplplot.plotitf import \
	figure, getAllFigures, setFigure, axes, subplot, setAxes, clearAxes, repaintFigure, \
	figureTitle, windowTitle, plot, xlabel, ylabel, title, legend, grid, \
	setXlim, setYlim, setAxesXscale, setAxesYscale, init, setTalkback

import re
import sys

class ResponseVisualizer(object):
	log2minors=[2**(x/12.0)-1 for x in range(12)]
	log10minors=range(10)
	
	def __init__(self, setup, performanceEvaluator, debug=0):
		self.setup=setup
		self.pe=performanceEvaluator
		self.debug=debug
		
		self.plotTags={}
		self.plotAxes={}
		
		self.compiledStyles=[]
		self.tracesOnAxes={}
		self.compiledCornerNames={}
		
		self.compile()
	
	def compile(self):
		# Prepare a list of traces for every (plot, axes) pair
		self.tracesOnAxes={}
		for (graphName, graph) in self.setup['graphs'].iteritems():
			for (axesName, axes) in graph['axes'].iteritems():
				key=(graphName, axesName)
				self.tracesOnAxes[key]=[]
		for (traceName, trace) in self.setup['traces'].iteritems(): 
			graph=trace['graph']
			axes=trace['axes']
			key=(graph, axes)
			if key in self.tracesOnAxes:
				self.tracesOnAxes[key].append(traceName)
			
		# Prepare regexps
		self.compiledStyles=[]
		regexp=[]
		for style in self.setup['styles']:
			# Compile regexps in a pattern
			compiled=[]
			for regexp in style['pattern']:
				compiled.append(re.compile(regexp))
			
			# Replace pattern with compiled pattern
			self.compiledStyles.append({'pattern': compiled, 'style':style['style']})
		
		# Build a list of result indices corresponding to desired corners for every trace
		# Build a list of corner names
		
		# Get the complete list of corners for a particular trace
		self.compiledCornerNames={}
		for (traceName, trace) in self.setup['traces'].iteritems():
			xresult=trace['xresult']
			
			# Get complete set of corner
			if xresult in self.pe.measures:
				allCornerNames=self.pe.measures[xresult]['corners']
			else:
				allCornerNames=[]

			# Get initial set of corner names
			if 'corners' in trace:
				desiredCornerNames=set(trace['corners'])
			else:
				desiredCornerNames=set(allCornerNames)
			
			# Build a list of corner names and indices
			cornerNames=[]
			for cornerName in allCornerNames: 
				if cornerName in desiredCornerNames:
					cornerNames.append(cornerName)
			
			self.compiledCornerNames[traceName]=cornerNames

	def traceStyle(self, traceName, trace, cornerName): 
		graphName=trace['graph']
		axesName=trace['axes']
		
		finalStyle={}
		# Go through all styles
		for style in self.compiledStyles:
			# Compiled patterns
			pattern=style['pattern']
			# Match to trace
			if (pattern[0].match(graphName) and
				pattern[1].match(axesName) and
				pattern[2].match(cornerName) and
				pattern[3].match(traceName)):
				finalStyle.update(style['style'])
		
		# Finally update with trace style
		if 'style' in trace:
			finalStyle.update(trace['style'])
		
		return finalStyle
		
	# For pickling
	def __getstate__(self):
		state=self.__dict__.copy()
		del state['compiledStyles']
		
		return state
	
	# For unpickling
	def __setstate__(self, state):
		self.__dict__.update(state)
		
		self.compile()
	
	def __call__(self, prefixText='', postfixText='', createPlots=True, initalizePlotting=True):
		# Initialize plotting system
		if initalizePlotting:
			init()

		# Are we creating plots?
		if createPlots: 
			# Enable talkback
			setTalkback(True)
		
			# Get all graphs
			taglist=set(getAllFigures())
			
			# Go through all graph names
			graphsToCreate=[]
			for (graphName, graph) in self.setup['graphs'].iteritems():
				# See if it is in the plotTags dictionary
				if graphName not in self.plotTags:
					# Add graph name to the list of graphs to create
					if self.debug:
						print "RV: added missing graph (not in tag list) '"+graphName+"'"
					graphsToCreate.append(graphName)
				elif self.plotTags[graphName] not in taglist:
					# Add graph name to the list of graphs to create
					if self.debug:
						print "RV: added missing graph (not on screen) '"+graphName+"'"
					print "added mising tag", graphName
					graphsToCreate.append(graphName)
			
			# OK, now create graphs and store the tags
			for graphName in graphsToCreate:
				if self.debug:
					print "RV:   adding axes to graph '"+graphName+"'"
				graph=self.setup['graphs'][graphName]
				
				tag=figure(None, **(graph['shape']))
				self.plotTags[graphName]=tag
				
				# Turn off refresh
				repaintFigure(False)

				# Create axes
				axesDict={}
				for (axName, ax) in graph['axes'].iteritems():
					if self.debug:
						print "RV:     '"+axName+"'"
					opt=ax.get('options', {})
					# Handle polar axes
					if ax.get('grid', None)=='polar':
						opt.update(projection='polar')
					
					# Create axes
					if 'rectangle' in ax:
						axesDict[axName]=axes(ax['rectangle'], **opt)
					elif 'subplot' in ax:
						axesDict[axName]=subplot(*(ax['subplot']), **opt)
					else:
						axesDict[axName]=axes(**opt)
					
				# Put axes dict in self.plotAxes
				self.plotAxes[tag]=axesDict

		# Disable talkback, all commands act as a batch script passed to the GUI thread
		setTalkback(False)
		
		# Turn off refresh on all figures
		repaintFigure(False, self.plotTags.values())
		
		# Go through all graphs
		for (graphName, graph) in self.setup['graphs'].iteritems():
			if self.debug:
				print "RV: refreshing graph '"+graphName+"'"
				
			# Activate graph
			tag=self.plotTags[graphName]
			setFigure(tag)
			
			# Go through axes and add data. 
			for (axName, axtag) in self.plotAxes[tag].iteritems(): 
				if self.debug:
					print "RV:   refreshing axes '"+axName+"'"
					
				# Activate axes
				setAxes(axtag)
				
				# Get axes data for graph
				ax=graph['axes'][axName]
				
				# Clear axes
				clearAxes()
				
				# Go through all traces on these axes
				for traceName in self.tracesOnAxes[(graphName, axName)]: 
					if self.debug:
						print "RV:     refreshing trace '"+traceName+"'"
						
					trace=self.setup['traces'][traceName]
					xresult=trace['xresult']
					yresult=trace['yresult']
					
					# Go through all corners
					for cornerName in self.compiledCornerNames[traceName]: 
						if self.debug:
							print "RV:       in corner '"+cornerName+"'"
							
						# Get xresult and yresult
						if xresult in self.pe.results and cornerName in self.pe.results[xresult]: 
							x=self.pe.results[xresult][cornerName]
						else:
							x=None
							
						if yresult in self.pe.results and cornerName in self.pe.results[yresult]: 
							y=self.pe.results[yresult][cornerName]
						else:
							y=None
						
						# Calculate style
						style=self.traceStyle(traceName, trace, cornerName)
						
						# Set name
						style['label']=cornerName+'.'+traceName
						
						# Plot (TODO: handle polar plots correctly, need r, phi from x, y)
						if x is not None and y is not None: 
							plot(x, y, **style)
				
				if self.debug:
					print "RV:   finalizing axes settings for '"+axName+"'"
					
				# Handle log scale
				if ax.get('grid', None)=='polar':
					pass
				else:
					# Rectilinear grid, handle log scale
					
					# x-axis
					xscale=ax.get('xscale', None) 
					kwargs={}
					if xscale is None:
						type='linear'
					else:
						if xscale.get('type', None)=='log':
							type='log'
							
							if 'linthresh' in xscale:
								type='symlog'
								kwargs['linthreshx']=xscale['linthresh']
							
							if 'base' in xscale:
								kwargs['basex']=xscale['base']
							else:
								kwargs['basex']=10
							
							if 'subticks' in xscale:
								kwargs['subsx']=xscale['subticks']
							elif kwargs['basex']==10:
								kwargs['subsx']=self.log10minors
							elif kwargs['basex']==2:
								kwargs['subsx']=self.log2minors
						else:
							type='linear'
					setAxesXscale(type, **kwargs)
					
					# y-axis
					yscale=ax.get('yscale', None) 
					kwargs={}
					if yscale is None:
						type='linear'
					else:
						if yscale.get('type', None)=='log':
							if 'linthresh' in yscale:
								type='symlog'
								kwargs['linthreshy']=yscale['linthresh']
							
							if 'base' in yscale:
								kwargs['basey']=yscale['base']
							else:
								kwargs['basey']=10
							
							if 'subticks' in yscale:
								kwargs['subsy']=yscale['subticks']
							elif kwargs['basey']==10:
								kwargs['subsy']=self.log10minors
							elif kwargs['basey']==2:
								kwargs['subsy']=self.log2minors
						else:
							type='linear'
					setAxesYscale(type, **kwargs)
					
				# Labels, title, legend, grid
				ax=graph['axes'][axName]
				if 'xlabel' in ax:
					xlabel(ax['xlabel'])
				if 'ylabel' in ax:
					ylabel(ax['ylabel'])
				if 'title' in ax:
					title(ax['title'])
				if 'legend' in ax and ax['legend']:
					legend()
				if 'grid' in ax:
					grid(ax['grid'])
					
				# Set axis limits
				if 'xlimits' in ax:
					setXlim(ax['xlimits'])
				if 'ylimits' in ax:
					setYlim(ax['ylimits'])
					
			# TODO: xlimits and ylimits on polar axes
			
			if self.debug:
				print "RV: finalizing graph '"+graphName+"'"
				
			# Set plot and window title
			if len(prefixText)>0:
				prefix=prefixText+' : '
			else:
				prefix=''
			if len(postfixText)>0:
				postfix=' : '+postfixText
			else:
				postfix=''
			if 'title' in graph:
				gt=graph['title']
			else:
				gt=''
			figureTitle(prefix+gt+postfix)
			windowTitle(prefix+graphName+postfix)
			
		# Turn on refresh on all figures simultaneously
		repaintFigure(True, self.plotTags.values())
		
class OptResponseVisualizer(OptReporter):
	def __init__(self, setup, performanceEvaluator, debug=0):
		OptReporter.__init__(self)
		self.pe=performanceEvaluator
		self.visualizer=ResponseVisualizer(setup, performanceEvaluator, debug) 
				
	def __call__(self, x, f, opt, annotation=None):
		# Update best no matter what the annotation is 
		if self.fbest is None or f<self.fbest:
			self.fbest=f
			self.xbest=x
			
			# Write annotation
			if annotation is not None:
				self.pe.results=annotation
				
			# Report (plot)
			if not self.quiet:
				self.visualizer('iter='+str(opt.niter), 'f='+str(f))
		
		# Return annotation
		return self.pe.results
			
		
			
			
			
			
			
			
			
			
			
			
			
			
			
			
			