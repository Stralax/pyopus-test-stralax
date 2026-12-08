#!/usr/bin/env python3
"""
Regression test of the parallel SADE optimizer (pyopus.optimizer.psade).
Based on demo/optimizer/psade.py.

Run from the repository root:

    python3 tests/test_psade.py

The optimizer is run with the settings from the demo (SchwefelA function with
n=30, 75000 evaluations) without the random delay, without MPI, and with a
fixed seed. It is also run on SchwefelA with n=10 and on several small
multimodal problems where it must find the global minimum. The final cost
function value must not be worse than the reference value stored in
tests/data/psade_reference.json (within tolerance).

NumPy deprecation warnings are turned into errors while the optimizer runs.

To regenerate the reference file (after verifying the optimizer is correct)
run

    python3 tests/test_psade.py --regenerate
"""
import os, sys, json, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.psade import ParallelSADE
from pyopus.problems import glbc

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "psade_reference.json")

# Final f may be worse than the reference by at most this much
RTOL=1e-6
ATOL=1e-10

SEED=0

# Default population size
NP=20

# Cases: (problem, maxiter, tolerance for f-fmin or None)
def cases():
	return {
		# Demo (no delay)
		"SchwefelA_30": (glbc.SchwefelA(n=30), 75000, None),
		"SchwefelA_10": (glbc.SchwefelA(n=10), 10000, None),
		# Global minimum must be found
		"SixHump_2": (glbc.SixHump(), 2000, 1e-3),
		"Branin_2": (glbc.Branin(), 2000, 1e-3),
		"Hartman_3": (glbc.Hartman(n=3), 2000, 1e-3),
	}

def runOpt(prob, maxiter, seed=SEED, x0=None, **kwargs):
	opt=ParallelSADE(prob, prob.xl, prob.xh, debug=0, maxiter=maxiter, seed=seed, **kwargs)
	with warnings.catch_warnings():
		warnings.filterwarnings("error", category=DeprecationWarning)
		opt.reset(x0)
		opt.run()
	return opt

def result(opt):
	return {"f": float(opt.f), "niter": int(opt.niter), "x": np.asarray(opt.x, dtype=float).tolist()}

def runAll():
	return {k: result(runOpt(prob, maxiter)) for k, (prob, maxiter, tol) in cases().items()}

class TestParallelSADE(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.opts={k: runOpt(prob, maxiter) for k, (prob, maxiter, tol) in cases().items()}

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

	def test_global_minimum(self):
		for k, (prob, maxiter, tol) in cases().items():
			if tol is None:
				continue
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertLess(opt.f-prob.fmin, tol, f"f={opt.f}, fmin={prob.fmin}")

	def test_progress(self):
		# Demo problem: final f is much better than the best initial point
		prob, maxiter, tol=cases()["SchwefelA_30"]
		opt=ParallelSADE(prob, prob.xl, prob.xh, debug=0, maxiter=maxiter, seed=SEED)
		opt.reset()
		finit=min(prob(opt.denormalize(x)) for x in opt.population)
		self.assertLess(self.opts["SchwefelA_30"].f, 1e-4*finit)

	def test_maxiter(self):
		# maxiter is a stop request, running local steps may finish
		for k, (prob, maxiter, tol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertGreaterEqual(opt.niter, maxiter)
				self.assertLess(opt.niter, maxiter+NP)
				self.assertTrue(opt.stop)

	def test_population(self):
		# Population is normalized to [0,1], stored values are function
		# values, best population value is the result
		for k, (prob, maxiter, tol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertEqual(opt.population.shape, (NP, prob.n))
				self.assertTrue(np.all(opt.population>=0.0) and np.all(opt.population<=1.0))
				for x, f in zip(opt.population, opt.fpopulation):
					self.assertAlmostEqual(prob(opt.denormalize(x)), f, delta=1e-12*max(1.0, abs(f)))
				self.assertEqual(opt.fpopulation.min(), opt.f)
				np.testing.assert_allclose(opt.denormalize(opt.population[np.argmin(opt.fpopulation)]), opt.x, rtol=1e-12, atol=1e-12)

	def test_scalar_f(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.f), ())

	def test_initial_population(self):
		# Latin hypercube in normalized coordinates: every variable has
		# exactly one point in each of the populationSize subintervals
		prob=glbc.SchwefelA(n=10)
		opt=ParallelSADE(prob, prob.xl, prob.xh, debug=0, maxiter=1000, seed=SEED)
		opt.reset()
		self.assertEqual(opt.population.shape, (NP, 10))
		for i in range(10):
			np.testing.assert_array_equal(np.sort(np.floor(opt.population[:,i]*NP)), np.arange(NP))
		# Annealer indices are a permutation
		np.testing.assert_array_equal(np.sort(opt.indices), np.arange(NP))

	def test_initial_point(self):
		# reset() with a point makes it the last population member
		prob=glbc.SixHump()
		x0=np.array([1.0, -1.0])
		opt=ParallelSADE(prob, prob.xl, prob.xh, debug=0, maxiter=2000, seed=SEED)
		opt.reset(x0)
		self.assertEqual(opt.population.shape, (NP, 2))
		np.testing.assert_allclose(opt.denormalize(opt.population[-1]), x0, rtol=1e-12, atol=1e-12)
		opt.run()
		self.assertLess(opt.f-prob.fmin, 1e-3)

	def test_given_population(self):
		# reset() with a population uses it
		prob=glbc.SixHump()
		rng=np.random.default_rng(1)
		pop=prob.xl+rng.random((NP, 2))*(prob.xh-prob.xl)
		opt=ParallelSADE(prob, prob.xl, prob.xh, debug=0, maxiter=2000, seed=SEED)
		opt.reset(pop)
		np.testing.assert_allclose(opt.denormalize(opt.population), pop, rtol=1e-12, atol=1e-12)
		opt.run()
		self.assertLess(opt.f-prob.fmin, 1e-3)
		# Wrong population size or population outside bounds
		for bad in (pop[:-1], pop+20.0):
			opt=ParallelSADE(prob, prob.xl, prob.xh, debug=0, maxiter=2000, seed=SEED)
			with self.assertRaises(Exception):
				opt.reset(bad)

	def test_list_bounds(self):
		# Bounds given as lists, reset() without arguments
		prob=glbc.SixHump()
		opt=ParallelSADE(prob, [-5.0, -5.0], [5.0, 5.0], debug=0, maxiter=2000, seed=SEED)
		opt.reset()
		opt.run()
		self.assertLess(opt.f-prob.fmin, 1e-3)

	def test_reproducible(self):
		prob, maxiter, tol=cases()["SchwefelA_10"]
		opt=runOpt(prob, maxiter)
		ref=self.opts["SchwefelA_10"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)
		# Different seed gives a different run
		opt=runOpt(prob, maxiter, seed=1)
		self.assertNotEqual(opt.f, ref.f)

	def test_other_seeds(self):
		for k in ("SixHump_2", "Hartman_3"):
			prob, maxiter, tol=cases()[k]
			for seed in (1, 2):
				with self.subTest(case=k, seed=seed):
					opt=runOpt(prob, maxiter, seed=seed)
					self.assertLess(opt.f-prob.fmin, tol)

	def test_fstop(self):
		prob, maxiter, tol=cases()["SixHump_2"]
		opt=runOpt(prob, maxiter, fstop=prob.fmin+1e-2)
		self.assertLessEqual(opt.f, prob.fmin+1e-2)
		self.assertTrue(opt.stop)
		self.assertLess(opt.niter, maxiter)

	def test_initial_temperatures(self):
		# Temperatures are finite, positive, decreasing from Tmax to Tmin
		# also when the initial population contains failed evaluations
		# (inf, nan) or is flat. No warnings from initialTempRange().
		sh=glbc.SixHump()
		def failInf(x):
			return np.inf if x[0]>2.0 else sh(x)
		def failNan(x):
			return np.nan if x[0]>2.0 else sh(x)
		def flat(x):
			return 1.0
		for name, f in (("inf", failInf), ("nan", failNan), ("flat", flat)):
			with self.subTest(case=name):
				opt=ParallelSADE(f, sh.xl, sh.xh, debug=0, maxiter=100, seed=SEED)
				opt.reset()
				# Evaluate initial population, then set up temperatures
				for i, x in enumerate(opt.population):
					opt.fpopulation[i]=f(opt.denormalize(x))
				with warnings.catch_warnings():
					warnings.simplefilter("error")
					opt.initialTempRange()
				self.assertTrue(np.all(np.isfinite(opt.T)) and np.all(opt.T>0))
				self.assertTrue(np.all(np.diff(opt.T)<=0))
				self.assertAlmostEqual(opt.T[-1], opt.Tmin, delta=1e-12*opt.Tmin)
				if name=="flat":
					np.testing.assert_allclose(opt.T, opt.Tmin)
	def test_failed_evaluations(self):
		# Failed evaluations (inf, nan) in a part of the domain: no warnings
		# (comparing two failed evaluations in contest(), accept(), and the
		# local step), cost function is never evaluated at a non-finite
		# point (local step quadratic model), global minimum is found
		sh=glbc.SixHump()
		for fail in (np.inf, np.nan):
			for seed in range(3):
				with self.subTest(fail=fail, seed=seed):
					bad=[]
					def f(x):
						if not np.all(np.isfinite(x)):
							bad.append(x.copy())
						return fail if x[0]>2.0 else sh(x)
					opt=ParallelSADE(f, sh.xl, sh.xh, debug=0, maxiter=2000, seed=seed, nanBarrier=True)
					with warnings.catch_warnings():
						warnings.simplefilter("error", RuntimeWarning)
						opt.reset()
						opt.run()
					self.assertEqual(len(bad), 0)
					# nanBarrier (default) treats nan as inf, best point is found
					self.assertLess(opt.f-sh.fmin, 1e-3)

	def test_huge_values(self):
		# Huge cost function values: differences in contest() and accept()
		# overflow to +-inf, handled without warnings, minimum is found
		sh=glbc.SixHump()
		f=lambda x: sh(x)*1e300
		for seed in range(3):
			with self.subTest(seed=seed):
				opt=ParallelSADE(f, sh.xl, sh.xh, debug=0, maxiter=2000, seed=seed)
				with warnings.catch_warnings():
					warnings.simplefilter("error", RuntimeWarning)
					opt.reset()
					opt.run()
				self.assertLess(opt.f/1e300-sh.fmin, 1e-3)

	def test_nan_best(self):
		# First evaluation returns nan (seed 0). nanBarrier is off by default
		# (nan in the first evaluation is a failure). With nanBarrier nan is
		# treated as inf and the best point is found.
		sh=glbc.SixHump()
		f=lambda x: np.nan if x[0]>2.0 else sh(x)
		opt=ParallelSADE(f, sh.xl, sh.xh, debug=0, maxiter=2000, seed=SEED)
		self.assertFalse(opt.nanBarrier)
		opt=ParallelSADE(f, sh.xl, sh.xh, debug=0, maxiter=2000, seed=SEED, nanBarrier=True)
		self.assertTrue(opt.nanBarrier)
		opt.reset()
		opt.run()
		self.assertLess(opt.f-sh.fmin, 1e-3)
		self.assertTrue(np.all(np.isfinite(opt.x)))

	def test_bad_settings(self):
		# run() calls check(), infinite bounds are rejected
		prob=glbc.SixHump()
		opt=ParallelSADE(prob, np.array([-np.inf, -5.0]), prob.xh, maxiter=100, seed=SEED)
		with self.assertRaises(Exception):
			opt.reset(np.array([0.0, 0.0]))
			opt.run()
		# Invalid settings are rejected by check() before any evaluation
		for kwargs in (
			{"populationSize": 4},
			{"pLocal": -0.1},
			{"pLocal": 1.1},
			{"Tmin": 0.0},
			{"Rmin": 0.0},
			{"Rmin": 2.0, "Rmax": 1.0},
			{"wmin": 0.0},
			{"wmin": 2.0, "wmax": 1.5},
			{"pxmin": 0.0},
			{"pxmin": 0.95, "pxmax": 0.9},
			{"pxmax": 1.5},
		):
			with self.subTest(**kwargs):
				opt=ParallelSADE(prob, prob.xl, prob.xh, maxiter=100, seed=SEED, **kwargs)
				opt.reset()
				with self.assertRaises(Exception) as cm:
					opt.run()
				self.assertIn("PSADEOPT", str(cm.exception))
				self.assertEqual(opt.niter, 0)

	def test_boundary_settings(self):
		# Settings at the boundaries of the allowed intervals are accepted
		prob=glbc.SixHump()
		for kwargs in (
			{"populationSize": 5},
			{"pLocal": 0.0},
			{"pLocal": 1.0},
			{"Rmin": 1.0, "Rmax": 1.0},
			{"wmin": 1.0, "wmax": 1.0},
			{"pxmin": 0.5, "pxmax": 0.5},
			{"pxmax": 1.0},
		):
			with self.subTest(**kwargs):
				opt=ParallelSADE(prob, prob.xl, prob.xh, maxiter=200, seed=SEED, **kwargs)
				opt.reset()
				opt.run()
				self.assertTrue(np.isfinite(opt.f))

	def test_error_labels(self):
		# Errors in reset() are labelled with the PSADE subsystem name
		prob=glbc.SixHump()
		opt=ParallelSADE(prob, prob.xl, prob.xh, maxiter=100, seed=SEED)
		with self.assertRaises(Exception) as cm:
			opt.reset(np.zeros((NP-1, 2)))
		self.assertIn("PSADEOPT", str(cm.exception))

if __name__=="__main__":
	if "--regenerate" in sys.argv:
		res=runAll()
		with open(REFFILE, "w") as f:
			json.dump(res, f, indent=1, sort_keys=True)
		print(f"Wrote {REFFILE}")
		for k, v in res.items():
			print(f"{k:20s} f={v['f']:16.8e} niter={v['niter']}")
	else:
		unittest.main()
