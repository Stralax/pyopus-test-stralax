#!/usr/bin/env python3
"""
Regression test of the global optimization test problems implemented in
pyopus.problems.glbc. Based on demo/problems/glbc.py.

Run from the repository root:

    python3 tests/test_glbc.py

For every problem the function value is computed at the center of the bounds,
at the best known solution (if given), and at a few fixed points within the
bounds. The results are compared to the reference values stored in
tests/data/glbc_reference.json. The function value at the best known solution
is also compared to the best known function value.

Known bugs are tested by tests marked as expected failures. When a bug is
fixed the corresponding test is reported as an unexpected success and the
expectedFailure decorator should be removed.

To regenerate the reference file (after verifying the module is correct) run

    python3 tests/test_glbc.py --regenerate
"""
import os, sys, json, pickle, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import glbc

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "glbc_reference.json")

NPOINTS=4
RTOL=1e-10
ATOL=1e-12

# Tolerance for f(xmin)-fmin (relative to max(1, |fmin|))
OPTTOL=1e-4
# Problems where xmin and fmin are published with fewer significant digits
OPTTOL_CASE={
	"Schwefel_30": 1e-3,       # 418.9829 and 420.9687 are rounded, 1.3e-5 per variable
}
# Problems where f(xmin) does not match fmin because of a bug
OPT_KNOWN_BUGS=set()
# Problems with a wrong function definition (f below fmin or infinite)
F_KNOWN_BUGS=set()
# Noisy problems (random term added to f)
NOISY={"QuarticNoisy"}

def problems():
	# All problems with default parameters
	probs=[(cls.__name__, cls()) for cls in glbc.GlobalBCsuite]
	# Variants
	probs.extend([
		("Quadratic", glbc.Quadratic(n=2)),
		("Rosenbrock_yang", glbc.Rosenbrock(n=10, yang=True)),
		("Rosenbrock_hedar", glbc.Rosenbrock(n=10, hedar=True)),
		("Rastrigin", glbc.Rastrigin(n=5)),
		("SixHump_yang", glbc.SixHump(yang=True)),
		("Hartman", glbc.Hartman(n=6)),
		("Shekel_m7", glbc.Shekel(m=7)),
		("Shekel_m10", glbc.Shekel(m=10)),
		("Perm0_yang", glbc.Perm0(n=4, yang=True)),
		("Schwefel_yang", glbc.Schwefel(n=5, yang=True)),
		("Zakharov_K4", glbc.Zakharov(n=5, K=4)),
		("Trid", glbc.Trid(n=6)),
	])
	return [(f"{name}_{p.n}", p) for name, p in probs]

def testPoints(p, amplitude=0.3):
	xl=np.asarray(p.xl, dtype=float)
	xh=np.asarray(p.xh, dtype=float)
	i=np.arange(1, p.n+1)
	center=(xl+xh)/2
	return [center]+[center+amplitude*np.sin(1.3*i*(k+1)+0.7*k)*(xh-xl)/2 for k in range(NPOINTS)]

def fval(p, x):
	if type(p).__name__ in NOISY:
		np.random.seed(0)
	return float(np.asarray(p(x)).ravel()[0])

def evaluate(p):
	pts=testPoints(p)
	return {
		"name": p.name, "n": p.n,
		"xl": np.asarray(p.xl, dtype=float).tolist(),
		"xh": np.asarray(p.xh, dtype=float).tolist(),
		"fmin": None if p.fmin is None else float(p.fmin),
		"xmin": None if p.xmin is None else np.asarray(p.xmin, dtype=float).tolist(),
		"fxmin": None if p.xmin is None else fval(p, np.asarray(p.xmin, dtype=float)),
		"points": [x.tolist() for x in pts],
		"f": [fval(p, x) for x in pts],
	}

def evaluateAll():
	res={}
	for k, p in problems():
		if k in res:
			raise Exception("Duplicate key "+k)
		res[k]=evaluate(p)
	return res

def optError(p):
	return abs(fval(p, np.asarray(p.xmin, dtype=float))-p.fmin)/max(1.0, abs(p.fmin))

class TestGLBC(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.got=evaluateAll()

	def assertClose(self, got, exp):
		np.testing.assert_allclose(np.asarray(got, dtype=float), np.asarray(exp, dtype=float), rtol=RTOL, atol=ATOL)

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(self.got))

	def test_problem_data(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				for name in ("name", "n", "fmin"):
					self.assertEqual(v[name], self.ref[k][name], name)
				for name in ("xl", "xh", "xmin", "points"):
					if self.ref[k][name] is None:
						self.assertIsNone(v[name], name)
					else:
						self.assertClose(v[name], self.ref[k][name])

	def test_function_values(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["f"], self.ref[k]["f"])
				if self.ref[k]["fxmin"] is None:
					self.assertIsNone(v["fxmin"])
				else:
					self.assertClose(v["fxmin"], self.ref[k]["fxmin"])

	def test_values_finite(self):
		for k, v in self.got.items():
			if k in F_KNOWN_BUGS:
				continue
			with self.subTest(case=k):
				self.assertTrue(np.all(np.isfinite(v["f"])))

	def test_f_scalar(self):
		for k, p in problems():
			with self.subTest(case=k):
				self.assertEqual(np.shape(p(testPoints(p)[1])), ())

	def test_bounds(self):
		for k, p in problems():
			with self.subTest(case=k):
				self.assertEqual(np.shape(p.xl), (p.n,))
				self.assertEqual(np.shape(p.xh), (p.n,))
				self.assertTrue(np.all(p.xl<p.xh))
				if p.xmin is not None:
					self.assertEqual(np.shape(p.xmin), (p.n,))
					self.assertTrue(np.all(p.xmin>=p.xl) and np.all(p.xmin<=p.xh))

	def test_best_known_solution(self):
		for k, p in problems():
			if p.xmin is None or p.fmin is None or k in OPT_KNOWN_BUGS or type(p).__name__ in NOISY:
				continue
			with self.subTest(case=k):
				self.assertLess(optError(p), OPTTOL_CASE.get(k, OPTTOL), f"f(xmin)={fval(p, p.xmin)}, fmin={p.fmin}")

	def test_shekel_foxholes(self):
		# f*=0.998003837794449 at (-31.97833, -31.97833)
		p=glbc.ShekelFoxholes()
		self.assertAlmostEqual(p(p.xmin), 0.998003837794449, places=12)
		self.assertGreater(p(np.array([-32.0, -32.0])), p.fmin)
		self.assertGreater(p(np.array([0.0, 0.0])), p.fmin)

	def test_hartman(self):
		# Minima from infinity77 and al-roomi
		p=glbc.Hartman(n=3)
		self.assertAlmostEqual(p(p.xmin), -3.86278214782076, places=12)
		p=glbc.Hartman(n=6)
		self.assertAlmostEqual(p.p[2,1], 0.1451)
		self.assertAlmostEqual(p(p.xmin), -3.32236801141551, places=12)

	def test_sixhump(self):
		# Two global minima, symmetric with respect to the origin
		for p in (glbc.SixHump(), glbc.SixHump(yang=True)):
			self.assertAlmostEqual(p(p.xmin), p.fmin, places=7)
			self.assertAlmostEqual(p(-p.xmin), p.fmin, places=7)
		# f(1,1)=4-2.1+1/3+1-4+4
		self.assertAlmostEqual(glbc.SixHump()(np.array([1.0, 1.0])), 3.2333333333333334)

	def test_best_known_value_not_beaten(self):
		# No test point should be better than the best known value
		for k, p in problems():
			if p.fmin is None or type(p).__name__ in NOISY or k in F_KNOWN_BUGS:
				continue
			with self.subTest(case=k):
				for x in testPoints(p):
					self.assertGreaterEqual(fval(p, x), p.fmin-1e-6*max(1.0, abs(p.fmin)))

	def test_perm(self):
		# f(0)=(-(1.5+2.5))**2+(-(1.5+4.5))**2
		p=glbc.Perm(n=2)
		self.assertAlmostEqual(p(np.zeros(2)), 52.0)
		p=glbc.Perm(n=20)
		for x in testPoints(p):
			self.assertGreaterEqual(p(x), 0.0)

	def test_powell(self):
		# SFU definition, per block (a,b,c,d):
		#   (a+10b)^2 + 5(c-d)^2 + (b-2c)^4 + 10(a-d)^4
		p=glbc.Powell(n=8)
		self.assertEqual(p(np.zeros(8)), 0.0)
		# (3-10)^2+5*1+1+10*16=215 per block
		self.assertAlmostEqual(p(np.tile([3.0, -1.0, 0.0, 1.0], 2)), 430.0)
		# 400+0+16+0=416 per block
		self.assertAlmostEqual(p(np.tile([0.0, 2.0, 0.0, 0.0], 2)), 832.0)

	def test_powersum(self):
		# Power sums of (1,2,2,3) are b=(8,18,44,114)
		p=glbc.PowerSum()
		self.assertEqual(p(np.array([1.0, 2.0, 2.0, 3.0])), 0.0)
		self.assertEqual(p(np.array([3.0, 2.0, 1.0, 2.0])), 0.0)
		# Power sums of (1,2,3,4) are (10,30,100,354)
		self.assertEqual(p(np.array([1.0, 2.0, 3.0, 4.0])), 4+144+3136+57600)

	def test_schwefel(self):
		# Minimum at x_i=420.9687, f=0 (SFU) or f=-418.9829*n (Yang)
		p=glbc.Schwefel(n=5)
		np.testing.assert_array_equal(p.xmin, 420.9687*np.ones(5))
		self.assertAlmostEqual(p(p.xmin), 0.0, places=3)
		self.assertAlmostEqual(p(np.zeros(5)), 418.9829*5)
		p=glbc.Schwefel(n=5, yang=True)
		self.assertAlmostEqual(p(p.xmin), -418.9829*5, places=3)
		# Agrees with SchwefelD (same function as Yang's version)
		x=testPoints(p)[1]
		self.assertAlmostEqual(p(x), glbc.SchwefelD(n=5)(x))

	def test_perm0(self):
		# f(0)=(-11-12*0.5)**2+(-11-12*0.25)**2
		p=glbc.Perm0(n=2)
		self.assertAlmostEqual(p(np.zeros(2)), 485.0)
		# Not separable, the inner sum is squared
		x=np.array([0.5, 0.0])
		self.assertAlmostEqual(p(x), (11*(0.5-1)-12*0.5)**2+(11*(0.25-1)-12*0.25)**2)

	def test_colville(self):
		# f(0)=0+1+1+0+10.1*2+19.8
		p=glbc.Colville()
		self.assertAlmostEqual(p(np.zeros(4)), 42.0)
		# f(2,1,0,3)=100*9+1+1+90*9+10.1*4+0
		self.assertAlmostEqual(p(np.array([2.0, 1.0, 0.0, 3.0])), 1752.4)

	def test_noisy_problem(self):
		p=glbc.QuarticNoisy(n=5)
		x=np.zeros(5)
		values=[p(x) for i in range(10)]
		self.assertTrue(all(0.0<=v<1.0 for v in values))
		self.assertGreater(len(set(values)), 1)

	def test_yang1_defined_once(self):
		# Yang1 must not be replaced by a copy of Yang2
		p=glbc.Yang1(n=4)
		self.assertEqual(p(np.zeros(4)), 0.0)
		self.assertNotEqual(p.fmin, glbc.Yang2(n=4).fmin)

	def test_cpi(self):
		for k, p in problems():
			with self.subTest(case=k):
				itf=p.cpi()
				self.assertEqual(itf["n"], p.n)
				self.assertEqual(itf["m"], 0)
				self.assertEqual(itf["name"], p.name)
				self.assertEqual(itf["fmin"], p.fmin)
				np.testing.assert_array_equal(itf["xlo"], p.xl)
				np.testing.assert_array_equal(itf["xhi"], p.xh)
				if type(p).__name__ not in NOISY:
					x=testPoints(p)[1]
					self.assertEqual(itf["f"](x), p(x))

	def test_cpi_pickle(self):
		for k, p in problems():
			if type(p).__name__ in NOISY:
				continue
			with self.subTest(case=k):
				itf=pickle.loads(pickle.dumps(p.cpi()))
				x=testPoints(p)[2]
				self.assertEqual(itf["f"](x), p(x))

	def test_bad_dimensions(self):
		for ctor in (
			lambda: glbc.Rosenbrock(n=1),
			lambda: glbc.ShekelFoxholes(n=3),
			lambda: glbc.Hartman(n=4),
			lambda: glbc.Shekel(m=6),
			lambda: glbc.Powell(n=6),
			lambda: glbc.PowerSum(n=3),
			lambda: glbc.Zakharov(K=1),
		):
			with self.assertRaises(glbc.TestFunctionError):
				ctor()

if __name__=="__main__":
	if "--regenerate" in sys.argv:
		res=evaluateAll()
		with open(REFFILE, "w") as f:
			json.dump(res, f, indent=1, sort_keys=True)
		print(f"Wrote {REFFILE} ({len(res)} problems)")
	else:
		unittest.main()
