#!/usr/bin/env python3
"""
Test of the ghalton extension module (pyopus.misc._ghalton).

Run from the repository root:

    python3 tests/test_ghalton.py

Sequences are generated under several settings and compared to sequences
computed by an independent pure Python implementation of the (scrambled)
radical inverse.

The integer-seeded constructor GeneralizedHalton(dim, seed) is not tested
because it relies on srand()/std::random_shuffle(), whose output depends on
the C/C++ runtime library.
"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.misc import ghalton

TOL=1e-14

CUSTOM_PERMS=[
	[0, 1],
	[0, 2, 1],
	[0, 3, 1, 4, 2],
	[0, 5, 2, 6, 3, 1, 4],
]

def identityPerms(dim):
	return [list(range(p)) for p in ghalton.PRIMES[:dim]]

def eaPerms(dim):
	return [list(p) for p in ghalton.EA_PERMS[:dim]]

def radicalInverse(i, base, perm):
	value=0.0
	f=1.0/base
	while i>0:
		value+=perm[i%base]*f
		i//=base
		f/=base
	return value

def independent(perms, n, start=0):
	return [[radicalInverse(i, len(p), p) for p in perms] for i in range(start+1, start+n+1)]

def halton(dim, n):
	return ghalton.Halton(dim).get(n)

def eaHalton(dim, n):
	return ghalton.GeneralizedHalton(ghalton.EA_PERMS[:dim]).get(n)

def customHalton(n):
	return ghalton.GeneralizedHalton(CUSTOM_PERMS).get(n)

def chunked(n):
	g=ghalton.Halton(4)
	pts=[]
	for i in range(5):
		pts.extend(g.get(1))
	pts.extend(g.get(0))
	pts.extend(g.get(n-5))
	return pts

def afterReset(n):
	g=ghalton.GeneralizedHalton(ghalton.EA_PERMS[:6])
	g.get(37)
	g.reset()
	return g.get(n)

def reseeded(n):
	g=ghalton.GeneralizedHalton(ghalton.EA_PERMS[:4])
	g.get(11)
	g.seed(CUSTOM_PERMS)
	return g.get(n)

CASES={
	"halton_dim1_n50": (lambda: halton(1, 50), lambda: independent(identityPerms(1), 50)),
	"halton_dim5_n100": (lambda: halton(5, 100), lambda: independent(identityPerms(5), 100)),
	"halton_dim20_n64": (lambda: halton(20, 64), lambda: independent(identityPerms(20), 64)),
	"ea_dim10_n100": (lambda: eaHalton(10, 100), lambda: independent(eaPerms(10), 100)),
	"ea_dim100_n20": (lambda: eaHalton(100, 20), lambda: independent(eaPerms(100), 20)),
	"custom_dim4_n200": (lambda: customHalton(200), lambda: independent(CUSTOM_PERMS, 200)),
	"halton_dim4_chunked_n40": (lambda: chunked(40), lambda: independent(identityPerms(4), 40)),
	"ea_dim6_reset_n30": (lambda: afterReset(30), lambda: independent(eaPerms(6), 30)),
	"ea_dim4_reseed_custom_n30": (lambda: reseeded(30), lambda: independent(CUSTOM_PERMS, 30)),
}

class TestGHalton(unittest.TestCase):
	def assertSequencesEqual(self, got, exp):
		self.assertEqual(len(got), len(exp))
		for a, b in zip(got, exp):
			self.assertEqual(len(a), len(b))
			for x, y in zip(a, b):
				self.assertAlmostEqual(x, y, delta=TOL)

	def test_sequences(self):
		for name, (gen, ref) in CASES.items():
			with self.subTest(case=name):
				self.assertSequencesEqual(gen(), ref())

	def test_continuation(self):
		g=ghalton.GeneralizedHalton(ghalton.EA_PERMS[:5])
		g.get(123)
		self.assertSequencesEqual(g.get(40), independent(eaPerms(5), 40, start=123))

	def test_points_in_unit_interval(self):
		for name, (gen, ref) in CASES.items():
			with self.subTest(case=name):
				for pt in gen():
					for x in pt:
						self.assertTrue(0.0<=x<1.0)

	def test_wrong_scrambling_size(self):
		with self.assertRaises(IndexError):
			ghalton.GeneralizedHalton([[0, 1], [0, 1]])

if __name__=='__main__':
	unittest.main()
