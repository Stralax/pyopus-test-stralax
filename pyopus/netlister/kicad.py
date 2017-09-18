# -*- coding: UTF-8 -*-
"""
Main KiCad netlister module. 

Invoke it by running
	
	python3 -m pyopus.netlister.kicad <options>

Command line arguments:

* ``-t``, ``--console`` - run in console mode. Displays output and errors in 
  console. By default the netlister runs in GUI mode where the resulting 
  netlist and errors are reported by popping up a window. 
* ``-c``, ``--config-file`` - name of the default config file/name suffix. 
  If not specified ``netlister.json`` is used. 
* ``-s``, ``--skip-config`` - do not read a config file in JSON format. 
* ``-n``, ``--no-print-netlist`` - disables displaying the netlist on success. 
* ``-d``, ``--dump-config`` - dumps the configuration in JSON format to an
  output file if it is specified with ``-o``. Otherwise dumps to a popup 
  window or STDOUT (if ``-t`` is specified). 
  This feature is useful for debugging. It can also be used for creating an 
  initial configuration file that is a starting point for customizing netlist 
  generation. 
* ``-i``, ``--input-file`` - input KiCad XML netlist file. 
  Default is ``netlist.xml``. 
* ``-o``, ``--output-file`` - output Spice Opus netlist file
  Default is ``netlist.cir``. 
  Also used for specifying where to store the JSON configuration file. 

By default a JSON config file is read from ``<output file>.netlister.json``. 
If this file is not found the config is read from ``netlister.json``. The 
default configuration file/name suffix can be specified with the ``-c`` 
option. 

The config file is in JSON format. The top level data structure is an 
associative array with two keys: ``config`` and ``devMap``. The former 
holds the config settings that override the default configuration. 
The latter holds the components' ``devMap`` entries you want to override or 
add. The format of a component ``devMap`` entry is somewhat different from 
the one used in ``devMap``. It is a list with 3 entries: library name, 
component name, and an associative array with the same keys as the 
description of an entry in the ``devMap``. 

To use it from KiCad, select Tools/Generate Netlist File in Eeschema menu. 
Click "Add Plugin" and enter::

  python3 -m pyopus.netlister.kicad -i "%I" -o "%O"

as the "Netlist command". Under windows the command should be:: 

  python.exe -m pyopus.netlister.kicad -i "%I" -o "%O"

Enter::

  Spice Opus

as the "Title". A new tab named "Spice Opus" will appear. You only need to 
do this once. KiCad will store your settings in its configuration. Make 
sure python.exe/python3 is in your path. Also make sure PyOPUS installation 
folder is listed in the PYTHONPATH environmental variable if PyOPUS is not 
installed in the Python libraries folder. 

To generate a Spice Opus netlist, select the "Spice Opus" tab, click on 
"Generate" and select an output file for the netlist. A window with the 
generated netlist will pop up. In case of an error the window will show 
the error message. To disable the popup window and show it only in case 
of an error add the ``-n`` option to the netlister. 
"""

import argparse, json, traceback, sys

from pyopus.netlister import PyNetlisterError
from .kicadxml import readKicadXML
from .kicadsocfg import *
from .kicadso import spiceOutput
from .popup import *


if __name__ == "__main__":
	parser = argparse.ArgumentParser(
		description='KiCAD netlister module for outputting Spice Opus netlists.'
	)
	
	parser.add_argument(
		"-t", "--console", 
		help="console mode (errors are printed to stderr)", 
		action="store_true"
	)
	parser.add_argument(
		"-c", "--config-file", 
		type=str, 
		help="default config file name"
	)
	parser.add_argument(
		"-s", "--skip-config", 
		help="do not read config file", 
		action="store_true"
	)
	parser.add_argument(
		"-n", "--no-print-netlist", 
		help="print/display netlist on success", 
		action="store_true"
	)
	
	parser.add_argument(
		"-d", "--dump-config", 
		help="dump configuration in JSON format to output file (-o), STDOUT, or popup window", 
		action="store_true"
	)
	
	parser.add_argument(
		"-i", "--input-file", 
		type=str, 
		help="input XML netlist file (defaults to netlist.xml)"
	)
	parser.add_argument(
		"-o", "--output-file", 
		type=str, 
		help="output netlist file. Defaults to netlist.cir (or netlist.json for -d)."
	)
	
	args=parser.parse_args()
	
	try:
		# Output file 
		if args.input_file:
			infile=args.input_file
		else:
			infile="netlist.xml"
			
		# Input file
		if args.output_file:
			outfile=args.output_file
		else:
			outfile="netlist.cir"
		
		# Default config file
		if args.config_file:
			cfgname=args.config_file
		else:
			cfgname="netlister.json"
		
		# Read JSON config file
		cfgread=None
		if not args.skip_config:
			# Try <output file>.json
			f=None
			if args.output_file:
				try:
					cfgtry=args.output_file+"."+cfgname
					f=open(cfgtry, "r")
					cfgread=cfgtry
				except IOError:
					pass
			# Try defualt config file
			if f is None:
				try:
					cfgtry=cfgname
					f=open(cfgtry, "r")
					cfgread=cfgtry
				except IOError:
					pass
			
			# Read file and parse
			if f:
				txt=f.read(-1)
				f.close()
				
				try:
					# Parse and extract configuration
					if txt is not None:
						dat=json.loads(txt)
						
						jsonConfig=dat["config"] if "config" in dat else {}
						if "devMap" in dat:
							jsonDevMap={ (e[0], e[1]): e[2] for e in dat["devMap"] }
						else:
							jsonDevMap={}
						
						config.update(jsonConfig)
						devMap.update(jsonDevMap)
				except:
					raise PyNetlisterError("Failed to parse JSON file '"+cfgread+"'.")
					cfgread=None
					
		if args.dump_config:
			# Dump merged config
			cfg={
				'config': config, 
				'devMap': [ [key[0], key[1], devMap[key] ]for key in devMap.keys() ]
			}
			txt=json.dumps(cfg, indent=4)
			if not args.output_file:
				# Write to STDOUT or popup
				if not args.console:
					popup("KiCad netlister configuration", txt)
				else:
					print(txt)
			else:
				with open(outfile, "w") as f:
					f.write(txt)
			
			
		else:
			# Generate netlist
			data=readKicadXML(infile)
			
			txt=(
				"*********\n"+
				"* SPICE OPUS netlister for KiCad\n"+
				"* (c)2017 Arpad Buermen\n"+
				"*********\n"
			)
			
			if cfgread is None:
				txt+="* Default netlister configuration used\n"
			else:
				txt+="* Configuration: %s\n" % (cfgread)
			
			txt+="* Input : "+infile+"\n"
			txt+="* Output: "+outfile+"\n"
			
			txt+=spiceOutput(data)
			
			with open(outfile, "w") as f:
				f.write(txt)
				
			if not args.no_print_netlist:
				if args.console:
					print(txt)
				else:
					popup("Spice Opus netlist", txt)
	except PyNetlisterError as e:
		txt=str(e)
		if args.console:
			sys.stderr.write(txt+"\n")
			sys.stderr.flush()
		else:
			popup("PyOPUS KiCad netlister error", txt)
	except:
		txt=traceback.format_exc()
		if args.console:
			sys.stderr.write(txt+"\n")
			sys.stderr.flush()
		else:
			popup("PyOPUS KiCad netlister error", txt)
	
		
		
	
