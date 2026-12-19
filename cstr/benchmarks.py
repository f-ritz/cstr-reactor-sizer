"""Independent reference cases from Fogler, Essentials of CRE, 2nd ed. (2018).

Numerical inputs and published answers only, with original implementation and
unit conversions. No reproduced textbook problem prose or illustrations.
"""
from math import exp, sqrt
from .model import Case, Species, Reaction, R, TREF, example, EXAMPLES

FOGLER = "Fogler, Essentials of Chemical Reaction Engineering, 2nd ed. (2018)"
F5 = "Fogler 5-2(a) | Ethylene glycol sizing"
F5B = "Fogler 5-2(b) | Parallel branch rating"
F84 = "Fogler 8-4 | Consecutive reactions"
F86 = "Fogler 8-6 | Complex reaction network"
F123 = "Fogler 12-3 | Adiabatic reactor"
F124 = "Fogler 12-4 | Cooling coil"
F126 = "Fogler 12-6 | Five steady states"
BENCHMARKS = {
    F5: ("pp. 165–167, Ex. 5-2(a)", "V = 5,538 L; X = 80%; EG = 46.4 mol/s. Rounded worked-solution inputs; heat duty not benchmarked."),
    F5B: ("pp. 167–168, Ex. 5-2(b)", "X = 81% at 800 US gal per identical parallel branch; heat duty not benchmarked."),
    F84: ("pp. 314–316, Ex. 8-4", "Space time 3.16 h; CA/CB/CC = 0.78/0.75/0.47 mol/L; X = 61%; heat duty not benchmarked."),
    F86: ("pp. 323–325, Ex. 8-6", "CA/CB/CC/CD = 0.53/0.085/0.19/0.25 mol/L; X = 73%; SC/D ≈ 0.75; heat duty not benchmarked."),
    F123: ("pp. 596–600, Ex. 12-3", "Printed: 613 °R and 83%; equations E12-3.10/14 give 613.65 °R and 85.73%. Limit: 585 °R."),
    F124: ("pp. 600–602, Ex. 12-4", "T ≈ 563.7 °R (313.2 K); X ≈ 36.4%."),
    F126: ("pp. 614–617, Table E12-6.2", "Five steady states at approximately 310, 363, 449, 558, 677 K; compare rounded concentrations."),
}
ALL_EXAMPLES = tuple(BENCHMARKS) + EXAMPLES
DEFAULT_EXAMPLE = F5

def glycol(parallel=False):
    # Use rounded numbers in the book's substitution (Eq. E5-2.4/5).
    # Water is in excess; its apparent order is zero, but it participates
    # in the species balance. No thermal property data are needed for sizing.
    scale = .5 if parallel else 1.0
    c=Case([Species("EO",58*scale),Species("Water",201*scale),Species("EG")],
           [Reaction("Hydrolysis",{"EO":-1,"Water":-1,"EG":1},.0052,tref=328.15,orders={"EO":1})],
           flow=3.62 if parallel else 7.2,target_species="EO",conversion=.8,tin=328.15,temperature=328.15,
           mode="Rating" if parallel else "Design",volume=800*3.785 if parallel else 5538)
    return c

def propylene(cooled=False):
    # US customary units converted to mol, L, seconds, kelvin, J.
    lbmol=453.59237; btu=1055.05585262; ft3=28.316846592
    cp_factor=btu/lbmol*1.8
    enthalpy_factor=btu/lbmol/1000
    delta_cp=(46-35-18)*cp_factor
    # Follow the final solved energy balance (E12-3.14), which uses 36,400
    # rather than the 36,000 shown once in the preceding derivation.
    # Reference heat is at 528 R; translate to app reference 298.15 K.
    dh=-36400*enthalpy_factor+delta_cp*(TREF-528/1.8)/1000
    # Use the activation-temperature value in the final equation
    # (16,306 degrees Rankine); avoids compounding rounding of R in US units.
    ea=R*16306/1.8/1000
    tref=300.
    k=16.96e12/3600*exp(-ea*1000/(R*tref))
    return Case([Species("PO",43.0*lbmol/3600,35*cp_factor),
                 Species("Water",802.8*lbmol/3600,18*cp_factor),
                 Species("PG",0,46*cp_factor,dh),
                 Species("Methanol",71.87*lbmol/3600,19.5*cp_factor)],
                [Reaction("Hydrolysis",{"PO":-1,"Water":-1,"PG":1},k,ea,tref,{"PO":1})],
                flow=326.3*ft3/3600,tin=535/1.8,thermal="Jacketed" if cooled else "Adiabatic",
                ua=4000*btu/3600*1.8 if cooled else 0,jacket=545/1.8,mode="Rating",
                volume=300*3.785411784,target_species="PO",temperature=535/1.8,
                tmin=280,tmax=390)

def get_example(name=DEFAULT_EXAMPLE):
    if name==F5: return glycol()
    if name==F5B: return glycol(True)
    if name==F84:
        # Fogler specifies space time, not an absolute flow. Adopt 1 L/h.
        return Case([Species("A",2/3600),Species("B"),Species("C")],
                    [Reaction("A to B",{"A":-1,"B":1},.5/3600),
                     Reaction("B to C",{"B":-1,"C":1},.2/3600)],
                    flow=1/3600,mode="Rating",volume=1/sqrt(.5*.2))
    if name==F86:
        # k2C is the disappearance rate coefficient of C; divide by 3
        # to obtain the rate per stoichiometric reaction event.
        return Case([Species("A",200/60),Species("B",200/60),Species("C"),Species("D")],
                    [Reaction("A + 2B to C",{"A":-1,"B":-2,"C":1},10/60),
                     Reaction("2A + 3C to D",{"A":-2,"C":-3,"D":1},15/3/60)],
                    flow=100/60,mode="Rating",volume=2500)
    if name==F123: return propylene()
    if name==F124: return propylene(True)
    if name==F126:
        return Case([Species("A",5,200,0),Species("B",0,200,-55),Species("C",0,200,-126.5)],
                    [Reaction("A to B",{"A":-1,"B":1},3.3/60,9900*4.184/1000,300),
                     Reaction("B to C",{"B":-1,"C":1},4.58/60,27000*4.184/1000,500)],
                    flow=1000/60,tin=283,thermal="Jacketed",ua=40000/60,jacket=330,
                    mode="Rating",volume=10,tmin=280,tmax=750)
    return example(name)
