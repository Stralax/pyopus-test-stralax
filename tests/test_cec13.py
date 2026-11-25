#!/usr/bin/env python3
"""
Regression test of the CEC13 test problems (pyopus.problems._cec13).
Based on demo/problems/cec13.py.

Run from the repository root:

    python3 tests/test_cec13.py

For every problem and several dimensions the function is evaluated at the
origin, at the minimum, and at a few fixed points. The results, the minimum
position and the minimum value are compared to the reference values stored in
tests/data/cec13_reference.json. To regenerate the reference file (after
verifying the module is correct) run

    python3 tests/test_cec13.py --regenerate
"""
import os, sys, json, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems.cec13 import CEC13
from pyopus.problems.cpi import TestFunctionError

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cec13_reference.json")

DIMS=(2, 10, 30)
NPOINTS=3
RTOL=1e-10
ATOL=1e-9

def testPoints(n):
	i=np.arange(1, n+1)
	pts=[80.0*np.sin(1.3*i*(k+1)+0.7*k) for k in range(NPOINTS)]
	pts.append(np.where(i%2==0, 100.0, -100.0))
	return np.array(pts)

def key(number, n):
	return "%02d_%s_n%d" % (number, CEC13.names[number], n)

def evaluate(number, n):
	prob=CEC13(number=number, n=n)
	return {
		"xmin": prob.xmin.tolist(),
		"fmin": float(prob.fmin),
		"f0": float(prob(np.zeros(n))[0]),
		"fxmin": float(prob(prob.xmin)[0]),
		"fpoints": prob(testPoints(n)).tolist(),
	}

def allCases():
	return [(number, n) for n in DIMS for number in range(len(CEC13.names))]

class TestCEC13(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.got={key(number, n): evaluate(number, n) for number, n in allCases()}

	def assertClose(self, got, exp):
		np.testing.assert_allclose(got, exp, rtol=RTOL, atol=ATOL)

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(self.got))

	def test_minimum_position(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				np.testing.assert_array_equal(v["xmin"], self.ref[k]["xmin"])

	def test_minimum_value(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertEqual(v["fmin"], self.ref[k]["fmin"])

	def test_value_at_origin(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["f0"], self.ref[k]["f0"])

	def test_value_at_test_points(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["fpoints"], self.ref[k]["fpoints"])

	def test_value_at_minimum(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertClose(v["fxmin"], self.ref[k]["fxmin"])
				self.assertClose(v["fxmin"], v["fmin"])

	def test_batch_equals_single(self):
		for number in range(len(CEC13.names)):
			with self.subTest(number=number):
				prob=CEC13(number=number, n=10)
				pts=testPoints(10)
				batch=prob(pts)
				single=np.array([prob(p)[0] for p in pts])
				self.assertEqual(batch.shape, (len(pts),))
				np.testing.assert_array_equal(batch, single)

	def test_switching_problems(self):
		a=CEC13(number=7, n=10)
		b=CEC13(number=21, n=30)
		pa=testPoints(10)
		pb=testPoints(30)
		fa=a(pa)
		fb=b(pb)
		np.testing.assert_array_equal(a(pa), fa)
		np.testing.assert_array_equal(b(pb), fb)
		np.testing.assert_array_equal(CEC13(number=7, n=10)(pa), fa)

	def test_construction_by_name(self):
		for number, name in enumerate(CEC13.names):
			with self.subTest(name=name):
				p=CEC13(name=name, n=10)
				self.assertEqual(p.number, number)
				self.assertEqual(p.n, 10)
				self.assertEqual(p.xl.shape, (10,))
				self.assertTrue(np.all(p.xl==-100.0) and np.all(p.xh==100.0))

	def test_bad_problem(self):
		for kwargs in ({"number": -1}, {"number": 28}, {"name": "NoSuchFunction"}, {}, {"name": "Sphere", "number": 0}):
			with self.subTest(**kwargs):
				with self.assertRaises(TestFunctionError):
					CEC13(**kwargs)

	def test_bad_dimension(self):
		for n in (1, 3, 15, 101):
			with self.subTest(n=n):
				with self.assertRaises(Exception):
					CEC13(number=0, n=n)

	def test_bad_argument(self):
		p=CEC13(number=0, n=10)
		with self.assertRaises(Exception):
			p(np.zeros(10, dtype=np.int64))
		with self.assertRaises(TestFunctionError):
			p(np.zeros((2, 5, 1)))

def regenerate():
	os.makedirs(os.path.dirname(REFFILE), exist_ok=True)
	data={key(number, n): evaluate(number, n) for number, n in allCases()}
	with open(REFFILE, "w") as f:
		json.dump(data, f, indent=1)
		f.write("\n")
	print("Wrote", REFFILE)

if __name__=='__main__':
	if "--regenerate" in sys.argv:
		regenerate()
	else:
		unittest.main()
