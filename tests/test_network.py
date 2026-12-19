import unittest
import numpy as np
from cstr.model import example
from cstr.network import Bank,rate_network
from cstr.benchmarks import glycol

class NetworkTests(unittest.TestCase):
    def test_series(self):
        r=rate_network(example(),[Bank((2,)),Bank((2,))])
        self.assertAlmostEqual(r.conversion,1-1/9)
    def test_parallel(self):
        r=rate_network(example(),[Bank((2,2))])
        self.assertAlmostEqual(r.conversion,.8)
    def test_recycle_balance(self):
        r=rate_network(example(),[Bank((4,))],.5)
        self.assertAlmostEqual(r.conversion,.8,places=7)
        self.assertAlmostEqual(r.product.flows.sum(),1,places=7)
    def test_fogler_parallel(self):
        c=glycol(); c.flow=7.24
        r=rate_network(c,[Bank((3028,3028))])
        self.assertAlmostEqual(r.conversion,.81,delta=.005)
    def test_invalid_split(self):
        with self.assertRaises(ValueError): rate_network(example(),[Bank((2,2),(.2,.2))])
