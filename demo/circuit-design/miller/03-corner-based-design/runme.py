# Test performance evaluator

from pyopus.parallel.mpi import MPI
from pyopus.design.cbd import CornerBasedDesign, generateCorners
from pyopus.parallel.cooperative import cOS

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
				# 'mos': { 'file': 'cmos180n.lib', 'section': 'wcd' },
				'tm': { 'file': 'cmos180n.lib', 'section': 'tm' },
				'wp': { 'file': 'cmos180n.lib', 'section': 'wp' }, 
				'ws': { 'file': 'cmos180n.lib', 'section': 'ws' }, 
				'wo': { 'file': 'cmos180n.lib', 'section': 'wo' }, 
				'wz': { 'file': 'cmos180n.lib', 'section': 'wz' }, 
			}, 
			'options': {
				'method': 'trap'
			}, 
			'params': {
				'ibias': 1e-6, 
				'lev1': -0.5,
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
			'modules': [ 'def', 'tb' ], 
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
			'modules': [ 'def', 'tb' ], 
			'options': {
				'method': 'gear'
			},
			'params': {
				'rin': 1e6,
				'rfb': 1e6
			},	
			'saves': [ ], 
			'command': "dc(-2.0, 2.0, 'lin', 100, 'vin', 'dc')"
		}, 
		'ac': {
			'head' : 'opus', 
			'modules': [ 'def', 'tb' ], 
			'options': {
				'method': 'gear'
			}, 
			'params': {
				'rin': 1e6,
				'rfb': 1e6
			},
			'saves': [ "all()" ], 
			'command': "ac(1, 1e9, 'dec', 10)"
		}, 
		'tran': {
			'head' : 'opus', 
			'modules': [ 'def', 'tb' ], 
			'options': {
				'reltol': 1e-4
			},
			'params': {
				'rin': 0.1e6,
				'rfb': 1e6
			},
			'saves': [ "all()" ], 
			'command': "tran(param['tr']*10, param['pw']*4)"
		}
	}
	
	measures = {
		'isup': {
			'analysis': 'op', 
			'script': "__result=-i('vdd')", 
			'upper': 200e-6, 
		}, 
		'out_op': {
			'analysis': 'op', 
			'expression': "v('out')", 
		},
		# Vgs overdrive (Vgs-Vth)
		'vgs_drv': {
			'analysis': 'op', 
			'expression': "array(map(m.Poverdrive(p, 'vgs', p, 'vth'), ipath(var['mosList'], 'x1', 'm0')))", 
			'vector': True, 
			'lower': 1e-3, 
		}, 
		# Vds overdrive (Vds-Vdsat)
		'vds_drv': {
			'analysis': 'op', 
			'expression': "array(map(m.Poverdrive(p, 'vds', p, 'vdsat'), ipath(var['mosList'], 'x1', 'm0')))", 
			'vector': True, 
			'lower': 1e-3, 
		}, 
		'swing': {
			'analysis': 'dc', 
			'expression': "m.DCswingAtGain(v('out'), v('inp', 'inn'), 0.5, 'out')", 
			'lower': 1.1, 
		},
		'gain': {
			'analysis': 'ac', 
			'expression': "m.ACgain(m.ACtf(v('out'), v('inp', 'inn')))", 
			'lower': 80.0, 
		},
		'ugbw': {
			'analysis': 'ac', 
			'expression': "m.ACugbw(m.ACtf(v('out'), v('inp', 'inn')), scale())", 
			'lower': 20e6, 
		}, 
		'pm': {
			'analysis': 'ac', 
			'expression': "m.ACphaseMargin(m.ACtf(v('out'), v('inp', 'inn')))", 
			'lower': 70.0, 
		}, 
		'undershoot': {
			'analysis': 'tran', 
			'expression': "m.Tundershoot(v('out'), scale(), t1=0.0, t2=(param['pw']+param['tstart']))", 
			'upper': 0.01, 
		},
		'overshoot': {
			'analysis': 'tran', 
			'expression': "m.Tovershoot(v('out'), scale(), t1=(param['pw']+param['tstart']))", 
			'upper': 0.01, 
		},
		'tsetdn': {
			'analysis': 'tran', 
			'expression': "m.TsettlingTime(v('out'), scale(), t1=0.0, t2=(param['pw']+param['tstart']))", 
			'upper': 400e-9,
		}, 
		'tsetup': {
			'analysis': 'tran', 
			'expression': "m.TsettlingTime(v('out'), scale(), t1=(param['pw']+param['tstart'])+param['tr'])", 
			'upper': 400e-9,
		}, 
		'slewdn': {
			'analysis': 'tran', 
			'expression': "m.TslewRate('falling', v('out'), scale(), t1=0.0, t2=(param['pw']+param['tstart']))", 
			'lower': 6e6,
		}, 
		'slewup': {
			'analysis': 'tran', 
			'expression': "m.TslewRate('rising', v('out'), scale(), t1=(param['pw']+param['tstart']))", 
			'lower': 6e6,
		}, 
		'area': {
			'analysis': None,
			'corners': [ 'nom' ], # Evaluate it in only one corner
			'expression': (
				"param['mirr_w']*param['mirr_l']*(2+2+16)"
				"+param['out_w']*param['out_l']*(16)"
				"+param['load_w']*param['load_l']*(2+2)"
				"+param['dif_w']*param['dif_l']*(1+1)"
				"+param['r_out']/1e3*12e-12"
				"+param['c_out']/1e-12*100e-12"
			), 
			'upper': 4000e-12
		}
	}

	# Input parameters specification
	designParams={
		'mirr_w': {
			'lo':	1e-6, 
			'hi':	95e-6, 
			'init': 7.46e-005,
		}, 
		'mirr_wd': {
			'lo':	1e-6, 
			'hi':	95e-6, 
			'init': 7.46e-005,
		}, 
		'mirr_wo': {
			'lo':	1e-6, 
			'hi':	95e-6, 
			'init': 7.46e-005,
		}, 
		'mirr_l': {
			'lo':	0.18e-6, 
			'hi':	4e-6, 
			'init': 5.63e-007,
		}, 
		'out_w': {
			'lo':	1e-6, 
			'hi':	95e-6, 
			'init': 4.800592541419e-005,
		},
		'out_l': {
			'lo':	0.18e-6, 
			'hi':	4e-6, 
			'init': 3.750131780858e-007,
		},
		'load_w': {
			'lo':	1e-6, 
			'hi':	95e-6, 
			'init': 3.486243671853e-005,
		},
		'load_l': {
			'lo':	0.18e-6, 
			'hi':	4e-6, 
			'init': 2.572996921261e-006,
		},
		'dif_w': {
			'lo':	1e-6, 
			'hi':	95e-6, 
			'init': 7.728734451428e-006,
		},
		'dif_l': {
			'lo':	0.18e-6, 
			'hi':	4e-6, 
			'init': 1.082371380389e-006,
		},
		'c_out': {
			'lo':	1e-15, 
			'hi':	10e-12, 
			'init': 8.211596855053e-012,
		},
		'r_out': {
			'lo':	1, 
			'hi':	10e3, 
			'init': 1.968986740568e+001,
		}
	}
	
	# Set these to values that correspond to a nominal transistor (no mismatch)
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
	
	# Operating parameters and transistor model
	# Generate 3*3*4=36 corners
	corners=generateCorners(
		paramSpec={
			'vdd': [1.6, 1.8, 2.0], 
			'temperature': [0.0, 25, 100.0]
		}, 
		modelSpec={
			'mos': ['wp', 'ws', 'wo', 'wz']
		}
	)
	# Add nominal corner
	nominalCorner={
		'nom': {
			'params': {
				'vdd': 1.8, 
				'temperature': 25
			}, 
			'modules': [ 'tm' ]
		}
	}
	corners.update(nominalCorner)
		
	# Performa an initial design in nominal corner using global optimization
	#cbdNom=CornerBasedDesign(
	#	designParams, heads, analyses, measures, nominalCorner, 
	#	fixedParams=[statParams], variables=variables, norms=None, 
	#	method='global', 
	#	evaluatorOptions={'debug': 0}, 
	#	debug=1
	#)
	#nomSolution, aggregator, anCount = cbdNom()
	
	# Use the default (mean of lo and hi) as the initial point
	nomSolution=None
	
	# Prepare parallel environment
	cOS.setVM(MPI(mirrorMap={'*':'.'}))
	
	# Design it across corners with the global optimizer
	cbd=CornerBasedDesign(
		designParams, heads, analyses, measures, corners, 
		fixedParams=[statParams], variables=variables, norms=None, 
		initial=nomSolution, 
		method='global', 
		evaluatorOptions={'debug': 0}, 
		debug=1
	)
	cbd()
	
	cOS.finalize()
	