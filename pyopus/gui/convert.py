from copy import deepcopy
from . import values
from pprint import pprint

__all__ = [ "convertProject" ]

def convertProject(data):
	converted=False
	
	if data['info']['version']=="1.0":
		# Collect analysis names
		names=set()
		for name, anDict in data["analyses"]:
			names.add(name)
		
		# Generate blank analysis name
		if "blank" not in names:
			blankName="blank"
		else:
			ii=0
			while True:
				blankName="blank%d" % ii
				if blankName not in names:
					break
				ii+=1
		
		# Choose first head name
		if len(data["heads"])>0:
			hName=data["heads"][0][0]
		else:
			hName=""
		
		# Add blank analysis
		an=deepcopy(values.blankAnalysis)
		an[0]=blankName
		an[1]["head"]=hName
		data["analyses"].append(
			an
		)
		
		# Convert measure definitions (None -> blank analysis)
		for name, measDict in data["measures"]:
			if len(measDict["analysis"].strip())<1:
				measDict["analysis"]=blankName
		
		# Change version to 2.0
		data['info']['version']="1.1"
		
		# Finished this step of conversion
		converted=True
		
	if data['info']['version']=="1.1":
		return "OK", converted
	
	return ("Conversion from format %s failed." % (data['info']['version'])), converted
	
	
