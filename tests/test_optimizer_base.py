#!/usr/bin/env python3
"""
Test of the optimizer base classes (pyopus.optimizer.base): handling of box
constraint violations (extremeBarrierBox) and nan cost function values
(nanBarrier) when evaluating the cost function.

Run from the repository root:

    python3 tests/test_optimizer_base.py
"""
import os, sys, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.base import BoxConstrainedOptimizer, ConstrainedOptimizer

XLO=np.array([-1.0, -1.0])
XHI=np.array([1.0, 1.0])
X0=np.array([0.5, 0.5])
XOUT=np.array([2.0, 0.0])

def f(x):
	return (x**2).sum()

def fnan(x):
	return np.nan

def c(x):
	return np.array([x.sum()])

class TestExtremeBarrierBox(unittest.TestCase):
	def test_default(self):
		# By default a point outside bounds raises an exception
		opt=BoxConstrainedOptimizer(f, XLO, XHI)
		self.assertFalse(opt.extremeBarrierBox)
		opt.reset(X0)
		with self.assertRaises(Exception):
			opt.fun(XOUT)

	def test_box_constrained(self):
		# extremeBarrierBox is passed to the optimizer, a point outside
		# bounds gives f=inf
		opt=BoxConstrainedOptimizer(f, XLO, XHI, extremeBarrierBox=True)
		self.assertTrue(opt.extremeBarrierBox)
		opt.reset(X0)
		self.assertEqual(opt.fun(XOUT), np.inf)
		self.assertEqual(opt.fun(X0), f(X0))

	def test_constrained(self):
		# Passed through ConstrainedOptimizer as well
		opt=ConstrainedOptimizer(f, XLO, XHI, constraints=c, clo=np.array([-10.0]), chi=np.array([10.0]), extremeBarrierBox=True)
		self.assertTrue(opt.extremeBarrierBox)
		opt.reset(X0)
		fval, cval=opt.funcon(XOUT)
		self.assertEqual(fval, np.inf)

class TestNanBarrier(unittest.TestCase):
	def test_default(self):
		# By default nan is returned as is (except at the first evaluated
		# point, see TestFirstValueNan)
		g=lambda x: np.nan if x[0]>1.0 else f(x)
		opt=BoxConstrainedOptimizer(g, np.array([-3.0, -3.0]), np.array([3.0, 3.0]))
		self.assertFalse(opt.nanBarrier)
		opt.reset(X0)
		self.assertEqual(opt.fun(X0), f(X0))
		self.assertTrue(np.isnan(opt.fun(XOUT)))
		self.assertEqual(opt.f, f(X0))

	def test_nan_barrier(self):
		# nan is treated as inf
		opt=BoxConstrainedOptimizer(fnan, XLO, XHI, nanBarrier=True)
		opt.reset(X0)
		self.assertEqual(opt.fun(X0), np.inf)

class TestFirstValueNan(unittest.TestCase):
	# Without the nan barrier a nan cost function value at the first
	# evaluated point is a failure (exception). Later nan values are allowed.
	def test_box_constrained(self):
		opt=BoxConstrainedOptimizer(f, XLO, XHI)
		opt.reset(X0)
		with self.assertRaises(Exception) as cm:
			opt.newResult(X0, np.nan)
		self.assertIn("first evaluated point is nan", str(cm.exception))
		# Later nan values do not replace the best value
		opt=BoxConstrainedOptimizer(f, XLO, XHI)
		opt.reset(X0)
		opt.newResult(X0, 1.0)
		opt.newResult(XOUT, np.nan)
		self.assertEqual(opt.f, 1.0)
		# With the barrier nan is converted to inf before it is registered
		opt=BoxConstrainedOptimizer(fnan, XLO, XHI, nanBarrier=True)
		opt.reset(X0)
		self.assertEqual(opt.fun(X0), np.inf)
		self.assertEqual(opt.f, np.inf)

	def test_constrained(self):
		opt=ConstrainedOptimizer(f, XLO, XHI, constraints=c, clo=np.array([-10.0]), chi=np.array([10.0]))
		opt.reset(X0)
		with self.assertRaises(Exception) as cm:
			opt.newResult(X0, np.nan, np.array([0.0]))
		self.assertIn("first evaluated point is nan", str(cm.exception))

	def test_optimizers(self):
		# Every optimizer reports a nan at the first evaluated point if
		# nanBarrier is off, runs normally if it is on
		from pyopus.optimizer.boxcomplex import BoxComplex
		from pyopus.optimizer.coordinate import CoordinateSearch
		from pyopus.optimizer.hj import HookeJeeves
		from pyopus.optimizer.nm import NelderMead
		from pyopus.optimizer.grnm import GRNelderMead
		from pyopus.optimizer.sanm import SANelderMead
		from pyopus.optimizer.sdnm import SDNelderMead
		from pyopus.optimizer.de import DifferentialEvolution
		from pyopus.optimizer.psade import ParallelSADE
		from pyopus.optimizer.qpmads import QPMADS
		lo=np.array([-5.0, -5.0])
		hi=np.array([5.0, 5.0])
		makers={
			"BoxComplex": lambda g, **k: BoxComplex(g, lo, hi, maxiter=100, **k),
			"CoordinateSearch": lambda g, **k: CoordinateSearch(g, lo, hi, maxiter=100, **k),
			"HookeJeeves": lambda g, **k: HookeJeeves(g, lo, hi, maxiter=100, **k),
			"NelderMead": lambda g, **k: NelderMead(g, maxiter=100, **k),
			"GRNelderMead": lambda g, **k: GRNelderMead(g, maxiter=100, **k),
			"SANelderMead": lambda g, **k: SANelderMead(g, maxiter=100, **k),
			"SDNelderMead": lambda g, **k: SDNelderMead(g, maxiter=100, **k),
			"DifferentialEvolution": lambda g, **k: DifferentialEvolution(g, lo, hi, maxiter=100, populationSize=10, **k),
			"ParallelSADE": lambda g, **k: ParallelSADE(g, lo, hi, maxiter=100, **k),
			"QPMADS": lambda g, **k: QPMADS(g, lo, hi, maxiter=50, **k),
		}
		for name, mk in makers.items():
			for barrier in (False, True):
				with self.subTest(optimizer=name, nanBarrier=barrier):
					first=[True]
					def g(x):
						if first[0]:
							first[0]=False
							return np.nan
						return f(x)
					np.random.seed(0)
					opt=mk(g, nanBarrier=barrier)
					opt.reset(X0)
					if barrier:
						opt.run()
						self.assertTrue(np.isfinite(opt.f))
					else:
						with self.assertRaises(Exception) as cm:
							opt.run()
						self.assertIn("first evaluated point is nan", str(cm.exception))

if __name__=="__main__":
	unittest.main()
