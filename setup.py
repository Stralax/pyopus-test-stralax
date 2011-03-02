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
	
# Extensions for all platforms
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
	)
]

# Extensions for Linux
if system()!='Windows':
	ext_modules.append(
		Extension(
			'pyopus.parallel._pypvm_core', 
			['src/pypvm/pypvm_coremodule.c'], 
			include_dirs=[os.path.join(get_python_inc(plat_specific=1), 'numpy')], 
			define_macros=define_macros, 
			libraries=['pvm3', 'fpvm3', 'gpvm3', 'pvmtrc']
		)
	)

# Settings
setup(name='PyOpus',
	version='0.6',
	description='A simulation-based optimization library',
	author='Arpad Buermen',
	author_email='arpadb@fides.fe.uni-lj.si',
	url='http://www.pyopus.si/',
	platforms='Linux, Windows', 
	license='GPL V2', 
	packages=[
		'pyopus', 
		'pyopus.misc', 
		'pyopus.wxmplplot',
		'pyopus.visual', 
		'pyopus.optimizer', 
		'pyopus.parallel', 
		'pyopus.simulator', 
		'pyopus.performance'
	],
	ext_modules=ext_modules
)
