import unittest
from dataclasses import replace
import numpy as np
from cstr.model import Case, Model, Species, Reaction, example, EXAMPLES, RG

class ModelTests(unittest.TestCase):
    def test_first_order_design(self):
        c=example()
        r=Model(c).solve()[0]
        self.assertAlmostEqual(r.volume,4,places=7)
        self.assertAlmostEqual(r.conversion,.8,places=7)
        np.testing.assert_allclose(r.flows,[.2,.8],atol=1e-7)
        self.assertAlmostEqual(r.space_time,4,places=7)
    def test_second_order_rating(self):
        # C_A0=1, k=2 L/mol/s, V=1 L, q=1 L/s
        # 1-C_A-2 C_A**2=0 => C_A=0.5.
        c=example(); c.mode="Rating"; c.volume=1
        c.reactions[0].k=2; c.reactions[0].orders={"A":2}
        self.assertAlmostEqual(Model(c).solve()[0].conversion,.5,places=7)
    def test_parallel(self):
        c=example("Parallel reactions")
        r=Model(c).solve()[0]
        np.testing.assert_allclose(r.flows,[.2,.6,.2],atol=1e-7)
    def test_consecutive(self):
        c=example(); c.mode="Rating"; c.volume=2
        c.species.append(Species("C",0))
        c.reactions.append(Reaction("B to C",{"B":-1,"C":1},.5))
        np.testing.assert_allclose(Model(c).solve()[0].flows,[1/3,1/3,1/3],atol=1e-7)
    def test_reversible_liquid(self):
        c=example(); c.mode="Rating"; c.volume=2; c.reactions[0].kr=.5
        self.assertAlmostEqual(Model(c).solve()[0].conversion, .5, places=7)
    def test_equilibrium_infeasible(self):
        c=example(); c.reactions[0].kr=1; c.conversion=.8
        with self.assertRaisesRegex(ValueError,"No feasible"):
            Model(c).solve()
    def test_expanding_gas(self):
        c=example(); c.phase="Ideal gas"; c.mode="Rating"; c.pressure=2
        c.reactions[0].stoich={"A":-1,"B":2}
        c.volume=RG*c.temperature/c.pressure # tau inlet=1s
        r=Model(c).solve()[0]
        # X=(1-X)/(1+X); X=sqrt(2)-1.
        self.assertAlmostEqual(r.conversion,np.sqrt(2)-1,places=7)
        self.assertAlmostEqual(r.outlet_flow,c.volume*(1+r.conversion),places=7)
    def test_adiabatic(self):
        c=example(); c.thermal="Adiabatic"; c.species[1].href=-10
        r=Model(c).solve()[0]
        self.assertAlmostEqual(r.temperature,c.tin+80,places=6)
        self.assertAlmostEqual(r.heat_kw,0,places=7)
    def test_isothermal_heat_duty(self):
        c=example(); c.species[1].href=-10
        self.assertAlmostEqual(Model(c).solve()[0].heat_kw,-8,places=7)
    def test_jacketed_balance(self):
        c=example(); c.thermal="Jacketed"; c.ua=50; c.jacket=c.tin
        c.species[1].href=-10
        r=Model(c).solve()[0]
        self.assertAlmostEqual(r.temperature,c.tin+8000/150,places=6)
        self.assertAlmostEqual(r.heat_kw,50*(c.jacket-r.temperature)/1000,places=7)
    def test_multistart(self):
        c=example("Exothermic jacketed")
        rs=Model(c).solve()
        self.assertGreaterEqual(len(rs),2)
        for r in rs:
            self.assertLess(r.residual,1e-7)
    def test_startup(self):
        c=example(); m=Model(c)
        t,y,temp,stop=m.startup(4,10)
        # dC_A/dt=1/4 -1.25*C_A; C_A(0)=1
        np.testing.assert_allclose(y[:,0],.2+.8*np.exp(-1.25*t),atol=1e-6)
        np.testing.assert_allclose(y.sum(axis=1),1,atol=1e-6)
        np.testing.assert_allclose(temp,c.temperature,atol=1e-8)
        self.assertFalse(stop)
    def test_nonisothermal_startup(self):
        c=example(); c.thermal="Adiabatic"; c.species[1].href=-10
        m=Model(c); r=m.solve()[0]
        _,y,temp,stopped=m.startup(r.volume,40)
        self.assertFalse(stopped)
        self.assertAlmostEqual(temp[-1],r.temperature,places=4)
        np.testing.assert_allclose(y[-1],r.concentrations,atol=1e-6)
    def test_json(self):
        for e in EXAMPLES:
            c=example(e)
            self.assertEqual(Case.from_dict(c.to_dict()).to_dict(),c.to_dict())
    def test_input_validation(self):
        for c in [replace(example(),conversion=1.0),replace(example(),flow=-1),replace(example(),tmin=2000),replace(example(),target_species="Z")]:
            with self.assertRaises(ValueError): Model(c)
    def test_arrhenius(self):
        c=example(); c.reactions[0].ea=50;c.reactions[0].tref=300
        m=Model(c); self.assertAlmostEqual(m.rates([1,0],300)[0],1)
        self.assertGreater(m.rates([1,0],350)[0],1)
    def test_gas_startup_not_supported(self):
        with self.assertRaisesRegex(ValueError,"liquids only"):
            Model(example("Reversible gas")).startup(20,10)
    def test_unknown_species(self):
        c=example(); c.reactions[0].stoich={"A":-1,"Z":1}
        with self.assertRaisesRegex(ValueError,"Unknown species"): Model(c)

if __name__=="__main__":
    unittest.main()
