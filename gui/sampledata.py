
__all_ = [ 'data' ]

data = {
	'info': {
		'version': '1.0', 
	}, 
	'files': [
		# name content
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
		# name pythonic_expression
		[ 'nmoslist', '["mn1", "mn2"]' ],
		[ 'pmoslist', '["mp1", "mp2"]' ], 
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
		# name low high initial
		[ 'mirrw', '1e-6', '95e-6', '10e-6' ], 
		[ 'mirrl', '0.18e-6', '4e-6', '2e-6' ]
	], 
	'oppar': [
		# name low high nominal
		[ 'vdd', '1.6', '2.0', '1.8' ], 
		[ 'temperature', '0', '80', '25' ], 
	], 
	'statpar': [
		# name low high distribution
		[ 'p1', '-10.0', '10.0', 'Normal(0.0,1.0)' ],
		[ 'p2', '-10.0', '10.0', 'Normal(0.0,1.0)' ], 
	], 
	'tasks': [
	],
}
