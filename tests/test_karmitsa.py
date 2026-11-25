#!/usr/bin/env python3
"""
Regression test of the Karmitsa test problems (pyopus.problems._karmitsa).
Based on demo/problems/karmitsa.py.

Run from the repository root:

    python3 tests/test_karmitsa.py

For the unconstrained (LSNSU), bound constrained (LSNSB), and inequality
constrained (LSNSI) problems the initial point, the bounds, the function value,
the subgradient, the constraint values, and the constraint Jacobian are
computed at the initial point and at a few fixed points. The results are
compared to the reference values stored in tests/data/karmitsa_reference.json.
To regenerate the reference file (after verifying the module is correct) run

    python3 tests/test_karmitsa.py --regenerate
"""
import os, sys, json, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import _karmitsa
from pyopus.problems.karmitsa import LSNSU, LSNSB, LSNSI
from pyopus.problems.cpi import TestFunctionError

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "karmitsa_reference.json")

DIMS_U=(10, 30, 50)
DIMS_B=(10, 50)
DIMS_I=(10,)
WATSON_MAXDIM=31
NPOINTS=3
RTOL=1e-10
ATOL=1e-12

def testPoints(x0):
	i=np.arange(1, x0.size+1)
	return [x0+0.5*np.sin(1.3*i*(k+1)+0.7*k)*(1.0+np.abs(x0)) for k in range(NPOINTS)]

def tolist(a):
	return np.asarray(a, dtype=float).tolist()

def casesU():
	return [(number, n) for n in DIMS_U for number in range(len(LSNSU.names)) if number!=11 or n<=WATSON_MAXDIM]

def casesB():
	return [(number, n, feasible) for n in DIMS_B for number in range(len(LSNSB.names)) for feasible in (0, 1, 2)]

def casesI():
	return [(number, cnumber, n) for n in DIMS_I for number in range(len(LSNSI.names)) for cnumber in range(len(LSNSI.cnames))]

def keyU(number, n):
	return "U_%02d_%s_n%d" % (number, LSNSU.names[number], n)

def keyB(number, n, feasible):
	return "B_%02d_%s_n%d_feas%d" % (number, LSNSB.names[number], n, feasible)

def keyI(number, cnumber, n):
	return "I_%02d_%d_%s_%s_n%d" % (number, cnumber, LSNSI.names[number], LSNSI.cnames[cnumber], n)

def evalFG(func, number, x):
	f, g=func(number, x)
	return float(f[0]), tolist(g)

def evaluateU(number, n):
	p=LSNSU(number=number, n=n)
	f0, g0=evalFG(_karmitsa.funcu, number, p.initial)
	fg=[evalFG(_karmitsa.funcu, number, x) for x in testPoints(p.initial)]
	return {
		"initial": tolist(p.initial),
		"fmin": None if p.fmin is None else float(p.fmin),
		"f0": f0, "g0": g0,
		"fpoints": [v[0] for v in fg], "gpoints": [v[1] for v in fg],
	}

def evaluateB(number, n, feasible):
	p=LSNSB(number=number, n=n, feasible=feasible)
	bt, xl, xh=_karmitsa.bounds(number, n)
	f0, g0=evalFG(_karmitsa.funcb, number, p.initial)
	pts=[np.clip(x, p.xl, p.xh) for x in testPoints(p.initial)]
	fg=[evalFG(_karmitsa.funcb, number, x) for x in pts]
	return {
		"initial": tolist(p.initial),
		"boundtype": np.asarray(bt).tolist(),
		"xl": tolist(p.xl), "xh": tolist(p.xh),
		"fmin": None if p.fmin is None else float(p.fmin),
		"f0": f0, "g0": g0,
		"fpoints": [v[0] for v in fg], "gpoints": [v[1] for v in fg],
	}

def evaluateI(number, cnumber, n):
	p=LSNSI(number=number, cnumber=cnumber, n=n)
	f0, g0=evalFG(_karmitsa.funci, number, p.initial)
	c0, J0=_karmitsa.cineq(number, cnumber, p.initial)
	pts=testPoints(p.initial)
	return {
		"initial": tolist(p.initial),
		"m": int(p.m),
		"feasible": bool(((c0>p.cl) & (c0<p.ch)).all()),
		"f0": f0, "g0": g0,
		"c0": tolist(c0), "J0": tolist(J0),
		"fpoints": [evalFG(_karmitsa.funci, number, x)[0] for x in pts],
		"cpoints": [tolist(_karmitsa.cineq(number, cnumber, x)[0]) for x in pts],
	}

def evaluateAll():
	data={}
	for c in casesU():
		data[keyU(*c)]=evaluateU(*c)
	for c in casesB():
		data[keyB(*c)]=evaluateB(*c)
	for c in casesI():
		data[keyI(*c)]=evaluateI(*c)
	return data

class TestKarmitsa(unittest.TestCase):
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

	def test_unconstrained(self):
		self.compareFields("U_", [], ["fmin", "initial", "f0", "g0", "fpoints", "gpoints"])

	def test_bound_constrained(self):
		self.compareFields("B_", ["boundtype"], ["fmin", "initial", "xl", "xh", "f0", "g0", "fpoints", "gpoints"])

	def test_inequality_constrained(self):
		self.compareFields("I_", ["m", "feasible"], ["initial", "f0", "g0", "c0", "J0", "fpoints", "cpoints"])

	def test_wrapper_matches_module(self):
		p=LSNSU(number=3, n=10)
		self.assertEqual(p.f(p.initial), _karmitsa.funcu(3, p.initial)[0])
		p=LSNSB(number=5, n=10)
		self.assertEqual(p.f(p.initial), _karmitsa.funcb(5, p.initial)[0])
		p=LSNSI(number=2, cnumber=6, n=10)
		self.assertEqual(p.f(p.initial), _karmitsa.funci(2, p.initial)[0])
		np.testing.assert_array_equal(p.c(p.initial), _karmitsa.cineq(2, 6, p.initial)[0])

	def test_feasible_initial_point(self):
		for number, n, feasible in casesB():
			if feasible==0:
				continue
			with self.subTest(number=number, n=n, feasible=feasible):
				p=LSNSB(number=number, n=n, feasible=feasible)
				self.assertTrue(np.all(p.initial>=p.xl) and np.all(p.initial<=p.xh))

	def test_construction_by_name(self):
		for cls in (LSNSU, LSNSB):
			for number, name in enumerate(cls.names):
				with self.subTest(cls=cls.__name__, name=name):
					self.assertEqual(cls(name=name, n=10).number, number)
		p=LSNSI(name="ChainedLQ", cname="P20I", n=10)
		self.assertEqual((p.fnumber, p.cnumber, p.name), (2, 6, "ChainedLQ_P20I"))

	def test_cpi(self):
		itf=LSNSB(number=1, n=10).cpi()
		self.assertEqual(itf["name"], "GeneralizedMXHILB")
		self.assertEqual(itf["n"], 10)
		self.assertEqual(itf["f"](itf["x0"]), LSNSB(number=1, n=10).f(itf["x0"]))
		itf=LSNSI(number=0, cnumber=0, n=10).cpi()
		self.assertEqual(itf["m"], 8)

	def test_bad_problem(self):
		for make in (
			lambda: LSNSU(number=12), lambda: LSNSU(number=-1), lambda: LSNSU(name="NoSuch"), lambda: LSNSU(),
			lambda: LSNSB(number=10), lambda: LSNSB(name="GeneralizedWatson"),
			lambda: LSNSI(number=10, cnumber=0), lambda: LSNSI(number=0, cnumber=8), lambda: LSNSI(number=0),
		):
			with self.assertRaises(TestFunctionError):
				make()

	def test_bad_dimension(self):
		with self.assertRaises(Exception):
			LSNSU(number=11, n=WATSON_MAXDIM+1)
		with self.assertRaises(Exception):
			LSNSU(number=0, n=0)

	def test_bad_argument(self):
		p=LSNSU(number=0, n=10)
		with self.assertRaises(TestFunctionError):
			p.f(np.zeros(9))
		with self.assertRaises(Exception):
			_karmitsa.funcu(0, np.zeros(10, dtype=np.int64))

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
