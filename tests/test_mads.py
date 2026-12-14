#!/usr/bin/env python3
"""
Regression test of the MADS test problems implemented in the binary module
pyopus.problems._mads (MDO and STYRENE). Based on demo/problems/madsprob.py.

Run from the repository root:

    python3 tests/test_mads.py

For both problems the function value and the constraint values are computed at
the feasible initial point, at the infeasible initial point (if given), and at
a few fixed points within the bounds. The results are compared to the
reference values stored in tests/data/mads_reference.json. To regenerate the
reference file (after verifying the module is correct) run

    python3 tests/test_mads.py --regenerate
"""
import os, sys, json, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import _mads
from pyopus.problems.madsprob import MDO, STYRENE, MADSPROBsuite

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "mads_reference.json")

PROBLEMS=(MDO, STYRENE)
NPOINTS=4
RTOL=1e-10
ATOL=1e-12

def testPoints(p, amplitude=0.05):
	i=np.arange(1, p.n+1)
	span=p.xh-p.xl
	return [np.clip(p.initial+amplitude*np.sin(1.3*i*(k+1)+0.7*k)*span, p.xl, p.xh) for k in range(NPOINTS)]

def fcval(p, x):
	f, c=p.fc(x)
	return float(np.asarray(f).ravel()[0]), np.asarray(c, dtype=float).tolist()

def evaluate(cls):
	p=cls()
	pts=[p.initial]+([p.initialinf] if p.initialinf is not None else [])+testPoints(p)
	fc=[fcval(p, x) for x in pts]
	return {
		"n": p.n, "nc": p.nc, "fmin": p.fmin,
		"xl": p.xl.tolist(), "xh": p.xh.tolist(),
		"cl": p.cl.tolist(), "ch": p.ch.tolist(),
		"points": [np.asarray(x, dtype=float).tolist() for x in pts],
		"f": [v[0] for v in fc],
		"c": [v[1] for v in fc],
	}

def evaluateAll():
	return {cls.__name__: evaluate(cls) for cls in PROBLEMS}

class TestMADS(unittest.TestCase):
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
				for name in ("n", "nc", "fmin"):
					self.assertEqual(v[name], self.ref[k][name], name)
				for name in ("xl", "xh", "cl", "ch", "points"):
					self.assertClose(v[name], self.ref[k][name])

	def test_function_values(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["f"], self.ref[k]["f"])

	def test_constraint_values(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["c"], self.ref[k]["c"])

	def test_values_finite(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertTrue(np.all(np.isfinite(v["f"])) and np.all(np.isfinite(v["c"])))

	def test_result_shapes(self):
		for cls in PROBLEMS:
			with self.subTest(cls=cls.__name__):
				p=cls()
				f, c=p.fc(p.initial)
				self.assertEqual(np.shape(f), (1,))
				self.assertEqual(np.shape(c), (p.nc,))

	def test_initial_point_feasibility(self):
		for cls in PROBLEMS:
			with self.subTest(cls=cls.__name__):
				p=cls()
				f, c=p.fc(p.initial)
				self.assertTrue(np.all(p.initial>=p.xl) and np.all(p.initial<=p.xh))
				self.assertTrue(np.all(c<=p.ch))
		p=MDO()
		f, c=p.fc(p.initialinf)
		self.assertFalse(np.all(c<=p.ch))

	def test_repeated_evaluation(self):
		mdo=MDO()
		sty=STYRENE()
		xm=testPoints(mdo)[0]
		xs=testPoints(sty)[0]
		fm, cm=mdo.fc(xm)
		fs, cs=sty.fc(xs)
		for i in range(3):
			mdo.fc(testPoints(mdo)[1])
			sty.fc(testPoints(sty)[2])
			f, c=mdo.fc(xm)
			np.testing.assert_array_equal(f, fm)
			np.testing.assert_array_equal(c, cm)
			f, c=sty.fc(xs)
			np.testing.assert_array_equal(f, fs)
			np.testing.assert_array_equal(c, cs)

	def test_styrene_failed_simulation(self):
		p=STYRENE()
		f, c=p.fc(testPoints(p, amplitude=0.1)[1])
		np.testing.assert_array_equal(f, [1e20])
		self.assertTrue(np.all(np.isfinite(c)))
		f, c=p.fc(p.initial)
		self.assertLess(f[0], 1e20)

	def test_mdo_tolerance_arguments(self):
		p=MDO()
		f1, c1=MDO(eps=1e-12, maxiter=100).fc(p.initial)
		f2, c2=_mads.mdo_wrap(p.initial, 1e-12, 100)
		np.testing.assert_array_equal(f1, f2)
		np.testing.assert_array_equal(c1, c2)
		f3, c3=MDO(eps=1e-3, maxiter=100).fc(p.initial)
		self.assertTrue(np.all(np.isfinite(f3)) and np.all(np.isfinite(c3)))
		np.testing.assert_allclose(f3, f1, rtol=1e-2)

	def test_in_suite(self):
		self.assertIn(MDO, MADSPROBsuite)
		self.assertIn(STYRENE, MADSPROBsuite)

	def test_cpi(self):
		for cls in PROBLEMS:
			with self.subTest(cls=cls.__name__):
				p=cls()
				itf=p.cpi()
				self.assertEqual(itf["name"], p.name)
				self.assertEqual(itf["n"], p.n)
				self.assertEqual(itf["m"], p.nc)
				self.assertEqual(itf["fmin"], p.fmin)
				f, c=itf["fc"](itf["x0"])
				f0, c0=p.fc(p.initial)
				np.testing.assert_array_equal(f, f0)
				np.testing.assert_array_equal(c, c0)

	def test_bad_arguments(self):
		x10=MDO().initial
		x8=STYRENE().initial
		for call in (
			lambda: _mads.mdo_wrap(np.zeros(9), 1e-12, 100),
			lambda: _mads.mdo_wrap(x10.astype(np.int64), 1e-12, 100),
			lambda: _mads.mdo_wrap(x10, 0.0, 100),
			lambda: _mads.mdo_wrap(x10, 1e-12, 0),
			lambda: _mads.mdo_wrap(x10, 1e-12),
			lambda: _mads.sty_wrap(np.zeros(7)),
			lambda: _mads.sty_wrap(x8.astype(np.int64)),
			lambda: _mads.sty_wrap(x8, 1),
		):
			with self.assertRaises(Exception):
				call()

def regenerate():
	os.makedirs(os.path.dirname(REFFILE), exist_ok=True)
	with open(REFFILE, "w") as f:
		json.dump(evaluateAll(), f, indent=1)
		f.write("\n")
	print("Wrote", REFFILE)

if __name__=='__main__':
	if "--regenerate" in sys.argv:
		regenerate()
	else:
		unittest.main()
