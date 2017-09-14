# -*- coding: UTF-8 -*-
"""
Basic configuration of the KiCAD XML -> Spice Opus netlister. 

*config* is a dictionary with the following entries:

* ``enumerateNets`` - when set to ``True`` all nets that are not explicitly 
  named are renamed to ``<prefix><number>``. If ``False`` nets keep the names 
  assigned by the CAD tool. All illegal characters are converted to 
  underscores. ``+`` and ``-`` are converted to ``p`` and ``m``, respectively. 
* ``netPrefix`` in the ``<prefix>`` used in renaming. 
* ``netNumbers`` - number of decimal places used for constructing 
  ``<number>``. Numbers that don't fill all the reserved places are prefixed 
  with zeros. If set to ``None`` the number takes as many places as it 
  requires and no prefixing with zeros takes place. 
* ``suppressEnd`` - when set to ``True`` the ``.end`` card is not added. 
  This is useful for dumping include files. ``.end`` is never added to files 
  that define a subcircuit. 
* ``groundNets`` - list of net names that represent the ground. These nets are 
  renamed to ``0``. 
* ``opusSymbolLib`` - name of the KiCAD library that holds the symbols 
  representing SPICE devices and netlist directives. 
* ``skipComponents`` - list holding the names of the Kicad components that 
  represent netlist directives. These components are not handled by the 
  ``devMap`` rules. 

*devMap* specifies how KiCAD devices are netlisted. It is a dictionary with 
pairs of the form ``(library, component)`` as keys. Every entry correspond to 
one KiCAD component from one library. Entries are dictuionaries with the 
following entries. 

* ``nameprefix`` - SPICE device name prefix (one letter) used for this 
  component. Case is ignored. If a refdes does not start with this letter 
  the name is prefixed with this letter. 
* ``spicedev`` - SPICE device name used for this component. Currently not 
  used. 
* ``valueismodel`` - if set to ``True`` the Value field is treated as 
  the model name for the generated SPICE instance. 
* ``valuepar`` - specified the name of the SPICE instance parameter whose 
  value is given by the Value field. If set to ``None`` the Value 
  field does not correspond to any of the instance parameters. 
* ``params`` - the list of field names that correspond to SPICE instance 
  parameters with the same name. 
* ``pinnummap`` - the list of pin nuibers that specifies how pins are 
  mapped to SPICE instance nodes. If this list is missing the pins are 
  dumped in the increasing pin number order. 
* ``pattern`` - string with macros that specifies how SPICE instance(s) 
  correspondint to a component should be generated. The following macros 
  can be used: 
  
  * ``#REF()`` - refdes of a component with an optionally added prefix 
    letter (see ``nameprefix``. 
  * ``#PINS()`` - nets corresponding to pins ordered as specified by 
    ``pinnummap``. 
  * ``#PINS(pin1 pin2 ...)`` - nets corresponding to listed pins
  * ``#MODEL()`` - SPICE model name (specified by Value or Model field)
  * ``#PV(field)`` - the value of the specified field. Expands to 
    an empty string if the field is not specified. 
  * ``#PNV(field)`` - same as ``#PV``, except that the field is 
    formated as ``<fie;d name>=<field value>``. Expands to an 
    empty string if the field is not specified. 
  * ``#PNV()`` - equivalent to ``#PNV(f1) #PNV(f2) ...`` where fields
    ``f1``, ``f2``, ... are specified by ``pinnummap. 

An exception is the entry with ``None`` for key. This is the default 
entry. It is used when no match is found for a component in the `devMap`` 
dictionary. 
"""

__all__ = [ "devMap", "config" ]

# Configuration
config={
	'enumerateNets': True, 
	'netPrefix': "net", 
	'netNumbers': 3, 
	'suppressEnd': False, 
	'groundNets': ["GND", "GNDA", "GNDD", "GNDPWR", "GNDREF"], 
	'opusSymbolLib': "pyopus", 
	'skipComponents': ["INCLUDE", "LIB", "PARAM", "SUBCKT", "SUBCKT_PARAM", "MODEL"], 
}

# Device mapper
devMap={
	("pyopus", "RES"): {
		"nameprefix": "R", 
		"spicedev": "r", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "r", "temp", "tc", "tc1", "tc2", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "RES_SEMI"): {
		"nameprefix": "R", 
		"spicedev": "r", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "w", "l", "temp", "tc", "tc1", "tc2", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "CAP"): {
		"nameprefix": "C", 
		"spicedev": "c", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "c", "ic", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "CAP_SEMI"): {
		"nameprefix": "C", 
		"spicedev": "c", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "w", "l", "ic", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "IND"): {
		"nameprefix": "L", 
		"spicedev": "l", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "l", "ic", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "IND_COUPLING"): {
		"nameprefix": "K", 
		"spicedev": "k", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "k" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PV(Ind1) #PV(Ind2)) #PNV() #PV(Specification)"
	},
	("pyopus", "DIO"): {
		"nameprefix": "D", 
		"spicedev": "d", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "area", "pj", "m", "off", "ic", "temp" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "NPN"): {
		"nameprefix": "Q", 
		"spicedev": "npn", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "area", "m", "off", "ic", "icvbe", "icvce", "temp" ],
		"pinnummap": [ 1, 2, 3 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PNP"): {
		"nameprefix": "Q", 
		"spicedev": "pnp",
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "area", "m", "off", "ic", "icvbe", "icvce", "temp" ],
		"pinnummap": [ 1, 2, 3 ], 
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	}, 
	# TODO: 4-pin BJT
	("pyopus", "NMOS"): {
		"nameprefix": "M", 
		"spicedev": "nmos", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [
			"w", "l", "ad", "as", "pd", "ps", "nrd", "nrs", "m", 
			"off", "nqsmod", "ic", "icvds", "icvgs", "icvbs", 
			"vth0_absdelta", "u0_reldelta", "check", "geo", "temp"
		],
		"pinnummap": [ 1, 2, 3, 4 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PMOS"): {
		"nameprefix": "Q", 
		"spicedev": "pnp",
		"valueismodel": False, 
		"valuepar": None,
		"params" : [
			"w", "l", "ad", "as", "pd", "ps", "nrd", "nrs", "m", 
			"off", "nqsmod", "ic", "icvds", "icvgs", "icvbs", 
			"vth0_absdelta", "u0_reldelta", "check", "geo", "temp"
		],
		"pinnummap": [ 1, 2, 3, 4 ], 
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	}, 
	("pyopus", "NJF"): {
		"nameprefix": "J", 
		"spicedev": "njf", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "area", "m", "off", "ic", "icvds", "icvgs", "temp" ],
		"pinnummap": [ 1, 2, 3 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PJF"): {
		"nameprefix": "J", 
		"spicedev": "pjf", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "area", "m", "off", "ic", "icvds", "icvgs", "temp" ],
		"pinnummap": [ 1, 2, 3 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "NMF"): {
		"nameprefix": "Z", 
		"spicedev": "nmf", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "area", "m", "off", "ic", "icvds", "icvgs" ],
		"pinnummap": [ 1, 2, 3 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PMF"): {
		"nameprefix": "Z", 
		"spicedev": "pmf", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : ["area", "m", "off", "ic", "icvds", "icvgs"],
		"pinnummap": [ 1, 2, 3 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "SW"): {
		"nameprefix": "S", 
		"spicedev": "sw", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "on", "off", "m" ],
		"pinnummap": [ 1, 2, 3, 4 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "CSW"): {
		"nameprefix": "W", 
		"spicedev": "csw", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "on", "off", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS() #PV(Ctlvsrc)) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "ISRC"): {
		"nameprefix": "I", 
		"spicedev": "isrc", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "dc", "ac", "acmag", "acphase", "pulse", "sin", "exp", "pwl", "sffm", "m", "nolift" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "VSRC"): {
		"nameprefix": "V", 
		"spicedev": "vsrc", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "dc", "ac", "acmag", "acphase", "pulse", "sin", "exp", "pwl", "sffm", "m", "nolift" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "VSRC_NONLIN"): {
		"nameprefix": "B", 
		"spicedev": "asrc", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "v", "m" ], 
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	}, 
	("pyopus", "ISRC_NONLIN"): {
		"nameprefix": "B", 
		"spicedev": "asrc", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "i", "m" ], 
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "VCVS"): {
		"nameprefix": "E", 
		"spicedev": "vcvs", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "gain", "m" ],
		"pinnummap": [ 1, 2, 3, 4 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	}, 
	("pyopus", "CCCS"): {
		"nameprefix": "F", 
		"spicedev": "cccs", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "gain", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS() #PV(Ctlvsrc)) #PNV() #PV(Specification)"
	}, 
	("pyopus", "VCCS"): {
		"nameprefix": "G", 
		"spicedev": "vccs", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "gain", "m" ],
		"pinnummap": [ 1, 2, 3, 4 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "CCVS"): {
		"nameprefix": "H", 
		"spicedev": "ccvs", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "gain", "m" ],
		"pinnummap": [ 1, 2 ],
		"pattern": "#REF() (#PINS() #PV(Ctlvsrc)) #PNV() #PV(Specification)"
	},
	("pyopus", "LOSSLESS_LINE"): {
		"nameprefix": "T", 
		"spicedev": "tra", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "z0", "td", "f", "nl", "ic", "v1", "v2", "i1", "i2", "rel", "abs", "m" ],
		"pinnummap": [ 1, 2, 3, 4 ],
		"pattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "LOSSY_LINE"): {
		"nameprefix": "O", 
		"spicedev": "tra", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "ic", "v1", "v2", "i1", "i2", "m" ],
		"pinnummap": [ 1, 2, 3, 4 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	}, 
	("pyopus", "URC_LINE"): {
		"nameprefix": "U", 
		"spicedev": "urc", 
		"valueismodel": False, 
		"valuepar": None,
		"params" : [ "l", "n", "m" ],
		"pinnummap": [ 1, 2, 3 ],
		"pattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	
	# By default a device is treated as a subcircuit
	# Pins are ordered by their pinnum
	# Value is the subcircuit definition name
	# Valid parameters are specified by 'Specification' attribute of symbol
	# If Model attribute is specified it overrides Value and sets the model name
	(None, None): {
		"nameprefix": "x",
		"spicedev": "subcircuit",  
		"valueismodel": True, 
		"valuepar": None, 
		"params": [], 
		"pattern": "#REF() (#PINS()) #MODEL() #PV(Specification)"
	}
}

