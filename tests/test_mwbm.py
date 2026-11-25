#!/usr/bin/env python3
"""
Regression test of the More-Wild benchmark problems (pyopus.problems._mwbm).
Based on demo/problems/mwbm.py.

Run from the repository root:

    python3 tests/test_mwbm.py

For every problem the initial point, the vector of partial functions, and the
function value of the smooth, piecewise-smooth, and deterministically noisy
variants are computed at the initial point and at a few fixed points. The
results are compared to the reference values stored in
tests/data/mwbm_reference.json. The stochastically noisy variant is checked
against bounds derived from the smooth variant. To regenerate the reference
file (after verifying the module is correct) run

    python3 tests/test_mwbm.py --regenerate
"""
import os, sys, json, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import _mwbm
from pyopus.problems.mwbm import MWBM

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "mwbm_reference.json")

NPOINTS=3
TYPES=(0, 1, 2)
RTOL=1e-10
ATOL=1e-12

def testPoints(x0):
	i=np.arange(1, x0.size+1)
	return [x0+0.1*np.sin(1.3*i*(k+1)+0.7*k)*(1.0+np.abs(x0)) for k in range(NPOINTS)]

def key(num):
	return "%02d_%s" % (num, MWBM(num).name)

def evaluate(num):
	p=MWBM(num)
	pts=[p.initial]+testPoints(p.initial)
	return {
		"name": p.name,
		"probNdx": p.probNdx, "n": p.n, "m": p.m, "s": p.s,
		"initial": p.initial.tolist(),
		"fvec": [_mwbm.dfovec(p.m, x, p.probNdx).tolist() for x in pts],
		"f": {str(t): [float(MWBM(num, problemType=t).f(x)) for x in pts] for t in TYPES},
	}

def evaluateAll():
	return {key(num): evaluate(num) for num in range(len(MWBM.descriptors))}

class TestMWBM(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.got=evaluateAll()

	def assertClose(self, got, exp):
		np.testing.assert_allclose(got, exp, rtol=RTOL, atol=ATOL)

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(self.got))

	def test_descriptors(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				for name in ("name", "probNdx", "n", "m", "s"):
					self.assertEqual(v[name], self.ref[k][name], name)

	def test_initial_point(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["initial"], self.ref[k]["initial"])

	def test_partial_functions(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["fvec"], self.ref[k]["fvec"])

	def test_function_values(self):
		for k, v in self.got.items():
			for t in TYPES:
				with self.subTest(case=k, problemType=t):
					self.assertClose(v["f"][str(t)], self.ref[k]["f"][str(t)])

	def test_smooth_is_sum_of_squares(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["f"]["0"], [float((np.array(fv)**2).sum()) for fv in v["fvec"]])

	def test_initial_point_scaling(self):
		for num, (prob, n, m, s) in enumerate(MWBM.descriptors):
			with self.subTest(num=num):
				p=MWBM(num)
				np.testing.assert_allclose(p.initial, _mwbm.dfoxs(prob-1, n, 1.0)*10.0**s, rtol=1e-15)

	def test_stochastic_noise_bounds(self):
		eps=1e-3
		for num in range(len(MWBM.descriptors)):
			with self.subTest(num=num):
				p=MWBM(num, problemType=3, epsilon=eps)
				f0=MWBM(num).f(p.initial)
				for i in range(5):
					f=p.f(p.initial)
					self.assertTrue((1-eps)**2*f0*(1-1e-12)<=f<=(1+eps)**2*f0*(1+1e-12))

	def test_cpi(self):
		for num in (0, 17, 52):
			with self.subTest(num=num):
				p=MWBM(num)
				itf=p.cpi()
				self.assertEqual(itf["name"], p.name)
				self.assertEqual(itf["n"], p.n)
				self.assertEqual(itf["info"], {"m": p.m, "s": p.s})
				np.testing.assert_array_equal(itf["x0"], p.initial)
				self.assertEqual(itf["f"](itf["x0"]), p.f(p.initial))

	def test_bad_arguments(self):
		with self.assertRaises(IndexError):
			MWBM(len(MWBM.descriptors))
		for call in (
			lambda: _mwbm.dfoxs(22, 3, 1.0),
			lambda: _mwbm.dfoxs(-1, 3, 1.0),
			lambda: _mwbm.dfoxs(0, 0, 1.0),
			lambda: _mwbm.dfovec(45, np.zeros(9, dtype=np.int64), 0),
			lambda: _mwbm.dfovec(45, np.zeros(9), 22),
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
