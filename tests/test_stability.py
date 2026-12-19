import unittest
import numpy as np
from cstr.model import Model,example
from cstr.benchmarks import get_example,F126
from cstr.stability import stability,jacket_locus

class StabilityTests(unittest.TestCase):
    def test_isothermal_eigenvalues(self):
        m=Model(example()); r=m.solve()[0]
        label,alpha,eigen=stability(m,r)
        self.assertEqual(label,"Stable")
        np.testing.assert_allclose(sorted(eigen),[-1.25,-.25],rtol=1e-6)
    def test_fogler_five_states(self):
        m=Model(get_example(F126)); rs=m.solve()
        self.assertEqual([stability(m,r)[0] for r in rs],["Stable","Unstable","Stable","Unstable","Stable"])
    def test_locus(self):
        c=example("Exothermic jacketed")
        rows,folds=jacket_locus(c,41)
        self.assertEqual(len(rows),41)
        for t,tj,a,label in rows:
            if np.isfinite(tj):
                from dataclasses import replace
                m=Model(replace(c,jacket=tj))
                # Isothermal result supplies the state for this prescribed T.
                r=Model(replace(c,thermal="Isothermal",temperature=t)).solve(False)[0]
                self.assertAlmostEqual(m.balances(r.flows,t,r.volume)[1],0,delta=1e-7)
