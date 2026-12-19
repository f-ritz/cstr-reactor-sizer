"""Regression against independently published worked examples, not solver output."""
import unittest
from math import exp
import numpy as np
from scipy.optimize import brentq
from cstr.benchmarks import *
from cstr.model import Model

class FoglerBenchmarks(unittest.TestCase):
    def solve(self,name):
        results=Model(get_example(name)).solve()
        self.assertTrue(results)
        for r in results:
            self.assertLess(r.residual,1e-7)
        return results
    def test_5_2a_volume(self):
        r=self.solve(F5)[0]
        self.assertAlmostEqual(r.volume,5538,delta=1)
        self.assertAlmostEqual(r.conversion,.8,places=7)
        self.assertAlmostEqual(r.flows[2],46.4,places=5)
        self.assertAlmostEqual(r.flows[1],201-46.4,places=5)
    def test_5_2b_parallel_branch(self):
        r=self.solve(F5B)[0]
        self.assertAlmostEqual(r.conversion,.81,delta=.005)
        self.assertAlmostEqual(r.volume,3028,delta=.1)
    def test_8_4_series_reactions(self):
        r=self.solve(F84)[0]
        self.assertAlmostEqual(r.space_time/3600,3.16,delta=.005)
        np.testing.assert_allclose(r.concentrations,[.78,.75,.47],atol=.007,rtol=0)
        self.assertAlmostEqual(r.conversion,.61,delta=.005)
        self.assertAlmostEqual(r.concentrations[1]/r.concentrations[2],1.60,delta=.03)
    def test_8_6_complex(self):
        r=self.solve(F86)[0]
        np.testing.assert_allclose(r.concentrations,[.53,.085,.19,.25],atol=.006,rtol=0)
        self.assertAlmostEqual(r.conversion,.73,delta=.005)
        self.assertAlmostEqual(r.concentrations[2]/r.concentrations[3],.75,delta=.01)
    def test_12_3_adiabatic_equations(self):
        # The printed graphical answer 83% differs from the book's own final
        # equations. Solve those independent equations for the reference.
        def conversion(t):
            a=2.084e12*exp(-16306/t)
            return a/(1+a)
        root=brentq(lambda t:conversion(t)-403.3*(t-535)/(36400+7*(t-528)),600,625)
        self.assertAlmostEqual(root,613.65,delta=.01)
        self.assertAlmostEqual(conversion(root),.8573,delta=.0001)
        r=self.solve(F123)[0]
        self.assertAlmostEqual(r.temperature*1.8,root,delta=.3)
        self.assertAlmostEqual(r.conversion,conversion(root),delta=.003)
        self.assertAlmostEqual(r.heat_kw,0,delta=1e-5)
        self.assertGreater(r.temperature,585/1.8)
    def test_12_4_cooling_coil(self):
        r=self.solve(F124)[0]
        self.assertAlmostEqual(r.temperature*1.8,563.7,delta=.3)
        self.assertAlmostEqual(r.conversion,.364,delta=.004)
        self.assertLess(r.temperature,585/1.8)
    def test_12_6_all_five_steady_states(self):
        rs=self.solve(F126)
        self.assertEqual(len(rs),5)
        np.testing.assert_allclose([r.temperature for r in rs],[310,363,449,558,677],atol=2.,rtol=0)
        np.testing.assert_allclose([r.concentrations for r in rs],
                                   [[.285,.015,0],[.189,.111,0],[.033,.265,.002],[.004,.163,.132],[.001,.005,.294]],
                                   atol=.0025,rtol=0)
    def test_excess_reactant_depletion_rejected(self):
        c=get_example(F5)
        c.species[1].feed=10 # target requires 46.4 mol/s of water
        with self.assertRaises(ValueError):
            Model(c).solve()
    def test_excess_reactant_transient_disabled(self):
        c=get_example(F5)
        with self.assertRaisesRegex(ValueError,"zero-order"):
            Model(c).startup(5538,30)

if __name__=="__main__":
    unittest.main()
