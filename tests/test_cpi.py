#!/usr/bin/env python3
"""
Test of the common problem interface in pyopus.problems.cpi (bounds handling,
member function wrappers, and problem rotation). Based on demo/problems/cpi.py.

Run from the repository root:

    python3 tests/test_cpi.py

The rotated problem must evaluate the original problem at Qx, the rotated
initial point and solution must map back to the original ones, and bounds
must be converted to constraints. No reference file is needed.

Known bugs are tested by tests marked as expected failures. When a bug is
fixed the corresponding test is reported as an unexpected success and the
expectedFailure decorator should be removed.
"""
import os, sys, pickle, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.problems import cpi, mgh, glbc, madsprob
from pyopus.problems.cpi import CPI, MemberWrapper, TestFunctionError, rotateProblem

def orthogonal(n, seed=0):
	rng=np.random.default_rng(seed)
	Q, R=np.linalg.qr(rng.standard_normal((n, n)))
	return Q*np.sign(np.diag(R))

def points(n, count=4, seed=1):
	rng=np.random.default_rng(seed)
	return [rng.standard_normal(n) for i in range(count)]

class TestCPIBase(unittest.TestCase):
	def test_prepare_cpi(self):
		itf=CPI().prepareCPI(3, 2)
		for k in ("setup", "x0", "f", "g", "c", "cg", "fc", "xlo", "xhi", "clo", "chi", "fmin", "xmin"):
			self.assertIsNone(itf[k], k)
		self.assertEqual(itf["n"], 3)
		self.assertEqual(itf["m"], 2)
		self.assertEqual(itf["info"], {})

	def test_fix_bounds_defaults(self):
		p=CPI()
		itf=p.fixBounds(p.prepareCPI(3, 2))
		for k, s in (("xlo", -1), ("xhi", 1), ("clo", -1), ("chi", 1)):
			self.assertEqual(itf[k].shape, (2 if k[0]=="c" else 3,))
			self.assertTrue(np.all(itf[k]==s*np.inf), k)

	def test_fix_bounds_unconstrained(self):
		p=CPI()
		itf=p.fixBounds(p.prepareCPI(3, 0))
		self.assertIsNone(itf["clo"])
		self.assertIsNone(itf["chi"])

	def test_fix_bounds_large_values(self):
		p=CPI()
		itf=p.prepareCPI(3, 2)
		itf["xlo"]=np.array([-1e20, -1e21, -1.0])
		itf["xhi"]=np.array([1e20, 1e30, 1.0])
		itf["clo"]=np.array([-1e20, 0.0])
		itf["chi"]=np.array([5.0, 2e20])
		itf=p.fixBounds(itf)
		np.testing.assert_array_equal(itf["xlo"], [-np.inf, -np.inf, -1.0])
		np.testing.assert_array_equal(itf["xhi"], [np.inf, np.inf, 1.0])
		np.testing.assert_array_equal(itf["clo"], [-np.inf, 0.0])
		np.testing.assert_array_equal(itf["chi"], [5.0, np.inf])

	def test_cpi_not_supported(self):
		with self.assertRaises(TestFunctionError):
			CPI().cpi()

	def test_member_wrapper_pickle(self):
		p=mgh.Rosenbrock()
		w=MemberWrapper(p, "f")
		x=np.array([0.3, -0.7])
		self.assertEqual(w(x), p.f(x))
		w2=pickle.loads(pickle.dumps(w))
		self.assertEqual(w2(x), p.f(x))
		self.assertIsNot(w2.obj, p)

class TestRotateUnconstrained(unittest.TestCase):
	# Bounded unconstrained problem with gradient (Rosenbrock with Gay's bounds)
	def setUp(self):
		self.p=mgh.Rosenbrock()
		self.itf=self.p.cpi(bounds=True)
		self.Q=orthogonal(2)
		self.rot=rotateProblem(self.itf, self.Q)

	def test_original_unchanged(self):
		itf=self.p.cpi(bounds=True)
		np.testing.assert_array_equal(self.itf["xlo"], itf["xlo"])
		np.testing.assert_array_equal(self.itf["xhi"], itf["xhi"])
		self.assertEqual(self.itf["m"], 0)

	def test_bounds_to_constraints(self):
		cndx=np.where(np.isfinite(self.itf["xlo"])|np.isfinite(self.itf["xhi"]))[0]
		self.assertEqual(self.rot["m"], cndx.size)
		self.assertTrue(np.all(np.isinf(self.rot["xlo"])) and np.all(np.isinf(self.rot["xhi"])))
		np.testing.assert_array_equal(self.rot["clo"], self.itf["xlo"][cndx])
		np.testing.assert_array_equal(self.rot["chi"], self.itf["xhi"][cndx])
		self.assertIsNotNone(self.rot["c"])
		for x in points(2):
			np.testing.assert_allclose(self.rot["c"](x), (self.Q@x)[cndx], rtol=1e-14, atol=1e-14)

	def test_initial_point(self):
		np.testing.assert_allclose(self.Q@self.rot["x0"], self.itf["x0"], rtol=1e-14, atol=1e-14)

	def test_function(self):
		for x in points(2):
			self.assertAlmostEqual(self.rot["f"](x), self.p.f(self.Q@x), places=12)

	def test_no_extreme_barrier(self):
		x=self.Q.T@np.array([-100.0, -100.0])
		self.assertTrue(np.isfinite(self.rot["f"](x)))

	def test_extreme_barrier(self):
		rot=rotateProblem(self.itf, self.Q, extremeBarrierBounds=True)
		self.assertEqual(rot["f"](self.Q.T@np.array([-100.0, -100.0])), np.inf)
		x=self.Q.T@np.array([-1.0, 1.0])
		self.assertEqual(rot["f"](x), self.p.f(self.Q@x))

	def test_gradient(self):
		# The gradient of f(Qx) is Q^T g(Qx)
		for x in points(2):
			g=self.rot["g"](x)
			np.testing.assert_allclose(g, self.Q.T@self.p.g(self.Q@x), rtol=1e-12)
			# Compare to central finite difference of the rotated function
			h=1e-6
			gfd=np.array([(self.rot["f"](x+h*e)-self.rot["f"](x-h*e))/(2*h) for e in np.eye(2)])
			np.testing.assert_allclose(g, gfd, rtol=1e-6, atol=1e-6)

	def test_pickle(self):
		rot=pickle.loads(pickle.dumps(self.rot))
		for x in points(2):
			self.assertEqual(rot["f"](x), self.rot["f"](x))

class TestRotateUnbounded(unittest.TestCase):
	# Unbounded unconstrained problem with xmin (glbc problem without bounds)
	def test_no_constraints_added(self):
		p=mgh.Rosenbrock()
		itf=p.cpi()
		rot=rotateProblem(itf, orthogonal(2))
		self.assertEqual(rot["m"], 0)
		self.assertIsNone(rot["c"])

	def test_xmin(self):
		p=glbc.Rosenbrock(n=4)
		itf=p.cpi()
		Q=orthogonal(4)
		rot=rotateProblem(itf, Q)
		np.testing.assert_allclose(Q@rot["xmin"], itf["xmin"], rtol=1e-14, atol=1e-14)
		self.assertAlmostEqual(rot["f"](rot["xmin"]), 0.0, places=20)
		self.assertEqual(rot["m"], 4)

class TestRotateConstrained(unittest.TestCase):
	# Bounded problem with nonlinear constraints, gradients, and Jacobian
	def setUp(self):
		self.p=madsprob.G2(n=4)
		self.itf=self.p.cpi()
		self.Q=orthogonal(4)
		self.rot=rotateProblem(self.itf, self.Q)
		self.cndx=np.arange(4)

	def test_constraint_bounds(self):
		m=self.itf["m"]
		self.assertEqual(self.rot["m"], m+4)
		np.testing.assert_array_equal(self.rot["clo"][:m], self.itf["clo"])
		np.testing.assert_array_equal(self.rot["chi"][:m], self.itf["chi"])
		np.testing.assert_array_equal(self.rot["clo"][m:], self.itf["xlo"])
		np.testing.assert_array_equal(self.rot["chi"][m:], self.itf["xhi"])

	def test_constraints(self):
		for x in points(4):
			xr=self.Q@x
			np.testing.assert_allclose(self.rot["c"](x), np.concatenate((self.p.c(xr), xr)), rtol=1e-12, atol=1e-12)

	def test_function(self):
		for x in points(4):
			self.assertAlmostEqual(self.rot["f"](x), self.p.f(self.Q@x), places=12)

	def test_constraint_jacobian(self):
		# The Jacobian of c(Qx) is Jc(Qx) Q, bounds add rows Q[cndx,:]
		for x in points(4):
			xr=self.Q@x
			J=self.rot["cg"](x)
			np.testing.assert_allclose(
				J,
				np.concatenate((self.p.cjc(xr)@self.Q, self.Q[self.cndx,:])),
				rtol=1e-12, atol=1e-12
			)
			# Compare to central finite difference of the rotated constraints
			h=1e-6
			Jfd=np.array([(self.rot["c"](x+h*e)-self.rot["c"](x-h*e))/(2*h) for e in np.eye(4)]).T
			np.testing.assert_allclose(J, Jfd, rtol=1e-6, atol=1e-6)

	def test_gradient(self):
		for x in points(4):
			h=1e-6
			gfd=np.array([(self.rot["f"](x+h*e)-self.rot["f"](x-h*e))/(2*h) for e in np.eye(4)])
			np.testing.assert_allclose(self.rot["g"](x), gfd, rtol=1e-6, atol=1e-6)

class TestRotateFC(unittest.TestCase):
	# Problem with combined function and constraints evaluator
	def setUp(self):
		self.p=madsprob.SNAKE()
		itf=self.p.cpi()
		# Replace f and c with fc
		itf["fc"]=MemberWrapper(self.p, "fc")
		itf["f"]=None
		itf["c"]=None
		itf["g"]=None
		itf["cg"]=None
		# Add bounds
		itf["xlo"]=np.array([-30.0, -np.inf])
		itf["xhi"]=np.array([30.0, np.inf])
		self.itf=itf
		self.Q=orthogonal(2)

	def test_fc(self):
		rot=rotateProblem(self.itf, self.Q)
		self.assertEqual(rot["m"], self.itf["m"]+1)
		self.assertIsNone(rot["c"])
		for x in points(2):
			xr=self.Q@x
			f, c=rot["fc"](x)
			f0, c0=self.p.fc(xr)
			self.assertEqual(f, f0)
			np.testing.assert_allclose(c, np.concatenate((c0, xr[[0]])), rtol=1e-14, atol=1e-14)

	def test_fc_extreme_barrier(self):
		rot=rotateProblem(self.itf, self.Q, extremeBarrierBounds=True)
		f, c=rot["fc"](self.Q.T@np.array([40.0, 0.0]))
		self.assertEqual(f, np.inf)
		self.assertEqual(c.size, 0)
		x=self.Q.T@np.array([10.0, 0.0])
		f, c=rot["fc"](x)
		self.assertEqual(f, self.p.fc(self.Q@x)[0])

if __name__=="__main__":
	unittest.main()
