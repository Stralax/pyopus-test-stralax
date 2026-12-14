#!/usr/bin/env python3
"""
Regression test of the More-Garbow-Hillstrom test problems implemented in
pyopus.problems.mgh. Based on demo/problems/mgh.py.

Run from the repository root:

    python3 tests/test_mgh.py

For every problem the function value and the gradient are computed at the
initial point and at a few fixed points around it. The results are compared to
the reference values stored in tests/data/mgh_reference.json. The gradient is
also compared to a central finite difference approximation.

Known bugs are tested by tests marked as expected failures. When a bug is
fixed the corresponding test is reported as an unexpected success and the
expectedFailure decorator should be removed.

To regenerate the reference file (after verifying the module is correct) run

    python3 tests/test_mgh.py --regenerate
"""
import os, sys, json, pickle, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import mgh

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "mgh_reference.json")

NPOINTS=4
RTOL=1e-10
ATOL=1e-12
# Gradient vs. finite difference tolerance (relative to max(1, |g|))
GTOL=1e-4

# Problems that are not differentiable at the initial point
NONSMOOTH_INITIAL={"McKinnon"}

def problems():
	# All problems with default parameters
	probs=[cls() for cls in mgh.MGHsuite]
	probs.append(mgh.HilbertQuadratic())
	# Additional dimensions (also used in tests/test_optimizer.py)
	probs.extend([
		mgh.ExtendedRosenbrock(6),
		mgh.ExtendedRosenbrock(10),
		mgh.ExtendedPowellSingular(12),
		mgh.PenaltyI(10),
		mgh.PenaltyII(10),
		mgh.VariablyDimensioned(10),
		mgh.BrownAlmostLinear(10),
		mgh.Quadratic(8),
		mgh.Chebyquad(9),
		mgh.Chebyquad(10),
		mgh.GaoHanAlmostQuadratic(4),
		mgh.HilbertQuadratic(5),
		mgh.OrenPower(5),
	])
	return probs

def key(p):
	return f"{type(p).__name__}_{p.n}"

def testPoints(p, amplitude=0.1):
	x0=np.asarray(p.initial, dtype=float)
	i=np.arange(1, p.n+1)
	scale=np.maximum(1.0, np.abs(x0))
	return [x0+amplitude*np.sin(1.3*i*(k+1)+0.7*k)*scale for k in range(NPOINTS)]

def scalar(f):
	return float(np.asarray(f).ravel()[0])

def fdGradient(p, x):
	g=np.zeros(p.n)
	for i in range(p.n):
		h=1e-6*max(1.0, abs(x[i]))
		e=np.zeros(p.n)
		e[i]=h
		g[i]=(scalar(p.f(x+e))-scalar(p.f(x-e)))/(2*h)
	return g

def evaluate(p):
	pts=[np.asarray(p.initial, dtype=float)]+testPoints(p)
	return {
		"name": p.name, "n": p.n, "m": p.m,
		"xl": None if p.xl is None else np.asarray(p.xl, dtype=float).tolist(),
		"xh": None if p.xh is None else np.asarray(p.xh, dtype=float).tolist(),
		"points": [x.tolist() for x in pts],
		"f": [scalar(p.f(x)) for x in pts],
		"g": [np.asarray(p.g(x), dtype=float).tolist() for x in pts],
	}

def evaluateAll():
	res={}
	for p in problems():
		k=key(p)
		if k in res:
			raise Exception("Duplicate key "+k)
		res[k]=evaluate(p)
	return res

class TestMGH(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.got=evaluateAll()

	def assertClose(self, got, exp, rtol=RTOL, atol=ATOL):
		np.testing.assert_allclose(np.asarray(got, dtype=float), np.asarray(exp, dtype=float), rtol=rtol, atol=atol)

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(self.got))

	def test_problem_data(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				for name in ("name", "n", "m"):
					self.assertEqual(v[name], self.ref[k][name], name)
				for name in ("xl", "xh"):
					if self.ref[k][name] is None:
						self.assertIsNone(v[name], name)
					else:
						self.assertClose(v[name], self.ref[k][name])
				self.assertClose(v["points"], self.ref[k]["points"])

	def test_function_values(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["f"], self.ref[k]["f"])

	def test_gradient_values(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["g"], self.ref[k]["g"])

	def test_values_finite(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertTrue(np.all(np.isfinite(v["f"])) and np.all(np.isfinite(v["g"])))

	def test_bounds(self):
		for p in problems():
			with self.subTest(case=key(p)):
				self.assertEqual(np.shape(p.initial), (p.n,))
				if p.xl is not None:
					self.assertEqual(np.shape(p.xl), (p.n,))
				if p.xh is not None:
					self.assertEqual(np.shape(p.xh), (p.n,))
				if p.xl is not None and p.xh is not None:
					self.assertTrue(np.all(np.asarray(p.xl)<=np.asarray(p.xh)))

	def test_gradient_finite_difference(self):
		for p in problems():
			for j, x in enumerate([np.asarray(p.initial, dtype=float)]+testPoints(p)):
				if j==0 and type(p).__name__ in NONSMOOTH_INITIAL:
					continue
				with self.subTest(case=key(p), point=j):
					g=np.asarray(p.g(x), dtype=float)
					gfd=fdGradient(p, x)
					self.assertEqual(g.shape, (p.n,))
					err=np.abs(g-gfd).max()/max(1.0, np.abs(g).max())
					self.assertLess(err, GTOL, f"g={g}, fd={gfd}")

	def test_fg(self):
		for p in problems():
			with self.subTest(case=key(p)):
				x=testPoints(p)[0]
				f, g=p.fg(x)
				self.assertEqual(scalar(f), scalar(p.f(x)))
				np.testing.assert_array_equal(g, p.g(x))

	def test_f_scalar(self):
		for p in problems():
			with self.subTest(case=key(p)):
				self.assertEqual(np.shape(p.f(p.initial)), ())
				self.assertEqual(np.shape(p.fg(p.initial)[0]), ())

	def test_cpi(self):
		for p in problems():
			with self.subTest(case=key(p)):
				itf=p.cpi(bounds=True)
				self.assertEqual(itf["n"], p.n)
				self.assertEqual(itf["m"], 0)
				self.assertEqual(itf["name"], p.name)
				self.assertEqual(itf["info"]["m"], p.m)
				self.assertEqual(itf["xlo"].shape, (p.n,))
				self.assertEqual(itf["xhi"].shape, (p.n,))
				x=testPoints(p)[0]
				self.assertEqual(scalar(itf["f"](x)), scalar(p.f(x)))
				np.testing.assert_array_equal(itf["g"](x), p.g(x))
				itf=p.cpi()
				self.assertTrue(np.all(np.isinf(itf["xlo"])) and np.all(np.isinf(itf["xhi"])))

	def test_cpi_pickle(self):
		for p in problems():
			with self.subTest(case=key(p)):
				itf=pickle.loads(pickle.dumps(p.cpi(bounds=True)))
				x=testPoints(p)[1]
				self.assertEqual(scalar(itf["f"](x)), scalar(p.f(x)))
				np.testing.assert_array_equal(itf["g"](x), p.g(x))

	def test_bad_dimensions(self):
		for ctor in (
			lambda: mgh.Rosenbrock(n=3),
			lambda: mgh.VariablyDimensioned(n=4, m=5),
			lambda: mgh.Chebyquad(n=5, m=4),
			lambda: mgh.Dixon(n=8),
		):
			with self.assertRaises(mgh.TestFunctionError):
				ctor()

if __name__=="__main__":
	if "--regenerate" in sys.argv:
		res=evaluateAll()
		with open(REFFILE, "w") as f:
			json.dump(res, f, indent=1, sort_keys=True)
		print(f"Wrote {REFFILE} ({len(res)} problems)")
	else:
		unittest.main()
