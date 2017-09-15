# -*- coding: UTF-8 -*-
"""
Outputs a Spice Opus netlist from data imported from a kicad XML netlist. 

Make sure pyopus.lib and pyopus.dcm are installed. Add pyopus to your  
libraries list by selecting Preferences/Component Libraries in the 
Eeschema menu and clicking Add. This will add the pyopus symbols to 
the list of libraries so that you can use them in the schematic editor. 
"""

import re
from .kicadsocfg import *
from pyopus.netlister import PyNetlisterError

__all__ = [ "spiceOutput" ]


numberPat=re.compile("^[0-9]+$")
badCharsPat=re.compile("[^a-z0-9_]")
nodeCharsPat=re.compile("^[a-z0-9_]+$")
nodePat=re.compile("^(([a-z_][0-9a-z_]*)|([1-9][0-9]*)|0)$")
instPat=re.compile("^([a-z_][0-9a-z_]*)$")
paramPat=re.compile("^([a-z_][0-9a-z_]*)$")
modelPat=re.compile("^([a-z_][0-9a-z_]*)$")

macroPat=re.compile(r"#([A-Z_][A-Z0-9_]*)\(([A-Za-z0-9_ ]*)\)")

def macroText(errorTemplate, seq, mCommand, mArgs, dm, compName, comp, specials):
	# Split arguments
	args=mArgs.split(" ") if len(mArgs)>0 else []
	
	# Get fields
	fields=comp["fields"] if "fields" in comp else {}
	
	if mCommand=="REF":
		return compName
	elif mCommand=="PINS":
		if len(args)==0:
			if "PinMap" in fields:
				try:
					order=[int(pinstr) for pinstr in fields["PinMap"]]
				except:
					raise PyNetlisterError(
						"%s, macro %d, argument %d: PinMap attribute has an invalid value." %
						(errorTemplate, seq+1, ii+1)
					)
			elif "PinMap" in dm:
				order=dm["PinMap"]
			else:
				order=sorted(list(comp["slots"].keys()))
		else:
			order=[]
			for ii in range(len(args)):
				arg=args[ii]
				try:
					jj=int(arg)
				except:
					raise PyNetlisterError(
						"%s, macro %d, argument %d: Cannot convert argument to integer" %
						(errorTemplate, seq+1, ii+1)
					)
				order.append(jj)
				
		nets=[]
		for ii in order:
			try:
				nets.append(comp["slots"][ii])
			except:
				raise PyNetlisterError(
					"(%s, macro %d: Bad pin number %d." %
					(errorTemplate, seq+1, ii)
				)
			
		return " ".join(nets)
	elif mCommand=="MODEL":
		if comp["modelName"] is not None:
			return comp["modelName"]
		else:
			raise PyNetlisterError("%s, macro %d: No model is defined for this instance." %
				(errorTemplate, seq+1)
			)
	elif mCommand=="PV":
		if len(args)!=1:
			raise PyNetlisterError(
				"%s, macro %d: Macro requires one argument." %
				(errorTemplate, seq+1)
			)
		
		parName=args[0]
		
		if parName not in fields:
			return ""
		
		pv=fields[parName]
		
		# Treat "-" value as boolean parameter set to True
		if pv=="-":
			return parName
		else:
			return str(pv)
	elif mCommand=="PNV":
		if len(args)>1:
			raise PyNetlisterError(
				"%s, macro %d: Macro can have at most one argument." %
				(errorTemplate, seq+1)
			)
		
		if len(args)==1:
			parNames=args
		else:
			parNames=comp["parameters"]
			
		txtList=[]
		for parName in parNames:
			if parName not in fields:
				continue
			
			pv=fields[parName]
			
			# Treat "-" value as boolean parameter set to True
			if pv=="-":
				txtList.append(parName)
			else:
				txtList.append(parName+"="+str(pv))
		
		return " ".join(txtList)
	else:
		raise PyNetlisterError(
			"%s, macro %d: Unknown macro %s." %
			(errorTemplate, seq+1, mCommand)
		)
		
def substituteMacros(txt, errorTemplate, dm, compName, comp, specials):
	out=""
	pos=0
	
	copyTo=0
	seq=0
	while True:
		m=macroPat.search(txt, pos)
		
		if m is not None:
			# Copy text before macro
			out+=txt[pos:m.start()]
			
			# Handle macro
			mCommand=m.group(1)
			mArgs=m.group(2)
			expTxt=macroText(errorTemplate, seq, mCommand, mArgs, dm, compName, comp, specials)
			out+=expTxt
			
			pos=m.end()
			seq+=1
		else:
			# Copy the rest and stop
			out+=txt[pos:]
			break
	return out

def clearInvalidNodeChars(txt):
	txt=txt.lower()
	
def nameNets(nets):
	netMap={}
	conflictMap={}
	renamePattern=re.compile(config["RenameNetPattern"])
	groundNets=set(config["GroundNets"])
	ndx=1
	for name in nets.keys():
		# Check if it is a ground node
		if name in groundNets:
			name2="0"
			netMap[name]=name2
			continue
		
		# Lowercase
		name2=name.lower()
		
		if renamePattern.search(name):
			# Generated net (matches RenamedNetPatter)
			if config["EnumerateNets"]:
				if config["NetNumbers"] is not None:
					name2="%s%0*d" % (config["NetPrefix"], config["NetNumbers"], ndx)
				else:
					name2="%s%d" % (config["NetPrefix"], ndx)
				ndx+=1
			else:
				# Translate +- to pn
				name2=name2.replace("+", "p")
				name2=name2.replace("-", "n")
				
				# Replace bad characters
				name2=badCharsPat.sub("_", name2)
		else:
			# Strip leading slash, 
			if name2[0]=="/":
				name2=name2[1:]
				
			# Convert slashes to underscores
			name2=name2.replace("/", "_")
			
			# Translate +- to pn
			name2=name2.replace("+", "p")
			name2=name2.replace("-", "n")
			
			# Replace bad characters
			name2=badCharsPat.sub("_", name2)
			
		if not nodeCharsPat.search(name2):
			# Bad chars found
			raise PyNetlisterError("Net name '"+name2+"' is not valid.")
		
		if not nodePat.search(name2):
			# No bad chars, but needs a leading underscore
			name2="_"+name2
			
		netMap[name]=name2
		
		if name2 in conflictMap:
			raise PyNetlisterError("Node name conflict at translated node '"+name2+"'. Check nodes '"+conflictMap[name2]+"' and '"+name2+"'.")
		
		conflictMap[name2]=name
		
	return netMap

def dumpParameter(name, value):
	if value is True:
		return name
	elif value is False:
		return ""
	else:
		return "%s=%s" % (name, value)

def scanComponents(data, netMap):
	skipComponents=set(config["Components"])
	# Scan components, prepare slots for nets
	comps={}
	for name, desc in data["components"].items():
		libsource=desc["libsource"]
		fields=desc["fields"] if "fields" in desc else {}
		
		# Special devices are handled separately
		if (libsource[0]==config["SymbolLib"] and libsource[1] in skipComponents):
			continue
			
		# Lowercase name
		name1=name.lower()
		
		# Find in devMap
		if libsource in devMap:
			dm=devMap[libsource]
		else:
			# Default device map
			dm=devMap[None,None]
		
		# Check name validity (lowercase name), report error with original name
		if not instPat.search(name1):
			raise PyNetlisterError("Component name '"+name+"' is not valid.") 
		
		# Check first character of name
		if "NamePrefix" in fields:
			pfx=fields["NamePrefix"].lower()
		elif "NamePrefix" in dm:
			pfx=dm["NamePrefix"].lower()
		else:
			pfx=None
		if pfx is not None and name1[0].lower()!=pfx:
			# Prepend letter
			name1=pfx+name1
		
		comps[name]={
			"name": name1, 
			"slots": {}, 
			"libsource": libsource, 
			"modelName": None, 
			"fields": desc["fields"] if "fields" in desc else {}
		}
		
		# Handle value as model
		if "ValueIsModel" in fields:
			valueismodel=fields["ValueIsModel"]
		elif "ValueIsModel" in dm:
			valueismodel=dm["ValueIsModel"]
		else:
			valueismodel=False
		if valueismodel and "value" in desc:
			comps[name]["modelName"]=desc["value"]
		
		# Parameters field
		if "Parameters" in fields:
			parameters=fields["Parameters"].split(" ")
		elif "Parameters" in dm:
			parameters=dm["Parameters"]
		else:
			parameters=[]
		
		# Handle fields
		params={}
		ptmp=set(parameters)
		for fieldName, fieldValue in fields.items():
			# Handle Model field (SPICE model override)
			if fieldName=="Model":
				comps[name]["modelName"]=fieldValue
			
		
		# Handle value as parameter
		if "ValueParameter" in fields:
			valuepar=fields["ValueParameter"]
		elif "ValueParameter" in dm:
			valuepar=dm["ValueParameter"]
		else:
			valuepar=None
		print(name, valuepar)
		# Add value as a new field named valuepar
		if valuepar is not None and "value" in desc:
			# Get value
			fields[valuepar]=desc["value"]
		
		# List of allowed parameter names
		comps[name]["parameters"]=parameters
		
		
	# Scan nets, connect pins
	for name, desc in data["nets"].items():
		# SPICE net name
		netName=netMap[name]
		
		for comp, pinnum in desc["pins"]:
			comps[comp]["slots"][pinnum]=netName
	
	# Group components by sheets
	compList={}
	for sheet in data["design"]["sheetOrder"]:
		compList[sheet]=[]
	
	for compName in data["componentOrder"]:
		# For specials
		if compName not in comps:
			continue
		
		desc=comps[compName]
		sheetpath=data["components"][compName]["sheetpath"]["names"]
		
		compList[sheetpath].append(compName)
	
	return compList, comps

def scanSpecials(data):
	skipComponents=set(config["Components"])
	specials={
		'includeTop': [], 
		'includeBottom': [], 
		'include': {}, 
		
		'paramTop': [], 
		'param': {}, 
		
		'subckt': None, 
		
		'subcktParamTop': [], 
		'subcktParam': {}, 
		
		'modelTop': [], 
		'model': {}, 
		
		'suppressEnd': False, 
	}
	
	for name, desc in data["components"].items():
		libsource=desc["libsource"]
		
		if (libsource[0]!=config["SymbolLib"] or libsource[1] not in skipComponents):
			continue
		
		# Extract number
		if name[0]!="a" and name[0]!="A":
			raise PyNetlisterError("Bad directive refdes (should start with 'A').")
		if not numberPat.search(name[1:]):
			raise PyNetlisterError("Bad directive refdes. 'A' should be followed by a number.")
		refnum=int(name[1:])
		
		# Extract position
		fields=desc["fields"] if "fields" in desc else {}
		positionTop=False
		if "Position" in fields:
			if fields["Position"]=='top':
				positionTop=True
			elif fields["Position"]=='bottom':
				positionTop=False
			else:
				raise PyNetlisterError("Position attribute should be 'top' or 'bottom'.")
		
		# Handle directive
		if libsource[1] in ["INCLUDE", "LIB"]:
			refnumList=specials["includeTop"] if positionTop else specials["includeBottom"]
			refnumList.append(refnum)
			if libsource[1]=="INCLUDE":
				specials["include"][refnum]=fields["Filename"]
			else:
				specials["include"][refnum]=(fields["Filename"], fields["Section"])
		elif libsource[1]=="MODEL": 
			specials["modelTop"].append(refnum)
			
			mname=fields["Name"].lower()
			if not modelPat.search(mname):
				raise PyNetlisterError("Model name '"+mname+"' is not valid.") 
			
			# NPN PNP NJF PJF NMT PMT NMOS PMOS SW CSW R C D LTRA URC
			mtype=fields["Type"].lower()
			
			mdef=fields["Specification"].lower()
			
			specials["model"][refnum]=(mname, mtype, mdef)
		elif libsource[1]=="PARAM": 
			specials["paramTop"].append(refnum)
			
			pname=fields["Name"]
			if not paramPat.search(pname):
				raise PyNetlisterError("Parameter name '"+pname+"' is not valid.") 
			
			specials["param"][refnum]=(pname, fields["Expression"])
		elif libsource[1]=="SUBCKT_PARAM": 
			specials["subcktParamTop"].append(refnum)
			
			pname=fields["Name"]
			if not paramPat.search(pname):
				raise PyNetlisterError("Subcircuit parameter name '"+pname+"' is not valid.") 
			defval=fields["Default"] if "Default" in fields and len(fields["Default"])>0 else None
			
			specials["subcktParam"][refnum]=(pname, defval)
		elif libsource[1]=="SUBCKT": 
			if specials["subckt"] is not None:
				raise PyNetlisterError("There can be only one SUBCKT directive per hierarchy.") 
			
			sname=fields["Name"]
			if not modelPat.search(sname):
				raise PyNetlisterError("Subcircuit name '"+sname+"' is not valid.") 
			specials["subckt"]=(sname, fields["Pins"])
		elif libsource[1]=="SUPPRESS_END": 
			specials["suppressEnd"]=True
		
	# Sort by refdes number
	specials["includeTop"].sort()
	specials["modelTop"].sort()
	specials["includeBottom"].sort()
	specials["paramTop"].sort()
	specials["subcktParamTop"].sort()
	
	return specials

def dump(data, compList, comps, specials):
	txt=""
	
	# Dump include/lib top
	for refnum in specials["includeTop"]:
		inc=specials["include"][refnum]
		if type(inc) is tuple:
			txt+=".lib '"+inc[0]+"' "+inc[1]+"\n"
		else:
			txt+=".include "+inc+"\n"
	if len(specials["includeTop"])>0:
		txt+="\n"
	
	# Dump subckt head
	if specials["subckt"] is not None:
		sub=specials["subckt"]
		txt+=".subckt "+sub[0]+" "+sub[1]
		
		# Dump parameters
		subpar=specials["subcktParamTop"]
		if len(subpar)>0:
			txt+="\n+ param: "
			txt+=" ".join(
				[
					specials["subcktParam"][num][0]+
					(
						("="+specials["subcktParam"][num][1])
						if specials["subcktParam"][num][1] is not None
						else ""
					)
					for num in subpar
				]
			)
		txt+="\n"
	txt+="\n"
	
	# Dump params
	for num in specials["paramTop"]:
		par=specials["param"][num]
		txt+=".param "+par[0]+"="+par[1]+"\n"
	if len(specials["paramTop"])>0:
		txt+="\n"
		
	# Dump models
	for num in specials["modelTop"]:
		par=specials["model"][num]
		txt+=".model "+par[0]+" "+par[1]+" ("+par[2]+")\n"
	if len(specials["modelTop"])>0:
		txt+="\n"
	
	# Dump components
	for sheetName in data["design"]["sheetOrder"]:
		txt+="* Sheet: "+sheetName+"\n"
		for compName in compList[sheetName]:
			desc=comps[compName]
			fields=desc["fields"] if "fields" in desc else {}
			
			# Get libsource
			libsource=desc["libsource"]
			
			# Use default devMap entry if exact match is not found
			dm=devMap[libsource] if libsource in devMap else devMap[None,None]
			
			# Build error template
			if libsource in devMap:
				errorTemplate="(%s,%s):%s" % (libsource[0], libsource[1], compName)
			else:
				errorTemplate="(%s,%s):%s, using default devMap" % (libsource[0], libsource[1], compName)
				
			if "OutPattern" in fields: 
				pattern=fields["OutPattern"]
			elif "OutPattern" in dm:
				pattern=dm["OutPattern"]
			else:
				raise PyNetlisterError(
					"%s: OutPattern is not defined." % (errorTemplate)
				)
			txt+=substituteMacros(pattern, errorTemplate, dm, compName, desc, specials)+"\n"
		txt+="\n"
		
	# Dump subckt tail
	if specials["subckt"] is not None:
		txt+=".ends\n\n"
	
	# Dump include/lib bottom
	for refnum in specials["includeBottom"]:
		inc=specials["include"][refnum]
		if type(inc) is tuple:
			txt+=".lib '"+inc[0]+"' "+inc[1]+"\n"
		else:
			txt+=".include "+inc+"\n"
	if len(specials["includeBottom"])>0:
		txt+="\n"
	
	return txt
		
	
def spiceOutput(data):
	"""
	returns a string representing the Spice Opus netlist generated from 
	the data structure read from a KiCAD XML netlist. 
	"""
	# Generate nice names for nets
	netMap=nameNets(data["nets"])
	
	# Go through all devices
	compList, comps = scanComponents(data, netMap)
	
	# Scan specials
	specials=scanSpecials(data)
	
	# Prefix
	txt=(
		"* Date  : "+data["design"]["date"]+"\n"+
		"* Tool  : "+data["design"]["tool"]+"\n"+
		"* Source: "+data["design"]["source"]+"\n"+
		"*********\n\n"
	)
	
	# Dump
	txt+=dump(data, compList, comps, specials)
	
	# Suffix (.end)
	if not (config["SuppressEnd"] or specials["suppressEnd"] or specials["subckt"] is not None):
		txt+=".end\n"
	
	return txt
	

if __name__=="__main__":
	from kicadxml import readKicadXML
	import sys
	
	filename=sys.argv[1]
	
	data=readKicadXML(filename)
	txt=spiceOutput(data)
	
	print(txt)
