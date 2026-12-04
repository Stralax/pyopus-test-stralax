#!/usr/bin/env python3
"""
Regression test of the QPMADS optimizer (pyopus.optimizer.qpmads).

Run from the repository root:

    python3 tests/test_qpmads.py

The optimizer is run on constrained problems from Table 7 of the ORTHO-MADS
paper (Abramson, Audet, Dennis, Le Digabel, SIAM J. Optim. 20(2), 2009):
G2 (n=10), Crescent (n=10), Disk (n=10), and Hs114 (n=9) with the
paper's budget of 1000n function evaluations. The final cost function
value must not be worse than the reference
value stored in tests/data/qpmads_reference.json (within tolerance), the
final point must be feasible, and the final f must be better than f at the
initial point. The number of function evaluations is only reported.

NumPy deprecation warnings are turned into errors while the optimizer runs.

To regenerate the reference file (after verifying the optimizer is correct)
run

    python3 tests/test_qpmads.py --regenerate
"""
import os, sys, json, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.optimizer.qpmads import QPMADS
from pyopus.problems import madsprob

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "qpmads_reference.json")

# Final f may be worse than the reference by at most this much
RTOL=1e-6
ATOL=1e-10

# Tolerance for constraint and bound violation of the final point
CTOL=1e-9

SEED=0

# Function evaluation budget per variable (as in the paper)
MAXITER_PER_VAR=1000

def cases():
	return {
		"G2_10": madsprob.G2(n=10),
		"Crescent_10": madsprob.CRESCENT(n=10),
		"Disk_10": madsprob.DISK(n=10),
		"Hs114": madsprob.HS114_mod(),
	}

def problem(prob):
	cpi=prob.cpi()
	if cpi["setup"] is not None:
		cpi["setup"]()
	return cpi

def fc(cpi, x):
	if cpi["fc"] is not None:
		f, c=cpi["fc"](x)
	else:
		f, c=cpi["f"](x), cpi["c"](x)
	return float(f), np.asarray(c, dtype=float)

def runOpt(cpi, seed=SEED):
	np.random.seed(seed)
	maxiter=MAXITER_PER_VAR*cpi["n"]
	if cpi["fc"] is not None:
		opt=QPMADS(None, cpi["xlo"], cpi["xhi"], fc=cpi["fc"], clo=cpi["clo"], chi=cpi["chi"], debug=0, maxiter=maxiter)
	else:
		opt=QPMADS(cpi["f"], cpi["xlo"], cpi["xhi"], constraints=cpi["c"], clo=cpi["clo"], chi=cpi["chi"], debug=0, maxiter=maxiter)
	with warnings.catch_warnings():
		warnings.filterwarnings("error", category=DeprecationWarning)
		opt.reset(cpi["x0"])
		opt.run()
	return opt

def result(opt):
	return {"f": float(opt.f), "niter": int(opt.niter), "x": np.asarray(opt.x, dtype=float).tolist()}

def runAll():
	return {k: result(runOpt(problem(prob))) for k, prob in cases().items()}

class TestQPMADS(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)
		cls.cpis={k: problem(prob) for k, prob in cases().items()}
		cls.opts={k: runOpt(cpi) for k, cpi in cls.cpis.items()}

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(cases()))

	def test_not_worse_than_reference(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				got=result(opt)
				fref=self.ref[k]["f"]
				self.assertTrue(np.isfinite(got["f"]))
				self.assertLessEqual(
					got["f"], fref+max(RTOL*abs(fref), ATOL),
					f"f={got['f']:.10e} (ref {fref:.10e}), niter={got['niter']} (ref {self.ref[k]['niter']})"
				)

	def test_feasible(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				cpi=self.cpis[k]
				x=np.asarray(opt.x)
				self.assertTrue(np.all(x>=cpi["xlo"]-CTOL) and np.all(x<=cpi["xhi"]+CTOL), f"x={x}")
				f, c=fc(cpi, x)
				self.assertTrue(np.all(c>=cpi["clo"]-CTOL) and np.all(c<=cpi["chi"]+CTOL), f"c={c}")
				# f at the final point is the returned f
				self.assertEqual(f, float(opt.f))

	def test_improved(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				f0, c0=fc(self.cpis[k], self.cpis[k]["x0"])
				self.assertLess(opt.f, f0)
				# Not below the best known minimum
				self.assertGreaterEqual(opt.f, self.cpis[k]["fmin"]-1e-6*abs(self.cpis[k]["fmin"]))

	def test_scalar_f(self):
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				self.assertEqual(np.shape(opt.f), ())

	def test_maxiter(self):
		# maxiter is a stop request, the optimizer may also stop earlier
		# when the step becomes small
		for k, opt in self.opts.items():
			with self.subTest(case=k):
				maxiter=MAXITER_PER_VAR*self.cpis[k]["n"]
				self.assertTrue(
					(opt.stop and opt.niter>=maxiter) or opt.step<opt.stopStep,
					f"niter={opt.niter}, step={opt.step}"
				)
				self.assertLessEqual(opt.niter, 2*maxiter)

if __name__=="__main__":
	if "--regenerate" in sys.argv:
		res=runAll()
		with open(REFFILE, "w") as f:
			json.dump(res, f, indent=1, sort_keys=True)
		print(f"Wrote {REFFILE}")
		for k, v in res.items():
			print(f"{k:20s} f={v['f']:16.8e} niter={v['niter']}")
	else:
		unittest.main()
