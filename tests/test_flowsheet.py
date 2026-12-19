import unittest
import json
from cstr.model import example
from cstr.network import Bank
from cstr.flowsheet import Flowsheet

class FlowsheetTests(unittest.TestCase):
    def test_roundtrip(self):
        fs=Flowsheet([Bank((2,2),(.3,.7)),Bank((3,))],.2)
        c=example()
        fs2,c2=Flowsheet.from_dict(json.loads(json.dumps(fs.to_dict(c))))
        self.assertEqual(fs,fs2)
        a=fs.solve(c);b=fs2.solve(c2)
        self.assertAlmostEqual(a.conversion,b.conversion,places=10)
    def test_series_flowsheet(self):
        r=Flowsheet([Bank((2,)),Bank((2,))]).solve(example())
        self.assertAlmostEqual(r.conversion,8/9)
    def test_invalid(self):
        with self.assertRaises(ValueError): Flowsheet([Bank((2,3),(.5,.7))]).validate()
