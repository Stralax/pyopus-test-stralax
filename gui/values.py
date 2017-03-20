from translator import Translator

__all__ = [ 
	'simulators', 'optimizers', 'varTypes', 'blankFile', 'blankHead', 
	'blankVariable', 
	'blankStatParam', 'blankOpParam', 'blankDesignParam', 
	'blankAnalysis', 'blankSave', 
	'blankMeasure', 
	'simulatorTranslator', 'varTypeTranslator' 
]	

simulators = [
	[ 'SPICE OPUS', 		'SpiceOpus' ], 
	[ 'Synopsys HSPICE',	'HSPICE' ], 
	[ 'Cadence Spectre', 	'SPECTRE' ],
]

optimizers = [
	[ 'PSADE (global)', 					'ParallelSADE' ],
	[ 'Differential evolution (global)', 	'DifferentialEvolution' ], 
	[ 'QPMADS',								'QPMADS' ], 
	[ 'Box\'s constrained simplex', 		'BoxComplex' ],
	[ 'Hooke-Jeeves', 						'HookeJeeves' ],
]

simulatorTranslator = Translator(simulators)

saveTypes = [
	[ 'Default', 	'default' ], 
	[ 'Voltage', 	'voltage' ], 
	[ 'Current', 	'devcurrent' ],
	[ 'Property', 	'devvar' ], 
	[ 'Advanced',	'expression' ]
]

measureTypes = [
	[ 'Scalar', 'scalar' ], 
	[ 'Vector, enumerated components', 'vector' ],
	[ 'Vector, named components', 'vectornamed' ],
	[ 'Vector, components named by expression', 'vectornamedexpr' ], 
]

saveTypeTranslator = Translator(saveTypes)


blankFile = [ "New file", "" ]

blankHead = [ "New setup", {
	'simulator': "SpiceOpus", 
	'settings': [], 
	'options': [], 
	'params': [], 
	'moddefs': [], 
}]

blankVariable=[ '', 'stringlist', '' ]

blankStatParam=[ '', '-10.0', '10.0', 'Normal(0.0,1.0)' ]

blankOpParam=[ '', '', '' ]

blankDesignParam=[ '', '', '' ]

blankAnalysis=[
	"New analysis", {
		'head': '', 
		'modules': [], 
		'options': [], 
		'params': [], 
		'saves': [], 
		'command': ""
	}
]
	
blankSave=[ 'default', '' ]

blankMeasure=[
	"New measure", {
		'analysis': '', 
		'type': 'scalar', 
		'components': "", 
		'depends': '', 
		'expression': "", 
	}
]