from .dumptools import *

__all__ = [ 'dumpPostprocessing' ]


def dumpMeasures(measuresData):
	names=[]
	nameIndices={}
	isDependent=[]
	for ii in range(len(measuresData)):
		name=measuresData[ii][0].strip()
		if name in nameIndices:
			jj=nameIndices[name]
			raise QPDumpError("Postprocessing measure defined twice. First definition is in row "+str(jj+1)+".")
			
		names.append(name)
		nameIndices[name]=ii
		isDependent.append(len(measuresData[ii][1]['analysis'].strip())<1)
	
	mStruct={}
	for ii in range(len(measuresData)):
		m=measuresData[ii]
		name=m[0].strip()
		
		m1={}
		
		try:
			if not validateIdentifier(name):
				raise QPDumpError("Measure name '"+name+"' is not valid.")
			
			# Lower
			m1['lower']=None
			if len(m[1]['lower'].strip())>0:
				try:
					lo=int(readNumeric(m[1]['lower']))
				except Exception as e:
					raise QPDumpError("Lower bound for measure '"+name+"' is not a number. \n"+str(e))
				m1['lower']=lo
			else:
				lo=None
				
			# Upper
			m1['upper']=None
			if len(m[1]['upper'].strip())>0:
				try:
					hi=int(readNumeric(m[1]['upper']))
				except Exception as e:
					raise QPDumpError("Upper bound for measure '"+name+"' is not a number. \n"+str(e))
				m1['upper']=hi
			else:
				hi=None
			# Norm
			m1['norm']=None
			if len(m[1]['norm'].strip())>0:
				try:
					norm=int(readNumeric(m[1]['norm']))
				except Exception as e:
					raise QPDumpError("Norm for measure '"+name+"' is not a number. \n"+str(e))
				m1['norm']=norm
			else:
				norm=None
				
			# Verify
			if lo is not None and hi is not None and lo>hi:
				raise QPDumpError("Lower bound is greater than upper bound for measure '"+name+"'.")
			if norm is not None and norm<=0:
				raise QPDumpError("Norm is not greater than zero for measure '"+name+"'.")
			
			# Analysis
			anName=m[1]['analysis'].strip()
			m1['analysis']=anName
			
			# Dependent
			if len(anName)<1:
				# No analysis
				m1['analysis']=None
			
				m1['depends']=[]
				for kk in range(len(m[1]['depends'])):
					depName=m[1]['depends'][kk][0].strip()
					if depName not in names:
						raise QPDumpError("Measure depends on an undefined measure '"+depName+"'.")
					if isDependent[names.index(depName)]:
						raise QPDumpError("Measure is dependent and depends on '"+depName+"' which is also dependent.")
					m1['depends'].append(depName)
			
			# Type
			m1['vector']=m[1]['vector']
			
			# Expression/script
			if len(m[1]['expression'].strip())<=0:
				raise QPDumpError("Measure expression has zero length.\n")
			
			failed=False
			try:
				c=compileCode(m[1]['expression'], name+" expression", isEval=True)
			except QPDumpError as e:
				# Not an expression
				failed=True
			
			if failed:
				# Try script
				try: 
					c=compileCode(m[1]['expression'], name+" expression", isEval=False)
				except QPDumpError as e:
					raise QPDumpError("Expression parse failed.\n"+str(e))
				
			m1['expression']=m[1]['expression']
			
		except QPDumpError as e:
			raise QPDumpError("In measure definition '"+name+"' (row "+str(ii+1)+"). \n"+str(e))
		
		mStruct[name]=m1
	
	return mStruct
	
def dumpTraces(tData):
	names=[]
	nameIndices={}
	for ii in range(len(tData)):
		name=tData[ii][0].strip()
		if name in nameIndices:
			jj=nameIndices[name]
			raise QPDumpError("Trace defined twice. First definition is in row "+str(jj+1)+".")
			
		names.append(name)
		nameIndices[name]=ii

	tStruct={}
	for ii in range(len(tData)):
		t=tData[ii]
		name=t[0].strip()
		
		t1={}
		
		try:
			if not validateIdentifier(name):
				raise QPDumpError("Trace name '"+name+"' is not valid.")
			
			# Analysis
			anName=t[1]['analysis'].strip()
			t1['analysis']=anName
			
			if len(anName)<1:
				# No analysis
				t1['analysis']=None
			
			# Uses other analyses/corners flags
			t1['otheranalyses']=t[1]['otheranalyses']
			t1['othercorners']=t[1]['othercorners']
			
			# Expression/script
			if len(t[1]['expression'].strip())>0:
				failed=False
				try:
					c=compileCode(t[1]['expression'], name+" expression", isEval=True)
				except QPDumpError as e:
					# Not an expression
					failed=True
				if failed:
					try: 
						c=compileCode(t[1]['expression'], name+" expression", isEval=False)
					except QPDumpError as e:
						raise QPDumpError("Expression parse failed.\n"+str(e))
				t1['expression']=t[1]['expression']
			else:
				raise QPDumpError("No expression specified.")
			
			# Scale expression/script
			if len(t[1]['scale'].strip())>0:
				failed=False
				try:
					c=compileCode(t[1]['scale'], name+" scale expression", isEval=True)
				except QPDumpError as e:
					failed=True
				if failed:
					try: 
						c=compileCode(t[1]['scale'], name+" scale expression", isEval=False)
					except QPDumpError as e:
						raise QPDumpError("Scale expression parse failed.\n"+str(e))
				t1['scale']=t[1]['scale']
			else:
				t1['scale']=None
		
		except QPDumpError as e:
			raise QPDumpError("In trace definition '"+name+"' (row "+str(ii+1)+"). \n"+str(e))
		
		tStruct[name]=t1
	
	return tStruct

def dumpAxes(aData):
	names=[]
	nameIndices={}
	for ii in range(len(aData)):
		name=aData[ii][0].strip()
		if name in nameIndices:
			jj=nameIndices[name]
			raise QPDumpError("Trace defined twice. First definition is in row "+str(jj+1)+".")
			
		names.append(name)
		nameIndices[name]=ii
	
	aStruct={}
	for ii in range(len(aData)):
		a=aData[ii]
		name=a[0].strip()
		
		a1={}
		
		try:
			if not validateIdentifier(name):
				raise QPDumpError("Axes name '"+name+"' is not valid.")
			
			a1['title']=a[1]['title']
			a1['xlabel']=a[1]['xlabel']
			a1['ylabel']=a[1]['ylabel']
			
			a1['type']=a[1]['type']
			
			
			try:
				fp=int(readNumeric(a[1]['xpos']))
			except Exception as e:
				raise QPDumpError("Axes x position must be a number. \n"+str(e))
			if fp<0:
				raise QPDumpError("Axes x position must be positive.")
			a1['xpos']=fp 
			
			try:
				fp=int(readNumeric(a[1]['xspan']))
			except Exception as e:
				raise QPDumpError("Axes x span must be a number. \n"+str(e))
			if fp<0:
				raise QPDumpError("Axes x span must be positive.")
			a1['xspan']=fp 
			
			try:
				fp=int(readNumeric(a[1]['ypos']))
			except Exception as e:
				raise QPDumpError("Axes y position must be a number. \n"+str(e))
			if fp<0:
				raise QPDumpError("Axes y position must be positive.")
			a1['ypos']=fp 
			
			try:
				fp=int(readNumeric(a[1]['yspan']))
			except Exception as e:
				raise QPDumpError("Axes y span must be a number. \n"+str(e))
			if fp<0:
				raise QPDumpError("Axes y span must be positive.")
			a1['yspan']=fp 
			
			
			a1['xlo']=None
			if len(a[1]['xlo'].strip())>0:
				try:
					fp=int(readNumeric(a[1]['xlo']))
				except Exception as e:
					raise QPDumpError("Axes x lower limit must be a number. \n"+str(e))
				a1['xlo']=fp
			
			a1['xhi']=None
			if len(a[1]['xhi'].strip())>0:
				try:
					fp=int(readNumeric(a[1]['xhi']))
				except Exception as e:
					raise QPDumpError("Axes x upper limit must be a number. \n"+str(e))
				a1['xhi']=fp 
			
			a1['ylo']=None
			if len(a[1]['ylo'].strip())>0:
				try:
					fp=int(readNumeric(a[1]['ylo']))
				except Exception as e:
					raise QPDumpError("Axes y lower limit must be a number. \n"+str(e))
				a1['xlo']=fp 
			
			a1['yhi']=None
			if len(a[1]['yhi'].strip())>0:
				try:
					fp=int(readNumeric(a[1]['yhi']))
				except Exception as e:
					raise QPDumpError("Axes y upper limit must be a number. \n"+str(e))
				a1['xhi']=fp 
			
			if a1['xlo'] is not None and a1['xhi'] is not None:
				if a1['xlo']>=a['xhi']:
					raise QPDumpError("Axes x lower limit must be below upper limit.")
				
			if a1['ylo'] is not None and a1['yhi'] is not None:
				if a1['ylo']>=a['yhi']:
					raise QPDumpError("Axes y lower limit must be below upper limit.")
			
			
			a1['traces']=dumpTraces(a[1]['traces'])
		
		except QPDumpError as e:
			raise QPDumpError("In axes definition '"+name+"' (row "+str(ii+1)+"). \n"+str(e))
		
		aStruct[name]=a1
			
	return aStruct
			
def dumpPlots(pData):
	names=[]
	nameIndices={}
	for ii in range(len(pData)):
		name=pData[ii][0].strip()
		if name in nameIndices:
			jj=nameIndices[name]
			raise QPDumpError("Plot defined twice. First definition is in row "+str(jj+1)+".")
			
		names.append(name)
		nameIndices[name]=ii
	
	pStruct={}
	for ii in range(len(pData)):
		p=pData[ii]
		name=p[0].strip()
		
		p1={}
		
		try:
			if not validateIdentifier(name):
				raise QPDumpError("Plot name '"+name+"' is not valid.")
			
			p1['title']=p[1]['title']
			
			p1['axes']=dumpAxes(p[1]['axes'])
			
		except QPDumpError as e:
			raise QPDumpError("In plot definition '"+name+"' (row "+str(ii+1)+"). \n"+str(e))
		
		pStruct[name]=p1
	
	return pStruct

def dumpPostprocessing(ppData):
	ppStruct={
		'measures': dumpMeasures(ppData['measures']), 
		'plots': dumpPlots(ppData['plots']) 
	}
	
	return ppStruct
