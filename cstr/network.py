"""Steady-state series/parallel banks with whole-effluent recycle."""
from dataclasses import dataclass, replace
import numpy as np
from .model import Model
from .eos import EOS_NAMES

@dataclass
class Bank:
    volumes: tuple[float, ...]
    splits: tuple[float, ...] = ()
    temperatures: tuple[float, ...] = ()  # optional branch selection/setpoints

@dataclass
class Stream:
    flows: np.ndarray
    temperature: float
    liquid_flow: float

@dataclass
class NetworkResult:
    banks: list
    product: Stream
    conversion: float | None
    volume: float
    heat_kw: float
    iterations: int
    recycle_residual: float

def mix(streams, cp):
    f=sum((s.flows for s in streams), np.zeros_like(cp))
    t=sum(float(s.flows@cp)*s.temperature for s in streams)/float(f@cp)
    return Stream(f,t,sum(s.liquid_flow for s in streams))

def scale(s, frac):
    return Stream(s.flows*frac,s.temperature,s.liquid_flow*frac)

def rate_network(case, banks, recycle=0.0, tolerance=1e-9, max_iterations=300):
    """Banks connected in series; branches in each bank are split and remixed.
    Recycle is fraction of final effluent returned to fresh-feed mixer.
    Common pressure, chemistry and thermal mode; branch UA allocated by volume.
    """
    if case.phase in EOS_NAMES:
        raise ValueError("Network mixing currently supports liquid and ideal gas; cubic gases are supported in the single reactor.")
    model=Model(case)
    if not 0 <= recycle < .95 or not banks or not np.isfinite(recycle):
        raise ValueError("Provide at least one bank and recycle from 0 to <95%.")
    for bank in banks:
        v=np.array(bank.volumes,float)
        s=np.array(bank.splits or tuple(np.ones(len(v))/len(v)),float)
        if not len(v) or not np.all(np.isfinite(v)) or np.any(v<=0) or len(s)!=len(v) or not np.all(np.isfinite(s)) or np.any(s<=0) or abs(s.sum()-1)>1e-8:
            raise ValueError("Positive branch volumes and split fractions summing to 1 are required.")
        if bank.temperatures and (len(bank.temperatures)!=len(v) or not np.all(np.isfinite(bank.temperatures))):
            raise ValueError("Enter one finite branch temperature per volume.")
    total=sum(sum(b.volumes) for b in banks)
    fresh=Stream(model.fin,case.tin,case.flow)
    inlet=fresh
    for iteration in range(1,max_iterations+1):
        stream=inlet; all_results=[]; heat=0.
        for bank in banks:
            v=bank.volumes; splits=bank.splits or tuple(np.ones(len(v))/len(v))
            outlets=[]; records=[]
            for i,(vol,frac) in enumerate(zip(v,splits)):
                branch=scale(stream,frac)
                temp=bank.temperatures[i] if bank.temperatures else case.temperature
                c=replace(case,mode="Rating",volume=vol,tin=branch.temperature,
                    flow=branch.liquid_flow,temperature=temp,
                    ua=case.ua*vol/total,
                    species=[replace(s,feed=float(f)) for s,f in zip(case.species,branch.flows)])
                rs=Model(c).solve(multistart=c.thermal!="Isothermal")
                r=min(rs,key=lambda r:abs(r.temperature-temp))
                records.append(r); heat+=r.heat_kw
                outlets.append(Stream(r.flows,r.temperature,branch.liquid_flow))
            stream=mix(outlets,model.cp); all_results.append(records)
        next_inlet=mix([fresh,scale(stream,recycle)],model.cp)
        error=max(float(np.max(np.abs(next_inlet.flows-inlet.flows)))/model.fscale,
                  abs(next_inlet.temperature-inlet.temperature)/max(1,case.tin),
                  abs(next_inlet.liquid_flow-inlet.liquid_flow)/case.flow)
        if error<=tolerance:
            product=scale(stream,1-recycle)
            conversion=None if model.target is None or model.fin[model.target]<=0 else 1-product.flows[model.target]/model.fin[model.target]
            return NetworkResult(all_results,product,conversion,total,heat,iteration,error)
        inlet=next_inlet
    raise ValueError("Recycle failed to converge. Try a smaller recycle or different thermal branch; no solution was accepted.")
