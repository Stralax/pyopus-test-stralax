#!/usr/bin/env python3
"""
Regression test of the grid-restrained Nelder-Mead optimizer
(pyopus.optimizer.grnm). Based on demo/optimizer/grnm.py.

Run from the repository root:

    python3 tests/test_grnm.py

The optimizer is run with the settings from the demo on a subset of the MGH
test suite used in the demo (8 of 39 problems), and with the originalGrid and
gridRestrainInitial options. The subset includes the McKinnon function with
the initial simplex for which the original Nelder-Mead algorithm converges to
a non-stationary point. The grid-restrained algorithm converges to a
stationary point on all problems. The algorithm is deterministic. The final
cost function value must not be worse than the reference value stored in
tests/data/grnm_reference.json (within tolerance) and the final point must be
close to the known solution. The number of function evaluations is only
reported.

NumPy deprecation warnings are turned into errors while the optimizer runs.

To regenerate the reference file (after verifying the optimizer is correct)
run

    python3 tests/test_grnm.py --regenerate
"""
import os, sys, json, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.grnm import GRNelderMead
from pyopus.problems import mgh

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "grnm_reference.json")

# Final f may be worse than the reference by at most this much
RTOL=1e-6
ATOL=1e-10

# Settings from the demo
SETTINGS={"maxiter": 100000}

# McKinnon's initial simplex for which the original NM converges to (0,0)
# which is not a stationary point (the minimum is at (0,-0.5))
MCKINNON_SIMPLEX=np.array([
	[0.0, 0.0],
	[1.0, 1.0],
	[(1.0+np.sqrt(33.0))/8.0, (1.0-np.sqrt(33.0))/8.0]
])

# Cases: (problem, initial simplex or None, optimizer arguments, solution, f at solution)
def cases():
	return {
		"Rosenbrock_2": (mgh.Rosenbrock(), None, {}, [1.0, 1.0], 0.0),
		"Beale_2": (mgh.Beale(), None, {}, [3.0, 0.5], 0.0),
		"McKinnon_2": (mgh.McKinnon(), None, {}, [0.0, -0.5], -0.25),
		# GRNM converges to the minimum, original NM fails
		"McKinnon_2_simplex": (mgh.McKinnon(), MCKINNON_SIMPLEX, {}, [0.0, -0.5], -0.25),
		"HelicalValley_3": (mgh.HelicalValley(), None, {}, [1.0, 0.0, 0.0], 0.0),
		"Wood_4": (mgh.Wood(), None, {}, [1.0, 1.0, 1.0, 1.0], 0.0),
		"PowellSingular_4": (mgh.PowellSingular(), None, {}, [0.0, 0.0, 0.0, 0.0], 0.0),
		"ExtendedRosenbrock_6": (mgh.ExtendedRosenbrock(6), None, {}, [1.0]*6, 0.0),
		# Options
		"Rosenbrock_2_originalGrid": (mgh.Rosenbrock(), None, {"originalGrid": True}, [1.0, 1.0], 0.0),
		"McKinnon_2_simplex_gridRestrainInitial": (
			mgh.McKinnon(), MCKINNON_SIMPLEX, {"gridRestrainInitial": True}, [0.0, -0.5], -0.25
		),
		# Initial grid built from a given simplex before ndim is known
		"McKinnon_2_simplex_originalGrid": (
			mgh.McKinnon(), MCKINNON_SIMPLEX, {"originalGrid": True}, [0.0, -0.5], -0.25
		),
	}

# Tolerance for the distance of the final point from the solution,
# for the difference of the final f from f at the solution, and
# for the gradient norm at the final point
XTOL=1e-4
FTOL=1e-10
GTOL=1e-6

def runOpt(prob, simplex=None, **kwargs):
	args=dict(SETTINGS)
	args.update(kwargs)
	opt=GRNelderMead(prob.f, debug=0, **args)
	with warnings.catch_warnings():
		warnings.filterwarnings("error", category=DeprecationWarning)
		opt.reset(prob.initial if simplex is None else simplex)
		opt.run()
	return opt

def result(opt):
	return {"f": float(opt.f), "niter": int(opt.niter), "x": np.asarray(opt.x, dtype=float).tolist()}

def runAll():
	return {k: result(runOpt(prob, simplex, **kwargs)) for k, (prob, simplex, kwargs, xsol, fsol) in cases().items()}

class TestGRNelderMead(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.opts={k: runOpt(prob, simplex, **kwargs) for k, (prob, simplex, kwargs, xsol, fsol) in cases().items()}

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(cases()))

	def test_not_worse_than_reference(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				got=result(opt)
				fref=self.ref[k]["f"]
				self.assertTrue(np.isfinite(got["f"]))
				self.assertLessEqual(
					got["f"], fref+max(RTOL*abs(fref), ATOL),
					f"f={got['f']:.10e} (ref {fref:.10e}), niter={got['niter']} (ref {self.ref[k]['niter']})"
				)

	def test_solution(self):
		for k, (prob, simplex, kwargs, xsol, fsol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertLess(np.abs(opt.x-np.array(xsol)).max(), XTOL, f"x={opt.x}")
				self.assertLess(abs(opt.f-fsol), FTOL)
				# f at the final point is the returned f
				self.assertEqual(prob.f(opt.x), opt.f)

	def test_stationary(self):
		# GRNM converges to a stationary point on all problems
		for k, (prob, simplex, kwargs, xsol, fsol) in cases().items():
			with self.subTest(case=k):
				self.assertLess(np.linalg.norm(prob.g(self.opts[k].x)), GTOL)

	def test_scalar_f(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.f), ())

	def test_simplex(self):
		# Final simplex, its best value is f, stored values are function
		# values at simplex points
		for k, (prob, simplex, kwargs, xsol, fsol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				n=opt.ndim
				self.assertEqual(opt.simplex.shape, (n+1, n))
				self.assertEqual(opt.simplexf.min(), opt.f)
				for x, f in zip(opt.simplex, opt.simplexf):
					self.assertEqual(prob.f(x), f)

	def test_grid(self):
		# Grid density has one positive component per dimension
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.delta), (opt.ndim,))
				self.assertTrue(np.all(opt.delta>0))
		# Initial original grid has the same density in all directions,
		# the run refines it in every direction separately
		prob=mgh.Rosenbrock()
		opt=GRNelderMead(prob.f, debug=0, originalGrid=True, **SETTINGS)
		opt.reset(prob.initial)
		self.assertTrue(np.all(opt.delta==opt.delta[0]))
		# Grid origin is the initial point
		np.testing.assert_array_equal(opt.z, prob.initial)

	def test_initial_simplex(self):
		# reset() with a simplex starts at its first point
		prob=mgh.McKinnon()
		opt=GRNelderMead(prob.f, debug=0, **SETTINGS)
		opt.reset(MCKINNON_SIMPLEX)
		np.testing.assert_array_equal(opt.x, MCKINNON_SIMPLEX[0])
		np.testing.assert_array_equal(opt.simplex, MCKINNON_SIMPLEX)
		# Initial simplex built around x0 has x0 as its first point
		opt.reset(prob.initial)
		self.assertEqual(opt.simplex.shape, (3, 2))
		np.testing.assert_array_equal(opt.simplex[0], prob.initial)

	def test_constructor_simplex(self):
		# Simplex given to the constructor is used instead of the one built
		# around x0, same run as passing it to reset()
		prob=mgh.McKinnon()
		opt=GRNelderMead(prob.f, debug=0, simplex=MCKINNON_SIMPLEX, **SETTINGS)
		opt.reset(prob.initial)
		np.testing.assert_array_equal(opt.simplex, MCKINNON_SIMPLEX)
		opt.run()
		ref=self.opts["McKinnon_2_simplex"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)

	def test_reproducible(self):
		prob, simplex, kwargs, xsol, fsol=cases()["Wood_4"]
		opt=runOpt(prob, simplex, **kwargs)
		ref=self.opts["Wood_4"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)

	def test_maxiter(self):
		# maxiter is a stop request, the optimizer may finish its current
		# step before stopping
		prob, simplex, kwargs, xsol, fsol=cases()["Rosenbrock_2"]
		opt=runOpt(prob, simplex, maxiter=50)
		self.assertGreaterEqual(opt.niter, 50)
		self.assertLess(opt.niter, 100)
		self.assertTrue(opt.stop)
		self.assertTrue(np.isfinite(opt.f))

	def test_fstop(self):
		prob, simplex, kwargs, xsol, fsol=cases()["Rosenbrock_2"]
		opt=runOpt(prob, simplex, fstop=1e-2)
		self.assertLessEqual(opt.f, 1e-2)
		self.assertTrue(opt.stop)
		self.assertLess(opt.niter, self.opts["Rosenbrock_2"].niter)

	def test_bad_settings(self):
		prob=mgh.Rosenbrock()
		for kwargs in (
			# Nelder-Mead settings
			{"expand": 1.0},
			{"reflect": 0.0},
			{"shrink": 1.0},
			{"xtol": -1.0},
			# Grid settings
			{"lam": 0.0},
			{"Lam": 0.0},
			{"lam": 4.0, "Lam": 3.0},
			{"tau_r": -1.0},
			{"tau_a": -1.0},
		):
			with self.subTest(**kwargs):
				opt=GRNelderMead(prob.f, maxiter=1000, **kwargs)
				with self.assertRaises(Exception):
					opt.reset(prob.initial)
					opt.run()

	def test_psi(self):
		# psi is passed to the optimizer and checked
		prob=mgh.Rosenbrock()
		opt=GRNelderMead(prob.f, maxiter=1000, psi=1e-3)
		self.assertEqual(opt.psi, 1e-3)
		opt=GRNelderMead(prob.f, maxiter=1000, psi=-1.0)
		with self.assertRaises(Exception):
			opt.reset(prob.initial)
			opt.run()

if __name__=="__main__":
	if "--regenerate" in sys.argv:
		res=runAll()
		with open(REFFILE, "w") as f:
			json.dump(res, f, indent=1, sort_keys=True)
		print(f"Wrote {REFFILE}")
		for k, v in res.items():
			print(f"{k:40s} f={v['f']:16.8e} niter={v['niter']}")
	else:
		unittest.main()
