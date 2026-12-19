"""Saveable graphical series/parallel/recycle flowsheets.

A bank is a splitter, one or more parallel CSTRs and a mixer. Banks are
connected in sequence. The final mixed stream can be recycled to the feed.
"""
from dataclasses import dataclass,asdict,replace
import json
import math
from .model import Case,Model
from .network import Bank,rate_network

@dataclass
class Flowsheet:
    banks: list[Bank]
    recycle: float=0.
    def validate(self):
        if not 1<=len(self.banks)<=30 or not math.isfinite(self.recycle) or not 0<=self.recycle<.95:
            raise ValueError("Use 1–30 banks and a recycle fraction below 95%.")
        for b in self.banks:
            if not 1<=len(b.volumes)<=12 or any(not math.isfinite(v) or v<=0 for v in b.volumes):
                raise ValueError("Use 1–12 reactors per bank with positive volume.")
            if b.splits and (len(b.splits)!=len(b.volumes) or any(not math.isfinite(s) or s<=0 for s in b.splits) or abs(sum(b.splits)-1)>1e-8):
                raise ValueError("Split fractions must be positive and sum to one in each bank.")
            if b.temperatures and (len(b.temperatures)!=len(b.volumes) or any(not math.isfinite(t) or t<=0 for t in b.temperatures)):
                raise ValueError("Specify a positive temperature per branch or leave all blank.")
        return self
    def to_dict(self,case):
        self.validate()
        return {"flowsheet_schema_version":1,"case":case.to_dict(),"banks":[asdict(b) for b in self.banks],"recycle":self.recycle}
    @classmethod
    def from_dict(cls,data):
        if data.get("flowsheet_schema_version")!=1: raise ValueError("Unsupported flowsheet format.")
        fs=cls([Bank(tuple(b["volumes"]),tuple(b.get("splits",())),tuple(b.get("temperatures",()))) for b in data["banks"]],float(data["recycle"])).validate()
        case=Case.from_dict(data["case"]); Model(case)
        return fs,case
    def solve(self,case):
        self.validate()
        return rate_network(case,self.banks,self.recycle)
