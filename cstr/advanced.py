"""Additional engineering tools, accessible from the Tools menu."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import numpy as np
from .network import Bank, rate_network

def numbers(s):
    return tuple(float(x.strip()) for x in s.split(",") if x.strip())

def tool_window(app,title,description,fields,calculate,default_case=None):
    """Run solver work off the GUI thread and present a scrollable result."""
    from .ui import Plot
    if app.running: return
    w=tk.Toplevel(app); w.title(title); w.geometry("900x720"); w.minsize(650,430)
    w.transient(app)
    frame=ttk.Frame(w,padding=16); frame.pack(fill="both",expand=True)
    ttk.Label(frame,text=title,style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text=description,wraplength=770,style="Hint.TLabel").pack(anchor="w",pady=(4,14))
    form=ttk.Frame(frame); form.pack(fill="x")
    variables={}
    for i,(key,label,default) in enumerate(fields):
        ttk.Label(form,text=label).grid(row=i,column=0,sticky="w",padx=(0,12),pady=3)
        variables[key]=tk.StringVar(value=str(default))
        ttk.Entry(form,textvariable=variables[key]).grid(row=i,column=1,sticky="ew",pady=3)
    form.columnconfigure(1,weight=1)
    bar=ttk.Frame(frame); bar.pack(fill="x",pady=12)
    output=ttk.Frame(frame); output.pack(fill="both",expand=True)
    result=tk.Text(output,wrap="none",font=("Consolas",10),height=9)
    vs=ttk.Scrollbar(output,orient="vertical",command=result.yview); hs=ttk.Scrollbar(output,orient="horizontal",command=result.xview)
    result.configure(yscrollcommand=vs.set,xscrollcommand=hs.set); result.grid(row=0,column=0,sticky="nsew"); vs.grid(row=0,column=1,sticky="ns"); hs.grid(row=1,column=0,sticky="ew")
    output.rowconfigure(0,weight=1); output.columnconfigure(0,weight=1)
    result.configure(state="disabled")
    plot=None
    def show(s):
        nonlocal plot
        if not w.winfo_exists(): return
        if isinstance(s,tuple):
            s,data=s
            if plot is None: plot=Plot(frame); plot.pack(fill="both",expand=True)
            plot.set_data(*data)
        elif plot is not None:
            plot.destroy(); plot=None
        if not w.winfo_exists(): return
        result.configure(state="normal"); result.delete("1.0","end"); result.insert("1.0",s); result.configure(state="disabled")
    def run():
        if app.running: return
        try: c=default_case() if default_case else app.current_case(); vals={k:v.get() for k,v in variables.items()}
        except Exception as e: messagebox.showerror("Check inputs",str(e),parent=w); return
        show("Calculating…")
        app.run(lambda:calculate(c,vals),show,title+"…")
    def export():
        path=filedialog.asksaveasfilename(parent=w,defaultextension=".txt",filetypes=[("Text","*.txt")])
        if path:
            with open(path,"w",encoding="utf-8") as f: f.write(result.get("1.0","end-1c"))
    ttk.Button(bar,text="Calculate",style="Primary.TButton",command=run).pack(side="left")
    ttk.Button(bar,text="Export results…",command=export).pack(side="right")
    show("Uses current Setup, Components and Reactions. Click Calculate when ready.")
    return w

def network_window(app):
    def calculate(c,v):
        banks=[Bank(numbers(x)) for x in v["banks"].split(";") if x.strip()]
        if v["splits"].strip():
            splits=v["splits"].split(";")
            if len(splits)!=len(banks): raise ValueError("One split list per bank.")
            banks=[Bank(b.volumes,numbers(s)) for b,s in zip(banks,splits)]
        r=rate_network(c,banks,float(v["recycle"])/100)
        lines=[f"Total volume (L): {r.volume:.7g}",f"Overall conversion (%): {100*r.conversion:.6g}" if r.conversion is not None else "Conversion not defined",
               f"Product temperature (K): {r.product.temperature:.7g}",f"Total heat duty (kW): {r.heat_kw:.7g}",f"Recycle residual: {r.recycle_residual:.3g} ({r.iterations} iterations)","",
               "Bank / branch    Volume (L)    Temperature (K)    Outlet mol/s"]
        for b,rs in enumerate(r.banks,1):
            for i,x in enumerate(rs,1):
                lines.append(f"{b}/{i}              {x.volume:.7g}          {x.temperature:.7g}        "+", ".join(f"{s.name}={f:.7g}" for s,f in zip(c.species,x.flows)))
        lines+=["","Net product mol/s: "+", ".join(f"{s.name}={f:.7g}" for s,f in zip(c.species,r.product.flows))]
        return "\n".join(lines)
    return tool_window(app,"Reactor network","Volumes separated by commas are parallel; semicolons connect banks in series. Equal splits by default. Recycle returns mixed effluent to fresh feed. Common chemistry, pressure and thermal settings; total UA distributed by volume. Rating only.",
        [("banks","Bank volumes (L)","2; 2"),("splits","Split fractions (optional)",""),("recycle","Recycle fraction (%)","0")],calculate)

def add_tools(app,menu):
    from .flowsheet_ui import FlowsheetWindow
    menu.add_command(label="Graphical flowsheet…",command=lambda:FlowsheetWindow(app))
    menu.add_command(label="Reactor network…",command=lambda:network_window(app))
    menu.add_command(label="Stability and ignition/extinction…",command=lambda:stability_window(app))
    menu.add_command(label="Cubic EOS properties…",command=lambda:eos_window(app))
    menu.add_command(label="Nonideal mixing and RTD…",command=lambda:rtd_window(app))
    menu.add_command(label="Tracer RTD moments…",command=lambda:tracer_window(app))
    menu.add_command(label="Optimize reactor operation…",command=lambda:optimization_window(app))

def stability_window(app):
    from .model import Model
    from .stability import stability,jacket_locus
    from dataclasses import replace
    def calculate(c,v):
        m=Model(c)
        rs=m.solve()
        lines=["Local linear stability (eigenvalues in 1/s). Isothermal: composition states only. Nonisothermal: composition and temperature.",""]
        for r in rs:
            label,alpha,eigen=stability(m,r)
            lines.append(f"T={r.temperature:.5g} K, V={r.volume:.6g} L: {label}; max Re(lambda)={alpha:.6g}")
            lines.append("  Eigenvalues: "+", ".join(f"{x.real:.5g}{x.imag:+.5g}j" for x in eigen))
        if v["curve"].strip().lower() in ("yes","y","1"):
            r=rs[0]; c=replace(c,mode="Rating",volume=r.volume)
            rows,folds=jacket_locus(c,int(v["points"]))
            lines+=["","Candidate ignition/extinction folds (jacket K / reactor K):"]
            lines += [f"{k}: {tj:.7g} / {t:.7g}" for k,t,tj in folds] or ["No extrema found within bounds."]
            lines+=["","Reactor K     Jacket K      max Re(lambda)     Stability"]
            lines.extend(f"{t:12.5f} {tj:12.5f} {a:16.6g} {s}" for t,tj,a,s in rows)
            x=np.array([r[0] for r in rows]); y=np.array([r[1] for r in rows])
            return "\n".join(lines),(x,[("Required jacket T",y)],"Reactor temperature (K)","Jacket temperature (K)")
        return "\n".join(lines)
    return tool_window(app,"Stability and ignition/extinction","Classify steady states using liquid-state Jacobian eigenvalues. For a jacketed case, optionally trace the required jacket temperature and locate turning points. This is a local branch analysis, not an exhaustive bifurcation or safety assessment.",[("curve","Trace jacket locus? (yes/no)","no"),("points","Locus samples","121")],calculate)

def eos_window(app):
    from .eos import EOS_NAMES,gas_state,R
    from .model import Species
    def calculate(c,v):
        t=float(v["t"]); p=float(v["p"])
        s=Species(v["name"],tc=float(v["tc"]),pc=float(v["pc"]),omega=float(v["omega"]))
        lines=["Pure-component vapor-root calculation","Model                   Z            V (L/mol)      H departure (J/mol)"]
        for name in EOS_NAMES:
            g=gas_state(name,t,p,[1],[s])
            lines.append(f"{name:24} {g.z:12.8g} {g.z*R*t/(p*100):14.8g} {g.h_departure:16.8g}")
            lines.append("  Admissible roots: "+", ".join(f"{z:.8g}" for z in g.roots))
        return "\n".join(lines)
    return tool_window(app,"Cubic EOS property calculator","Default inputs: Smith, Van Ness et al., 8th ed., Problem 3.46(d,e), p. 125 (SF6). Largest admissible root; does not establish stable vapor phase. Edit properties or use this calculator to check entered data.",[("name","Species","SF6"),("t","Temperature (K)",348.15),("p","Pressure (bar)",15),("tc","Critical T (K)",318.7),("pc","Critical P (bar)",37.6),("omega","Acentric factor",.286)],calculate,default_case=lambda:None)

def rtd_window(app):
    from .rtd import nonideal_rating,tanks_rtd
    def calculate(c,v):
        n=int(v["n"]); bypass=float(v["bypass"])/100; dead=float(v["dead"])/100; vol=float(v["volume"])
        r,product,conv,mean=nonideal_rating(c,vol,n,bypass,dead)
        t=np.linspace(0,mean*max(4,1+5/np.sqrt(n)),301)
        e,f=tanks_rtd(t,mean,n)
        lines=[f"Nominal vessel volume: {vol:.7g} L",f"Active volume: {r.volume:.7g} L",
               f"Active-path mean residence time: {mean:.7g} s",f"Overall mean residence time: {(1-bypass)*mean:.7g} s",
               f"Overall bypass impulse mass at t=0: {bypass:.6g}",f"Overall conversion: {100*conv:.6g}%" if conv is not None else "Conversion undefined",
               f"Product temperature: {product.temperature:.7g} K","Product mol/s: "+", ".join(f"{s.name}={f:.7g}" for s,f in zip(c.species,product.flows)),
               "Continuous E(t) plotted; bypass impulse at zero is reported separately."]
        return "\n".join(lines),(t,[("Continuous E(t)",(1-bypass)*e)],"Time (s)","E(t) (1/s)")
    return tool_window(app,"Nonideal liquid mixing and RTD","Rate a tanks-in-series model with optional bypass and inactive volume. The nominal volume and current case determine the residence-time distribution; not a complete micromixing model.",[("volume","Nominal total volume (L)","4"),("n","Number of equal tanks","3"),("bypass","Bypass (%)","0"),("dead","Inactive volume (%)","0")],calculate)

def tracer_window(app):
    from .rtd import tracer_moments,tanks_rtd
    def calculate(c,v):
        t=np.array(numbers(v["times"])); signal=numbers(v["signal"])
        e,mean,var,n=tracer_moments(t,signal)
        lines=[f"Mean residence time: {mean:.7g} s",f"Variance: {var:.7g} s²",f"Moment-fit equivalent tanks: {n:.7g}",
               "Baseline-correct first. Include the full tracer tail; truncation biases moments. A moment match does not determine the unique mixing model."]
        ys=[("Normalized measured E(t)",e)]
        if 1<=n<=1000: ys.append(("Moment-fit gamma E(t)",tanks_rtd(t,mean,n)[0]))
        else: lines.append("Moment fit outside the supported gamma range.")
        return "\n".join(lines),(t,ys,"Time (s)","E(t) (1/s)")
    return tool_window(app,"Tracer RTD moments","Enter comma-separated sampling times and baseline-corrected tracer concentration/signal. The tool normalizes the area and calculates the mean, variance and equivalent tanks by moments.",[("times","Times (s)","0,1,2,3,4,5,6,8,10"),("signal","Tracer signals","0,0.4,0.6,0.5,0.3,0.18,0.09,0.02,0")],calculate,default_case=lambda:None)

def optimization_window(app):
    from .optimization import optimize,OBJECTIVES
    def calculate(c,v):
        found=optimize(c,v["objective"],numbers(v["volumes"]),numbers(v["temperatures"]),float(v["conversion"])/100,v["desired"].strip(),v["undesired"].strip())
        r=found.result
        return "\n".join([f"Objective: {v['objective']}",f"Objective value: {found.value:.9g}",f"Volume: {r.volume:.8g} L",
                           f"Temperature: {r.temperature:.8g} K",f"Conversion: {r.conversion*100:.7g}%",f"Heat duty: {r.heat_kw:.7g} kW",
                           f"Outlet mol/s: "+", ".join(f"{s.name}={f:.7g}" for s,f in zip(c.species,r.flows)),
                           f"Evaluations: {found.evaluations}; selected point {'converged locally' if found.local_converged else 'from feasible sampled/refined points'}",
                           "Finite bounded search; no global optimum guaranteed. Verify assumptions and constraints independently."])
    c=app.case
    return tool_window(app,"Optimize reactor operation","Isothermal operating-point search over volume and reactor temperature. Objectives: minimum volume, maximum conversion, maximum yield (net desired product per fed target), maximum selectivity (net desired/net undesired product). Specify a minimum conversion constraint; no economic or safety constraints.",[("objective","Objective","minimum volume"),("volumes","Volume bounds (L), min,max","1,10000"),("temperatures","Temperature bounds (K), min,max",f"{c.temperature},{c.temperature}"),("conversion","Minimum conversion (%)","50"),("desired","Desired product (yield/selectivity)",""),("undesired","Undesired product (selectivity)","")],calculate)
