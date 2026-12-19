import unittest
from cstr.model import example
from cstr.benchmarks import get_example,F84
from cstr.optimization import optimize

class OptimizationTests(unittest.TestCase):
    def test_minimum_volume(self):
        r=optimize(example(),"minimum volume",(.1,20),(298.15,298.15),.8)
        self.assertAlmostEqual(r.result.volume,4,places=5)
        self.assertAlmostEqual(r.result.conversion,.8,places=6)
    def test_fogler_optimal_intermediate(self):
        c=get_example(F84)
        r=optimize(c,"maximum yield",(.1,20),(298.15,298.15),desired="B")
        self.assertAlmostEqual(r.result.space_time/3600,3.16227766,places=4)
        self.assertAlmostEqual(r.result.concentrations[1],.75,delta=.007)
    def test_max_conversion(self):
        c=example(); r=optimize(c,"maximum conversion",(.1,5),(298.15,298.15))
        self.assertAlmostEqual(r.result.volume,5,places=6)
    def test_infeasible(self):
        with self.assertRaises(ValueError): optimize(example(),"minimum volume",(.1,.2),(298.15,298.15),.95)
