# -*- coding: UTF-8 -*-
"""
Main KiCad netlister module. 

Invoke it by running
	
	python3 -m pyopus.netlister.kicad <options>

Command line arguments:

* ``-t``, ``--console`` - run in console mode. Displays output and errors in 
  console. 
* ``-c``, ``--config-file`` - read a config file in JSON format the config. 
  The read configuration is added to the default configuration. On conflicts 
  the read configuration is used. 
* ``-p``, ``--print-netlist`` - on success prints or displays teh netlist in 
  a popup window
* ``-d``, ``--dump-config`` - dumps the configuration in JSON format to 
  STDOUT. Does not generate a netlist. Useful for debugging and creating an 
  initial configuration file for customizing netlist generation. 
* ``-i``, ``--input-file`` - input KiCad XML netlist file
* ``-o``, ``--output-file`` - output Spice Opus netlist file

To use it from KiCad, select Tools/Generate Netlist File in Eeschema menu. 
Click "Add Plugin" and enter::

  python3 -m pyopus.netlister.kicad -p -i "%I" -o "%O"

as the "Netlist command". Under windows the command should be:: 

  python.exe -m pyopus.netlister.kicad -p -i "%I" -o "%O"

Enter::

  Spice Opus

as the "Title". A new tab named "Spice Opus" will appear. You only need to 
do this once. KiCad will store your settings in its configuration. Make 
sure python.exe/python3 is in your path. also make sure PyOPUS installation 
folder is listed in the PYTHONPATH environmental variable if PyOPUS is not 
installed in Python libraries folder. 

To generate a Spice Opus netlist, select the "Spice Opus" tab, click on 
"Generate" and select an output file for the netlist. A window with the 
generated netlist will pop up. In case of an error the window will show 
the error message. To disable the popup window and show it only in case 
of an error, remove the -p option. 
"""

import argparse, json, traceback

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
		help="read a config file in JSON format"
	)
	parser.add_argument(
		"-p", "--print-netlist", 
		help="print/display netlist on success", 
		action="store_true"
	)
	
	parser.add_argument(
		"-d", "--dump-config", 
		help="dump configuration in JSON format to STDOUT", 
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
		help="output netlist file (defaults to netlist.cir)"
	)
	
	args=parser.parse_args()
	
	try:
		# Read JSON config file
		if args.config_file is not None:
			# Read file
			with open(args.config_file, "r") as f:
				txt=f.read(-1)
			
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
		
		if args.dump_config:
			# Dump merged config
			cfg={
				'config': config, 
				'devMap': [ [key[0], key[1], devMap[key] ]for key in devMap.keys() ]
			}
			print(json.dumps(cfg, indent=4))
		else:
			# Generate netlist
			if args.input_file:
				infile=args.input_file
			else:
				infile="netlist.xml"
				
			if args.output_file:
				outfile=args.output_file
			else:
				outfile="netlist.cir"
			
			# Read XML netlist
			data=readKicadXML(infile)
			txt=spiceOutput(data)
			
			with open(outfile, "w") as f:
				f.write(txt)
				
			if args.print_netlist:
				if args.console:
					print(txt)
				else:
					popup("Spice Opus netlist", txt)
	except PyNetlisterError as e:
		txt=str(e)
		if args.console:
			print(txt)
		else:
			popup("PyOPUS KiCad netlister error", txt)
	except:
		txt=traceback.format_exc()
		if args.console:
			print(txt)
		else:
			popup("PyOPUS KiCad netlister error", txt)
	
		
		
	
