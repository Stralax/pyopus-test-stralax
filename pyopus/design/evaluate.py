"""
.. inheritance-diagram:: pyopus.design.evaluate
    :parts: 1

**Evaluate design (PyOPUS subsystem name: EVAL)**

Evaluates the design for the given values of parameters. 
"""  

from pyopus.evaluator.performance import PerformanceEvaluator
from pyopus.evaluator.auxfunc import paramDict, listParamDesc

__all__ = [ 'Evaluator' ] 

class Evaluator(object):
	def __init__(self, heads, analyses, measures, debug=0):
		"""
		For details on the input structures see :mod:`pyopus.evaluate.performance`
		
		The *measures* structure is a dictionary with measure name for key and 
		dictionary as value. The dictionary has the following members:
		
		* ``analysis``  - analysis from whose results the measure is evaluated
		  if set to ``None`` the measure is evaluated from other previously 
		  evaluated measures. 
		* ``expression``  - expression for evaluating the measure 
		  (see :mod:`pyopus.evaluator.performance` for details)
		* ``script`` - script for evaluating the measure 
		  (see :mod:`pyopus.evaluator.performance` for details)
		* ``depends`` - an optional list of measures or (measure,corner) pairs
		  this measures depends on
		* ``lower`` - lower bound (optional)
		* ``upper`` - upper bound (optional)
		"""
		self.heads=heads
		self.analyses=analyses
		self.measures=measures
		self.debug=debug 
		
		# Construct a list of measures
		self.measuresInternal={}
		for key, value in self.measures.iteritems():
			meas={
				'analysis': value['analysis'], 
			}
			if 'expression' in value:
				meas['expression']=value['expression']
			if 'script' in value:
				meas['script']=value['script']
			if 'depends' in value:
				meas['depends']=value['depends']
			
			meas['corners']=['evl']
			
			self.measuresInternal[key]=meas
		
		# Construct a list of corners
		self.corners={
			'evl': {
				'modules': [], 
				'params': {}, 
			}
		}
		
		# Construct a performance evaluator
		self.pe=PerformanceEvaluator(heads, analyses, self.corners, self.measuresInternal, self.debug)
		
	def __call__(self, parameters):
		"""
		*parameters* is a dictionary with parameter names as keys and
		
		* parameter values as values or
		* a dictionaries with parameter descriptions as values. In 
		  this case the ``init`` member of the dictionary is used as 
		  the parameter value. 
		
		*parameters* can be a list of dictionaries describing 
		parameters. In this case parameters are merged from these 
		dictionaries with later values taking precedence over 
		earlier values. 
		
		Returns a dictionary with measure names as keys and measure 
		values as values. 
		"""
		
		# Collect parameters
		if type(parameters) is tuple or type(parameters) is list:
			srcList=parameters
		else:
			srcList=[parameters]
		
		paramVals={}
		for subList in srcList:
			nameList=subList.keys()
			if len(nameList)>0 and type(subList[nameList[0]]) is dict:
				# Parameter given by dictionary
				pd=paramDict(
					listParamDesc(subList, nameList, 'init'), 
					nameList
				)	
			else:
				# Parameter given by value 
				pd=subList
			# Update parameter dictionary
			paramVals.update(pd)
		
		# Call evaluator
		res=self.pe(paramVals)
		
		# Output structure
		self.results={}
		for measureName in self.measures.keys():
			self.results[measureName]=self.pe.results[measureName]['evl']
		
		# Clean up temporary files
		self.pe.finalize()
		
		return self.results

	def formatResults(self, outputOrder=None, nMeasureName=10, nResult=12, nPrec=3):
		"""
		Formats the results as a string. If lower and/or upper bound is given 
		also prints whether the bounds are violated. 
		
		*outputOrder* (if given) specifies the order in which the performance 
		measures are listed. 
		
		*nMeasureName* specifies the formatting width for the performance 
		measure name. 
		
		*nResult* and *nPrec* specify the formatting width and the number of 
		significant digits for the performance measure value. 
		"""
		if outputOrder is None:
			measureNames=self.measures.keys()
		else:
			measureNames=outputOrder
		
		str=''
		for measureName in measureNames:
			val=self.pe.results[measureName]['evl']
			if 'lower' in self.measures[measureName]:
				loStr="%*.*e" % (nResult, nPrec, self.measures[measureName]['lower'])
			else:
				loStr="%*s" % (nResult, "")
			if 'upper' in self.measures[measureName]:
				hiStr="%*.*e" % (nResult, nPrec, self.measures[measureName]['upper'])
			else:
				hiStr="%*s" % (nResult, "")
			
			if val is None:
				str+="%*s: %*s" % (nMeasureName, measureName, nResult, "FAILED\n")
			else:
				lo=False
				hi=False
				if (
					'lower' in self.measures[measureName] and
					val<self.measures[measureName]['lower']
				):
					lo=True
				if (
					'upper' in self.measures[measureName] and
					val>self.measures[measureName]['upper']
				):
					hi=True	
				if lo:
					status="VIOLATES lower"
				elif hi:
					status="VIOLATES upper"
				elif lo and hi:
					status="VIOLATES lower and upper"
				else:
					status="OK"
				str+="%*s: %*.*e : %s\n" % (nMeasureName, measureName, nResult, nPrec, val, status)
		
		return str
	