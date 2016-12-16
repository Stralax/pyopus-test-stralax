__all__ = [ 
	'simulators', 'blankFile', 'blankHead', 
	'blankVariable', 
	'blankStatParam', 'blankOpParam', 'blankDesignParam', 
]

simulators = [
	'SpiceOpus', 
	'HSPICE',
	'Spectre', 
]

blankFile = [ "New file", "" ]

blankHead = [ "New setup", {
	'simulator': "SpiceOpus", 
	'settings': [], 
	'options': [], 
	'params': [], 
	'moddefs': [], 
}]

blankVariable=[ '', '' ]

blankStatParam=[ '', '-10.0', '10.0', 'Normal(0.0,1.0)' ]

blankOpParam=[ '', '', '' ]

blankDesignParam=[ '', '', '' ]
