#!/usr/bin/env python3
"""
Regression test of the coordinate search optimizer (pyopus.optimizer.coordinate).
Based on demo/optimizer/coordinate.py.

Run from the repository root:

    python3 tests/test_coordinate.py

The optimizer is run on the problem from the demo (unconstrained Rosenbrock
function, step0=0.1, minstep=1e-6), on the same problem with an active upper
bound, with step increase after successful steps, and on the Beale function.
The algorithm is deterministic. The final cost function value must not be
worse than the reference value stored in tests/data/coordinate_reference.json
(within tolerance) and the final point must be close to the known solution.
The number of function evaluations is only reported.

NumPy deprecation warnings are turned into errors while the optimizer runs.

To regenerate the reference file (after verifying the optimizer is correct)
run

    python3 tests/test_coordinate.py --regenerate
"""
import os, sys, json, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.coordinate import CoordinateSearch
from pyopus.problems import mgh

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "coordinate_reference.json")

# Final f may be worse than the reference by at most this much
RTOL=1e-6
ATOL=1e-10

# Settings from the demo
STEP0=1e-1
MINSTEP=1e-6

# Cases: (problem, optimizer arguments, solution, f at solution)
def cases():
	return {
		# Demo
		"Rosenbrock": (mgh.Rosenbrock(), {}, [1.0, 1.0], 0.0),
		# Active upper bound on x1, solution is (0.5, 0.25)
		"Rosenbrock_bound": (mgh.Rosenbrock(), {"xlo": [-10.0, -10.0], "xhi": [0.5, 10.0]}, [0.5, 0.25], 0.25),
		# Step increase after successful step
		"Rosenbrock_stepup": (mgh.Rosenbrock(), {"stepup": 2.0}, [1.0, 1.0], 0.0),
		"Beale": (mgh.Beale(), {}, [3.0, 0.5], 0.0),
	}

# Tolerance for the distance of the final point from the solution and
# for the difference of the final f from f at the solution
XTOL=1e-2
FTOL=1e-4

def runOpt(prob, step0=STEP0, minstep=MINSTEP, maxiter=100000, **kwargs):
	opt=CoordinateSearch(prob.f, debug=0, maxiter=maxiter, step0=step0, minstep=minstep, **kwargs)
	with warnings.catch_warnings():
		warnings.filterwarnings("error", category=DeprecationWarning)
		opt.reset(prob.initial)
		opt.run()
	return opt

def result(opt):
	return {"f": float(opt.f), "niter": int(opt.niter), "x": np.asarray(opt.x, dtype=float).tolist()}

def runAll():
	return {k: result(runOpt(prob, **kwargs)) for k, (prob, kwargs, xsol, fsol) in cases().items()}

class TestCoordinateSearch(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.opts={k: runOpt(prob, **kwargs) for k, (prob, kwargs, xsol, fsol) in cases().items()}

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
		for k, (prob, kwargs, xsol, fsol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertLess(np.abs(opt.x-np.array(xsol)).max(), XTOL, f"x={opt.x}")
				self.assertLess(opt.f-fsol, FTOL)
				# f at the final point is the returned f
				self.assertEqual(prob.f(opt.x), opt.f)

	def test_bounds(self):
		opt=self.opts["Rosenbrock_bound"]
		self.assertTrue(np.all(opt.x>=opt.xlo) and np.all(opt.x<=opt.xhi))
		# Active bound is reached exactly
		self.assertEqual(opt.x[0], 0.5)

	def test_scalar_f(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.f), ())

	def test_stopping_condition(self):
		# Run stops when all step sizes fall below minstep
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertTrue(np.all(opt.step<MINSTEP), f"step={opt.step}")
				self.assertLess(opt.niter, 100000)

	def test_reproducible(self):
		prob, kwargs, xsol, fsol=cases()["Rosenbrock"]
		opt=runOpt(prob, **kwargs)
		ref=self.opts["Rosenbrock"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)

	def test_vector_step(self):
		# Vector step0 and minstep with equal components give the same run as
		# scalars when the step is not increased (stepup=1)
		prob, kwargs, xsol, fsol=cases()["Rosenbrock"]
		opt=runOpt(prob, step0=[STEP0, STEP0], minstep=[MINSTEP, MINSTEP])
		ref=self.opts["Rosenbrock"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)

	def test_reset_restores_step(self):
		# A run must not modify step0 so that reset() restores the initial
		# state (vector step0 and stepup>1 increase step components in place)
		prob=mgh.Rosenbrock()
		opt=CoordinateSearch(prob.f, debug=0, maxiter=100000, step0=[STEP0, STEP0], minstep=MINSTEP, stepup=2.0)
		opt.reset(prob.initial)
		opt.run()
		np.testing.assert_array_equal(opt.step0, [STEP0, STEP0])
		f1, n1, x1=opt.f, opt.niter, opt.x.copy()
		opt.reset(prob.initial)
		opt.run()
		self.assertEqual(opt.f, f1)
		self.assertEqual(opt.niter, n1)
		np.testing.assert_array_equal(opt.x, x1)

	def test_default_steps(self):
		# step0 and minstep default to 1/10 and 1/1000 of the bounds range
		prob=mgh.Rosenbrock()
		opt=CoordinateSearch(prob.f, [-10.0, -10.0], [10.0, 10.0], debug=0, maxiter=100000)
		opt.reset(prob.initial)
		np.testing.assert_allclose(opt.step0, [2.0, 2.0])
		np.testing.assert_allclose(opt.minstep, [0.02, 0.02])
		opt.run()
		self.assertTrue(np.all(opt.step<opt.minstep))
		self.assertLess(opt.f, prob.f(prob.initial))

	def test_maxiter(self):
		# maxiter is a stop request, the optimizer may finish its current
		# step before stopping
		prob, kwargs, xsol, fsol=cases()["Rosenbrock"]
		opt=runOpt(prob, maxiter=50)
		self.assertGreaterEqual(opt.niter, 50)
		self.assertLess(opt.niter, 100)
		self.assertTrue(opt.stop)
		self.assertTrue(np.isfinite(opt.f))

	def test_fstop(self):
		prob, kwargs, xsol, fsol=cases()["Rosenbrock"]
		opt=runOpt(prob, fstop=1e-2)
		self.assertLessEqual(opt.f, 1e-2)
		self.assertTrue(opt.stop)
		self.assertLess(opt.niter, self.opts["Rosenbrock"].niter)

	def test_bad_settings(self):
		prob=mgh.Rosenbrock()
		for kwargs in (
			{"step0": 0.0},
			{"step0": [0.1, -0.1]},
			{"stepup": 0.5},
			{"stepdn": 1.0},
			{"stepdn": 0.0},
		):
			with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
				args={"step0": STEP0, "minstep": MINSTEP}
				args.update(kwargs)
				opt=CoordinateSearch(prob.f, **args)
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
