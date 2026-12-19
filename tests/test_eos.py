import unittest
from dataclasses import replace
import numpy as np
from cstr.eos import gas_state,EOS_NAMES,R
from cstr.model import Species,Model,example

class EOSTests(unittest.TestCase):
    def test_dilute_limit(self):
        s=[Species("CH4",tc=190.56,pc=45.99,omega=.011)]
        for name in EOS_NAMES:
            g=gas_state(name,300,1e-5,[1],s)
            self.assertAlmostEqual(g.z,1,places=6)
            self.assertAlmostEqual(g.h_departure,0,delta=.01)
    def test_methane_pressure_equation(self):
        s=[Species("CH4",tc=190.56,pc=45.99,omega=.011)]
        for name in EOS_NAMES:
            t=300.; p=50e5; g=gas_state(name,t,p/1e5,[1],s)
            pr=name==EOS_NAMES[0]
            k=.37464+1.54226*.011-.26992*.011**2 if pr else .480+1.574*.011-.176*.011**2
            a=(.45724 if pr else .42748)*R**2*190.56**2/45.99e5*(1+k*(1-np.sqrt(t/190.56)))**2
            b=(.07780 if pr else .08664)*R*190.56/45.99e5
            v=g.z*R*t/p
            actual=R*t/(v-b)-a/(v*(v+b)+b*(v-b) if pr else v*(v+b))
            self.assertAlmostEqual(actual/p,1,places=10)
            self.assertLess(g.h_departure,0)
    def test_rating_mass_and_energy(self):
        c=example(); c.phase=EOS_NAMES[0]; c.pressure=50; c.mode="Rating"
        c.species=[replace(s,tc=190.56,pc=45.99,omega=.011) for s in c.species]
        m=Model(c); r=m.solve()[0]
        self.assertAlmostEqual(r.flows.sum(),1,places=7)
        self.assertAlmostEqual(r.conversion,c.volume/(c.volume+m.qin),places=7)
        self.assertAlmostEqual(r.heat_kw,0,places=7)
    def test_missing_critical(self):
        c=example(); c.phase=EOS_NAMES[0]
        with self.assertRaises(ValueError): Model(c)
    def test_smith_problem_3_46(self):
        sf=[Species("SF6",tc=318.7,pc=37.6,omega=.286)]
        tr=348.15/318.7; pr=15/37.6; om=.286
        for name in EOS_NAMES:
            if name==EOS_NAMES[0]:
                b=.0778*pr/tr
                a=.45724*pr/tr**2*(1+(.37464+1.54226*om-.26992*om**2)*(1-np.sqrt(tr)))**2
                eps=1-np.sqrt(2); sig=1+np.sqrt(2)
            else:
                b=.08664*pr/tr
                a=.42748*pr/tr**2*(1+(.48+1.574*om-.176*om**2)*(1-np.sqrt(tr)))**2
                eps=0; sig=1
            z=1.
            for _ in range(100):
                z=1+b-a*(z-b)/((z+eps*b)*(z+sig*b))
            self.assertAlmostEqual(gas_state(name,348.15,15,[1],sf).z,z,places=10)
