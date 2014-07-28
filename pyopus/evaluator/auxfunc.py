# Miscellaneous tools for setting up problems - deprecated

from ..misc.debug import DbgMsgOut, DbgMsg
from numpy import array, ndarray

__all__ = [ 'reduceDictionary', 'reduceMeasures',
	   'dictParamDesc', 'listParamDesc', 'paramList', 'paramDict', ]

import pdb

# Returns reduced dictionary with references to original dictionary entries
def reduceDictionary(keys, d):
	dnew={}
	
	for key in keys:
		dnew[key]=d[key]
	
	return dnew

# Returns reduced measure list with fixed dependencies
def reduceMeasures(measureList, measures):
	# Empty result
	result={}
	# First copy all measures in measureList
	for measureName in measureList:
		result[measureName]=measures[measureName]
	
	# Now check dependencies
	for measureName in measureList:
		# Get measure
		measure=measures[measureName]
		
		# Measures with an analysis, ignore depends
		if 'analysis' in measure:
			if measure['analysis'] is not None:
				continue
		
		# Does it have a depends list
		if 'depends' in measure:
			# Yes, scan list
			for depend in measure['depends']:
				if type(depend) is str:
					# String dependency, depends on all corners of a dependent measure
					dependsOnMeasures=[depend]
					dependsOnCorners=measure['corners']
				else:
					# List or tuple dependency (pairs of the form (measures, corners))
					dependsOnMeasures=depend[0]
					dependsOnCorners=depend[1]
				
				# If dependendcy is a string, change it to a list
				if type(dependsOnMeasures) is str:
					dependsOnMeasures=[dependsOnMeasures]
				if type(dependsOnCorners) is str:
					dependsOnCorners=[dependsOnCorners]
				
				# Handle all (measure, corner) pairs
				for depMeasureName in dependsOnMeasures: 
					# Dependency may not be a measure with no analysis
					if 'analysis' not in measures[depMeasureName]:
						raise Exception, DbgMsgOut("MI", "Dependent measures can't depend on dependent measures.")
					if measures[depMeasureName]['analysis'] is None:
						raise Exception, DbgMsgOut("MI", "Dependent measures can't depend on dependent measures.")
						
					# Add dependency 
					if depMeasureName not in result:
						result[depMeasureName]=measures[depMeasureName]
					for depCornerName in dependsOnCorners:
						# Add corners
						if depCornerName not in result[depMeasureName]['corners']:
							result[depMeasureName]['corners'].append(depCornerName)

	return result
	
def listParamDesc(inputDict, nameList, propName=None, indices=None):
	"""
	Processes parameter definition dictionary and produces ordered 
	property value lists. 
	
	A parameter definition dictionary has entries with parameter 
	names for keys and property dictionaries for values. A property 
	dictionary has property names for keys and stores peroperty values.
	
	*nameList* is the list of parameter names used in vectorization. 
	
	Returns a list of ordered parameter names, and a dictionary with 
	property names for keys and property value vectors for values. 
	The order of values in the property value vectors corresponds to \
	the ordered parameter names. 
	
	If some property is not given for a parameter the corresponding 
	entry in the property value is is set to ``None``. 
	
	If *propname* is given a single list is returned corresponding to 
	the specified property. 
	
	If *indices* is given, only the parameters with specified indices 
	are included in the output. 
	"""
	if indices is None:
		ndx=range(len(nameList))
	else:
		ndx=indices
		
	if propName is not None:
		output=[]
		for ii in ndx:
			name=nameList[ii]
			output.append(inputDict[name][propName])
		
		return output
	else:
		# Prepare set of property names
		propSet=set([])
		for key, value in inputDict.iteritems():
			propSet=propSet.union(set(value.keys()))
		
		# Prepare output dictionary
		output={}
		for key in propSet:
			output[key]=[]
			
		# Extract entries from dictionary
		for ii in ndx:
			name=nameList[ii]
			for prop in propSet:
				if prop in inputDict[name]:
					output[prop].append(inputDict[name][prop])
				else:
					output[prop].append(None)
		
		return output

def dictParamDesc(inputList, nameList, indices=None):
	"""
	Processes property value lists stored in a dictionary with property 
	name for key. Returns a parameter definition dictionary with parameter 
	name for key and a property dictionary corresponding to a parameter for 
	value. 
	
	*nameList* is a list of parameter names corresponding to individual 
	propeerty list positions. 
	
	If *indices* is given only the parameters with specified indices 
	are included in the output. 
	
	If property value is ``None`` it is not put into the corresponding 
	parameter's dictionary. 
	"""
	if indices is None:
		ndx=range(len(nameList))
	else:
		ndx=indices
		
	output={}
	for ii in ndx:
		name=nameList[ii]
		output[name]={}
		for prop,propList in vectParamDesc.iteritems():
			val=propList[ii]
			if val is not None:
				output[name][prop]=val 
	
	return output

def paramList(inputDict, nameList, indices=None):
	"""
	Coverts a dictionary of values into a vector of values. *nameList* 
	is a list of keys specifying the order of values. 
	
	If *indices* is given only the parameters with specified indices 
	are included in the output. 
	"""
	if indices is None:
		ndx=range(len(nameList))
	else:
		ndx=indices
		
	output=[]
	
	for ii in ndx:
		name=nameList[ii]
		output.append(inputDict[name])
	
	return output

def paramDict(inputList, nameList, indices=None):
	"""
	Converts a list of parameter values into a dictionary. *nameList* 
	specifies the keys corresponding to values in the list. 
	
	If *indices* is given only the parameters with specified indices 
	are included in the output. 
	"""
	if indices is None:
		ndx=range(len(nameList))
	else:
		ndx=indices
		
	output={}
	for ii in ndx: 
		name=nameList[ii]
		output[name]=inputList[ii]
	
	return output

