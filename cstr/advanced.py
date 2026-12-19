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
    from .ui import fmt
    if app.running: return
    w=tk.Toplevel(app); w.title(title); w.geometry("850x620"); w.minsize(650,430)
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
    result=tk.Text(frame,wrap="none",font=("Consolas",10),height=12)
    result.pack(fill="both",expand=True)
    result.configure(state="disabled")
    def show(s):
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
    menu.add_command(label="Reactor network…",command=lambda:network_window(app))
