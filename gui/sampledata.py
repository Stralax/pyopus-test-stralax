
__all_ = [ 'data' ]

data = {
	'info': {
		'version': '1.0', 
		'description': '', 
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
		[ 'spectre', {
			'simulator': 'SPECTRE', 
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
		# name num|string|numlist|stringlist|expression pythonic_expression
		[ 'nmoslist', 'mn1 mn2' ],
		[ 'pmoslist', '#["mp1", "mp2"]' ],
		# [ 'apmoslist', '#1/0' ],
	], 
	'analyses': [
		[ 'ac', {
			'head': 'spectre', 
			'modules': [ 
				['def'], 
				['tm']
			], 
			'options': [
				[ 'reltol', '1e-4' ], 
			], 
			'params': [
				[ 'v1', '1.1' ], 
				[ 'v2', '1.2' ], 
			], 
			'saves': [
				[ 'default', ''],
				[ 'voltage', 'a1 a2 a3' ],
				[ 'devcurrent', 'vdd vin' ],
				[ 'devvar', 'm1 m2 m3 m4 ; vds vgs vdsat vth' ],
				[ 'expression', "p(ipath(var['nmosList'], 'x1', 'm0'), ['vgs', 'vth', 'vds', 'vdsat'])"]
			], 
			'command': "ac(1, 1e12, 'dec', 10)"
		}], 
		[ 'dc', {
			'head': 'spectre', 
			'modules': [ 
				['tm']
			], 
			'options': [], 
			'params': [], 
			'saves': [
				[ 'default', '', '' ],
			], 
			'command': "dc(-2.0, 2.0, 'lin', 100, 'vin', 'dc')"
		}],
		[ 'tran', {
			'head': 'spectre', 
			'modules': [ 
				['def'], 
			], 
			'options': [], 
			'params': [], 
			'saves': [
				[ 'default', '', '' ],
			], 
			'command': "tran(1e-6, 1e-3)"
		}],
	], 
	'measures': [
		[ 'swing', {
			'analysis': 'dc', 
			'depends': [], 
			'expression': "m.DCswingAtGain(v('out'), v('inp', 'inn'), 0.5, 'out')", 
			'type': 'scalar', 
			'components': "", 
		}], 
		[ 'gain', {
			'analysis': 'ac', 
			'depends': [], 
			'expression': """
__result=m.ACmag(m.ACtf(v('out'), v('inp', 'inn')))[0]
""", 
			'type': "vectornamed", 
			'components': "c1 c2 c3 c4", 
		}], 
		[ 'vgs_drv', {
			'analysis': 'op', 
			'depends': [], 
			'expression': "vgs_drv=array(map(m.Poverdrive(p, 'vgs', p, 'vth'), ipath(var['mosList'], 'x1', 'm0')))", 
			'type': 'scalar', 
			'components': "var['nmosList']", 
		}],
		[ 'cmrr', {
			'analysis': '', 
			'depends': [['gain'], ['gain_com']],
			'expression': "param['mirr_w']*param['mirr_l']", 
			'type': 'scalar', 
			'components': "", 
		}],
		[ 'area', {
			'analysis': '', 
			'depends': [], 
			'expression': "param['mirr_w']*param['mirr_l']", 
			'type': 'scalar', 
			'components': "", 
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
		[ "Nominal design", {
				'type': 'cbd', 
				'requirements': [
					['gain',  '60.0', '', '10.0'], 
					['swing', '1.2', '', '0.1'], 
				], 
				'initial': [
					[ 'mirrw', '10e-6' ], 
					[ 'mirrl', '2e-6' ]
				], 
				'corners': [
					[ 'nominal', {
						'params': [
						], 
						'modules': [
						], 
					}], 
				], 
				'settings': {
				}, 
				'output': {
				}
			},
		], 
		[ "Corner design", {
				'type': 'cbd', 
			}, 
		]
	],
}
