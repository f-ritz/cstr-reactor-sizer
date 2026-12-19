"""Bounded isothermal steady-state operating-point optimization."""
from dataclasses import dataclass,replace
from functools import lru_cache
import numpy as np
from scipy.optimize import minimize
from .model import Model

OBJECTIVES=("minimum volume","maximum conversion","maximum yield","maximum selectivity")
@dataclass
class Optimum:
    result: object
    value: float
    evaluations: int
    local_converged: bool

def optimize(case,objective,volume_bounds,temp_bounds,min_conversion=0,desired="",undesired=""):
    """Coarse grid and multistart constrained refinement; no global guarantee."""
    if case.thermal!="Isothermal":
        raise ValueError("Optimization currently supports isothermal rating only.")
    objective=objective.strip().lower()
    if objective not in OBJECTIVES: raise ValueError("Unknown optimization objective.")
    vl,vh=map(float,volume_bounds); tl,th=map(float,temp_bounds)
    if not np.all(np.isfinite([vl,vh,tl,th,min_conversion])) or not 0<vl<=vh<=case.vmax or not case.tmin<=tl<=th<=case.tmax or not 0<=min_conversion<1:
        raise ValueError("Use positive volume bounds, ordered temperatures within solver limits and minimum conversion from 0 to <100%.")
    m=Model(replace(case,mode="Rating",volume=vl,temperature=tl))
    if m.target is None or m.fin[m.target]<=0: raise ValueError("A fed target reactant is required.")
    if objective in ("maximum yield","maximum selectivity") and desired not in m.names: raise ValueError("Enter the desired product species exactly as listed under Components.")
    if objective=="maximum selectivity" and (undesired not in m.names or undesired==desired): raise ValueError("Enter a distinct undesired product species.")
    di=m.names.index(desired) if desired in m.names else None
    ui=m.names.index(undesired) if undesired in m.names else None
    @lru_cache(maxsize=4096)
    def evaluate(x,y):
        x=float(np.clip(x,0,1)); y=float(np.clip(y,0,1))
        v=vl*(vh/vl)**x; t=tl+(th-tl)*y
        try:
            r=Model(replace(case,mode="Rating",volume=v,temperature=t)).solve(multistart=False)[0]
            if r.conversion is None: return None,np.nan
            if objective=="minimum volume": val=v
            elif objective=="maximum conversion": val=r.conversion
            else:
                desired_net=r.flows[di]-m.fin[di]
                if desired_net<0: return None,np.nan
                if objective=="maximum yield": val=desired_net/m.fin[m.target]
                else:
                    denom=r.flows[ui]-m.fin[ui]
                    if denom<=max(1e-10*m.fscale,1e-15): return None,np.nan
                    val=desired_net/denom
            return r,float(val)
        except (ValueError,OverflowError,FloatingPointError): return None,np.nan
    def metric(z):
        r,v=evaluate(*z)
        if r is None: return 1e10
        return v/vh if objective=="minimum volume" else -v
    def constraint(z):
        r,_=evaluate(*z); return r.conversion-min_conversion if r is not None else -1.
    candidates=[]
    grid=[np.array([x,y]) for x in np.linspace(0,1,11 if vh>vl else 1) for y in np.linspace(0,1,7 if th>tl else 1)]
    for z in grid:
        if constraint(z)>=-1e-8: candidates.append((metric(z),z,False))
    starts=sorted(grid,key=lambda z:(max(0,-constraint(z)),metric(z)))[:5]
    bounds=[(0,1) if vh>vl else (0,0),(0,1) if th>tl else (0,0)]
    for z in starts:
        try:
            sol=minimize(metric,z,method="SLSQP",bounds=bounds,constraints=[{"type":"ineq","fun":constraint}],options={"maxiter":100,"ftol":1e-10})
            if constraint(sol.x)>=-1e-7: candidates.append((metric(sol.x),sol.x,sol.success))
        except (ValueError,FloatingPointError): continue
    if not candidates: raise ValueError("No feasible point found within the specified bounds and conversion constraint.")
    _,z,success=min(candidates,key=lambda v:v[0])
    r,value=evaluate(*z)
    return Optimum(r,value,evaluate.cache_info().misses,success)
