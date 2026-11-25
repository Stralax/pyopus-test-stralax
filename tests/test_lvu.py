#!/usr/bin/env python3
"""
Regression test of the Luksan-Vlcek unconstrained test problems
(pyopus.problems._lvu). Based on demo/problems/lvu.py.

Run from the repository root:

    python3 tests/test_lvu.py

For every problem and several dimensions the initial point and the function
value at the initial point and at a few fixed points are compared to the
reference values stored in tests/data/lvu_reference.json. To regenerate the
reference file (after verifying the module is correct) run

    python3 tests/test_lvu.py --regenerate

The binary module keeps the problem in global variables, so a problem must be
set up (LVU.setup()) before it is evaluated.

TrigonometricExponential2 is defined only for odd n (for even n it reads past
the end of x), so it is tested with n+1.
"""
import os, sys, json, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import _lvu
from pyopus.problems.lvu import LVU
from pyopus.problems.cpi import TestFunctionError

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "lvu_reference.json")

DIMS=(20, 50)
NPOINTS=3
RTOL=1e-10
ATOL=1e-12

def testPoints(x0):
	i=np.arange(1, x0.size+1)
	return [x0+0.1*np.sin(1.3*i*(k+1)+0.7*k)*(1.0+np.abs(x0)) for k in range(NPOINTS)]

def key(number, n):
	return "%02d_%s_n%d" % (number, LVU.names[number], n)

ODD_N_ONLY=(LVU.functionNumber["TrigonometricExponential2"], )

def allCases():
	return [
		(number, n+1 if number in ODD_N_ONLY and n%2==0 else n)
		for n in DIMS for number in range(len(LVU.names))
	]

def evaluate(number, n):
	p=LVU(number=number, n=n)
	info=p.setup()
	return {
		"xmax": float(info["xmax"]),
		"initial": p.initial.tolist(),
		"f0": float(p.f(p.initial)[0]),
		"fpoints": [float(p.f(x)[0]) for x in testPoints(p.initial)],
	}

def evaluateAll():
	return {key(number, n): evaluate(number, n) for number, n in allCases()}

class TestLVU(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.got=evaluateAll()

	def assertClose(self, got, exp):
		np.testing.assert_allclose(got, exp, rtol=RTOL, atol=ATOL)

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(self.got))

	def test_initial_point(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertEqual(v["xmax"], self.ref[k]["xmax"])
				self.assertClose(v["initial"], self.ref[k]["initial"])

	def test_value_at_initial_point(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["f0"], self.ref[k]["f0"])

	def test_value_at_test_points(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["fpoints"], self.ref[k]["fpoints"])

	def test_values_finite(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertTrue(np.all(np.isfinite([v["f0"]]+v["fpoints"])))

	def test_setup_restores_problem(self):
		a=LVU(number=0, n=20)
		x=testPoints(a.initial)[0]
		fa=a.f(x)
		LVU(number=40, n=50)
		a.setup()
		np.testing.assert_array_equal(a.f(x), fa)

	def test_wrapper_matches_module(self):
		p=LVU(number=7, n=20)
		np.testing.assert_array_equal(p.initial, _lvu.tiud28(7, 20)["x0"])
		np.testing.assert_array_equal(p.f(p.initial), _lvu.tffu28(7, p.initial))

	def test_construction_by_name(self):
		for number, name in enumerate(LVU.names):
			with self.subTest(name=name):
				self.assertEqual(LVU(name=name, n=20).number, number)

	def test_cpi(self):
		p=LVU(number=3, n=20)
		itf=p.cpi()
		self.assertEqual(itf["name"], p.name)
		self.assertEqual(itf["n"], 20)
		np.testing.assert_array_equal(itf["x0"], p.initial)
		itf["setup"]()
		np.testing.assert_array_equal(itf["f"](itf["x0"]), p.f(p.initial))

	def test_bad_problem(self):
		for kwargs in ({"number": -1}, {"number": 92}, {"name": "NoSuchFunction"}, {}, {"name": "ChainedWood", "number": 1}):
			with self.subTest(**kwargs):
				with self.assertRaises(TestFunctionError):
					LVU(**kwargs)

	def test_bad_argument(self):
		p=LVU(number=0, n=20)
		with self.assertRaises(TestFunctionError):
			p.f(np.zeros(19))
		with self.assertRaises(TestFunctionError):
			p.f(np.zeros((20, 1)))
		with self.assertRaises(Exception):
			_lvu.tffu28(0, np.zeros(20, dtype=np.int64))
		with self.assertRaises(Exception):
			_lvu.tiud28(92, 20)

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
