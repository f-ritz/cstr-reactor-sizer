"""Single-phase, perfectly mixed CSTR models.

Internal units: L, s, mol, K, bar, J. Positive heat enters reactor.
Reference species enthalpies in kJ/mol at 298.15 K.
Rate law coefficients use concentrations in mol/L and rate in mol/(L s).
"""
from dataclasses import dataclass, asdict, replace
import math
import numpy as np
from scipy.optimize import least_squares, root
from scipy.integrate import solve_ivp
from .eos import EOS_NAMES, gas_state

R = 8.314462618
RG = 0.08314462618
TREF = 298.15

@dataclass
class Species:
    name: str
    feed: float = 0.0  # mol/s
    cp: float = 100.0  # J/(mol K)
    href: float = 0.0  # kJ/mol
    tc: float = 0.0  # K, cubic EOS only
    pc: float = 0.0  # bar, cubic EOS only
    omega: float = 0.0  # acentric factor

@dataclass
class Reaction:
    name: str
    stoich: dict
    k: float
    ea: float = 0.0  # kJ/mol
    tref: float = 298.15
    orders: dict | None = None
    kr: float = 0.0
    ear: float = 0.0
    reverse_orders: dict | None = None

@dataclass
class Case:
    species: list[Species]
    reactions: list[Reaction]
    phase: str = "Liquid"
    flow: float = 1.0
    pressure: float = 1.0
    tin: float = 298.15
    thermal: str = "Isothermal"
    temperature: float = 298.15
    ua: float = 0.0  # W/K
    jacket: float = 298.15
    mode: str = "Design"
    volume: float = 4.0
    target_species: str = "A"
    conversion: float = 0.8
    tmin: float = 200.0
    tmax: float = 1500.0
    vmax: float = 1e7

    def to_dict(self):
        return {"schema_version": 1, **asdict(self)}

    @classmethod
    def from_dict(cls, data):
        data = dict(data)
        if data.pop("schema_version", None) != 1:
            raise ValueError("Unsupported project format.")
        data["species"] = [Species(**s) for s in data["species"]]
        data["reactions"] = [Reaction(**r) for r in data["reactions"]]
        return cls(**data)

@dataclass
class Result:
    volume: float
    temperature: float
    flows: np.ndarray
    concentrations: np.ndarray
    rates: np.ndarray
    heat_kw: float
    space_time: float
    outlet_flow: float
    conversion: float | None
    residual: float

def example(name="First-order liquid"):
    a = [Species("A", 1.0), Species("B", 0)]
    r = [Reaction("A → B", {"A": -1, "B": 1}, 1.0)]
    c = Case(a, r)
    if name == "Parallel reactions":
        c.species.append(Species("C", 0))
        c.reactions.append(Reaction("A → C", {"A": -1, "C": 1}, 0.25))
        c.reactions[0].k = 0.75
    elif name == "Reversible gas":
        c.phase = "Ideal gas"; c.pressure = 2
        c.reactions[0].k = 2; c.reactions[0].kr = 0.5
        c.mode = "Rating"; c.volume = 20
    elif name == "Exothermic jacketed":
        c.species[0].cp = 200; c.species[1].cp = 200; c.species[1].href = -40
        c.reactions[0].k = 0.16; c.reactions[0].ea = 60; c.reactions[0].tref = 350
        c.thermal = "Jacketed"; c.ua = 100; c.jacket = 300; c.tin = 300
        c.mode = "Rating"; c.volume = 5; c.tmax = 650
    return c

EXAMPLES = ("First-order liquid", "Parallel reactions", "Reversible gas", "Exothermic jacketed")

class Model:
    def __init__(self, case):
        self.case = case
        self.names = [s.name for s in case.species]
        if len(self.names) < 2 or len(set(self.names)) != len(self.names) or any(not n.strip() for n in self.names):
            raise ValueError("Enter at least two species with distinct, nonempty names.")
        if not case.reactions:
            raise ValueError("Add at least one reaction.")
        if case.phase not in ("Liquid", "Ideal gas", *EOS_NAMES) or case.thermal not in ("Isothermal", "Adiabatic", "Jacketed") or case.mode not in ("Design", "Rating"):
            raise ValueError("Select valid phase, thermal and calculation modes.")
        self.fin = np.array([s.feed for s in case.species], dtype=float)
        self.cp = np.array([s.cp for s in case.species], dtype=float)
        self.href = np.array([s.href*1000 for s in case.species], dtype=float)
        self.nu = np.zeros((len(self.names), len(case.reactions)))
        self.forward = []; self.reverse = []
        self.excess = np.zeros(len(self.names), dtype=bool)
        for j,rx in enumerate(case.reactions):
            self.nu[:,j] = self.vector(rx.stoich)
            if not (np.any(self.nu[:,j] < 0) and np.any(self.nu[:,j] > 0)):
                raise ValueError(f"{rx.name}: enter negative reactant and positive product coefficients.")
            self.forward.append(self.vector(rx.orders) if rx.orders is not None else np.maximum(-self.nu[:,j],0))
            self.reverse.append(self.vector(rx.reverse_orders) if rx.reverse_orders is not None else np.maximum(self.nu[:,j],0))
            if not all(math.isfinite(v) for v in (rx.k,rx.kr,rx.ea,rx.ear,rx.tref)) or min(rx.k,rx.kr,rx.ea,rx.ear) < 0 or rx.tref <= 0:
                raise ValueError(f"{rx.name}: rate constants and activation energies must be nonnegative; reference temperature must be positive.")
            if np.any(self.forward[-1] < 0) or np.any(self.reverse[-1] < 0):
                raise ValueError(f"{rx.name}: negative reaction orders are not supported.")
            # An apparent zero order for a consumed species (e.g. excess water)
            # is permissible in steady state only while that species remains present.
            self.excess |= (self.nu[:,j]<0) & (self.forward[-1]==0) & (rx.k>0)
            self.excess |= (self.nu[:,j]>0) & (self.reverse[-1]==0) & (rx.kr>0)
        numeric = [case.flow,case.pressure,case.tin,case.temperature,case.ua,case.jacket,case.volume,case.conversion,case.tmin,case.tmax,case.vmax]
        if not np.all(np.isfinite(numeric)) or not np.all(np.isfinite(np.r_[self.fin,self.cp,self.href,self.nu.ravel(),np.ravel(self.forward),np.ravel(self.reverse)])):
            raise ValueError("All numerical inputs must be finite.")
        if np.any(self.fin < 0) or self.fin.sum() <= 0 or np.any(self.cp <= 0):
            raise ValueError("Feed flows must be nonnegative with positive total feed; heat capacities must be positive.")
        if min(case.tin,case.temperature,case.pressure,case.flow,case.jacket,case.tmin,case.vmax) <= 0 or case.tmax <= case.tmin or case.ua < 0:
            raise ValueError("Flow, pressure and absolute temperatures must be positive; temperature bounds must be ordered; UA cannot be negative.")
        if case.mode == "Rating" and not 0 < case.volume <= case.vmax:
            raise ValueError("Rating volume must be positive and no greater than the maximum volume.")
        if case.thermal == "Isothermal" and not case.tmin <= case.temperature <= case.tmax:
            raise ValueError("Specified temperature lies outside the solver bounds.")
        self.target = self.names.index(case.target_species) if case.target_species in self.names else None
        if case.mode == "Design" and (self.target is None or self.fin[self.target] <= 0 or not 0 < case.conversion < 1):
            raise ValueError("Design requires a fed target species and conversion strictly between 0 and 100%.")
        self.fscale = max(float(self.fin.sum()), 1e-12)
        self.escale = max(1.0,float(np.dot(self.fin,self.cp))*100, self.fscale*1000,case.ua*100 if case.thermal=="Jacketed" else 0)
        self.qin = self.concentrations(self.fin,case.tin)[1]

    def vector(self, data):
        unknown = set(data)-set(self.names)
        if unknown:
            raise ValueError("Unknown species: " + ", ".join(sorted(unknown)))
        return np.array([float(data.get(n,0)) for n in self.names])

    def enthalpy(self, t):
        return self.href+self.cp*(t-TREF)

    def flow_enthalpy(self,f,t):
        ideal=float(f@self.enthalpy(t))
        if self.case.phase in EOS_NAMES and np.maximum(f,0).sum()>0:
            ideal+=float(np.maximum(f,0).sum())*gas_state(self.case.phase,t,self.case.pressure,f,self.case.species).h_departure
        return ideal

    def concentrations(self, f, t):
        q = self.case.flow if self.case.phase == "Liquid" else float(f.sum())*RG*t/self.case.pressure
        if self.case.phase in EOS_NAMES and q>1e-30:
            q*=gas_state(self.case.phase,t,self.case.pressure,f,self.case.species).z
        if q <= 1e-30:
            return np.zeros(len(f)),q
        return f/q,q

    def rates(self,c,t):
        c=np.maximum(c,0)
        rates=[]
        for j,rx in enumerate(self.case.reactions):
            def term(k,ea,orders):
                if k == 0: return 0.0
                active=orders>0
                if np.any(c[active] == 0): return 0.0
                logval=math.log(k)+ea*1000/R*(1/rx.tref-1/t)+float(np.dot(orders[active],np.log(c[active])))
                return math.exp(max(-745,min(300,logval)))
            rates.append(term(rx.k,rx.ea,self.forward[j])-term(rx.kr,rx.ear,self.reverse[j]))
        return np.array(rates)

    def heat(self, t):
        return self.case.ua*(self.case.jacket-t) if self.case.thermal=="Jacketed" else 0.0

    def balances(self,f,t,v):
        c,q=self.concentrations(f,t)
        rates=self.rates(c,t)
        material=self.fin-f+v*(self.nu@rates)
        required=self.flow_enthalpy(f,t)-self.flow_enthalpy(self.fin,self.case.tin)
        energy=self.heat(t)-required
        return material,energy,required,c,q,rates

    def solve(self, multistart=True):
        """Find distinct feasible steady-state candidates, not guaranteed exhaustive."""
        a=self.case; n=len(self.names)
        thermal=a.thermal!="Isothermal"; design=a.mode=="Design"
        fscale=self.fscale; vscale=max(self.qin,1e-9)
        tscale=300.
        lower=[0.]*n; upper=[np.inf]*n
        if thermal: lower.append(a.tmin/tscale); upper.append(a.tmax/tscale)
        if design: lower.append(0.); upper.append(a.vmax/vscale)
        def unpack(x):
            f=x[:n]*fscale
            t=x[n]*tscale if thermal else a.temperature
            v=x[-1]*vscale if design else a.volume
            return f,t,v
        def residual(x):
            f,t,v=unpack(x)
            if not np.isfinite(t) or t<=0 or not np.all(np.isfinite(f)) or not np.isfinite(v):
                return np.full(n+int(thermal)+int(design),1e100)
            mb,eb,_,_,_,_=self.balances(f,t,v)
            rr=list(mb/fscale)
            if thermal: rr.append(eb/self.escale)
            if design: rr.append((f[self.target]-self.fin[self.target]*(1-a.conversion))/self.fin[self.target])
            return np.array(rr)
        results=[]
        def accept(x):
            if not np.all(np.isfinite(x)): return False
            f,t,v=unpack(x)
            if t<a.tmin or t>a.tmax or not 0<v<=a.vmax or np.min(f)<-1e-10*fscale:
                return False
            f=np.maximum(f,0)
            x=np.array(x,copy=True); x[:n]=f/fscale
            err=float(np.max(np.abs(residual(x))))
            mb,eb,required,c,q,rr=self.balances(f,t,v)
            if err>1e-7 or q<=0 or f.sum()<=0 or not np.all(np.isfinite(np.r_[f,t,v,c,rr,required])):
                return False
            if np.any(f[self.excess]<=1e-8*fscale):
                return False
            conv=None if self.target is None or self.fin[self.target]<=0 else float(1-f[self.target]/self.fin[self.target])
            if not any(abs(t-r.temperature)<1e-4 and abs(v-r.volume)<1e-5*max(1.,v) and np.max(np.abs(f-r.flows))<1e-6*fscale for r in results):
                results.append(Result(float(v),float(t),f,c,rr,float(required/1000),float(v/self.qin),float(q),conv,err))
            return True

        def attempt(x0):
            # Try an unconstrained root as a fast route/polish; accept only
            # bounded, physically admissible candidates with checked residuals.
            try:
                sol=root(residual,x0,method="hybr",options={"xtol":1e-10})
                if accept(sol.x): return
            except (ValueError, FloatingPointError, OverflowError, ZeroDivisionError):
                pass
            try:
                sol=least_squares(residual,x0,bounds=(lower,upper),xtol=1e-11,ftol=1e-11,gtol=1e-11,max_nfev=600,x_scale="jac")
                if accept(sol.x): return
                polished=root(residual,sol.x,method="hybr",options={"xtol":1e-10})
                accept(polished.x)
            except (ValueError, FloatingPointError, OverflowError, ZeroDivisionError):
                pass

        temps=np.unique(np.clip([a.tin,a.temperature,a.jacket]+(list(np.linspace(a.tmin,a.tmax,9)) if thermal and multistart else []),a.tmin+1e-6,a.tmax-1e-6)) if thermal else [a.temperature]
        fractions=[.1,.5,.9] if multistart else [.5]
        for t in temps:
            for frac in fractions:
                f=np.maximum(self.fin.copy(),1e-8*fscale)
                for j in range(self.nu.shape[1]):
                    nu=self.nu[:,j]; react=nu<0
                    extent=frac*min(f[react]/(-nu[react]))
                    f=np.maximum(f+extent*nu,1e-8*fscale)
                if design:
                    f[self.target]=self.fin[self.target]*(1-a.conversion)
                x0=list(f/fscale)
                if thermal: x0.append(t/tscale)
                if design:
                    _,_,_,c,_,rr=self.balances(f,t,1)
                    net=-(self.nu@rr)[self.target]
                    guess=self.fin[self.target]*a.conversion/net if net>0 else max(a.volume,self.qin)
                    x0.append(min(max(guess,1e-9),a.vmax*.95)/vscale)
                attempt(x0)
        if thermal and multistart:
            # Temperature-aware seeds: solve species balances at a grid of
            # fixed temperatures, then seed the coupled solve with that state.
            # This is especially helpful for consecutive reactions whose
            # dominant product changes as temperature rises.
            grid=np.linspace(a.tmin,a.tmax,33)
            for t in grid:
                try:
                    iso=Model(replace(a,thermal="Isothermal",temperature=float(t)))
                    candidates=iso.solve(multistart=False)
                    for r in candidates:
                        seed=list(np.maximum(r.flows/fscale,1e-12))+[t/tscale]
                        if design: seed.append(r.volume/vscale)
                        attempt(seed)
                except ValueError:
                    continue
        if not results:
            raise ValueError("No feasible steady state found within the volume/temperature bounds. Check conversion, feed, kinetics and equilibrium; convergence is not proof that no solution exists.")
        return sorted(results,key=lambda r:(r.temperature,r.volume))

    def startup(self,volume,duration,initial_temperature=None,initial_concentrations=None,points=201):
        """Liquid constant-volume transient; tank initially at feed composition unless specified."""
        a=self.case
        if a.phase!="Liquid":
            raise ValueError("Startup currently supports constant-volume liquids only.")
        if np.any(self.excess):
            raise ValueError("Startup is not supported for apparent zero-order consumed species. Use a depletion-aware rate law for transient simulation.")
        if not np.isfinite(duration) or duration<=0 or not np.isfinite(volume) or volume<=0:
            raise ValueError("Duration and operating volume must be positive.")
        c0=self.fin/a.flow if initial_concentrations is None else np.asarray(initial_concentrations,dtype=float)
        if c0.shape!=self.fin.shape or np.any(c0<0) or not np.all(np.isfinite(c0)) or c0.sum()<=0:
            raise ValueError("Invalid initial tank composition.")
        isoth=a.thermal=="Isothermal"
        t0=a.temperature if isoth else (a.tin if initial_temperature is None else initial_temperature)
        if not a.tmin<t0<a.tmax:
            raise ValueError("Initial temperature must be inside temperature bounds.")
        def rhs(_,z):
            c=np.maximum(z[:-1],0); t=float(z[-1])
            t=max(a.tmin,min(a.tmax,t))
            r=self.rates(c,t)
            dc=(self.fin-a.flow*c)/volume+self.nu@r
            cap=float(volume*(c@self.cp))
            dt=0. if isoth else (float(self.fin@self.cp)*(a.tin-t)+self.heat(t)-volume*float((self.nu.T@self.enthalpy(t))@r))/max(cap,1e-20)
            return np.r_[dc,dt]
        def low(_,z): return z[-1]-a.tmin
        def high(_,z): return a.tmax-z[-1]
        low.terminal=True; high.terminal=True
        low.direction=-1; high.direction=-1
        sol=solve_ivp(rhs,(0,duration),np.r_[c0,t0],method="BDF",rtol=1e-8,atol=1e-10,events=[low,high],dense_output=True)
        if not sol.success:
            raise ValueError("Transient integration failed: "+sol.message)
        times=np.linspace(0,sol.t[-1],points); y=sol.sol(times)
        if np.min(y[:-1]) < -1e-7*max(1,float(c0.max())):
            raise ValueError("Transient produced negative concentrations; review model.")
        return times,np.maximum(y[:-1],0).T,y[-1],sol.status==1
