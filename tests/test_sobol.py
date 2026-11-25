#!/usr/bin/env python3
"""
Test of the Sobol extension module (pyopus.misc._sobol).

Run from the repository root:

    python3 tests/test_sobol.py

Sequences are generated under several settings and compared to sequences
produced by the unscrambled Sobol generator in scipy.stats.qmc, which uses
the same Joe-Kuo direction numbers and the same Gray code ordering.
"""
import os, sys, unittest, warnings
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.misc.sobol import Sobol

try:
	from scipy.stats import qmc
except ImportError:
	qmc=None

def plain(dim, n):
	return Sobol(dim).get(n)

def skipped(dim, nskip, n):
	s=Sobol(dim)
	if nskip>0:
		s.skip(nskip)
	return s.get(n)

def chunked(dim, n):
	s=Sobol(dim)
	parts=[s.get(1) for i in range(5)]
	parts.append(s.get(3))
	parts.append(s.get(n-8))
	return np.vstack(parts)

def afterReset(dim, n):
	s=Sobol(dim)
	s.get(37)
	s.reset()
	return s.get(n)

def restoredState(dim, n):
	s=Sobol(dim)
	s.get(13)
	state=s.get_state()
	s.get(29)
	s.set_state(state)
	return s.get(n)

def cloned(dim, n):
	s=Sobol(dim)
	s.get(7)
	c=s.clone()
	s.get(50)
	return c.get(n)

CASES={
	"dim1_n256": (lambda: plain(1, 256), (1, 0, 256)),
	"dim3_n256": (lambda: plain(3, 256), (3, 0, 256)),
	"dim7_n512": (lambda: plain(7, 512), (7, 0, 512)),
	"dim10_n128": (lambda: plain(10, 128), (10, 0, 128)),
	"dim50_n64": (lambda: plain(50, 64), (50, 0, 64)),
	"dim1000_n4": (lambda: plain(1000, 4), (1000, 0, 4)),
	"dim21201_n4": (lambda: plain(21201, 4), (21201, 0, 4)),
	"dim5_skip2_n50": (lambda: skipped(5, 2, 50), (5, 2, 50)),
	"dim3_skip1000_n100": (lambda: skipped(3, 1000, 100), (3, 1000, 100)),
	"dim4_skip1048573_n8": (lambda: skipped(4, 2**20-3, 8), (4, 2**20-3, 8)),
	"dim6_chunked_n40": (lambda: chunked(6, 40), (6, 0, 40)),
	"dim6_reset_n30": (lambda: afterReset(6, 30), (6, 0, 30)),
	"dim6_state_n30": (lambda: restoredState(6, 30), (6, 13, 30)),
	"dim6_clone_n30": (lambda: cloned(6, 30), (6, 7, 30)),
}

def scipySobol(dim, nskip, n):
	with warnings.catch_warnings():
		warnings.simplefilter("ignore", UserWarning)
		g=qmc.Sobol(dim, scramble=False)
		if nskip>0:
			g.fast_forward(nskip)
		return g.random(n)

class TestSobol(unittest.TestCase):
	@unittest.skipIf(qmc is None, "scipy not available")
	def test_sequences(self):
		for name, (gen, (dim, nskip, n)) in CASES.items():
			with self.subTest(case=name):
				got=gen()
				self.assertEqual(got.dtype, np.float64)
				np.testing.assert_array_equal(got, scipySobol(dim, nskip, n))

	def test_points_in_unit_interval(self):
		for name, (gen, args) in CASES.items():
			with self.subTest(case=name):
				x=gen()
				self.assertTrue(np.all((x>=0.0) & (x<1.0)))

	def test_shape(self):
		self.assertEqual(Sobol(7).get(11).shape, (11, 7))
		with self.assertRaises(Exception):
			Sobol(7).get(0)

	def test_skip_equals_discard(self):
		a=Sobol(8)
		a.get(123)
		b=Sobol(8)
		b.skip(123)
		np.testing.assert_array_equal(a.get(20), b.get(20))

	def test_bad_dimension(self):
		for dim in (0, -1, 21202):
			with self.subTest(dim=dim):
				with self.assertRaises(Exception):
					Sobol(dim)

if __name__=='__main__':
	unittest.main()
