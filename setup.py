#!/usr/bin/env python

from distutils.core import setup, Extension
from distutils.sysconfig import get_python_inc, PREFIX
from platform import system
import os

# Detect platform, set up include directories and preprocessor macros 
if system()=='Windows':
	define_macros=[('WINDOWS', None)]
	include_dirs=[os.path.join(PREFIX, 'Lib', 'site-packages', 'numpy', 'core', 'include', 'numpy')]
else:
	define_macros=[('LINUX', None)]
	include_dirs=[os.path.join(get_python_inc(plat_specific=1), 'numpy')]
	
# Extensions
ext_modules=[
	Extension(
		'pyopus.simulator._rawfile', 
		['src/rawfile/rawfile.c'], 
		include_dirs=include_dirs, 
		define_macros=define_macros
	), 
	Extension(
		'pyopus.simulator._hspice_read', 
		['src/hspicefile/hspice_read.c'], 
		include_dirs=include_dirs, 
		define_macros=define_macros
	), 
	Extension( 
		'pyopus.misc._ghalton', 
		["src/ghalton/Halton_wrap.cxx", "src/ghalton/Halton.cpp"], 
		include_dirs=include_dirs, 
		define_macros=define_macros
	), 
]

# If not building under Windows, add the pypvm extension. 
# Version 2.6.x does not have the 'optional' option for extension so we have to 
# do this the old fashined way (if platform()!='WINDOWS'). 
if system()!='Windows':
	ext_modules.append(
		Extension(
			'pyopus.parallel._pypvm_core', 
			['src/pypvm/pypvm_coremodule.c'], 
			include_dirs=include_dirs, 
			define_macros=define_macros, 
			libraries=['pvm3', 'fpvm3', 'gpvm3', 'pvmtrc'], 
			# optional=True # Not supported in 2.6.x
		)
	)

# Settings
setup(name='PyOPUS',
	version='0.8',
	description='A simulation-based design optimization library',
	long_description=\
"""
PyOPUS is a library for simulation-based circuit optimization. It provides
several optimization algorithms (Coordinate Search, Hooke-Jeeves,
Nelder-Mead Simplex, Successive Approximation Simplex, PSADE (global), MADS, ...).
Optimization algorithms can be fitted with plugins that are triggered at
every function evaluation and have full access to the internals of the
optimization algorithm.

PyOPUS currently supports SpiceOpus, HSPICE, and SPECTRE (supports OP, DC, 
AC, TRAN, and NOISE analyses, supports collecting of device properties 
like Vdsat). The simulator interface is simple can be easily extended to 
support any simulator.

PyOPUS provides an extensible library of postprocessing functions which
enable you to easily extract performance measures like gain, bandwidth, rise
time, slew-rate, etc. from simulation results.

The collected performance measures can be further post-processed to obtain
a user-defined cost function which can be used for guiding the optimization
algorithms toward better circuits.

Parallel computing is supported through the use of the MPI library. The
cluster of computers is represented by a VirtualMachine object which
provides a simple interface to the underlying MPI library. Parallel programs 
can be written with the help of a simple cooperative mutitasking OS. This 
os can outsource function evaluations to computing nodes. Writing parallel 
programs follows the UNIX philosophy. Running a function remotly can be 
achieved by the ``Spawn`` OS call. One or more remotely evaluated function 
can be waited on by using the ``Join`` OS call. The OS is capable of running 
a parallel program on a single computing node using cooperative multitasking
or os a set of multiple computing nodes using a VirtualMachine object. 
Parallelism can be introduced on multiple levels of the program (i.e. function 
evaluation, optimization, ...) simultaneously. 

PyOPUS provides a plotting mechanism based on MatPlotLib and wxPython which
has an interface and capabilities similar to those available in Matlab.
The plots are handled by a separate thread so you can write your programs
just like you are were used to in Matlab. The plotting capability is used in
the visual module that enables the programmer to visualize the simulation
results after or even during the optimization run. 
""", 
	author='Arpad Buermen',
	author_email='arpadb@fides.fe.uni-lj.si',
	url='http://fides.fe.uni-lj.si/pyopus/',
	platforms='Linux, Windows', 
	license='LGPL V3', 
	packages=[
		'pyopus', 
		'pyopus.misc', 
		'pyopus.wxmplplot',
		'pyopus.visual', 
		'pyopus.optimizer', 
		'pyopus.parallel', 
		'pyopus.simulator', 
		'pyopus.evaluator'
	],
	ext_modules=ext_modules
)
