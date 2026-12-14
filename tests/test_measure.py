#!/usr/bin/env python3
"""
Test of the performance measure extraction module (pyopus.evaluator.measure).

Run from the repository root:

    python3 tests/test_measure.py

Every function is applied to signals with an analytically known result
(polynomials, single/multi-pole transfer functions, piecewise linear and
exponential transients).
"""
import os, sys, io, unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pyopus import PyOpusError
from pyopus.evaluator import measure as m
from pyopus.misc import debug as dbg


class ConversionTest(unittest.TestCase):
	def test_deg_rad(self):
		self.assertAlmostEqual(m.Deg2Rad(180.0), np.pi)
		self.assertAlmostEqual(m.Deg2Rad(-90.0), -np.pi/2)
		self.assertAlmostEqual(m.Rad2Deg(np.pi/4), 45.0)
		x=np.array([0.0, 30.0, 270.0])
		np.testing.assert_allclose(m.Rad2Deg(m.Deg2Rad(x)), x)

	def test_dB2gain(self):
		self.assertAlmostEqual(m.dB2gain(20.0), 10.0)
		self.assertAlmostEqual(m.dB2gain(20.0, 'db'), 10.0)
		self.assertAlmostEqual(m.dB2gain(-40.0, 'db20'), 0.01)
		self.assertAlmostEqual(m.dB2gain(10.0, 'db10'), 10.0)
		with self.assertRaises(PyOpusError):
			m.dB2gain(1.0, 'bogus')

	def test_gain2dB(self):
		self.assertAlmostEqual(m.gain2dB(10.0), 20.0)
		self.assertAlmostEqual(m.gain2dB(-10.0, 'db'), 20.0)
		self.assertAlmostEqual(m.gain2dB(0.01, 'db20'), -40.0)
		self.assertAlmostEqual(m.gain2dB(100.0, 'db10'), 20.0)
		for unit in ['db', 'db20', 'db10']:
			self.assertAlmostEqual(m.gain2dB(m.dB2gain(7.5, unit), unit), 7.5)
		with self.assertRaises(PyOpusError):
			m.gain2dB(1.0, 'bogus')


class IndexingTest(unittest.TestCase):
	def test_XatI(self):
		x=np.array([0.0, 10.0, 30.0, 60.0])
		self.assertEqual(m.XatI(x, 1), 10.0)
		self.assertAlmostEqual(m.XatI(x, 1.5), 20.0)
		self.assertAlmostEqual(m.XatI(x, 0), 0.0)
		self.assertAlmostEqual(m.XatI(x, 3), 60.0)
		np.testing.assert_allclose(m.XatI(x, np.array([0.5, 2.25])), [5.0, 37.5])
		self.assertEqual(m.XatI(x, np.array([])).size, 0)
		with self.assertRaises(PyOpusError):
			m.XatI(x, -0.1)
		with self.assertRaises(PyOpusError):
			m.XatI(x, 3.1)

	def test_XatI_list_index(self):
		x=np.array([0.0, 10.0, 30.0])
		np.testing.assert_allclose(m.XatI(x, [0.5, 1.5]), [5.0, 20.0])

	def test_IatXval(self):
		x=np.array([0.0, 2.0, 0.0])
		np.testing.assert_allclose(m.IatXval(x, 1.0), [0.5, 1.5])
		np.testing.assert_allclose(m.IatXval(x, 1.0, 'any'), [0.5, 1.5])
		np.testing.assert_allclose(m.IatXval(x, 1.0, 'rising'), [0.5])
		np.testing.assert_allclose(m.IatXval(x, 1.0, 'falling'), [1.5])
		np.testing.assert_allclose(m.IatXval(x, 2.0), [1.0])
		self.assertEqual(m.IatXval(x, 3.0).size, 0)
		self.assertEqual(m.IatXval(x, -1.0).size, 0)
		# Flat segment at the level: both endpoints returned
		np.testing.assert_allclose(m.IatXval(np.array([0.0, 1.0, 1.0, 0.0]), 1.0), [1.0, 2.0])
		with self.assertRaises(PyOpusError):
			m.IatXval(x, np.array([1.0, 2.0]))
		with self.assertRaises(PyOpusError):
			m.IatXval(x, 1.0, 'bogus')

	def test_filterI(self):
		i=np.array([0.5, 1.5, 2.5, 3.5])
		np.testing.assert_allclose(m.filterI(i), [1.5, 2.5, 3.5])
		np.testing.assert_allclose(m.filterI(i, 'right', includeStart=True), i)
		np.testing.assert_allclose(m.filterI(i, 'right', 1.5), [2.5, 3.5])
		np.testing.assert_allclose(m.filterI(i, 'right', 1.5, True), [1.5, 2.5, 3.5])
		np.testing.assert_allclose(m.filterI(i, 'left'), [0.5, 1.5, 2.5])
		np.testing.assert_allclose(m.filterI(i, 'left', 2.5), [0.5, 1.5])
		np.testing.assert_allclose(m.filterI(i, 'left', 2.5, True), [0.5, 1.5, 2.5])
		self.assertEqual(m.filterI(np.array([]), 'right').size, 0)
		self.assertEqual(m.filterI(np.array([]), 'left').size, 0)
		with self.assertRaises(PyOpusError):
			m.filterI(i, 'bogus')
		with self.assertRaises(PyOpusError):
			m.filterI(i, 'bogus', 1.0)

	def test_XatIrange(self):
		x=np.arange(5)*10.0
		np.testing.assert_allclose(m.XatIrange(x), x)
		np.testing.assert_allclose(m.XatIrange(x, 1, 3), [10.0, 20.0, 30.0])
		np.testing.assert_allclose(m.XatIrange(x, 0.5, 2.5), [5.0, 10.0, 20.0, 25.0])
		np.testing.assert_allclose(m.XatIrange(x, 1.2, 1.8), [12.0, 18.0])
		np.testing.assert_allclose(m.XatIrange(x, 1.2, 1.2), [12.0])
		np.testing.assert_allclose(m.XatIrange(x, 2.5), [25.0, 30.0, 40.0])
		np.testing.assert_allclose(m.XatIrange(x, i2=1.5), [0.0, 10.0, 15.0])
		with self.assertRaises(PyOpusError):
			m.XatIrange(x, -1)
		with self.assertRaises(PyOpusError):
			m.XatIrange(x, 0, 4.5)
		with self.assertRaises(PyOpusError):
			m.XatIrange(x, 3, 2)


class CalculusTest(unittest.TestCase):
	def test_dYdI(self):
		# 2nd order interpolation is exact for a quadratic, also at the edges
		i=np.arange(8.0)
		np.testing.assert_allclose(m.dYdI(3*i**2-i+2), 6*i-1, atol=1e-12)

	def test_dYdX(self):
		# Nonuniform grid, interior points exact for a quadratic
		x=np.array([0.0, 0.1, 0.3, 0.4, 0.8, 1.0, 1.5])
		y=x**2
		d=m.dYdX(y, x)
		np.testing.assert_allclose(d[1:-1], 2*x[1:-1], atol=1e-12)
		# Edges are simple differences
		self.assertAlmostEqual(d[0], x[0]+x[1])
		self.assertAlmostEqual(d[-1], x[-2]+x[-1])
		# Two points
		np.testing.assert_allclose(m.dYdX([1.0, 4.0], [2.0, 3.0]), [3.0, 3.0])
		with self.assertRaises(PyOpusError):
			m.dYdX([1.0], [2.0])

	def test_integYdX(self):
		# Exact for a quadratic on a nonuniform grid
		x=np.array([0.0, 0.1, 0.3, 0.4, 0.8, 1.0, 1.5])
		y=3*x**2+2*x+1
		np.testing.assert_allclose(m.integYdX(y, x), x**3+x**2+x, atol=1e-12)

	def test_short_vectors(self):
		# 3 points, still exact for a quadratic
		np.testing.assert_allclose(m.dYdI(np.array([1.0, 2.0, 5.0])), [0.0, 2.0, 4.0], atol=1e-12)
		x=np.array([0.0, 1.0, 3.0])
		np.testing.assert_allclose(m.integYdX(x**2, x), x**3/3, atol=1e-12)
		# 2 points, linear interpolation and trapezoidal rule
		np.testing.assert_allclose(m.dYdI(np.array([1.0, 4.0])), [3.0, 3.0])
		np.testing.assert_allclose(m.dYdI([1.0, 4.0]), [3.0, 3.0])
		np.testing.assert_allclose(m.integYdX(np.array([1.0, 3.0]), np.array([2.0, 4.0])), [0.0, 4.0])
		np.testing.assert_allclose(m.integYdX([1.0, 3.0], [2.0, 4.0]), [0.0, 4.0])
		# Fewer than 2 points
		for v in [np.array([1.0]), np.array([])]:
			with self.assertRaises(PyOpusError):
				m.dYdI(v)
			with self.assertRaises(PyOpusError):
				m.integYdX(v, v)


class DCTest(unittest.TestCase):
	def test_DCgain(self):
		x=np.linspace(-2, 2, 401)
		self.assertAlmostEqual(m.DCgain(np.clip(3*x, -3, 3), x), 3.0)
		self.assertAlmostEqual(m.DCgain(-np.clip(3*x, -3, 3), x), 3.0)

	def test_DCswingAtGain(self):
		x=np.linspace(-4, 4, 80001)
		y=np.tanh(x)
		# sech^2(x)=0.5 at x=asinh(1), tanh(asinh(1))=1/sqrt(2)
		self.assertAlmostEqual(m.DCswingAtGain(y, x, 0.5, 'in'), 2*np.arcsinh(1.0), places=4)
		self.assertAlmostEqual(m.DCswingAtGain(y, x, 0.5, 'out'), np.sqrt(2.0), places=4)
		self.assertAlmostEqual(m.DCswingAtGain(y, x, 0.5), np.sqrt(2.0), places=4)
		for lev in [0.0, 1.0, -0.5, 1.5]:
			with self.assertRaises(PyOpusError):
				m.DCswingAtGain(y, x, lev)
		with self.assertRaises(PyOpusError):
			m.DCswingAtGain(y, x, 0.5, 'bogus')
		# Gain never falls to the level on the right side
		xr=np.linspace(-4, 0, 4001)
		with self.assertRaises(PyOpusError):
			m.DCswingAtGain(np.tanh(xr), xr, 0.5)


def lowpass(f, fc, A0=1.0):
	return A0/(1+1j*f/fc)

def highpass(f, fc):
	return (1j*f/fc)/(1+1j*f/fc)

def resonator(f, f0, Q):
	s=1j*f/(Q*f0)
	return s/(1-(f/f0)**2+s)


class ACTest(unittest.TestCase):
	def test_ACcircle(self):
		self.assertEqual(m.ACcircle(), 360)
		self.assertEqual(m.ACcircle('deg'), 360)
		self.assertAlmostEqual(m.ACcircle('rad'), 2*np.pi)
		with self.assertRaises(PyOpusError):
			m.ACcircle('bogus')

	def test_ACtf(self):
		out=np.array([1+1j, 2.0, -4j])
		inp=np.array([1j, 2.0, 2.0])
		np.testing.assert_allclose(m.ACtf(out, inp), [1-1j, 1.0, -2j])

	def test_ACmag(self):
		tf=np.array([10j, -100.0, 0.1])
		np.testing.assert_allclose(m.ACmag(tf), [20.0, 40.0, -20.0])
		np.testing.assert_allclose(m.ACmag(tf, 'db20'), [20.0, 40.0, -20.0])
		np.testing.assert_allclose(m.ACmag(tf, 'db10'), [10.0, 20.0, -10.0])
		np.testing.assert_allclose(m.ACmag(tf, 'abs'), [10.0, 100.0, 0.1])
		with self.assertRaises(PyOpusError):
			m.ACmag(tf, 'bogus')

	def test_ACphase(self):
		tf=np.array([1.0, 1j, -1j, 1+1j])
		np.testing.assert_allclose(m.ACphase(tf), [0.0, 90.0, -90.0, 45.0])
		np.testing.assert_allclose(m.ACphase(tf, 'rad'), [0.0, np.pi/2, -np.pi/2, np.pi/4])
		with self.assertRaises(PyOpusError):
			m.ACphase(tf, 'bogus')
		# Phase of a pure delay is unwrapped beyond -180
		ph=-np.linspace(0, 3*np.pi, 31)
		tf=np.exp(1j*ph)
		np.testing.assert_allclose(m.ACphase(tf, 'rad'), ph, atol=1e-12)
		np.testing.assert_allclose(m.ACphase(tf, 'deg'), ph/np.pi*180, atol=1e-9)
		# unwrapTol outside (0,1) disables unwrapping
		self.assertTrue(m.ACphase(tf, 'deg', 0).min()>=-180.0)

	def test_ACgain(self):
		tf=np.array([0.5, 10j, -2.0])
		self.assertAlmostEqual(m.ACgain(tf), 20.0)
		self.assertAlmostEqual(m.ACgain(tf, 'db10'), 10.0)
		self.assertAlmostEqual(m.ACgain(tf, 'abs'), 10.0)

	def test_ACbandwidth_lp(self):
		f=np.logspace(0, 6, 60001)
		tf=lowpass(f, 1e3, 10.0)
		# -3dB exactly (not -3.0103dB)
		expected=1e3*np.sqrt(10**0.3-1)
		self.assertAlmostEqual(m.ACbandwidth(tf, f)/expected, 1.0, places=5)
		self.assertAlmostEqual(m.ACbandwidth(tf, f, 'lp', 'db20', -3.0)/expected, 1.0, places=5)
		self.assertAlmostEqual(m.ACbandwidth(tf, f, 'lp', 'db10', -1.5)/expected, 1.0, places=5)
		self.assertAlmostEqual(m.ACbandwidth(tf, f, 'lp', 'abs', 1/np.sqrt(2))/1e3, 1.0, places=5)
		with self.assertRaises(PyOpusError):
			m.ACbandwidth(np.ones(5), np.arange(5.0))
		with self.assertRaises(PyOpusError):
			m.ACbandwidth(tf, f, 'bogus')

	def test_ACbandwidth_hp(self):
		f=np.logspace(0, 6, 60001)
		tf=highpass(f, 1e3)
		self.assertAlmostEqual(m.ACbandwidth(tf, f, 'hp', 'abs', 1/np.sqrt(2))/1e3, 1.0, places=5)

	def test_ACbandwidth_bp(self):
		f=np.logspace(2, 4, 20001)
		tf=resonator(f, 1e3, 5.0)
		# -3dB bandwidth of a 2nd order resonator is f0/Q
		self.assertAlmostEqual(m.ACbandwidth(tf, f, 'bp', 'abs', 1/np.sqrt(2))/200.0, 1.0, places=4)

	def test_ACbandwidth_hp_no_crossing(self):
		f=np.logspace(0, 6, 601)
		with self.assertRaises(PyOpusError):
			m.ACbandwidth(lowpass(f, 1e3), f, 'hp')

	def test_ACbandwidth_bp_no_crossing(self):
		f=np.logspace(0, 6, 601)
		with self.assertRaises(PyOpusError):
			m.ACbandwidth(lowpass(f, 1e3), f, 'bp')

	def test_ACugbw(self):
		f=np.logspace(0, 8, 80001)
		tf=lowpass(f, 1e3, 1e3)
		expected=1e3*np.sqrt(1e6-1)
		self.assertAlmostEqual(m.ACugbw(tf, f)/expected, 1.0, places=5)
		with self.assertRaises(PyOpusError):
			m.ACugbw(0.5*np.ones(5), np.arange(5.0))

	def test_ACphaseMargin(self):
		A0, p1, p2=1e4, 10.0, 1e5
		f=np.logspace(0, 8, 80001)
		tf=A0/(1+1j*f/p1)/(1+1j*f/p2)
		# |H|=1: (1+u/p1^2)(1+u/p2^2)=A0^2, u=f^2
		a=1/(p1*p2)**2
		b=1/p1**2+1/p2**2
		c=1-A0**2
		u=(-b+np.sqrt(b*b-4*a*c))/(2*a)
		fu=np.sqrt(u)
		pmDeg=180-np.degrees(np.arctan(fu/p1)+np.arctan(fu/p2))
		self.assertAlmostEqual(m.ACphaseMargin(tf), pmDeg, places=2)
		self.assertAlmostEqual(m.ACphaseMargin(tf, 'deg'), pmDeg, places=2)
		self.assertAlmostEqual(m.ACphaseMargin(tf, 'rad'), np.radians(pmDeg), places=4)
		with self.assertRaises(PyOpusError):
			m.ACphaseMargin(0.5*np.ones(5))

	def test_ACgainMargin(self):
		# Three equal poles: -180deg at f=p*sqrt(3), |H|=A0/8
		A0, p=4.0, 1e3
		f=np.logspace(0, 6, 60001)
		tf=A0/(1+1j*f/p)**3
		self.assertAlmostEqual(m.ACgainMargin(tf, 'abs'), 2.0, places=4)
		self.assertAlmostEqual(m.ACgainMargin(tf), 20*np.log10(2.0), places=3)
		self.assertAlmostEqual(m.ACgainMargin(tf, 'db20'), 20*np.log10(2.0), places=3)
		self.assertAlmostEqual(m.ACgainMargin(tf, 'db10'), 10*np.log10(2.0), places=3)
		with self.assertRaises(PyOpusError):
			m.ACgainMargin(lowpass(f, p))


def ramp(t, tstart, tlen, v0=0.0, v1=1.0):
	return v0+(v1-v0)*np.clip((t-tstart)/tlen, 0.0, 1.0)


class TransientTest(unittest.TestCase):
	def setUp(self):
		self.t=np.linspace(0, 5, 501)

	def test_Tdelay_ramps(self):
		t=self.t
		s1=ramp(t, 1.0, 1.0)
		s2=ramp(t, 1.3, 1.0)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t), 0.3)
		self.assertAlmostEqual(m.Tdelay(s2, s1, t), -0.3)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, lev1type='abs', lev1=0.2, lev2type='abs', lev2=0.8), 0.9)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, lev1=0.1, lev2=0.9, edge1='rising', edge2='rising'), 1.1)
		with self.assertRaises(PyOpusError):
			m.Tdelay(s1, s2, t, edge1='falling')
		with self.assertRaises(PyOpusError):
			m.Tdelay(s1, s2, t, edge2='falling')
		with self.assertRaisesRegex(PyOpusError, "first signal"):
			m.Tdelay(s1, s2, t, lev1type='bogus')
		with self.assertRaisesRegex(PyOpusError, "second signal"):
			m.Tdelay(s1, s2, t, lev2type='bogus')

	def test_Tdelay_periodic(self):
		t=self.t
		s1=np.sin(2*np.pi*t)
		s2=np.sin(2*np.pi*(t-0.1))
		kw=dict(lev1type='abs', lev1=0.0, lev2type='abs', lev2=0.0)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', **kw), 0.1, places=9)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', skip1=1, **kw), -0.9, places=9)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', skip2=2, **kw), 2.1, places=9)
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, edge1='falling', edge2='falling', **kw), 0.1, places=9)
		# Window starting at t1, skips count from t1
		self.assertAlmostEqual(m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', t1=0.55, t2=3.0, **kw), 0.1, places=9)
		self.assertAlmostEqual(
			m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', skip1=1, skip2=1, t1=0.55, t2=3.0, **kw),
			0.1, places=9
		)
		with self.assertRaises(PyOpusError):
			m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', skip1=10, **kw)
		with self.assertRaises(PyOpusError):
			m.Tdelay(s1, s2, t, edge1='rising', edge2='rising', skip2=10, **kw)

	def test_refLevel_window(self):
		t=self.t
		s=ramp(t, 1.0, 1.0)
		with self.assertRaises(PyOpusError):
			m.Tdelay(s, s, t, t1=6.0)
		with self.assertRaises(PyOpusError):
			m.Tdelay(s, s, t, t2=6.0)
		with self.assertRaises(PyOpusError):
			m.Tdelay(s, s, t, t1=3.0, t2=2.0)

	def test_Tovershoot(self):
		t=self.t
		s=np.interp(t, [0, 1, 2, 3, 5], [0.0, 2.4, 1.8, 2.0, 2.0])
		self.assertAlmostEqual(m.Tovershoot(s, t), 0.2)
		self.assertAlmostEqual(m.Tovershoot(s, t, outputType='rel'), 0.2)
		self.assertAlmostEqual(m.Tovershoot(s, t, outputType='abs'), 0.4)
		self.assertAlmostEqual(m.Tshoot('over', s, t, outputType='abs'), 0.4)
		# Window after the peak
		self.assertAlmostEqual(m.Tovershoot(s, t, t1=2.0, t2=5.0, outputType='abs'), 0.0)
		# Falling signal has no overshoot
		self.assertEqual(m.Tovershoot(-s, t), 0)
		with self.assertRaises(PyOpusError):
			m.Tovershoot(np.ones(t.size), t)
		with self.assertRaises(PyOpusError):
			m.Tovershoot(s, t, outputType='bogus')
		with self.assertRaises(PyOpusError):
			m.Tshoot('bogus', s, t)

	def test_Tundershoot(self):
		t=self.t
		s=np.interp(t, [0, 1, 2, 3, 5], [2.0, -0.4, 0.2, 0.0, 0.0])
		self.assertAlmostEqual(m.Tundershoot(s, t), 0.2)
		self.assertAlmostEqual(m.Tundershoot(s, t, outputType='abs'), 0.4)
		self.assertAlmostEqual(m.Tshoot('under', s, t, outputType='abs'), 0.4)
		# Rising signal has no undershoot
		self.assertEqual(m.Tundershoot(-s, t), 0)
		with self.assertRaises(PyOpusError):
			m.Tundershoot(np.zeros(t.size), t)

	def test_TriseTime(self):
		t=self.t
		s=ramp(t, 1.0, 2.0, 1.0, 3.0)
		self.assertAlmostEqual(m.TriseTime(s, t), 1.6)
		self.assertAlmostEqual(m.TedgeTime('rising', s, t), 1.6)
		self.assertAlmostEqual(m.TriseTime(s, t, lev1=0.2, lev2=0.7), 1.0)
		self.assertAlmostEqual(m.TriseTime(s, t, 'abs', 1.5, 'abs', 2.5), 1.0)
		# Window: relative levels taken at t1=1.5 (1.5) and t2=2.5 (2.5)
		self.assertAlmostEqual(m.TriseTime(s, t, t1=1.5, t2=2.5), 0.8)
		with self.assertRaises(PyOpusError):
			m.TriseTime(s, t, 'abs', 5.0, 'abs', 6.0)
		with self.assertRaises(PyOpusError):
			m.TriseTime(s, t, 'abs', 1.5, 'abs', 5.0)
		with self.assertRaises(PyOpusError):
			m.TriseTime(s, t, lev1type='bogus')
		with self.assertRaises(PyOpusError):
			m.TfallTime(s, t)

	def test_TedgeTime_mixed_level_types(self):
		t=self.t
		s=ramp(t, 1.0, 2.0, 1.0, 3.0)
		self.assertAlmostEqual(m.TriseTime(s, t, 'abs', 1.2, 'rel', 0.9), 1.6)

	def test_TedgeTime_bad_lev2type(self):
		t=self.t
		s=ramp(t, 1.0, 2.0, 1.0, 3.0)
		with self.assertRaises(PyOpusError):
			m.TriseTime(s, t, 'rel', 0.1, 'bogus', 0.9)

	def test_TfallTime(self):
		t=self.t
		s=ramp(t, 1.0, 2.0, 3.0, 1.0)
		self.assertAlmostEqual(m.TfallTime(s, t), 1.6)
		self.assertAlmostEqual(m.TedgeTime('falling', s, t), 1.6)
		self.assertAlmostEqual(m.TfallTime(s, t, 'abs', 2.5, 'abs', 1.5), 1.0)
		with self.assertRaises(PyOpusError):
			m.TriseTime(s, t)

	def test_TslewRate(self):
		t=self.t
		up=ramp(t, 1.0, 2.0, 1.0, 3.0)
		down=ramp(t, 1.0, 2.0, 3.0, 1.0)
		self.assertAlmostEqual(m.TslewRate('rising', up, t), 1.0)
		self.assertAlmostEqual(m.TslewRate('falling', down, t), 1.0)
		self.assertAlmostEqual(m.TslewRate('rising', 4*up, t, 'abs', 6.0, 'abs', 10.0), 4.0)
		self.assertAlmostEqual(m.TslewRate('rising', up, t, t1=1.5, t2=2.5), 1.0)
		self.assertAlmostEqual(m.TslewRate('rising', up, t, 'abs', 1.2, 'rel', 0.9), 1.0)
		with self.assertRaises(PyOpusError):
			m.TslewRate('rising', up, t, lev1type='bogus')
		with self.assertRaises(PyOpusError):
			m.TslewRate('rising', up, t, lev2type='bogus')
		# Step within one time step gives an edge time of zero
		step=np.where(np.arange(5)>=2, 1.0, 0.0)
		with self.assertRaises(PyOpusError):
			m.TslewRate('rising', step, np.arange(5.0), 'abs', 1.0, 'abs', 1.0)

	def test_TsettlingTime(self):
		tau=0.5
		t=np.linspace(0, 10*tau, 100001)
		s=2.0*(1-np.exp(-t/tau))
		sEnd=s[-1]
		# |s-sEnd|=2*(exp(-t/tau)-exp(-10)) equals tolerance at
		eEnd=np.exp(-10.0)
		expRel=-tau*np.log(0.05*(1-eEnd)+eEnd)
		self.assertAlmostEqual(m.TsettlingTime(s, t), expRel, places=4)
		self.assertAlmostEqual(m.TsettlingTime(s, t, 'rel', 0.05), expRel, places=4)
		expAbs=-tau*np.log(0.01/2+eEnd)
		self.assertAlmostEqual(m.TsettlingTime(s, t, 'abs', 0.01), expAbs, places=4)
		# Measured from t1
		self.assertAlmostEqual(
			m.TsettlingTime(s, t, 'abs', 0.01, t1=0.25),
			expAbs-0.25, places=4
		)
		# Already settled on the whole interval
		self.assertEqual(m.TsettlingTime(s, t, 'abs', 10.0), 0.0)
		self.assertEqual(m.TsettlingTime(s, t, 'abs', 0.01, t1=4.0), 0.0)
		with self.assertRaises(PyOpusError):
			m.TsettlingTime(s, t, 'abs', -1.0)
		with self.assertRaises(PyOpusError):
			m.TsettlingTime(s, t, 'bogus')

	def test_TsettlingTime_flat(self):
		t=np.linspace(0, 1, 11)
		# Flat signal, relative tolerance is 0
		self.assertEqual(m.TsettlingTime(np.ones(11), t), 0.0)
		self.assertEqual(m.TsettlingTime(np.ones(11), t, 'abs', 0.0), 0.0)
		self.assertEqual(m.TsettlingTime(np.ones(11), t, 'abs', 0.1), 0.0)
		# Deviation exactly at tolerance counts as settled
		t=np.arange(5.0)
		s=np.array([0.0, 0.5, 0.75, 0.75, 1.0])
		self.assertEqual(m.TsettlingTime(s, t, 'abs', 0.25), 2.0)
		self.assertEqual(m.TsettlingTime(s, t, 'rel', 0.25), 2.0)


class PoverdriveTest(unittest.TestCase):
	def setUp(self):
		self.data={
			'mn1': {'vgs': np.array([1.0]), 'vth': np.array([0.4])},
			'mn2': {'vgs': np.array([0.9, 1.1]), 'vth': np.array([0.5, 0.5])},
		}

	def driver(self, inst, prop, scale=1.0):
		return self.data[inst][prop]*scale

	def test_poverdrive(self):
		obj=m.Poverdrive(self.driver, 'vgs', self.driver, 'vth')
		v=obj('mn1')
		self.assertEqual(np.ndim(v), 0)
		self.assertAlmostEqual(v, 0.6)
		np.testing.assert_allclose(obj('mn2'), [0.4, 0.6])
		np.testing.assert_allclose(
			np.array(list(map(obj, ['mn1', 'mn1']))), [0.6, 0.6]
		)
		# Tuple parameters are passed as positional arguments
		obj=m.Poverdrive(self.driver, ('vgs', 2.0), self.driver, ['vth'])
		self.assertAlmostEqual(obj('mn1'), 1.6)

	def test_poverdrive_scalar_driver(self):
		drv=lambda inst, prop: {'vgs': 1.0, 'vth': 0.4}[prop]
		obj=m.Poverdrive(drv, 'vgs', drv, 'vth')
		self.assertAlmostEqual(obj('mn1'), 0.6)


class DebugTest(unittest.TestCase):
	def test_debug(self):
		buf=io.StringIO()
		old=dbg.defaultPrinter
		dbg.DbgSetDefaultPrinter(buf)
		try:
			m.debug("value", 1, 2.5)
		finally:
			dbg.DbgSetDefaultPrinter(old)
		self.assertIn("MEAS: value 1 2.5", buf.getvalue())


if __name__=='__main__':
	unittest.main()
