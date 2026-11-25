#!/usr/bin/env python3
"""
Regression test of the ghalton extension module (pyopus.misc._ghalton).

Run from the repository root:

    python3 tests/test_ghalton.py

Sequences are generated under several settings and compared to the reference
sequences stored in tests/data/ghalton_reference.json. To regenerate the
reference file (after verifying the module is correct) run

    python3 tests/test_ghalton.py --regenerate

The integer-seeded constructor GeneralizedHalton(dim, seed) is not tested
because it relies on srand()/std::random_shuffle(), whose output depends on
the C/C++ runtime library.
"""
import os, sys, json, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus.misc import ghalton

REFFILE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ghalton_reference.json")

CUSTOM_PERMS=[
	[0, 1],
	[0, 2, 1],
	[0, 3, 1, 4, 2],
	[0, 5, 2, 6, 3, 1, 4],
]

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
	"halton_dim1_n50": lambda: halton(1, 50),
	"halton_dim5_n100": lambda: halton(5, 100),
	"halton_dim20_n64": lambda: halton(20, 64),
	"ea_dim10_n100": lambda: eaHalton(10, 100),
	"ea_dim100_n20": lambda: eaHalton(100, 20),
	"custom_dim4_n200": lambda: customHalton(200),
	"halton_dim4_chunked_n40": lambda: chunked(40),
	"ea_dim6_reset_n30": lambda: afterReset(30),
	"ea_dim4_reseed_custom_n30": lambda: reseeded(30),
}

def radicalInverse(i, base, perm):
	value=0.0
	f=1.0/base
	while i>0:
		value+=perm[i%base]*f
		i//=base
		f/=base
	return value

def independent(perms, n):
	return [[radicalInverse(i, len(p), p) for p in perms] for i in range(1, n+1)]

class TestGHalton(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		with open(REFFILE) as f:
			cls.ref=json.load(f)

	def test_reference_cases_present(self):
		self.assertEqual(sorted(self.ref), sorted(CASES))

	def test_sequences_match_reference(self):
		for name, fn in CASES.items():
			with self.subTest(case=name):
				self.assertEqual(fn(), self.ref[name])

	def test_halton_matches_radical_inverse(self):
		perms=[list(range(p)) for p in ghalton.PRIMES[:5]]
		got=ghalton.Halton(5).get(100)
		exp=independent(perms, 100)
		for a, b in zip(got, exp):
			for x, y in zip(a, b):
				self.assertAlmostEqual(x, y, delta=1e-14)

	def test_scrambled_matches_radical_inverse(self):
		got=ghalton.GeneralizedHalton(CUSTOM_PERMS).get(200)
		exp=independent(CUSTOM_PERMS, 200)
		for a, b in zip(got, exp):
			for x, y in zip(a, b):
				self.assertAlmostEqual(x, y, delta=1e-14)

	def test_points_in_unit_interval(self):
		for name, fn in CASES.items():
			with self.subTest(case=name):
				for pt in fn():
					for x in pt:
						self.assertTrue(0.0<=x<1.0)

	def test_wrong_scrambling_size(self):
		with self.assertRaises(IndexError):
			ghalton.GeneralizedHalton([[0, 1], [0, 1]])

def regenerate():
	os.makedirs(os.path.dirname(REFFILE), exist_ok=True)
	data={name: fn() for name, fn in CASES.items()}
	with open(REFFILE, "w") as f:
		json.dump(data, f, indent=1)
		f.write("\n")
	print("Wrote", REFFILE)

if __name__=='__main__':
	if "--regenerate" in sys.argv:
		regenerate()
	else:
		unittest.main()
