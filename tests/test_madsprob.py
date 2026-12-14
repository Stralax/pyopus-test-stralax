#!/usr/bin/env python3
"""
Regression test of the MADS test problems implemented in Python in
pyopus.problems.madsprob (SNAKE, DISK, CRESCENT, G2, B250, B500, DIFF2,
UFO7_26, UFO7_29) and of the MAD6_mod and HS114_mod problems that are based on
pyopus.problems._lvns. MDO and STYRENE are tested in tests/test_mads.py.
Based on demo/problems/madsprob.py.

Run from the repository root:

    python3 tests/test_madsprob.py

For every problem the function value and the constraint values are computed
at the feasible initial point, at the infeasible initial point (if given), and
at a few fixed points around the initial point. The results are compared to
the reference values stored in tests/data/madsprob_reference.json. Where
available the gradient and the constraint Jacobian are compared to the
reference values and to a central finite difference approximation.

To regenerate the reference file (after verifying the module is correct) run

    python3 tests/test_madsprob.py --regenerate
"""
import os, sys, json, pickle, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import madsprob
from pyopus.problems.madsprob import SNAKE, DISK, CRESCENT, G2, B250, B500, DIFF2, UFO7_26, UFO7_29

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "madsprob_reference.json")

NPOINTS=4
RTOL=1e-10
ATOL=1e-12
# Gradient vs. finite difference tolerance (relative to max(1, |g|))
GTOL=1e-5

# Problems implemented in Python. Entries are (key, constructor).
PYPROBLEMS=[
	("SNAKE", SNAKE),
	("DISK_10", DISK),
	("DISK_3", lambda: DISK(n=3)),
	("CRESCENT_10", CRESCENT),
	("CRESCENT_4", lambda: CRESCENT(n=4)),
	("G2_10", G2),
	("G2_5", lambda: G2(n=5)),
	("B250", B250),
	("B500", B500),
	("DIFF2", DIFF2),
	("UFO7_26", UFO7_26),
	("UFO7_29", UFO7_29),
]

# Problems with gradients (UFO7_26 and UFO7_29 do not implement them)
GRADIENTS={"SNAKE", "DISK_10", "DISK_3", "CRESCENT_10", "CRESCENT_4", "G2_10", "G2_5", "B250", "B500", "DIFF2"}

# Problems based on _lvns (shared internal state, call setup before evaluating)
# Initial point is infeasible (as given in the UFO manual)
INFEASIBLE_INITIAL={"UFO7_29"}

HAVE_LVNS=hasattr(madsprob, "MAD6_mod")
LVNSPROBLEMS=[
	("MAD6_mod", madsprob.MAD6_mod),
	("HS114_mod", madsprob.HS114_mod),
] if HAVE_LVNS else []

def testPoints(p, amplitude=0.05):
	x0=np.asarray(p.initial, dtype=float)
	i=np.arange(1, p.n+1)
	xl=np.asarray(p.xl, dtype=float)
	xh=np.asarray(p.xh, dtype=float)
	span=np.where(np.isfinite(xh-xl), xh-xl, np.maximum(1.0, np.abs(x0)))
	return [np.clip(x0+amplitude*np.sin(1.3*i*(k+1)+0.7*k)*span, xl, xh) for k in range(NPOINTS)]

def allPoints(p):
	x0=[np.asarray(p.initial, dtype=float)]
	xinf=[np.asarray(p.initialinf, dtype=float)] if getattr(p, "initialinf", None) is not None else []
	return x0+xinf+testPoints(p)

def fcval(p, x):
	f, c=p.fc(x)
	return float(np.asarray(f).ravel()[0]), np.asarray(c, dtype=float).tolist()

def fdGradient(func, x):
	n=x.size
	cols=[]
	for i in range(n):
		h=1e-6*max(1.0, abs(x[i]))
		e=np.zeros(n)
		e[i]=h
		cols.append((np.asarray(func(x+e), dtype=float)-np.asarray(func(x-e), dtype=float))/(2*h))
	return np.array(cols).T

def construct(k, ctor):
	p=ctor()
	if hasattr(p, "setup"):
		p.setup()
	return p

def evaluate(k, ctor):
	p=construct(k, ctor)
	pts=allPoints(p)
	fc=[fcval(p, x) for x in pts]
	res={
		"n": p.n, "nc": p.nc, "fmin": p.fmin,
		"xl": np.asarray(p.xl, dtype=float).tolist(), "xh": np.asarray(p.xh, dtype=float).tolist(),
		"cl": np.asarray(p.cl, dtype=float).tolist(), "ch": np.asarray(p.ch, dtype=float).tolist(),
		"points": [x.tolist() for x in pts],
		"f": [v[0] for v in fc],
		"c": [v[1] for v in fc],
	}
	if k in GRADIENTS:
		res["g"]=[np.asarray(p.g(x), dtype=float).tolist() for x in pts]
		res["Jc"]=[np.asarray(p.cjc(x), dtype=float).tolist() for x in pts]
	return res

def evaluateAll():
	return {k: evaluate(k, ctor) for k, ctor in PYPROBLEMS+LVNSPROBLEMS}

def jsonClean(v):
	# JSON has no inf, store as strings and convert back
	if isinstance(v, float) and not np.isfinite(v):
		return "inf" if v>0 else "-inf"
	if isinstance(v, list):
		return [jsonClean(x) for x in v]
	if isinstance(v, dict):
		return {k: jsonClean(x) for k, x in v.items()}
	return v

def jsonRestore(v):
	if v=="inf":
		return np.inf
	if v=="-inf":
		return -np.inf
	if isinstance(v, list):
		return [jsonRestore(x) for x in v]
	if isinstance(v, dict):
		return {k: jsonRestore(x) for k, x in v.items()}
	return v

class TestMADSPROB(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=jsonRestore(json.load(f))
		cls.got=evaluateAll()

	def assertClose(self, got, exp):
		np.testing.assert_allclose(np.asarray(got, dtype=float), np.asarray(exp, dtype=float), rtol=RTOL, atol=ATOL)

	def test_reference_cases_present(self):
		ref=set(self.ref)
		if not HAVE_LVNS:
			ref-={"MAD6_mod", "HS114_mod"}
		self.assertEqual(sorted(ref), sorted(self.got))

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

	def test_gradient_values(self):
		for k, v in self.got.items():
			if k not in GRADIENTS:
				continue
			with self.subTest(case=k):
				self.assertClose(v["g"], self.ref[k]["g"])
				self.assertClose(v["Jc"], self.ref[k]["Jc"])

	def test_values_finite(self):
		for k, v in self.got.items():
			with self.subTest(case=k):
				self.assertTrue(np.all(np.isfinite(v["f"])) and np.all(np.isfinite(np.asarray(v["c"], dtype=float))))

	def test_result_shapes(self):
		for k, ctor in PYPROBLEMS+LVNSPROBLEMS:
			with self.subTest(case=k):
				p=construct(k, ctor)
				f, c=p.fc(p.initial)
				self.assertEqual(np.shape(f), ())
				self.assertEqual(np.shape(c), (p.nc,))
				for name in ("xl", "xh"):
					self.assertEqual(np.shape(getattr(p, name)), (p.n,))
				for name in ("cl", "ch"):
					self.assertEqual(np.shape(getattr(p, name)), (p.nc,))
				self.assertTrue(np.all(p.xl<=p.xh) and np.all(p.cl<=p.ch))

	def test_f_c_consistent_with_fc(self):
		for k, ctor in PYPROBLEMS:
			with self.subTest(case=k):
				p=construct(k, ctor)
				x=testPoints(p)[0]
				f, c=p.fc(x)
				self.assertEqual(p.f(x), f)
				np.testing.assert_array_equal(p.c(x), c)

	def test_initial_point_feasibility(self):
		for k, ctor in PYPROBLEMS+LVNSPROBLEMS:
			with self.subTest(case=k):
				p=construct(k, ctor)
				f, c=p.fc(p.initial)
				self.assertTrue(np.all(p.initial>=p.xl) and np.all(p.initial<=p.xh))
				if k in INFEASIBLE_INITIAL:
					self.assertFalse(np.all(c>=p.cl) and np.all(c<=p.ch))
				else:
					self.assertTrue(np.all(c>=p.cl) and np.all(c<=p.ch))
				if getattr(p, "initialinf", None) is not None:
					f, c=p.fc(p.initialinf)
					feasible=(
						np.all(p.initialinf>=p.xl) and np.all(p.initialinf<=p.xh) and
						np.all(c>=p.cl) and np.all(c<=p.ch)
					)
					self.assertFalse(feasible)

	def test_best_known_value_not_beaten(self):
		# No feasible test point should be better than the best known value
		for k, ctor in PYPROBLEMS+LVNSPROBLEMS:
			p=construct(k, ctor)
			if p.fmin is None:
				continue
			with self.subTest(case=k):
				for x in allPoints(p):
					f, c=p.fc(x)
					if np.all(c>=p.cl) and np.all(c<=p.ch) and np.all(x>=p.xl) and np.all(x<=p.xh):
						self.assertGreaterEqual(f, p.fmin-1e-6*max(1.0, abs(p.fmin)))

	def test_gradient_finite_difference(self):
		for k, ctor in PYPROBLEMS:
			if k not in GRADIENTS:
				continue
			p=construct(k, ctor)
			for j, x in enumerate(testPoints(p)):
				with self.subTest(case=k, point=j):
					g=np.asarray(p.g(x), dtype=float)
					gfd=fdGradient(p.f, x)
					self.assertEqual(g.shape, (p.n,))
					err=np.abs(g-gfd).max()/max(1.0, np.abs(g).max())
					self.assertLess(err, GTOL, f"g={g}, fd={gfd}")
					if p.nc>0:
						J=np.asarray(p.cjc(x), dtype=float)
						Jfd=fdGradient(p.c, x)
						self.assertEqual(J.shape, (p.nc, p.n))
						err=np.abs(J-Jfd).max()/max(1.0, np.abs(J).max())
						self.assertLess(err, GTOL, f"Jc={J}, fd={Jfd}")

	def test_g2_gradient_small_x(self):
		# Test points near the initial point (x=5) do not test the derivative
		# of -2*prod(cos(x)**2) because the product is tiny there.
		p=G2(n=4)
		for x in (np.array([1.0, 2.0, 3.0, 4.0]), np.array([0.3, 0.5, 0.7, 0.9])):
			with self.subTest(x=x.tolist()):
				g=p.g(x)
				gfd=fdGradient(p.f, x)
				self.assertLess(np.abs(g-gfd).max()/max(1.0, np.abs(g).max()), GTOL, f"g={g}, fd={gfd}")

	def test_gradient_not_implemented(self):
		for k, ctor in PYPROBLEMS:
			if k in GRADIENTS:
				continue
			with self.subTest(case=k):
				p=construct(k, ctor)
				with self.assertRaises(madsprob.TestFunctionError):
					p.g(p.initial)

	def test_cpi(self):
		for k, ctor in PYPROBLEMS+LVNSPROBLEMS:
			with self.subTest(case=k):
				p=construct(k, ctor)
				itf=p.cpi()
				self.assertEqual(itf["n"], p.n)
				self.assertEqual(itf["m"], p.nc)
				self.assertEqual(itf["fmin"], p.fmin)
				np.testing.assert_array_equal(itf["x0"], p.initial)
				for name, attr in (("xlo", "xl"), ("xhi", "xh"), ("clo", "cl"), ("chi", "ch")):
					np.testing.assert_array_equal(itf[name], getattr(p, attr))
				if itf["setup"] is not None:
					itf["setup"]()
				x=testPoints(p)[1]
				f, c=p.fc(x)
				if itf["fc"] is not None:
					fi, ci=itf["fc"](x)
				else:
					fi, ci=itf["f"](x), itf["c"](x)
				self.assertEqual(fi, f)
				np.testing.assert_array_equal(ci, c)

	def test_cpi_pickle(self):
		for k, ctor in PYPROBLEMS:
			with self.subTest(case=k):
				p=construct(k, ctor)
				itf=pickle.loads(pickle.dumps(p.cpi()))
				x=testPoints(p)[2]
				self.assertEqual(itf["f"](x), p.f(x))
				np.testing.assert_array_equal(itf["c"](x), p.c(x))

	@unittest.skipUnless(HAVE_LVNS, "pyopus.problems._lvns not available")
	def test_lvns_setup_switching(self):
		# MAD6_mod and HS114_mod share the internal state of _lvns.
		# Calling setup must restore correct values after switching.
		mad6=madsprob.MAD6_mod()
		hs114=madsprob.HS114_mod()
		mad6.setup()
		f6, c6=mad6.fc(mad6.initial)
		hs114.setup()
		f114, c114=hs114.fc(hs114.initial)
		for i in range(2):
			mad6.setup()
			f, c=mad6.fc(mad6.initial)
			self.assertEqual(f, f6)
			np.testing.assert_array_equal(c, c6)
			hs114.setup()
			f, c=hs114.fc(hs114.initial)
			self.assertEqual(f, f114)
			np.testing.assert_array_equal(c, c114)

	def test_suite(self):
		names=[cls.__name__ for cls in madsprob.MADSPROBsuite]
		for k, ctor in PYPROBLEMS:
			cls=ctor if isinstance(ctor, type) else None
			if cls is not None:
				self.assertIn(cls.__name__, names)

if __name__=="__main__":
	if "--regenerate" in sys.argv:
		res=evaluateAll()
		with open(REFFILE, "w") as f:
			json.dump(jsonClean(res), f, indent=1, sort_keys=True)
		print(f"Wrote {REFFILE} ({len(res)} problems)")
	else:
		unittest.main()
