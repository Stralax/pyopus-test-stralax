
__all_ = [ 'data' ]

data = {
	'info': {
		'version': '1.0', 
	}, 
	'files': [
		[
			'netlist.cir', 'hello world'
		], 
		[
			'wrapper.inc', 'hello again'
		]
	], 
	'heads': [
		[ 'hspice', {
			'simulator': 'HSPICE', 
			'settings': [
				[ 'debug', '0' ], 
			], 
			'options': [
				[ 'method', 'trap' ], 
			], 
			'params': [
				[ 'ibias', '100e-6' ], 
				[ 'rload', '100e6' ],
			], 
			'moddefs': [
				[ 'def', 'opamp.inc', '' ], 
				[ 'tm', 'cmos180n.lib', 'tm' ],
			]
		}], 
	], 
	'variables': [
	], 
	'analyses': [
		[ 'ac', {
		}], 
		[ 'dc', {
		}],
		[ 'tran', {
		}],
	], 
	'measures': [
		[ 'swing', {
		}], 
		[ 'gain', {
		}], 
		[ 'pm', {
		}],
		[ 'ugbw', {
		}], 
		[ 'area', {
		}], 
	], 
	'designpar': [
	], 
	'oppar': [
	], 
	'statpar': [
		[ 'p1', '-10.0', '10.0', 'Normal(0.0,1.0)' ],
		[ 'p2', '-10.0', '10.0', 'Normal(0.0,1.0)' ], 
	], 
	'tasks': [
	],
}
