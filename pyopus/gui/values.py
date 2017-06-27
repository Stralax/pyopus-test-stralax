from .translator import Translator

__all__ = [ 
	'simulators', 'optimizers', 'blankFile', 'blankHead', 
	'blankVariable', 
	'blankStatParam', 'blankOpParam', 'blankDesignParam', 
	'blankAnalysis', 'blankSave', 
	'blankMeasure', 'blankCorner', 
	'simulatorTranslator', 
	'blankProject', 'version', 
]	

version="1.0"

simulators = [
	[ 'SPICE OPUS', 		'SpiceOpus' ], 
	[ 'Synopsys HSPICE',	'HSPICE' ], 
	[ 'Cadence Spectre', 	'SPECTRE' ],
]

optimizers = [
	[ 'Evaluate only',						'none' ], 
	[ 'PSADE (global)', 					'ParallelSADE' ],
	[ 'Differential evolution (global)', 	'DifferentialEvolution' ], 
	[ 'QPMADS',								'QPMADS' ], 
	[ 'Box\'s constrained simplex', 		'BoxComplex' ],
	[ 'Hooke-Jeeves', 						'HookeJeeves' ],
]

simulatorTranslator = Translator(simulators)

saveTypes = [
	[ 'Default', 	'default' ], 
	[ 'Node Voltage', 	'voltage' ], 
	[ 'Device Current', 	'devcurrent' ],
	[ 'Device Property', 	'devvar' ], 
	[ 'Advanced (Expression)',	'expression' ]
]

saveTypeTranslator = Translator(saveTypes)

cbdSaveWaveforms = [
	[ 'Never', 'never' ], 
	[ 'Only for verification across corners', 'verification' ],
	[ 'For every saved result', 'always' ], 
]

blankFile = [ "New file", { 'external': False, 'content': "" } ]

blankHead = [ "New setup", {
	'simulator': "SpiceOpus", 
	'settings': [], 
	'options': [], 
	'params': [], 
	'moddefs': [], 
}]

blankVariable=[ 'New variable', '' ]

blankStatParam=[ '', '-10.0', '10.0', 'Normal(0.0,1.0)' ]

blankOpParam=[ '', '', '', '' ]

blankDesignParam=[ '', '', '', '' ]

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
		'depends': [], 
		'expression': "", 
		'vector': False, 
		'components': "", 
	}
]
	
blankCorner=[
	'New corner', {
		'heads': [], 
		'params': [], 
		'modules': [], 
	}
]
	
blankProject = {
	'info': {
		'version': version, 
		'description': '', 
	}, 
	'files': [], 
	'heads': [], 
	'variables': [], 
	'analyses': [], 
	'measures': [], 
	'designpar': [], 
	'oppar': [], 
	'statpar': [], 
	'tasks': [],
}

