#!/usr/bin/env python3
"""
Regression test of the differential evolution optimizer (pyopus.optimizer.de).
Based on demo/optimizer/de.py.

Run from the repository root:

    python3 tests/test_de.py

The optimizer is run with the settings from the demo (SchwefelA function with
n=30, population size 50, 150 generations, w=0.5, pc=0.3) without the random
delay, without MPI, and with a fixed seed. It is also run on SchwefelA with
n=10 and on several small multimodal problems where it must find the global
minimum. The final cost function value must not be worse than the reference
value stored in tests/data/de_reference.json (within tolerance).

Known bugs are tested by tests marked as expected failures. When a bug is
fixed the corresponding test is reported as an unexpected success and the
expectedFailure decorator should be removed.

NumPy deprecation warnings are turned into errors while the optimizer runs.

To regenerate the reference file (after verifying the optimizer is correct)
run

    python3 tests/test_de.py --regenerate
"""
import os, sys, json, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.de import DifferentialEvolution
from pyopus.problems import glbc

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "de_reference.json")

# Final f may be worse than the reference by at most this much
RTOL=1e-6
ATOL=1e-10

SEED=0

# Settings from the demo
DEMO={"maxGen": 150, "populationSize": 50, "w": 0.5, "pc": 0.3}
# Settings for small problems
SMALL={"maxGen": 100, "populationSize": 20}

# Cases: (problem, optimizer arguments, tolerance for f-fmin or None)
def cases():
	return {
		# Demo (no delay)
		"SchwefelA_30": (glbc.SchwefelA(n=30), DEMO, None),
		"SchwefelA_10": (glbc.SchwefelA(n=10), DEMO, None),
		# Global minimum must be found
		"SixHump_2": (glbc.SixHump(), SMALL, 1e-3),
		"Rastrigin_2": (glbc.Rastrigin(n=2), SMALL, 1e-3),
		"ShekelFoxholes_2": (glbc.ShekelFoxholes(), SMALL, 1e-3),
		"Hartman_3": (glbc.Hartman(n=3), SMALL, 1e-3),
	}

def runOpt(prob, settings, seed=SEED, x0=None, **kwargs):
	args=dict(settings)
	args.update(kwargs)
	opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=seed, **args)
	with warnings.catch_warnings():
		warnings.filterwarnings("error", category=DeprecationWarning)
		opt.reset(x0)
		opt.run()
	return opt

def result(opt):
	return {"f": float(opt.f), "niter": int(opt.niter), "x": np.asarray(opt.x, dtype=float).tolist()}

def runAll():
	return {k: result(runOpt(prob, settings)) for k, (prob, settings, tol) in cases().items()}

class TestDifferentialEvolution(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.opts={k: runOpt(prob, settings) for k, (prob, settings, tol) in cases().items()}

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
		for k, (prob, settings, tol) in cases().items():
			if tol is None:
				continue
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertLess(opt.f-prob.fmin, tol, f"f={opt.f}, fmin={prob.fmin}")

	def test_progress(self):
		# Demo problem: final f is much better than the best initial point
		prob, settings, tol=cases()["SchwefelA_30"]
		opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=SEED, **DEMO)
		opt.reset()
		finit=min(prob(x) for x in opt.population)
		self.assertLess(self.opts["SchwefelA_30"].f, 1e-3*finit)

	def test_generations(self):
		# Number of evaluations is (maxGen+1)*populationSize
		for k, (prob, settings, tol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertEqual(opt.niter, (settings["maxGen"]+1)*settings["populationSize"])
				self.assertTrue(opt.stop)

	def test_population(self):
		# Population is within bounds, stored values are function values,
		# best population point is the result
		for k, (prob, settings, tol) in cases().items():
			with self.subTest(case=k):
				opt=self.opts[k]
				self.assertEqual(opt.population.shape, (settings["populationSize"], prob.n))
				self.assertTrue(np.all(opt.population>=prob.xl) and np.all(opt.population<=prob.xh))
				for x, f in zip(opt.population, opt.fpopulation):
					self.assertEqual(prob(x), f)
				self.assertEqual(opt.fpopulation.min(), opt.f)
				np.testing.assert_array_equal(opt.population[np.argmin(opt.fpopulation)], opt.x)

	def test_scalar_f(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.f), ())

	def test_initial_population(self):
		# Latin hypercube: every variable has exactly one point in each of
		# the populationSize subintervals of the bounds
		prob=glbc.SchwefelA(n=10)
		opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=SEED, **DEMO)
		opt.reset()
		Np=DEMO["populationSize"]
		self.assertEqual(opt.population.shape, (Np, 10))
		rel=(opt.population-prob.xl)/(prob.xh-prob.xl)
		for i in range(10):
			np.testing.assert_array_equal(np.sort(np.floor(rel[:,i]*Np)), np.arange(Np))

	def test_given_population(self):
		# reset() with a population uses it
		prob=glbc.SixHump()
		Np=SMALL["populationSize"]
		rng=np.random.default_rng(1)
		pop=prob.xl+rng.random((Np, 2))*(prob.xh-prob.xl)
		opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=SEED, **SMALL)
		opt.reset(pop)
		np.testing.assert_array_equal(opt.population, pop)
		opt.run()
		self.assertLess(opt.f-prob.fmin, 1e-3)
		# Wrong population size or population outside bounds
		for bad in (pop[:-1], pop+20.0):
			opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=SEED, **SMALL)
			with self.assertRaises(Exception):
				opt.reset(bad)

	def test_reproducible(self):
		prob, settings, tol=cases()["SchwefelA_10"]
		opt=runOpt(prob, settings)
		ref=self.opts["SchwefelA_10"]
		self.assertEqual(opt.f, ref.f)
		self.assertEqual(opt.niter, ref.niter)
		np.testing.assert_array_equal(opt.x, ref.x)
		# Different seed gives a different run
		opt=runOpt(prob, settings, seed=1)
		self.assertNotEqual(opt.f, ref.f)

	def test_other_seeds(self):
		for k in ("SixHump_2", "Hartman_3"):
			prob, settings, tol=cases()[k]
			for seed in (1, 2):
				with self.subTest(case=k, seed=seed):
					opt=runOpt(prob, settings, seed=seed)
					self.assertLess(opt.f-prob.fmin, tol)

	def test_maxiter(self):
		# maxiter is a stop request
		prob=glbc.SixHump()
		opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=SEED, populationSize=20, maxiter=100)
		opt.reset()
		opt.run()
		self.assertGreaterEqual(opt.niter, 100)
		self.assertLess(opt.niter, 150)
		self.assertTrue(opt.stop)

	def test_fstop(self):
		prob, settings, tol=cases()["SixHump_2"]
		opt=runOpt(prob, settings, fstop=prob.fmin+1e-2)
		self.assertLessEqual(opt.f, prob.fmin+1e-2)
		self.assertTrue(opt.stop)
		self.assertLess(opt.niter, self.opts["SixHump_2"].niter)

	def test_bad_settings(self):
		prob=glbc.SixHump()
		for kwargs in (
			{"populationSize": 2},
		):
			with self.subTest(**kwargs):
				args=dict(SMALL)
				args.update(kwargs)
				opt=DifferentialEvolution(prob, prob.xl, prob.xh, seed=SEED, **args)
				with self.assertRaises(Exception):
					opt.reset()
					opt.run()
		# Infinite bounds
		opt=DifferentialEvolution(prob, np.array([-np.inf, -5.0]), prob.xh, seed=SEED, **SMALL)
		with self.assertRaises(Exception):
			opt.reset()
			opt.run()

	def test_check_called(self):
		# run() calls check(), invalid w and pc are rejected
		prob=glbc.SixHump()
		for kwargs in (
			{"w": -0.1},
			{"w": 2.1},
			{"pc": -0.1},
			{"pc": 1.1},
		):
			with self.subTest(**kwargs):
				args=dict(SMALL)
				args.update(kwargs)
				opt=DifferentialEvolution(prob, prob.xl, prob.xh, seed=SEED, **args)
				with self.assertRaises(Exception):
					opt.reset()
					opt.run()

	def test_mutation_indices(self):
		# a, b, c used for the mutant of point i must differ from i
		prob=glbc.SixHump()
		opt=DifferentialEvolution(prob, prob.xl, prob.xh, debug=0, seed=SEED, **SMALL)
		opt.reset()
		Np=SMALL["populationSize"]
		# Proxy for the random generator that records permuted index lists
		# (methods of RandomState cannot be replaced)
		class Spy:
			def __init__(self, rg):
				self.rg=rg
				self.seen=[]
			def permutation(self, a):
				self.seen.append(np.array(a))
				return self.rg.permutation(a)
			def __getattr__(self, name):
				return getattr(self.rg, name)
		spy=Spy(opt.randGen)
		opt.randGen=spy
		for i in range(Np):
			spy.seen.clear()
			opt.generatePoint(i)
			with self.subTest(i=i):
				self.assertEqual(len(spy.seen), 1)
				self.assertNotIn(i, spy.seen[0])
				self.assertEqual(len(spy.seen[0]), Np-1)

	def test_nan_best(self):
		# Failed evaluations return nan. nanBarrier is off by default (nan
		# in the first evaluation is a failure). With nanBarrier nan is
		# treated as inf and the best point is found.
		prob=glbc.SixHump()
		f=lambda x: np.nan if x[0]>2.0 else prob(x)
		self.assertFalse(DifferentialEvolution(f, prob.xl, prob.xh, debug=0, seed=SEED, **SMALL).nanBarrier)
		# Find a seed for which the first evaluated point fails
		for seed in range(100):
			opt=DifferentialEvolution(f, prob.xl, prob.xh, debug=0, seed=seed, nanBarrier=True, **SMALL)
			opt.reset()
			if np.isnan(f(opt.population[0])):
				break
		self.assertTrue(np.isnan(f(opt.population[0])))
		self.assertTrue(opt.nanBarrier)
		opt.run()
		self.assertLess(opt.f-prob.fmin, 1e-3)

	def test_list_bounds(self):
		# Bounds given as lists, reset() without arguments
		prob=glbc.SixHump()
		opt=DifferentialEvolution(prob, [-5.0, -5.0], [5.0, 5.0], debug=0, seed=SEED, **SMALL)
		opt.reset()
		opt.run()
		self.assertLess(opt.f-prob.fmin, 1e-3)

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
