# Test performance evaluator

from pyopus.evaluator.performance import PerformanceEvaluator

if __name__=='__main__':
	heads = {
		'opus': {
			'simulator': 'SpiceOpus', 
			'settings': {
				'debug': 0
			}, 
			'moddefs': {
				'def':     { 'file': 'opamp.inc' }, 
				'tb':      { 'file': 'topdc.inc' }, 
				'mos': { 'file': 'cmos180n.lib', 'section': 'wcd' }, 
			}, 
			'options': {
				'method': 'trap'
			}, 
			'params': {
				'ibias': 1e-6, 
				'lev1': 0.0,
				'lev2': 0.5,
				'tstart': 1e-9, 
				'tr': 1e-9, 
				'tf': 1e-9, 
				'pw': 500e-9
			}
		}
	}
			
	variables={
		'mosList': [ 'xmn2', 'xmn3', 'xmn1', 'xmn1b', 'xmn4', 'xmp1', 'xmp2', 'xmp3' ]
	}

	analyses = {
		'op': {
			'head': 'opus', 
			'modules': [ 'def', 'tb', 'mos' ], 
			'options': {
				'method': 'gear'
			}, 
			'params': {
				'rin': 1e6,
				'rfb': 1e6
			},
			# Save current through vdd. Save voltages at inp, inn, and out. 
			# Save vgs, vth, vds, and vdsat for mn2, mn3, and mn1. 
			'saves': [ 
				"all()", 
				"p(ipath(var['mosList'], 'x1', 'm0'), ['vgs', 'vth', 'vds', 'vdsat'])"
			],  
			'command': "op()"
		}, 
		'dc': {
			'head': 'opus', 
			'modules': [ 'def', 'tb', 'mos' ], 
			'options': {
				'method': 'gear'
			},
			'params': {
				'rin': 1e6,
				'rfb': 1e6
			},	
			'saves': [ ], 
			'command': "dc(-2.0, 2.0, 'lin', 100, 'vin', 'dc')"
		}
	}
	
	measures = {
		'isup': {
			'analysis': 'op', 
			'script': "__result=-i('vdd')"
		}, 
		'out_op': {
			'analysis': 'op', 
			'expression': "v('out')"
		},
		# Vgs overdrive (Vgs-Vth)
		'vgs_drv': {
			'analysis': 'op', 
			'expression': "array(map(m.Poverdrive(p, 'vgs', p, 'vth'), ipath(var['mosList'], 'x1', 'm0')))", 
			'vector': True
		}, 
		# Vds overdrive (Vds-Vdsat)
		'vds_drv': {
			'analysis': 'op', 
			'expression': "array(map(m.Poverdrive(p, 'vds', p, 'vdsat'), ipath(var['mosList'], 'x1', 'm0')))", 
			'vector': True
		}, 
		'swing': {
			'analysis': 'dc', 
			'expression': "m.DCswingAtGain(v('out'), v('inp', 'inn'), 0.5, 'out')"
		},
		'area': {
			'analysis': None, 
			'expression': (
				"param['mirr_w']*param['mirr_l']*(2+2+16)"
				"+param['out_w']*param['out_l']*(16)"
				"+param['load_w']*param['load_l']*(2+2)"
				"+param['dif_w']*param['dif_l']*(1+1)"
				"+param['r_out']/1e3*12e-12"
				"+param['c_out']/1e-12*100e-12"
			)
		}
	}

	# Input parameters
	designParams={
		'mirr_w':  7.46e-005,
		'mirr_wd': 7.46e-005, 
		'mirr_wo': 7.46e-005, 
		'mirr_l':  5.63e-007, 
		'out_w':   4.800592541419e-005,
		'out_l':   3.750131780858e-007,
		'load_w':  3.486243671853e-005,
		'load_l':  2.572996921261e-006,
		'dif_w':   7.728734451428e-006,
		'dif_l':   1.082371380389e-006,
		'c_out':   8.211596855053e-012,
		'r_out':   1.968986740568e+001
	}
	
	opParams={
		'vdd': 1.8, 
		'temperature': 25
	}
	
	statParams={
		'p1vt':  0.0, 'p1u0':  0.0,
		'p2vt':  0.0, 'p2u0':  0.0, 
		'p3vt':  0.0, 'p3u0':  0.0,
		'n1bvt': 0.0, 'n1bu0': 0.0, 
		'n1vt':  0.0, 'n1u0':  0.0,
		'n2vt':  0.0, 'n2u0':  0.0,
		'n3vt':  0.0, 'n3u0':  0.0,
		'n4vt':  0.0, 'n4u0':  0.0,
	}
	
	pe=PerformanceEvaluator(heads, analyses, measures, variables=variables, debug=2)
	results=pe([designParams, opParams, statParams])

	print("")
	print(pe.formatResults(nMeasureName=10, nCornerName=15))

	pe.finalize()
