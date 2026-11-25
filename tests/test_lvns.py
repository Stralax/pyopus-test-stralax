#!/usr/bin/env python3
"""
Regression test of the Luksan-Vlcek nonsmooth test problems
(pyopus.problems._lvns). Based on demo/problems/lvns.py.

Run from the repository root:

    python3 tests/test_lvns.py

For the unconstrained minimax (UMM), unconstrained nonsmooth (UNS), and
linearly constrained minimax (LCMM) problems the problem data (dimensions,
initial point, bounds, linear constraints), the partial functions, the
function value, and the constraint values are computed at the initial point
and at a few fixed points. The results are compared to the reference values
stored in tests/data/lvns_reference.json. To regenerate the reference file
(after verifying the module is correct) run

    python3 tests/test_lvns.py --regenerate

The binary module keeps the problem in global variables, so a problem must be
set up (setup() method) before it is evaluated.
"""
import os, sys, json, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import _lvns
from pyopus.problems.lvns import UMM, UNS, LCMM
from pyopus.problems.cpi import TestFunctionError

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "lvns_reference.json")

NPOINTS=3
RTOL=1e-10
ATOL=1e-12

def testPoints(x0):
	i=np.arange(1, x0.size+1)
	scale=np.where(x0==0, 1.0, np.abs(x0))
	return [x0+0.1*np.sin(1.3*i*(k+1)+0.7*k)*scale for k in range(NPOINTS)]

def tolist(a):
	return np.asarray(a, dtype=float).tolist()

def fval(f):
	return float(np.asarray(f).ravel()[0])

def nanToNone(v):
	return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)

def key(cls, number):
	return "%s_%02d_%s" % (cls.__name__, number, cls.names[number])

def evaluateUMM(number):
	p=UMM(number=number)
	p.setup()
	pts=[p.initial]+testPoints(p.initial)
	return {
		"n": p.n, "m": p.m, "maxAbs": bool(p.maxAbs), "fmin": nanToNone(p.fmin),
		"initial": tolist(p.initial),
		"fi": [tolist(p.fi(x)) for x in pts],
		"f": [fval(p.f(x)) for x in pts],
	}

def evaluateUNS(number):
	p=UNS(number=number)
	p.setup()
	pts=[p.initial]+testPoints(p.initial)
	return {
		"n": p.n, "fmin": nanToNone(p.fmin),
		"initial": tolist(p.initial),
		"f": [fval(p.f(x)) for x in pts],
	}

def evaluateLCMM(number):
	p=LCMM(number=number)
	p.setup()
	pts=[p.initial]+testPoints(p.initial)
	return {
		"n": p.n, "m": p.m, "nc": p.nc, "maxAbs": bool(p.maxAbs), "fmin": nanToNone(p.fmin),
		"initial": tolist(p.initial),
		"xl": tolist(p.xl), "xh": tolist(p.xh),
		"cl": tolist(p.cl), "ch": tolist(p.ch),
		"Jc": tolist(p.Jc),
		"fi": [tolist(p.fi(x)) for x in pts],
		"f": [fval(p.f(x)) for x in pts],
		"c": [tolist(p.c(x)) for x in pts],
	}

SUITES=((UMM, evaluateUMM), (UNS, evaluateUNS), (LCMM, evaluateLCMM))

def evaluateAll():
	return {key(cls, number): ev(number) for cls, ev in SUITES for number in range(len(cls.names))}

class TestLVNS(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.got=evaluateAll()

	def assertClose(self, got, exp):
		if exp is None:
			self.assertIsNone(got)
			return
		np.testing.assert_allclose(np.asarray(got, dtype=float), np.asarray(exp, dtype=float), rtol=RTOL, atol=ATOL)

	def compareFields(self, prefix, exact, close):
		keys=[k for k in self.got if k.startswith(prefix)]
		self.assertTrue(keys)
		for k in keys:
			with self.subTest(case=k):
				for name in exact:
					self.assertEqual(self.got[k][name], self.ref[k][name], name)
				for name in close:
					self.assertClose(self.got[k][name], self.ref[k][name])

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(self.got))

	def test_unconstrained_minimax(self):
		self.compareFields("UMM_", ["n", "m", "maxAbs"], ["fmin", "initial", "fi", "f"])

	def test_unconstrained_nonsmooth(self):
		self.compareFields("UNS_", ["n"], ["fmin", "initial", "f"])

	def test_linearly_constrained_minimax(self):
		self.compareFields("LCMM_", ["n", "m", "nc", "maxAbs"], ["fmin", "initial", "xl", "xh", "cl", "ch", "Jc", "fi", "f", "c"])

	def test_values_finite(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertTrue(np.all(np.isfinite(v["f"])))

	def test_minimax_is_max_of_partial_functions(self):
		for k, v in self.got.items():
			if "fi" not in v:
				continue
			with self.subTest(case=k):
				for fi, f in zip(v["fi"], v["f"]):
					fi=np.array(fi)
					self.assertEqual(f, np.abs(fi).max() if v["maxAbs"] else fi.max())

	def test_single_partial_function(self):
		for cls in (UMM, LCMM):
			for number in (0, 3, len(cls.names)-1):
				with self.subTest(cls=cls.__name__, number=number):
					p=cls(number=number)
					p.setup()
					x=testPoints(p.initial)[1]
					fi=p.fi(x)
					for i in range(p.m):
						self.assertEqual(p.fi(x, i)[0], fi[i])

	def test_constraints_are_linear(self):
		for number in range(len(LCMM.names)):
			with self.subTest(number=number):
				p=LCMM(number=number)
				np.testing.assert_array_equal(p.c(p.initial), p.Jc.dot(p.initial))

	def test_setup_restores_problem(self):
		a=UMM(number=2)
		a.setup()
		x=testPoints(a.initial)[0]
		fa=a.fi(x)
		UMM(number=10).setup()
		a.setup()
		np.testing.assert_array_equal(a.fi(x), fa)

	def test_uns_data_file_working_directory(self):
		wd=os.getcwd()
		p=UNS(number=20)
		self.assertEqual(os.getcwd(), wd)
		self.assertTrue(np.isfinite(fval(p.f(p.initial))))

	def test_construction_by_name(self):
		for cls in (UMM, UNS, LCMM):
			for number, name in enumerate(cls.names):
				with self.subTest(cls=cls.__name__, name=name):
					self.assertEqual(cls(name=name).number, number)

	def test_cpi(self):
		p=LCMM(number=2)
		itf=p.cpi()
		self.assertEqual(itf["name"], p.name)
		self.assertEqual(itf["n"], p.n)
		self.assertEqual(itf["m"], p.nc)
		itf["setup"]()
		self.assertEqual(itf["f"](itf["x0"]), p.f(p.initial))
		np.testing.assert_array_equal(itf["c"](itf["x0"]), p.c(p.initial))

	def test_bad_problem(self):
		for make in (
			lambda: UMM(number=25), lambda: UMM(number=-1), lambda: UMM(name="NoSuch"), lambda: UMM(),
			lambda: UNS(number=25), lambda: UNS(name="NoSuch"),
			lambda: LCMM(number=15), lambda: LCMM(name="NoSuch"),
		):
			with self.assertRaises(TestFunctionError):
				make()

	def test_bad_argument(self):
		for call in (
			lambda: _lvns.tiud06(25), lambda: _lvns.tiud19(25), lambda: _lvns.eild22(15),
			lambda: _lvns.tafu06(0, np.zeros(2, dtype=np.int64)),
			lambda: _lvns.tffu19(0, np.zeros(2, dtype=np.int64)),
			lambda: _lvns.tafu06(25, np.zeros(2)), lambda: _lvns.tafu06(-1, np.zeros(2)),
			lambda: _lvns.tffu19(25, np.zeros(2)), lambda: _lvns.tffu19(-1, np.zeros(2)),
			lambda: _lvns.tafu22(15, np.zeros(2)), lambda: _lvns.tafu22(24, np.zeros(2)),
			lambda: _lvns.tafu06(0, np.zeros(2), 3), lambda: _lvns.tafu06(0, np.zeros(2), -1),
			lambda: _lvns.tafu22(0, np.zeros(2), 3), lambda: _lvns.tafu22(0, np.zeros(2), -1),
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
