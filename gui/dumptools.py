import ast, string, re, traceback, sys

class QPDumpError(Exception):
	def __init__(self, message, *args):
		self.message=message
		super(QPDumpError, self).__init__(message, *args)

	
def isBoolean(txt):
	if txt =='True' or txt=='False':
		return True
	else:
		return False

def isNumber(txt):
	# Starts with a digit
	if txt[0]>='0' and txt[0]<='9':
		return True
	# Starts with a dot followed by a digit
	elif txt[0]=='.' and txt[1]>='0' and txt[1]<='9':
		return True
	else:
		return False

def isPythonExpression(txt):
	if txt[0]=='#':
		return True
	else:
		return False
	
def isList(txt):
	# Contains a space, tab, or cr/lf
	return any(c.isspace() for c in txt)
	
def readNumeric(txt):
	try:
		return ast.literal_eval(txt)
	except:
		raise QPDumpError("Failed to evaluate numeric literal.")

def readList(txt):
	ret=[]
	# Split at whitespace, drop empty strings
	ii=1
	for token in txt.split():
		if isNumber(token) or isBoolean(token):
			# Number 
			try:
				val=readNumeric(token)
			except Exception as e:
				raise QPDumpError("Error at list member "+str(ii)+":\n"+e.message)
				
			ret.append(val)
			ii+=1
		else:
			# String
			ret.append(token)
	
	return ret

reIdentifier=re.compile(r"^[^\d\W]\w*\Z")
	
def validateIdentifier(txt):
	return re.match(reIdentifier, txt)

	
indentStr="  "

# parameters
#   1) #literal string representing a Python expression
#   2) space separated list of items 3)-6)
#   3) 1e-5
#   4) 11
#   5) True/False
#   6) string_without_whitespace

# Compile expression
def compileCode(txt, name, isEval=True):
	try:
		return compile(txt, name, "eval" if isEval else "exec")
	except Exception, e:
		exc_type, exc_value, exc_traceback = sys.exc_info()
		tback="".join(traceback.format_exception(exc_type, exc_value, exc_traceback, 0))
		raise QPDumpError(e.message+"\n"+tback)

# Extract value
def extractValue(name, valstr, localsDict={}):
	if isPythonExpression(valstr):
		formatted=valstr[1:]
		c=compileCode(formatted, name+" expression", True)
		return eval(c, globals(), localsDict)
	elif isList(valstr):
		return readList(valstr)
	elif isNumber(valstr) or isBoolean(valstr):
		return readNumeric(valstr)
	else:
		# literal string
		return valstr

# Process parameter, option, setting, and variable values
def processParams(paramTab, item, ilevel=0):
	ii=0
	names=[]
	txt=''
	for row in paramTab:
		name=row[0]
		if not validateIdentifier(name):
			raise QPDumpError(item+" name '"+name+"' is not valid. See row "+str(ii+1)+".")
		if name in names:
			jj=names.index(name)
			raise QPDumpError(item+" '"+name+"' redefined. See rows "+str(jj+1)+" and "+str(ii+1)+".")
		
		names.append(name)
		
		# Extract value
		valstr=row[1]
		
		try:
			if isPythonExpression(valstr):
				formatted=valstr[1:]
				c=compileCode(formatted, name+" expression", isEval=True)
			elif isList(valstr):
				formatted=repr(readList(valstr))
			elif isNumber(valstr) or isBoolean(valstr):
				formatted=repr(readNumeric(valstr))
			else:
				# literal string
				formatted=repr(valstr)
		except Exception as e:
			raise QPDumpError(item+" parse failed for '"+name+"' (row "+str(ii)+"):\n"+e.message)
		
		txt+=(indentStr*ilevel)+"'"+name+"': "+formatted+", \n"
		
		ii+=1
	
	return txt

# Process modules
def processModules(modulesTab, ilevel=0):
	ii=0
	names=[]
	txt=''
	for row in modulesTab:
		name=row[0]
		if not validateIdentifier(name):
			raise QPDumpError("Input module name '"+name+"' is not valid. See row "+str(ii+1)+" in input files table.")
		if name in names:
			jj=names.index(name)
			raise QPDumpError("Input module '"+name+"' redefined. See rows "+str(jj+1)+" and "+str(ii+1)+" in input files table.")
		
		names.append(name)
		
		# Dump it
		txt+=(indentStr*ilevel)+"'"+name+"': { 'file': '"+row[1]+"'"
		if len(row)>2 and len(row[2])>0:
			txt+=", 'section': '"+row[2]+"'"
		txt+=" },\n"
		
		
	
	return txt

def dumpHeads(headsTab, ilevel=0):
	txt=(indentStr*ilevel)+'heads= {\n'
	ilevel+=1
	
	names=[]
	for ii in range(len(headsTab)):
		h=headsTab[ii]
		name=h[0]
		try:
			if not validateIdentifier(name):
				raise QPDumpError("Simulator setup name '"+name+"' is not valid. See row "+str(ii+1)+" in simulator setups.")
			
			if name in names:
				jj=names.index(name)
				raise QPDumpError("Simulator setup '"+name+"' defined twice. See rows "+str(jj+1)+" and "+str(ii+1)+" in simulator setups.")
			
			names.append(name)
			
			# OK, start building a head
			txt+=(indentStr*ilevel)+"'"+name+"': {\n"
			ilevel+=1
			
			# Simulator
			txt+=(indentStr*ilevel)+"'simulator': '"+h[1]['simulator']+"', \n"
			
			# Settings
			txt+=(indentStr*ilevel)+"'settings': {\n"
			ilevel+=1
			txt+=processParams(h[1]['settings'], "Setting", ilevel)
			ilevel-=1
			txt+=(indentStr*ilevel)+"},\n"
			
			# Options
			txt+=(indentStr*ilevel)+"'options': {\n"
			ilevel+=1
			txt+=processParams(h[1]['options'], "Option", ilevel)
			ilevel-=1
			txt+=(indentStr*ilevel)+"},\n"
			
			# Params
			txt+=(indentStr*ilevel)+"'params': {\n"
			ilevel+=1
			txt+=processParams(h[1]['params'], "Parameter", ilevel)
			ilevel-=1
			txt+=(indentStr*ilevel)+"},\n"
			
			# Modules
			txt+=(indentStr*ilevel)+"'moddefs': {\n"
			ilevel+=1
			txt+=processModules(h[1]['moddefs'], ilevel)
			ilevel-=1
			txt+=(indentStr*ilevel)+"},\n"
			
			# End building a head
			ilevel-=1
			txt+=(indentStr*ilevel)+"}, \n"
			ii+=1
		except Exception as e:
			raise QPDumpError("In simulator definition '"+name+"': "+e.message)
	
	ilevel-=1
	txt+=(indentStr*ilevel)+"}\n"
	return txt

def dumpVariables(varsTab, ilevel=0):
	txt=(indentStr*ilevel)+'variables= {\n'
	ilevel+=1
	
	try:
		txt+=processParams(varsTab, "Variable", ilevel)
	except Exception as e:
		raise QPDumpError("In variables definition: "+e.message)
	
	ilevel-=1
	txt+=(indentStr*ilevel)+"}\n"
	return txt

def getVariables(varsTab):
	varDict={}
	for var in varsTab:
		name, valtxt = var
		try:
			varDict[name]=extractValue(name, valtxt)
		except Exception, e:
			raise QPDumpError("Error evaluating variable '"+name+"': "+e.message)
	
	return varDict

def dumpAnalyses(description, ilevel=0):
	analysesTab=description['analyses']
	
	# Collect head names, build index map
	headsSet=set([h[0] for h in description['heads']])
	headIndexMap={}
	for ii in range(len(description['heads'])):
		h=description['heads'][ii]
		headIndexMap[h[0]]=ii
	txt=(indentStr*ilevel)+'analyses= {\n'
	ilevel+=1
	
	names=[]
	for ii in range(len(analysesTab)):
		h=analysesTab[ii]
		name=h[0]
		try:
			if not validateIdentifier(name):
				raise QPDumpError("Analysis name '"+name+"' is not valid. See row "+str(ii+1)+" in analyses table.")
			
			if name in names:
				jj=names.index(name)
				raise QPDumpError("Analysis '"+name+"' defined twice. See rows "+str(jj+1)+" and "+str(ii+1)+" in analyses table.")
			
			names.append(name)
			
			# OK, start building an analysis
			txt+=(indentStr*ilevel)+"'"+name+"': {\n"
			ilevel+=1
			
			# Simulator
			if h[1]['head'] not in headsSet:
				raise QPDumpError("Analysis is using an undefined simulator setup '"+h[1]['head']+"'.")
			txt+=(indentStr*ilevel)+"'head': '"+h[1]['head']+"', \n"
			
			# Collect module names
			modulesSet=set([mod[0] for mod in description['heads'][headIndexMap[h[1]['head']]][1]['moddefs']])
			
			# Modules
			txt+=(indentStr*ilevel)+"'modules': [\n"
			ilevel+=1
			for ii in range(len(h[1]['modules'])):
				row=h[1]['modules'][ii]
				if row[0] not in modulesSet:
					raise QPDumpError("Analysis is using an undefined input module '"+row[0]+"' (row "+str(ii+1)+").\nThe input module should be defined in the '"+h[1]['head']+"' simulator setup.")
				txt+=(indentStr*ilevel)+"'"+row[0]+"', \n"
			ilevel-=1
			txt+=(indentStr*ilevel)+"],\n"
			
			# Options
			txt+=(indentStr*ilevel)+"'options': {\n"
			ilevel+=1
			txt+=processParams(h[1]['options'], "Option", ilevel)
			ilevel-=1
			txt+=(indentStr*ilevel)+"},\n"
			
			# Params
			txt+=(indentStr*ilevel)+"'params': {\n"
			ilevel+=1
			txt+=processParams(h[1]['params'], "Parameter", ilevel)
			ilevel-=1
			txt+=(indentStr*ilevel)+"},\n"
			
			# Saves TODO
			
			# Command
			try:
				compileCode(h[1]['command'], name+" command", isEval=True)
			except Exception as e:
				raise QPDumpError(item+" parse failed for '"+name+"' (row "+str(ii)+"):\n"+e.message)
			txt+=(indentStr*ilevel)+"'command': '"+h[1]['command']+"', \n"
			
			# End building an analysis
			ilevel-=1
			txt+=(indentStr*ilevel)+"}, \n"
			ii+=1
			
		except Exception as e:
			raise QPDumpError("In analysis definition '"+name+"': "+e.message)
			
	ilevel-=1
	txt+=(indentStr*ilevel)+"}\n"
	return txt

	
from sampledata import data
from pprint import pprint

try:
	print dumpHeads(data['heads'], 0)
except Exception as e:
	print "Error dumping problem description.\n"+e.message
	sys.exit(0)

try:
	print dumpVariables(data['variables'], 0)
except Exception as e:
	print "Error dumping problem description.\n"+e.message
	sys.exit(0)

try:
	varDict=getVariables(data['variables'])
except Exception as e:
	print "Error dumping problem description.\n"+e.message
	sys.exit(0)

try:
	print dumpAnalyses(data, 0)
except Exception as e:
	print "Error dumping problem description.\n"+e.message
	raise
	sys.exit(0)

print "Evaluated variables dictionary: ", 
pprint(varDict)

