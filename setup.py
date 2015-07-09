#!/usr/bin/env python

from distutils.core import setup, Extension
import distutils.sysconfig
from distutils.sysconfig import get_python_inc, PREFIX
from platform import system
import os, sys

# Detect platform, set up include directories and preprocessor macros, modify options (disable warnings)
if system()=='Windows':
	define_macros=[('WINDOWS', None)]
	include_dirs=[os.path.join(PREFIX, 'Lib', 'site-packages', 'numpy', 'core', 'include', 'numpy')]
	f2clib=["vcf2c"]
	cxxlib=[]
else:
	define_macros=[('LINUX', None)]
	include_dirs=[os.path.join(get_python_inc(plat_specific=1), 'numpy')]
	f2clib=["f2c"]
	cxxlib=["stdc++"]
	
	# Get rid of warnings and other options
	cfg_vars = distutils.sysconfig.get_config_vars()
	for key, value in cfg_vars.items():
		if type(value) == str:
			processedValue = value
			
			processedValue = processedValue.replace("-Wstrict-prototypes", "")
			processedValue = processedValue.replace("-Wall", "")
			processedValue = processedValue.replace("-Werror=format-security", "")
			processedValue = processedValue.replace("-Wformat", "")
			processedValue = processedValue.replace("-Wunused-result", "")
			processedValue = processedValue.replace("-D_FORTIFY_SOURCE=2", "")
			
			cfg_vars[key] = processedValue
			
			#if value!=processedValue:
			#	print key, ":", value


# Build libf2c
if sys.argv[1].find("build")==0:
	libf2cOK=False
	wd=os.getcwd()
	os.chdir("src")
	os.chdir("libf2c")
	if system()=='Windows':
		if os.system("nmake -f makefile.vc"):
			print("Failed to compile libf2c.")
		else:
			print("Compiled libf2c successfully.")
			libf2cOK=True
	else:
		if os.system("make -f makefile.u"):
			print("Failed to compile libf2c.")
		else:
			print("Compiled libf2c successfully.")
			libf2cOK=True
	os.chdir(wd)
else:
	libf2cOK=True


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
		["src/ghalton/Halton_wrap.cpp", "src/ghalton/Halton.cpp"], 
		include_dirs=include_dirs, 
		define_macros=define_macros
	),
	Extension( 
		'pyopus.misc._sobol', 
		["src/sobol/sobol.c"], 
		include_dirs=include_dirs, 
		define_macros=define_macros, 
		libraries = cxxlib, 
	),
	Extension( 
		'pyopus.problems._mads', 
		["src/mads/mads.c", "src/mads/mdo.cpp",
		 "src/mads/styrene/bb.cpp", 
		 "src/mads/styrene/burner.cpp",
		 "src/mads/styrene/cashflow.cpp",
		 "src/mads/styrene/chemical.cpp",
		 "src/mads/styrene/column.cpp",
		 "src/mads/styrene/combrx.cpp",
		 "src/mads/styrene/flash.cpp",
		 "src/mads/styrene/heatx.cpp",
		 "src/mads/styrene/mix.cpp",
		 "src/mads/styrene/pfr.cpp",
		 "src/mads/styrene/profitability.cpp", 
		 "src/mads/styrene/pump.cpp", 
		 "src/mads/styrene/reaction.cpp", 
		 "src/mads/styrene/servor.cpp", 
		 "src/mads/styrene/split.cpp", 
		 "src/mads/styrene/stream.cpp", 
		 "src/mads/styrene/thermolib.cpp"
		], 
		include_dirs=include_dirs, 
		define_macros=define_macros, 
		libraries = cxxlib, 
	), 
]

if libf2cOK:
	# TODO: compile .f files to .c using f2c
	# Currently all .f files are precompiled with f2c. 
	
	# f2c is included via a proxy f2c.h file because adding libf2c to the include path triggers infinite include 
	# recursion under MSVC. 
	
	# Add FORTRAN modules built with f2c
	ext_modules.extend([
		Extension( 
			'pyopus.problems._mwbm', 
			["src/mwbm/mwbm.c", "src/mwbm/dfovec.c", "src/mwbm/dfoxs.c"], 
			include_dirs=include_dirs, 
			define_macros=define_macros, 
			libraries = f2clib,
			library_dirs = [os.path.join("src", "libf2c")],
		), 
		Extension( 
			'pyopus.problems._lvu', 
			["src/lvu/lvu.c", "src/lvu/test28.c"], 
			include_dirs=include_dirs, 
			define_macros=define_macros, 
			libraries = f2clib,
			library_dirs = [os.path.join("src", "libf2c")],
		), 
		Extension( 
			'pyopus.problems._lvns', 
			["src/lvns/lvns.c", "src/lvns/lvlcmm.c", "src/lvns/lvumm.c", "src/lvns/lvuns.c"], 
			include_dirs=include_dirs, 
			define_macros=define_macros, 
			libraries = f2clib,
			library_dirs = [os.path.join("src", "libf2c")],
		),
		Extension( 
			'pyopus.problems._karmitsa', 
			["src/karmitsa/karmitsa.c", "src/karmitsa/tnsboc.c", "src/karmitsa/tnsiec.c", "src/karmitsa/tnsunc.c"], 
			include_dirs=include_dirs, 
			define_macros=define_macros, 
			libraries = f2clib,
			library_dirs = [os.path.join("src", "libf2c")],
		), 
	])
else:
	print("FORTRAN modules _mwbm, _lvu, _lvns. and _karmitsa will not be built.")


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

PyOPUS provides means for evaluating sensitivity, worst case performance, 
worst case distance (parametric yield approximation), and parametric yield 
(via Monte Carlo analysis). Automated design across a large number of corners 
as well as automated design for achieving a parametric yield target are also 
available. 

Parallel computing is supported through the use of the MPI library. The
cluster of computers is represented by a VirtualMachine object which
provides a simple interface to the underlying MPI library. Parallel programs 
can be written with the help of a simple cooperative mutitasking OS. This 
OS can outsource function evaluations to computing nodes. Writing parallel 
programs follows the UNIX philosophy. Running a function remotly can be 
achieved by the ``Spawn`` OS call. One or more remotely evaluated function 
can be waited on by using the ``Join`` OS call. The OS is capable of running 
a parallel program on a single computing node using cooperative multitasking
OS or on a set of multiple computing nodes using a VirtualMachine object. 
Parallelism can be introduced on multiple levels of the program (i.e. function 
evaluation, optimization, ...). 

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
	license='GPL V3', 
	packages=[
		'pyopus', 
		'pyopus.design', 
		'pyopus.evaluator', 
		'pyopus.misc', 
		'pyopus.optimizer',
		'pyopus.parallel', 
		'pyopus.problems', 
		'pyopus.simulator', 
		'pyopus.visual', 
		'pyopus.wxmplplot'
	],
	ext_modules=ext_modules
)
