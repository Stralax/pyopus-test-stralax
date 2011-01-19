# Measurements module 

from numpy import array, floor, ceil, where, hstack, unique, abs, arctan, pi, NaN, log10
from scipy import angle, unwrap

import pdb

#------------------------------------------------------------------------------
# All functions must do one of the following
#   - return python numeric type (int, float, or complex)
#   - return n-D array (where n can be 0) of int, float or complex type
#	- return None to indicate a failure
#	- raise an exception to indicate a more severe failure

#------------------------------------------------------------------------------
# Conversions
def Deg2Rad(x):
	return x/180.0*pi

def Rad2Deg(x):
	return x*180.0/pi

def dB2gain(x, unit='db20'):
	if unit=='db':
		return 10.0**(x/20.0)
	elif unit=='db20':
		return 10.0**(x/20.0)
	elif unit=='db10':
		return 10.0**(x/10.0)
	else:
		raise Exception, "Bad magnitude unit."

def gain2dB(x, unit='db20'):
	if unit=='db':
		return 20.0*log10(x)
	elif unit=='db20':
		return 20.0*log10(x)
	elif unit=='db10':
		return 10.0*log10(x)
	else:
		raise Exception, "Bad magnitude unit."

#------------------------------------------------------------------------------
# Fractional indexing and cursors

# XatI(x, i)
# Input:
#   x ... one-dimensional real vector
#   i ... fractional index ranging from 0 to len(x)-1 (if it is a vector, the result
#         is also a vector)
# Output:
#   The value (vector of values) of x at fractional index (indices) i obtained with
#   linear interpolation.
def XatI(x, i):
	xLen=x.size
	
	xa=array(x)
	ia=array(i)
	
	if ia.size==0:
		return array([])
	
	if array(i<0).any() or array(i>xLen-1).any():
		raise Exception, "Index out of range."
	
	# Interpolate
	i1=floor(ia).astype(int)
	i2=ceil(ia).astype(int)
	frac=ia-i1
	xa1=xa[i1]
	xa2=xa[i2]
	
	return xa1+(xa2-xa1)*frac

# IatXval(x, val, slope='any')
# Input:
#   x     ... one-dimensional real vector
#   val   ... scalar real value
#   slope ... type of slope where intersection of x and val is taken into account
#             (can be: 'rising', 'falling', or 'any')
# Output:
#   One-dimensional real vector of fractional indices corresponding to intersections
#   between x and val, where x is of given slope.
def IatXval(x, val, slope='any'):
	xa=array(x)
	val=array(val)
	
	if val.size!=1:
		raise Exception, "Value must be a scalar."
	
	if (val<xa.min()) or (val>xa.max()):
		return array([], float)
	
	# Detect level corssing
	belowOrEqual=(xa<=val)
	aboveOrEqual=(xa>=val)
	
	# Detect edges
	risingEdge=belowOrEqual[:-1] & aboveOrEqual[1:]
	fallingEdge=aboveOrEqual[:-1] & belowOrEqual[1:]
	anyEdge=risingEdge | fallingEdge
	
	if slope=='rising':
		edge=risingEdge
	elif slope=='falling':
		edge=fallingEdge
	elif slope=='any':
		edge=anyEdge
	else:
		raise Exception, "Bad edge type."
	
	# Get candidate intervals
	candidates=where(edge)[0]
	
	# Prepare interval edges and deltas
	i1=candidates
	i2=candidates+array(1)
	x1=xa[i1]
	x2=xa[i2]
	dx=x2-x1
	
	# Zero delta interval indices
	zeroDeltaI=where(dx==0)[0]
	nonzeroDeltaI=where(dx!=0)[0]
	
	# Handle zero delta intervals
	ii=hstack((i1[zeroDeltaI], i2[zeroDeltaI]))
	
	# Handle nonzero delta intervals
	ii=hstack((ii, 1.0/dx[nonzeroDeltaI]*(val-x1[nonzeroDeltaI])+i1[nonzeroDeltaI]))
	
	return unique(ii)
	
# filterI(i, direction='right', start=None, includeStart=False)
# Input:
#   i            ... one-dimensional real vector of fractional indices (possibly
#                    obtained from IatXval())
#   direction    ... direction of search for valid indices (can be: 'left' or
#                    'right')
#   start        ... initial fractional index (default is i[0] for
#                    direction='right', and i[-1] for direction='left')
#   includeStart ... include fractional indices that are equal to start in result
# Output:
#   For direction 'right' ('left') returns one-dimensional real vector of filtered
#   fractional indices that are greater (less) than start. If includeStart is True
#   the comparison operators are greater (less) or equal than.
def filterI(i, direction='right', start=None, includeStart=False):
	if start is None:
		if direction=='right':
			if i.size>0:
				start=i[0]
			else:
				start=0
		elif direction=='left':
			if i.size>0:
				start=i[-1]
			else:
				start=0
		else:
			raise Exception, "Bad direction."
	
	if direction=='right':
		if includeStart:
			selector=i>=start
		else:
			selector=i>start
	elif direction=='left':
		if includeStart:
			selector=i<=start
		else:
			selector=i<start
	else:
		raise Exception, "Bad direction."
	
	return i[where(selector)[0]]

# XatIrange(x, i1, i2=None)
# Input:
#   x  ... one-dimensional real vector
#   i1 ... initial fractional index
#   i2 ... final fractional index (if not given a value of x at i1 is returned)
# Output:
#   Return a subvector of x corresponding to endpoint fractional indices i1 and i2.
#   Uses linear interpolation at endpoints.
def XatIrange(x, i1, i2=None):
	xLen=x.size
	
	if (i1<0) or (i1>xLen-1):
		raise Exception, "Bad fractional index (i1)."
	
	if i2 is None:
		return XatI(x, i1)
	
	if (i2<i1) or (i2<0) or (i2>xLen-1):
		raise Exception, "Bad fractional index range."
	
	if i1==i2:
		return XatI(x, i1)
	
	# Get integer subrange
	ilo=ceil(i1).astype(int)
	ihi=floor(i2).astype(int)
	
	# Get core vector for the integer subrange
	if ilo<=ihi:
		coreVector=x[ilo:(ihi+1)]
	else:
		coreVector=[]
	
	# Construct result
	if i1!=ilo:
		retval=XatI(x, i1)
	else:
		retval=[]
	
	retval=hstack((retval, coreVector))
	if i2!=ihi:
		retval=hstack((retval, XatI(x, i2)))
	
	# Done
	return retval


#------------------------------------------------------------------------------
# Calculus

# Derivative wrt integer index
def dYdI(y):
	# Interpolating polynomial of 2nd order
	#   indices used	for
	#   0, 1, 2 		0 and 1
	#   1, 2, 3 		2
	#   2, 3, 4 		3
	#   ...				...
	#   n-4, n-3, n-2	n-3
	#   n-3, n-2, n-1 	n-2 and n-1
	
	# y=a x^2 + b x + c
	# dy/dx = 2 a x + b
	
	# There are n-2 interpolating polynomials, get their coefficients
	yminus=array(y[:-2])
	y0=array(y[1:-1])
	yplus=array(y[2:])
	
	c=y0
	b=(yplus-yminus)/2.0
	a=(yplus+yminus-2.0*y0)/2.0
	
	# Now differentiate polynomial
	c=b
	b=2.0*a
	a=0
	
	# Generate edge points
	# For i=0 (effective index x=-1)
	dylo=-b[0]+c[0]
	# For i=n-1 (effective index x=1)
	dyhi=b[-1]+c[-1]
	# For everything else (effective index x=0)
	coreVector=c
	
	# Done
	return hstack((dylo, coreVector, dyhi))

# Derivative wrt vector
def dYdX(y,x):
	return dYdI(y)/dYdI(x)

# Integrate vector wrt scale
# Returns an array of values. Each value is an integral from the beginning to belonging x component.
def integYdX(y, x):
	# Interpolating polynomial of 2nd order
	#   indices used	for
	#   0, 1, 2 		0 and 1
	#   1, 2, 3 		2
	#   2, 3, 4 		3
	#   ...				...
	#   n-4, n-3, n-2	n-3
	#   n-3, n-2, n-1 	n-2 and n-1
	
	# y=a x^2 + b x + c
	# dy/dx = 2 a x + b
	
	# There are n-2 interpolating polynomials, get their coefficients
	hminus=array(x[:-2]-x[1:-1])
	hplus=array(x[2:]-x[1:-1])
	
	yminus=array(y[:-2])
	y0=array(y[1:-1])
	yplus=array(y[2:])
	
	c=y0
	a=(yminus*hplus-yplus*hminus-c*(hplus-hminus))/(hplus*hminus*(hminus-hplus))
	b=(yminus-c-a*hminus*hminus)/hminus
	
	# Integrate polynomial (resulting in a x^3 + b x^2 + c x + C)
	# Constant C is ignored.
	a=a/3.0
	b=b/2.0
	
	# Calculate integral for last interval based on last interpolation
	#   (corresponding to 0..hplus)
	ydxLast=a[-1]*(hplus[-1]**3)+b[-1]*(hplus[-1]**2)+c[-1]*hplus[-1]
	
	# Calculate integral for first interval based on first interpolation
	#   (corresponding to hminus..0)
	ydxFirst=-(a[0]*(hminus[0]**3)+b[0]*(hminus[0]**2)+c[0]*hminus[0])
	
	# Calculate core integral - leading part
	#   values of integral for i..i+1 (corresponding to hminus..0)
	coreVectorLeading=-(a*(hminus**3)+b*(hminus**2)+c*hminus)
	
	# Calculate core integral - trailing part
	#   values of integral for i..i+1 (corresponding to 0..hplus)
	coreVectorTrailing=a*(hplus**3)+b*(hplus**2)+c*hplus
	
	# With zero, leading core vector, and ydxLast do a cumulative sum
	integLeading=hstack((array(0.0), coreVectorLeading, ydxLast)).cumsum()
	
	# With zero, ydxFirst, and trailing core vector do a cumulative sum
	integTrailing=hstack((array(0.0), ydxFirst, coreVectorTrailing)).cumsum()
	
	# Done
	return (integLeading+integTrailing)/2.0


#------------------------------------------------------------------------------	
# DC measurements

# Maximal gain
def DCgain(output, input):
	# Get gain
	A=dYdX(output, input)
	
	# Return maximum
	return A.max()

# Swing at relative gain decrease
def DCswingAtGain(output, input, relLevel, type='out'):
	# Check
	if (relLevel<=0) or (relLevel>=1):
		raise Exception, "Bad relative level."
	
	# Get gain (absolute)
	A=abs(dYdX(output, input))
	
	# Get maximum and level
	Amax=A.max()
	Alev=Amax*relLevel
	
	# Find maximum
	maxI=IatXval(A, Amax)
	
	# Find crossings
	crossI=IatXval(A, Alev)
	
	if crossI.size<=0:
		raise Exception, "No crossings with specified level found."
	
	# Extract crossings to left and to right
	Ileft=filterI(crossI, 'left', maxI.min())
	Iright=filterI(crossI, 'right', maxI.max())
	
	if Ileft.size<=0:
		raise Exception, "No crossing to the left from the maximum found."
	
	if Iright.size<=0:
		raise Exception, "No crossing to the right from the maximum found."
	
	# max(), min() will raise an exception if no crossing is found
	i1=Ileft.max()
	i2=Iright.min()
	
	# Get corresponding range
	if type=='out':
		vec=output
	elif type=='in':
		vec=input
	else:
		raise Exception, "Bad output type."

	return abs(XatI(vec, i2)-XatI(vec, i1))


#------------------------------------------------------------------------------
# AC measurements

# Full circle in given units
def ACcircle(unit='deg'):
	if unit=='deg':
		return 360
	elif unit=='rad':
		return 2*pi
	else:
		raise Exception, "Bad angle unit."

# AC transfer function
def ACtf(output, input):
	return array(output)/array(input)

# Magnitude of a tf 
def ACmag(tf, unit='db'):
	mag=abs(array(tf))
	if (unit=='db') or (unit=='db20'):
		return 20*log10(mag)
	elif unit=='db10':
		return 10*log10(mag)
	elif unit=='abs':
		return mag
	else:
		raise Exception, "Bad magnitude unit."

# Phase of a tf
# Negative unwrapTol turns unwrapping off. 
def ACphase(tf, unit='deg', unwrapTol=0.5):
	# Get argument
	ph=angle(tf)
	
	# Unwrap if requested
	if (unwrapTol>0) and (unwrapTol<1):
		ph=unwrap(ph, unwrapTol*pi)
	
	# Convert to requested unit
	if unit=='deg':
		return ph/pi*180.0
	elif unit=='rad':
		return ph
	else:
		raise Exception, "Bad phase unit."

# Gain of a tf (maximal value of tf magnitude)
def ACgain(tf, type='db'):
	mag=ACmag(tf, type)
	return mag.max()

# ACbandwidth(tf, scl, filter='lp', type='db', level=-3.0)
# Input:
#   tf     ... transfer function (possibly obtained from ACtf())
#   scl    ... one-dimensional real vector representing the scale for the transfer
#              function
#   filter ... type of filter (can be: 'lp' (lowpass), 'hp' (highpass), or 'bp'
#              (bandpass))
#   type   ... type of interpretation of transfer function (can be: 'db' or 'db20
#              (transfer function in dB), 'db10' (transfer function in dBm), or
#              'abs' (transfer function in absolute values))
#   level  ... bandwidth edges (if type='abs' then bandwidth boundaries are at
#              max*level, otherwise at max+level; max is maximum value of transfer
#              function)
# Output:
#   Return bandwidth of transfer function.
def ACbandwidth(tf, scl, filter='lp', type='db', level=-3.0):
	# Magnitude
	mag=ACmag(tf, type)
	
	# Reference level
	ref=mag.max()
	
	# Crossing level
	if type=='abs':
		cross=ref*level
	else:
		cross=ref+level
	
	# Find crossings
	crossI=IatXval(mag, cross)
	
	# Find reference position
	crossMaxI=IatXval(mag, ref).min()
	
	if crossI.size<=0:
		raise Exception, "No crossings with specified level found."
		
	# Make scale real
	scl=abs(scl)
	
	# Handle filter type
	if filter=='lp':
		# Get first crossing to the right of the reference position
		# min() will raise an exception if no crossing is found
		bwI=filterI(crossI, 'right', crossMaxI)
		
		if bwI.size<=0:
			raise Exception, "No crossing to the right from the maximum found."
		
		bwI=bwI.min()
		
		bw=XatI(scl, bwI)
	elif filter=='hp':
		# Get first crossing to the left of the reference position
		# max() will raise an exception if no crossing is found
		bwI=filterI(crossI, 'left', crossMaxI).max()
		
		if bwI.size<=0:
			raise Exception, "No crossing to the left from the maximum found."
		
		bwI=bwI.max()
			
		bw=XatI(scl, bwI)
	elif filter=='bp':
		# Get first crossing to the left and the right of the reference position
		# max(), min() will raise an exception if no crossing is found
		bwI1=filterI(crossI, 'left', crossMaxI).max()
		bwI2=filterI(crossI, 'right', crossMaxI).min()
		
		if bwI1.size<=0:
			raise Exception, "No crossing to the left from the maximum found."
		
		if bwI2.size<=0:
			raise Exception, "No crossing to the right from the maximum found."
		
		bwI1=bwI1.max()
		bwI2=bwI2.min()
		
		bw=XatI(scl, bwI2)-XatI(scl, bwI1)
	else:
		raise Exception, "Bad filter type."
	
	return bw

# Unity gain bandwidth of a tf
def ACugbw(tf, scl):
	# Magnitude
	mag=ACmag(tf, 'db')
	
	# Make scale real
	scl=abs(scl)
	
	# Find 0dB magnitude
	# min() will raise an exception if no crossing is found
	crossI=IatXval(mag, 0.0)
	
	if crossI.size<=0:
		raise Exception, "No crossing with 0dB level found."
		
	crossI=crossI.min()
	
	# Calculate ugbw
	ugbw=XatI(scl, crossI)
	
	return ugbw

# Phase margin of a tf
def ACphaseMargin(tf, unit='deg', unwrapTol=0.5):
	# Magnitude
	mag=ACmag(tf, 'db')
	
	# Phase
	ph=ACphase(tf, unit, unwrapTol)
	
	# Find 0dB magnitude
	crossI=IatXval(mag, 0.0)
	
	if crossI.size<=0:
		raise Exception, "No crossing with 0dB level found."
		
	crossI=crossI.min()
	
	# Calculate phase at 0dB
	ph0=XatI(ph, crossI)
	
	# Return phase margin
	pm=ph0+ACcircle(unit)/2
	
	return pm

# Gain margin of a tf
def ACgainMargin(tf, unit='db', unwrapTol=0.5):
	# Magnitude
	mag=ACmag(tf, 'abs')
	
	# Phase
	ph=ACphase(tf, 'deg', unwrapTol)
	
	# Find -180deg in phase
	crossI=IatXval(ph, -180.0)
	
	if crossI.size<=0:
		raise Exception, "No crossing with -180 degrees level found."
	
	crossI=crossI.min()
	
	# Get gain at -180 degrees
	mag180=XatI(mag, crossI)
	
	# Gain margin in absolute units
	gm=1.0/mag180
	
	# Return selected units
	return ACmag(gm, unit)

	
#------------------------------------------------------------------------------
# Transient measurements

# Returns the indices at scl=t1 and scl=t2, and the coresponding values of sig
def _refLevel(sig, scl, t1=None, t2=None):
	# Get interesting part in terms of indices
	if t1 is None:
		i1=0
	else:
		i1=IatXval(scl, t1, 'rising')
		if i1.size<=0:
			raise Exception, "Start point not found."
		i1=i1[0]
	
	if t2 is None:
		i2=scl.size-1
	else:
		i2=IatXval(scl, t2, 'rising')
		if i2.size<=0:
			raise Exception, "End point not found."
		i2=i2[0]
			
	if i1>=i2:
		raise Exception, "Start point after end point."
	
	# Get reference levels
	s1=XatI(sig, i1)
	s2=XatI(sig, i2)
	
	return (i1, s1, i2, s2)

# Tdelay(sig1, sig2, scl, lev1type='rel', lev1=0.5, egde1='any', skip1=0,
#        lev2type='rel', lev2=0.5, egde2='any', skip2=0, t1=None, t2=None)
# Input:
#   sig1     ... one-dimensional real vector representing the first signal
#   sig2     ... one-dimensional real vector representing the second signal
#   scl      ... one-dimensional real vector representing the scale for the signals
#   lev1type ... type of level for finding reference point on the first signal (can
#                be: 'abs' (absolute signal value), or 'rel' (relative signal
#                value), if lev1type = 'rel' then 0 and 100% level for the signal
#                are measured at t1 and t2)
#   lev1     ... level defining reference point on the first signal
#   edge1    ... type of edge to consider for the first signal (can be 'rising',
#                'falling' or 'any')
#   skip1    ... number of edges to skip before marking the reference point for the
#                first signal (note: only signal between t1 and t2 is taken into
#                account)
#   lev2type ... type of level for finding reference point on the second signal (can
#                be: 'abs' (absolute signal value), or 'rel' (relative signal
#                value), if lev1type = 'rel' then 0 and 100% level for the signal
#                are measured at t1 and t2)
#   lev2     ... level defining reference point on the second signal
#   edge2    ... type of edge to consider for the second signal (can be 'rising',
#                'falling' or 'any')
#   skip1    ... number of edges to skip before marking the reference point for the
#                second signal (note: only signal between t1 and t2 is taken into
#                account)
#   t1       ... starting point of scale range that is considered
#                (default is beginning of scale)
#   t2       ... end point of scale range that is considered
#                (default is end of scale)
# Output:
#   Return time difference between two reference points (signal2 - signal1).
def Tdelay(sig1, sig2, scl, 
			lev1type='rel', lev1=0.5, edge1='any', skip1=0, 
			lev2type='rel', lev2=0.5, edge2='any', skip2=0, 
			t1=None, t2=None):
	# Get reference levels of sig1
	(i1, s11, i2, s12)=_refLevel(sig1, scl, t1, t2)

	# Get reference levels of sig2
	s21=XatI(sig2, i1)
	s22=XatI(sig2, i2)

	# Extract interesting part
	partsig1=XatIrange(sig1, i1, i2)
	partsig2=XatIrange(sig2, i1, i2)
	partscl=XatIrange(scl, i1, i2)

	# Get level crossing for signal 1
	if lev1type=='abs':
		crossI1=IatXval(partsig1, lev1, edge1)
	elif lev1type=='rel':
		crossI1=IatXval(partsig1, s11+(s12-s11)*lev1, edge1)
	else:
		raise Exception, "Bad level type for first signal."

	if skip1>=crossI1.size:
		raise Exception, "No such crossing for first signal."

	# Get level crossing for signal 2
	if lev2type=='abs':
		crossI2=IatXval(partsig2, lev2, edge2)
	elif lev2type=='rel':
		crossI2=IatXval(partsig2, s21+(s22-s21)*lev2, edge2)
	else:
		raise Exception, "Bad level type for first signal."

	if skip2>=crossI2.size:
		raise Exception, "No such crossing for second signal."

	crossI1=crossI1[skip1]
	crossI2=crossI2[skip2]

	delay=XatI(partscl, crossI2)-XatI(partscl, crossI1)

	return delay

# measure is either 'over' or 'under'
# type is either 'abs' or 'rel'.
# For 'rel' the 0 and the 1 level are measured at t1 and t2. 
def Tshoot(measureType, sig, scl, 
			t1=None, t2=None, outputType='rel'): 
	# Get reference levels
	(i1, s1, i2, s2)=_refLevel(sig, scl, t1, t2)
	
	# Extract interesting part
	partsig=XatIrange(sig, i1, i2)
	partscl=XatIrange(scl, i1, i2)
	
	if measureType=='over':
		# Overshoot
		if s1<=s2:
			delta=partsig.max()-s2
		else:
			delta=0
	elif measureType=='under':
		# Undershoot
		if s1>=s2:
			delta=s2-partsig.min()
		else:
			delta=0
	else:
		raise Exception, "Bad measurement type."
	
	if outputType=='abs':
		return delta
	elif outputType=='rel':
		span=abs(s2-s1)
		if span==0.0:
			raise Exception, "Can't get relative value on flat signal."
		return delta/span
	else:
		raise Exception, "Bad output type."

def Tovershoot(sig, scl, 
				t1=None, t2=None, outputType='rel'):
	return Tshoot('over', sig, scl, t1, t2, outputType);

def Tundershoot(sig, scl, 
				t1=None, t2=None, outputType='rel'):
	return Tshoot('under', sig, scl, t1, t2, outputType);

# TedgeTime(edgeType, sig, scl, lev1type='rel', lev1=0.1, lev2type='rel', lev2=0.9,
#           t1=None, t2=None)
# Input:
#   edgeType ... type of edge to consider (can be 'rising' or 'falling')
#   sig      ... one-dimensional real vector representing the signal
#   scl      ... one-dimensional real vector representing the scale for the signal
#   lev1type ... type of level for finding the first reference point (can be: 'abs'
#                (absolute signal value), or 'rel' (relative signal value))
#   lev1     ... level defining the first reference point
#   lev2type ... type of level for finding the second reference point (can be: 'abs'
#                (absolute signal value), or 'rel' (relative signal value))
#   lev2     ... level defining the second reference point
#   t1       ... starting point of scale range that is considered
#                (default is beginning of scale)
#   t2       ... end point of scale range that is considered
#                (default is end of scale)
# Output:
#   Return the edge time (rise/fall time of a signal) between two reference points
#   in a signal. If lev1type or lev2type is 'rel' the absolute signal value is
#   calculated relative to the levels of the signal at t1 and t2.
def TedgeTime(edgeType, sig, scl, 
				lev1type='rel', lev1=0.1, 
				lev2type='rel', lev2=0.9, 
				t1=None, t2=None): 
	# Get reference levels
	(i1, s1, i2, s2)=_refLevel(sig, scl, t1, t2)

	# Extract interesting part
	partsig=XatIrange(sig, i1, i2)
	partscl=XatIrange(scl, i1, i2)
	
	# Get crossing levels
	if lev1type=='abs':
		sc1=lev1
	elif lev1type=='rel':
		sc1=s1+(s2-s1)*lev1
	else:
		raise Exception, "Bad level type for first point."
	
	if lev2type=='abs':
		sc2=lev2
	elif lev1type=='rel':
		sc2=s1+(s2-s1)*lev2
	else:
		raise Exception, "Bad level type for second point."
	
	# Get level crossings
	crossI1=IatXval(partsig, sc1, edgeType)
	
	if crossI1.size<=0:
		raise Exception, "First point not found."
	
	# Use first crossing
	crossI1=crossI1.min()
	
	crossI2=IatXval(partsig, sc2, edgeType)
	# Expect second point after first point
	crossI2=filterI(crossI2, 'right', crossI1, includeStart=True)

	if crossI2.size<=0:
		raise Exception, "Second point not found."
	
	# Use first crossing that remains unfiltered
	crossI2=crossI2.min()
	
	# Get crossing times
	delta=XatI(partscl, crossI2)-XatI(partscl, crossI1)
	
	return delta

# TriseTime(sig, scl, lev1type='rel', lev1=0.1, lev2type='rel', lev2=0.9, t1=None,
#           t2=None)
# Input:
#   sig      ... one-dimensional real vector representing the signal
#   scl      ... one-dimensional real vector representing the scale for the signal
#   lev1type ... type of level for finding the first reference point (can be: 'abs'
#                (absolute signal value), or 'rel' (relative signal value))
#   lev1     ... level defining the first reference point
#   lev2type ... type of level for finding the second reference point (can be: 'abs'
#                (absolute signal value), or 'rel' (relative signal value))
#   lev2     ... level defining the second reference point
#   t1       ... starting point of scale range that is considered
#                (default is beginning of scale)
#   t2       ... end point of scale range that is considered
#                (default is end of scale)
# Output:
#   Return the rise time between two reference points in a signal. If lev1type or
#   lev2type is 'rel' the absolute signal value is calculated relative to the levels
#   of the signal at t1 and t2.
def TriseTime(sig, scl, 
				lev1type='rel', lev1=0.1, 
				lev2type='rel', lev2=0.9, 
				t1=None, t2=None): 
	return TedgeTime('rising', sig, scl, lev1type, lev1, lev2type, lev2, t1, t2)

# TfallTime(sig, scl, lev1type='rel', lev1=0.1, lev2type='rel', lev2=0.9, t1=None,
#           t2=None)
# Input:
#   sig      ... one-dimensional real vector representing the signal
#   scl      ... one-dimensional real vector representing the scale for the signal
#   lev1type ... type of level for finding the first reference point (can be: 'abs'
#                (absolute signal value), or 'rel' (relative signal value))
#   lev1     ... level defining the first reference point
#   lev2type ... type of level for finding the second reference point (can be: 'abs'
#                (absolute signal value), or 'rel' (relative signal value))
#   lev2     ... level defining the second reference point
#   t1       ... starting point of scale range that is considered
#                (default is beginning of scale)
#   t2       ... end point of scale range that is considered
#                (default is end of scale)
# Output:
#   Return the fall time between two reference points in a signal. If lev1type or
#   lev2type is 'rel' the absolute signal value is calculated relative to the levels
#   of the signal at t1 and t2.
def TfallTime(sig, scl, 
				lev1type='rel', lev1=0.1, 
				lev2type='rel', lev2=0.9, 
				t1=None, t2=None): 
	return TedgeTime('falling', sig, scl, lev1type, lev1, lev2type, lev2, t1, t2)

# edgeType is 'rising' or 'falling'
def TslewRate(edgeType, sig, scl, 
				lev1type='rel', lev1=0.1, 
				lev2type='rel', lev2=0.9, 
				t1=None, t2=None): 
	# Get reference levels
	(i1, s1, i2, s2)=_refLevel(sig, scl, t1, t2)
	sigDelta=s2-s1
	
	# Get edge time
	dt=TedgeTime(edgeType, sig, scl, lev1type, lev1, lev2type, lev2, t1, t2)
	
	if dt==0:
		raise Exception, "Can't evaluate slew rate if edge time is zero." 
	
	# Get slew rate
	return abs(sigDelta)/dt

# Measured from t1
# tolType is 'abs' or 'rel'
def TsettlingTime(sig, scl, 
					tolType='rel', tol=0.05, 
					t1=None, t2=None):
	# Get reference levels
	(i1, s1, i2, s2)=_refLevel(sig, scl, t1, t2)
	sigDelta=s2-s1
	
	# Extract interesting part
	partsig=XatIrange(sig, i1, i2)
	partscl=XatIrange(scl, i1, i2)
	
	# Get tolerance level
	if tolType=='abs':
		tolInt=tol
	elif tolType=='rel':
		tolInt=tol*abs(sigDelta)
	else:
		raise Exception, "Bad tolerance type."
	
	# Get absolute deviation from settled value
	sigdev=abs(partsig-s2)
	
	# Find crossing of absolute deviation with tolerance level
	crossI=IatXval(sigdev, tolInt, 'any')
	
	if crossI.size<=0:
		raise Exception, "No crossing with tolerance level found."
	
	# Take last crossing
	cross=crossI[-1]
	
	# Get settling time
	delta=XatI(partscl, cross)-partscl[0]
	
	if delta<0:
		raise Exception, "This is weird. Negative settling time."
		
	return delta

	
#------------------------------------------------------------------------------
# Overdrive calculation (generic)
#   e.g. Vgs-Vth

class Poverdrive:
	def __init__(self, driver1, p1, driver2, p2): 
		self.driver1=driver1
		self.p1=p1
		self.driver2=driver2
		self.p2=p2
	
	def __call__(self, instance):
		if type(self.p1) is str:
			v1=self.driver1(instance, self.p1)
		else:
			v1=self.driver1(instance, *self.p1)
		
		if type(self.p2) is str:
			v2=self.driver2(instance, self.p2)
		else:
			v2=self.driver2(instance, *self.p2)
		
		diff=array(v1-v2)
		
		# Scalarize if diff is 1 long
		if diff.size==1:
			diff=diff[0]
		
		return diff
