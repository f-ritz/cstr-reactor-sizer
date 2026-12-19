import unittest
import numpy as np
from scipy.integrate import trapezoid
from cstr.rtd import tanks_rtd,nonideal_rating,tracer_moments
from cstr.model import example

class RTDTests(unittest.TestCase):
    def test_cstr_rtd(self):
        t=np.linspace(0,100,10001); e,f=tanks_rtd(t,4,1)
        np.testing.assert_allclose(e,np.exp(-t/4)/4,rtol=1e-12)
        np.testing.assert_allclose(f,1-np.exp(-t/4),atol=1e-12)
    def test_gamma_moments(self):
        t=np.linspace(0,80,8001); e,f=tanks_rtd(t,4,3)
        self.assertAlmostEqual(trapezoid(e,t),1,places=7)
        _,mean,var,n=tracer_moments(t,e)
        self.assertAlmostEqual(mean,4,places=6)
        self.assertAlmostEqual(var,16/3,places=5)
        self.assertAlmostEqual(n,3,places=5)
    def test_nonideal_bypass(self):
        r,product,conv,mean=nonideal_rating(example(),4,2,.2,.1)
        self.assertAlmostEqual(mean,4*.9/.8)
        self.assertAlmostEqual(conv,.8*(1-(1+mean/2)**-2),places=7)
        self.assertAlmostEqual(product.flows.sum(),1,places=7)
    def test_bad_tracer(self):
        with self.assertRaises(ValueError): tracer_moments([0,1,1],[0,1,0])
    def test_fogler_q5_5b(self):
        from cstr.benchmarks import glycol
        c=glycol()
        _,_,x,_=nonideal_rating(c,3*800*3.785,3)
        reference=1-(1+.0052*(800*3.785/7.2))**-3
        self.assertAlmostEqual(x,reference,places=8)
