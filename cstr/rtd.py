"""Residence-time distribution diagnostics and nonideal liquid rating."""
from dataclasses import replace
import numpy as np
from scipy.special import gammaln,gammainc
from scipy.integrate import trapezoid
from .network import Bank,rate_network,mix,Stream,scale
from .model import Model

def tracer_moments(times,signals):
    t=np.asarray(times,float); c=np.asarray(signals,float)
    if t.ndim!=1 or len(t)<3 or t.shape!=c.shape or not np.all(np.isfinite(np.r_[t,c])) or t[0]<0 or np.any(np.diff(t)<=0) or np.any(c<0):
        raise ValueError("Enter at least three increasing, nonnegative times and nonnegative baseline-corrected tracer signals.")
    integral=float(trapezoid(c,t))
    if integral<=0: raise ValueError("Tracer area must be positive.")
    e=c/integral
    mean=float(trapezoid(t*e,t))
    variance=float(trapezoid((t-mean)**2*e,t))
    if mean<=0 or variance<=0: raise ValueError("Tracer moments must be positive.")
    return e,mean,variance,mean**2/variance

def tanks_rtd(t,mean,n):
    """Gamma RTD for N identical ideal stirred tanks in series, N>0. N<1 disallowed here."""
    t=np.asarray(t,float)
    if not np.isfinite(mean) or mean<=0 or not np.isfinite(n) or n<1 or n>1000 or np.any(t<0) or not np.all(np.isfinite(t)):
        raise ValueError("Positive mean time, 1–1000 tanks and nonnegative times are required.")
    x=t*n/mean
    e=np.zeros_like(x)
    pos=x>0
    e[pos]=np.exp(np.log(n/mean)+(n-1)*np.log(x[pos])-x[pos]-gammaln(n))
    if n==1: e[~pos]=1/mean
    return e,gammainc(n,x)

def nonideal_rating(case,volume,n,bypass=0,dead=0):
    """A bypass mixed with an active N-CSTR chain. Dead volume does not flow.
    All stages use same thermal mode and chemistry. No RTD-based kinetic
    inference for arbitrary micromixing is implied.
    """
    if case.phase!="Liquid": raise ValueError("Nonideal rating supports constant-flow liquids.")
    if int(n)!=n or not 1<=n<=100 or not np.isfinite(volume) or volume<=0 or not 0<=bypass<1 or not 0<=dead<1:
        raise ValueError("Use positive volume, 1–100 whole tanks and bypass/dead fractions below 100%.")
    m=Model(case)
    fresh=Stream(m.fin,case.tin,case.flow)
    active=scale(fresh,1-bypass)
    c=replace(case,mode="Rating",volume=volume*(1-dead)/n,flow=active.liquid_flow,
              species=[replace(s,feed=float(f)) for s,f in zip(case.species,active.flows)])
    r=rate_network(c,[Bank((c.volume,)) for _ in range(int(n))])
    product=mix([r.product,scale(fresh,bypass)],m.cp)
    conv=None if m.target is None or m.fin[m.target]<=0 else 1-product.flows[m.target]/m.fin[m.target]
    mean=volume*(1-dead)/active.liquid_flow
    return r,product,conv,mean
