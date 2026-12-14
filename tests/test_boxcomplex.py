#!/usr/bin/env python3
"""
Regression test of the Box complex optimizer (pyopus.optimizer.boxcomplex).
Based on demo/optimizer/boxcomplex.py.

Run from the repository root:

    python3 tests/test_boxcomplex.py

The optimizer is run on the problem from the demo (Rosenbrock function with
bounds [-10,10]), on the same problem with an active upper bound, and on the
Beale function. The initial complex is chosen randomly so the random number
generator is seeded before every run. The final cost function value must not
be worse than the reference value stored in tests/data/boxcomplex_reference.json
(within tolerance) and the final point must be close to the known solution.
The number of function evaluations is only reported.

NumPy deprecation warnings are turned into errors while the optimizer runs.

To regenerate the reference file (after verifying the optimizer is correct)
run

    python3 tests/test_boxcomplex.py --regenerate
"""
import os, sys, json, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.boxcomplex import BoxComplex
from pyopus.problems import mgh

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "boxcomplex_reference.json")

# Final f may be worse than the reference by at most this much
RTOL=1e-6
ATOL=1e-10

SEED=0

# Cases: (problem, lower bound, upper bound, solution, f at solution)
def cases():
	return {
		# Demo
		"Rosenbrock": (mgh.Rosenbrock(), [-10.0, -10.0], [10.0, 10.0], [1.0, 1.0], 0.0),
		# Active upper bound on x1, solution is (0.5, 0.25)
		"Rosenbrock_bound": (mgh.Rosenbrock(), [-10.0, -10.0], [0.5, 10.0], [0.5, 0.25], 0.25),
		"Beale": (mgh.Beale(), [-4.5, -4.5], [4.5, 4.5], [3.0, 0.5], 0.0),
	}

# Tolerance for the distance of the final point from the solution and
# for the difference of the final f from f at the solution
XTOL=1e-2
FTOL=1e-4

def runOpt(prob, xlo, xhi, seed=SEED, **kwargs):
	np.random.seed(seed)
	opt=BoxComplex(prob.f, xlo, xhi, debug=0, maxiter=100000, **kwargs)
	with warnings.catch_warnings():
		warnings.filterwarnings("error", category=DeprecationWarning)
		opt.reset(prob.initial)
		opt.run()
	return opt

def result(opt):
	return {"f": float(opt.f), "niter": int(opt.niter), "x": np.asarray(opt.x, dtype=float).tolist()}

def runAll():
	return {k: result(runOpt(prob, xlo, xhi)) for k, (prob, xlo, xhi, xsol, fsol) in cases().items()}

class TestBoxComplex(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.opts={k: runOpt(prob, xlo, xhi) for k, (prob, xlo, xhi, xsol, fsol) in cases().items()}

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
		for k, (prob, xlo, xhi, xsol, fsol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertLess(np.abs(opt.x-np.array(xsol)).max(), XTOL, f"x={opt.x}")
				self.assertLess(opt.f-fsol, FTOL)
				# f at the final point is the returned f
				self.assertEqual(prob.f(opt.x), opt.f)

	def test_bounds(self):
		for k, (prob, xlo, xhi, xsol, fsol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertTrue(np.all(opt.x>=np.array(xlo)) and np.all(opt.x<=np.array(xhi)))
				# Complex points must satisfy bounds
				self.assertTrue(np.all(opt.csimplex>=np.array(xlo)) and np.all(opt.csimplex<=np.array(xhi)))
		# Active bound is reached exactly
		self.assertEqual(self.opts["Rosenbrock_bound"].x[0], 0.5)

	def test_scalar_f(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.f), ())

	def test_reproducible(self):
		prob, xlo, xhi, xsol, fsol=cases()["Rosenbrock"]
		opt=runOpt(prob, xlo, xhi)
		ref=self.opts["Rosenbrock"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)

	def test_other_seeds(self):
		prob, xlo, xhi, xsol, fsol=cases()["Rosenbrock"]
		for seed in (1, 2):
			with self.subTest(seed=seed):
				opt=runOpt(prob, xlo, xhi, seed=seed)
				self.assertLess(np.abs(opt.x-np.array(xsol)).max(), XTOL, f"x={opt.x}")

	def test_complex_size(self):
		prob, xlo, xhi, xsol, fsol=cases()["Rosenbrock"]
		self.assertEqual(self.opts["Rosenbrock"].npts, 4)
		opt=runOpt(prob, xlo, xhi, population_factor=3.0)
		self.assertEqual(opt.npts, 6)
		self.assertEqual(opt.csimplex.shape, (6, 2))

	def test_maxiter(self):
		# maxiter is a stop request, the optimizer may finish its current
		# iteration (contraction loops) before stopping
		prob, xlo, xhi, xsol, fsol=cases()["Rosenbrock"]
		np.random.seed(SEED)
		opt=BoxComplex(prob.f, xlo, xhi, debug=0, maxiter=50)
		opt.reset(prob.initial)
		opt.run()
		self.assertGreaterEqual(opt.niter, 50)
		self.assertLess(opt.niter, 100)
		self.assertTrue(opt.stop)
		self.assertTrue(np.isfinite(opt.f))

	def test_bad_settings(self):
		prob=mgh.Rosenbrock()
		for kwargs in (
			{"initial_box": 0.0},
			{"initial_box": 1.5},
			{"population_factor": 1.0},
			{"reflection": 1.0},
			{"contraction": 0.0},
			{"contraction": 1.0},
			{"gamma": 0.0},
			{"gamma_stop": -1.0},
		):
			with self.subTest(**kwargs):
				opt=BoxComplex(prob.f, [-10, -10], [10, 10], **kwargs)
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
			print(f"{k:20s} f={v['f']:16.8e} niter={v['niter']} x={v['x']}")
	else:
		unittest.main()
