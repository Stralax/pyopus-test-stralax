# -*- coding: UTF-8 -*-
"""
Basic configuration of the KiCAD XML -> Spice Opus netlister. 

*config* is a dictionary with the following entries:

* ``EnumerateNets`` - when set to ``True`` all nets that are not explicitly 
  named (nets that match the ``RenameNetPattern`` regular expression) are 
  renamed to ``<prefix><number>``. If ``False`` nets keep the names 
  assigned by the CAD tool. All illegal characters are converted to 
  underscores. ``+`` and ``-`` are converted to ``p`` and ``m``, respectively. 
* ``RenameNetPattern`` - nets that match this regular expression
  are renamed to ``<prefix><number>``.  A new name is generated based on 
  ``NetPrefix`` and ``NetNumbeers``. 
* ``NetPrefix`` in the ``<prefix>`` used in renaming. 
* ``NetNumbers`` - number of decimal places used for constructing 
  ``<number>``. Numbers that don't fill all the reserved places are prefixed 
  with zeros. If set to ``None`` the number takes as many places as it 
  requires and no prefixing with zeros takes place. 
* ``GroundNets`` - list of net names that represent the ground. These nets are 
  renamed to ``0``. 
* ``SymbolLib`` - name of the KiCAD library that holds the symbols 
  representing SPICE devices and netlist directives. 
* ``Components`` - list holding the names of the Kicad components that 
  represent netlist directives. These components are not handled by the 
  ``devMap`` rules. 
* ``SuppressEnd`` - when set to ``True`` the ``.end`` card is not added. 
  This is useful for dumping include files. ``.end`` is never added to files 
  that define a subcircuit. 

*devMap* specifies how KiCAD devices are netlisted. It is a dictionary with 
pairs of the form ``(library, component)`` as keys. Every entry correspond to 
one KiCAD component from one library. Entries are dictuionaries with the 
following entries. 

* ``NamePrefix`` - SPICE device name prefix (one letter) used for this 
  component. Case is ignored. If a refdes does not start with this letter 
  the name is prefixed with this letter. 
* ``SpiceDevice`` - SPICE device name used for this component. 
  Currently not used. 
* ``ValueIsModel`` - if set to ``True`` the Value field is treated as 
  the model name for the generated SPICE instance. 
* ``ValueParameter`` - specified the name of the SPICE instance parameter whose 
  value is given by the Value field. If set to ``None`` the Value 
  field does not correspond to any of the instance parameters. 
  If a field with the same name as given by ``ValueParameter`` already 
  exists the value of the ``Value`` field will override it. 
  If the parameter is not listed in ``Parameters`` it will not be dumped via 
  ``##PNV()``. You will have to explicitly list it in the ``Pattern`` as 
  ``#PNV(<parameter name>``. 
* ``Parameters`` - the list of field names that correspond to SPICE instance 
  parameters with the same name. 
* ``PinMap`` - the list of pin nuibers that specifies how pins are 
  mapped to SPICE instance nodes. 
* ``OutPattern`` - string with macros that specifies how SPICE instance(s) 
  correspondint to a component should be generated. The following macros 
  can be used: 
  
  * ``#REF()`` - refdes of a component with an optionally added prefix 
    letter (see ``NamePrefix``. 
  * ``#PINS()`` - nets corresponding to pins ordered as specified by 
    ``PinMap``. 
  * ``#PINS(pin1 pin2 ...)`` - nets corresponding to listed pins
  * ``#MODEL()`` - SPICE model name (specified by Value or Model field)
  * ``PARAM()`` - expands to ``param:`` if at least one parameter is 
    specified. Otherwise expands to an empty string. 
    Only parameters that are listed under ``Parameters`` devMap setting
    or ``Parameters`` field of the component are considered when counting 
    passed parameters. Parameters passed via ``Specification`` field do 
    not count. 
  * ``#PV(field)`` - the value of the specified field. Expands to 
    an empty string if the field is not specified. Parameter with ``-`` 
    as value are treated as boolean parameters set to ``True``. For such 
    parameters the name of the parameter is returned. 
  * ``#PNV(field)`` - same as ``#PV``, except that the field is 
    formated as ``<field name>=<field value>``. Expands to an 
    empty string if the field is not specified. Parameter with ``-`` 
    as value are treated as boolean parameters set to ``True``. For such 
    parameters the name of the parameter is returned. 
  * ``#PNV()`` - equivalent to ``#PNV(f1) #PNV(f2) ...`` where fields
    ``f1``, ``f2``, ... are specified by ``PinMap. 

All the settings specified for a components in the *devMap* can be 
overridden by component attributes with corresponding names. 
The ``Parameters`` attribute must be specified as a space-separated list 
of parameter names. The ``PinMap`` attribute must be specified as a 
space-separated list of pin numbers. 

The default for ``NamePrefix`` is ``None`` (i.e. all device names are OK). 

The default for ``ValueIsModel`` is ``False``. 

The default for ``ValueParameter`` is ``None``. 

If ``Parameters`` is not defined it is assumed to be an empty list. 

If ``PinMap`` is not defined the pins are dumped in the increasing pin 
number order. 

Not specifying an ``OutPattern`` (either in *devMap* or as an attribute) 
results in an error. 

Every element is netlisted in such manner that the value of the Specification 
attribute is added at the end of the netlist line specifying the element. 
This makes it possible to quickly and easily add arbitrary parameters to the 
elements in the netlist. It is also used by the two independent sources for 
describing the type and the value of the source (i.e. AC, DC, PULSE, ...). 

The *devMap* entry with ``(None, None)`` for key is the default entry. 
It is used when no match is found for a component in the *devMap* dictionary. 
"""

__all__ = [ "devMap", "config" ]

# Configuration
config={
	'EnumerateNets': True, 
	'RenameNetPattern': r"^Net-\(", 
	'NetPrefix': "net", 
	'NetNumbers': 3, 
	'GroundNets': ["GND", "GNDA", "GNDD", "GNDPWR", "GNDREF"], 
	'SymbolLib': "pyopus", 
	'Components': ["INCLUDE", "LIB", "PARAM", "SUBCKT", "SUBCKT_PARAM", "MODEL", "SUPPRESS_END"], 
	'SuppressEnd': False, 
}

# Device mapper
devMap={
	("pyopus", "RES"): {
		"NamePrefix": "R", 
		"SpiceDevice": "r", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "r", "temp", "tc", "tc1", "tc2", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "RES_SEMI"): {
		"NamePrefix": "R", 
		"SpiceDevice": "r", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "w", "l", "temp", "tc", "tc1", "tc2", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "CAP"): {
		"NamePrefix": "C", 
		"SpiceDevice": "c", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "c", "ic", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "CAP_SEMI"): {
		"NamePrefix": "C", 
		"SpiceDevice": "c", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "w", "l", "ic", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "IND"): {
		"NamePrefix": "L", 
		"SpiceDevice": "l", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "l", "ic", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "IND_COUPLING"): {
		"NamePrefix": "K", 
		"SpiceDevice": "k", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "k" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PV(Ind1) #PV(Ind2)) #PNV() #PV(Specification)"
	},
	("pyopus", "DIO"): {
		"NamePrefix": "D", 
		"SpiceDevice": "d", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "area", "pj", "m", "off", "ic", "temp" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "NPN"): {
		"NamePrefix": "Q", 
		"SpiceDevice": "npn", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "area", "m", "off", "ic", "icvbe", "icvce", "temp" ],
		"PinMap": [ 1, 2, 3 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PNP"): {
		"NamePrefix": "Q", 
		"SpiceDevice": "pnp",
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "area", "m", "off", "ic", "icvbe", "icvce", "temp" ],
		"PinMap": [ 1, 2, 3 ], 
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	}, 
	# TODO: 4-pin BJT
	("pyopus", "NMOS"): {
		"NamePrefix": "M", 
		"SpiceDevice": "nmos", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [
			"w", "l", "ad", "as", "pd", "ps", "nrd", "nrs", "m", 
			"off", "nqsmod", "ic", "icvds", "icvgs", "icvbs", 
			"vth0_absdelta", "u0_reldelta", "check", "geo", "temp"
		],
		"PinMap": [ 1, 2, 3, 4 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PMOS"): {
		"NamePrefix": "Q", 
		"SpiceDevice": "pnp",
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [
			"w", "l", "ad", "as", "pd", "ps", "nrd", "nrs", "m", 
			"off", "nqsmod", "ic", "icvds", "icvgs", "icvbs", 
			"vth0_absdelta", "u0_reldelta", "check", "geo", "temp"
		],
		"PinMap": [ 1, 2, 3, 4 ], 
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	}, 
	("pyopus", "NJF"): {
		"NamePrefix": "J", 
		"SpiceDevice": "njf", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "area", "m", "off", "ic", "icvds", "icvgs", "temp" ],
		"PinMap": [ 1, 2, 3 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PJF"): {
		"NamePrefix": "J", 
		"SpiceDevice": "pjf", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "area", "m", "off", "ic", "icvds", "icvgs", "temp" ],
		"PinMap": [ 1, 2, 3 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "NMF"): {
		"NamePrefix": "Z", 
		"SpiceDevice": "nmf", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "area", "m", "off", "ic", "icvds", "icvgs" ],
		"PinMap": [ 1, 2, 3 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "PMF"): {
		"NamePrefix": "Z", 
		"SpiceDevice": "pmf", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : ["area", "m", "off", "ic", "icvds", "icvgs"],
		"PinMap": [ 1, 2, 3 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "SW"): {
		"NamePrefix": "S", 
		"SpiceDevice": "sw", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "on", "off", "m" ],
		"PinMap": [ 1, 2, 3, 4 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "CSW"): {
		"NamePrefix": "W", 
		"SpiceDevice": "csw", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "on", "off", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS() #PV(Ctlvsrc)) #MODEL() #PNV() #PV(Specification)"
	},
	("pyopus", "ISRC"): {
		"NamePrefix": "I", 
		"SpiceDevice": "isrc", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "dc", "ac", "acmag", "acphase", "pulse", "sin", "exp", "pwl", "sffm", "m", "nolift" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "VSRC"): {
		"NamePrefix": "V", 
		"SpiceDevice": "vsrc", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "dc", "ac", "acmag", "acphase", "pulse", "sin", "exp", "pwl", "sffm", "m", "nolift" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "VSRC_NONLIN"): {
		"NamePrefix": "B", 
		"SpiceDevice": "asrc", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "v", "m" ], 
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	}, 
	("pyopus", "ISRC_NONLIN"): {
		"NamePrefix": "B", 
		"SpiceDevice": "asrc", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "i", "m" ], 
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "VCVS"): {
		"NamePrefix": "E", 
		"SpiceDevice": "vcvs", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "gain", "m" ],
		"PinMap": [ 1, 2, 3, 4 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	}, 
	("pyopus", "CCCS"): {
		"NamePrefix": "F", 
		"SpiceDevice": "cccs", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "gain", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS() #PV(Ctlvsrc)) #PNV() #PV(Specification)"
	}, 
	("pyopus", "VCCS"): {
		"NamePrefix": "G", 
		"SpiceDevice": "vccs", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "gain", "m" ],
		"PinMap": [ 1, 2, 3, 4 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "CCVS"): {
		"NamePrefix": "H", 
		"SpiceDevice": "ccvs", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "gain", "m" ],
		"PinMap": [ 1, 2 ],
		"OutPattern": "#REF() (#PINS() #PV(Ctlvsrc)) #PNV() #PV(Specification)"
	},
	("pyopus", "LOSSLESS_LINE"): {
		"NamePrefix": "T", 
		"SpiceDevice": "tra", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "z0", "td", "f", "nl", "ic", "v1", "v2", "i1", "i2", "rel", "abs", "m" ],
		"PinMap": [ 1, 2, 3, 4 ],
		"OutPattern": "#REF() (#PINS()) #PNV() #PV(Specification)"
	},
	("pyopus", "LOSSY_LINE"): {
		"NamePrefix": "O", 
		"SpiceDevice": "tra", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "ic", "v1", "v2", "i1", "i2", "m" ],
		"PinMap": [ 1, 2, 3, 4 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	}, 
	("pyopus", "URC_LINE"): {
		"NamePrefix": "U", 
		"SpiceDevice": "urc", 
		"ValueIsModel": False, 
		"ValueParameter": None,
		"Parameters" : [ "l", "n", "m" ],
		"PinMap": [ 1, 2, 3 ],
		"OutPattern": "#REF() (#PINS()) #MODEL() #PNV() #PV(Specification)"
	},
	
	# By default a device is treated as a subcircuit
	# Pins are ordered by their pinnum
	# Value is the subcircuit definition name
	# Valid parameters are specified by 'Specification' attribute of symbol
	# If Model attribute is specified it overrides Value and sets the model name
	(None, None): {
		"NamePrefix": "x",
		"SpiceDevice": "subcircuit",  
		"ValueIsModel": True, 
		"ValueParameter": None, 
		"Parameters": [], 
		"OutPattern": "#REF() (#PINS()) #MODEL() #PARAM() #PNV() #PV(Specification)"
	}
}

