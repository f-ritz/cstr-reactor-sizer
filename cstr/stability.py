"""Local liquid-phase linear stability and jacket-temperature equilibrium locus."""
from dataclasses import replace
import numpy as np
from scipy.optimize import minimize_scalar
from .model import Model

def jacobian(model, result):
    c=model.case
    if c.phase!="Liquid" or np.any(model.excess):
        raise ValueError("Stability requires constant-volume liquid and depletion-aware kinetics.")
    thermal=c.thermal!="Isothermal"
    v=result.volume
    def rhs(z):
        conc=np.maximum(z[:len(model.names)],0)
        t=z[-1] if thermal else c.temperature
        rates=model.rates(conc,t)
        dc=(model.fin-c.flow*conc)/v+model.nu@rates
        if not thermal: return dc
        cap=v*(conc@model.cp)
        if cap<=0: raise ValueError("Positive tank heat capacity required.")
        dt=(model.fin@model.cp*(c.tin-t)+model.heat(t)-v*((model.nu.T@model.enthalpy(t))@rates))/cap
        return np.r_[dc,dt]
    z=np.r_[result.concentrations,result.temperature] if thermal else result.concentrations.copy()
    mat=np.zeros((len(z),len(z)))
    for j in range(len(z)):
        h=1e-5*max(abs(z[j]),1e-3)
        delta=np.zeros_like(z); delta[j]=h
        if z[j]-h<0: mat[:,j]=(rhs(z+delta)-rhs(z))/h
        else: mat[:,j]=(rhs(z+delta)-rhs(z-delta))/(2*h)
    return mat

def stability(model,result):
    eigen=np.linalg.eigvals(jacobian(model,result))
    alpha=float(np.max(eigen.real))
    tol=max(1e-9,1e-7*float(np.max(np.abs(eigen))))
    return ("Stable" if alpha < -tol else "Unstable" if alpha > tol else "Near-neutral",alpha,eigen)

def jacket_locus(case,points=121):
    """Use reactor T as the continuation coordinate; valid for a fixed UA.
    Folds are extrema of required jacket T along the selected isothermal material branch.
    """
    if case.phase!="Liquid" or case.thermal!="Jacketed" or case.ua<=0 or case.mode!="Rating":
        raise ValueError("Use a jacketed liquid Rating case with positive UA.")
    if not 11<=points<=1001: raise ValueError("Use 11–1001 sample points.")
    def evaluate(t):
        iso=replace(case,thermal="Isothermal",temperature=float(t))
        r=Model(iso).solve(multistart=False)[0]
        tj=t+r.heat_kw*1000/case.ua
        if tj<=0: raise ValueError("Nonphysical jacket temperature.")
        m=Model(replace(case,jacket=tj))
        label,alpha,_=stability(m,r)
        return (float(t),float(tj),alpha,label)
    rows=[]
    for t in np.linspace(case.tmin,case.tmax,points):
        try: rows.append(evaluate(t))
        except ValueError: rows.append((float(t),np.nan,np.nan,"Unavailable"))
    folds=[]
    for a,b,c in zip(rows,rows[1:],rows[2:]):
        if not np.all(np.isfinite([a[1],b[1],c[1]])): continue
        if (b[1]-a[1])*(c[1]-b[1])<0:
            minimum=b[1]<a[1]
            sign=1 if minimum else -1
            try:
                opt=minimize_scalar(lambda t:sign*evaluate(t)[1],bounds=(a[0],c[0]),method="bounded")
                if opt.success:
                    t,tj,_,_=evaluate(opt.x); folds.append(("Minimum" if minimum else "Maximum",t,tj))
            except ValueError: pass
    return rows,folds
