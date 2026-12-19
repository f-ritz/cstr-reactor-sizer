"""Beginner-oriented desktop interface using native Tk widgets."""
from __future__ import annotations
import csv
import json
import math
import sys
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
from . import __version__
from .model import Case, Species, Reaction, Model
from .eos import EOS_NAMES, gas_state
from .benchmarks import BENCHMARKS, ALL_EXAMPLES, DEFAULT_EXAMPLE, get_example, FOGLER

BG = "#f1f5f9"
INK = "#1c3448"
ACCENT = "#166b80"
COLORS = ["#166b80", "#d17b37", "#568c47", "#8459a8", "#c94c64", "#516fb4"]

def fmt(value):
    return "—" if value is None else f"{value:.7g}"

def parse_pairs(text, optional=False):
    if not text.strip():
        return None if optional else {}
    result = {}
    for item in text.split(";"):
        if not item.strip(): continue
        name, val = item.split(":", 1)
        name = name.strip()
        if not name or name in result:
            raise ValueError("Use distinct species names, followed by a colon and number.")
        result[name] = float(val)
    return result

def pairs(data):
    return "" if data is None else "; ".join(f"{k}: {v:g}" for k, v in data.items())

class Editor(tk.Toplevel):
    def __init__(self, parent, title, fields, callback):
        super().__init__(parent)
        self.title(title); self.transient(parent); self.resizable(True,False)
        self.configure(padx=18,pady=16)
        self.callback=callback; self.vars={}
        for i,(key,label,value,hint) in enumerate(fields):
            ttk.Label(self,text=label).grid(row=i*2,column=0,sticky="w",padx=(0,12),pady=(5,0))
            var=tk.StringVar(value=str(value)); self.vars[key]=var
            entry=ttk.Entry(self,textvariable=var,width=43)
            entry.grid(row=i*2,column=1,sticky="ew",pady=(5,0))
            if i==0: entry.focus_set()
            if hint:
                ttk.Label(self,text=hint,style="Hint.TLabel",wraplength=365).grid(row=i*2+1,column=1,sticky="w")
        buttons=ttk.Frame(self); buttons.grid(row=len(fields)*2,columnspan=2,sticky="e",pady=(16,0))
        ttk.Button(buttons,text="Cancel",command=self.destroy).pack(side="left",padx=4)
        ttk.Button(buttons,text="Save",style="Primary.TButton",command=self.save).pack(side="left")
        self.columnconfigure(1,weight=1); self.bind("<Escape>",lambda _:self.destroy()); self.grab_set()
        self.update_idletasks()
        self.geometry(f"+{parent.winfo_rootx()+max(10,(parent.winfo_width()-self.winfo_reqwidth())//2)}+{parent.winfo_rooty()+40}")
    def save(self):
        try:
            self.callback({k:v.get().strip() for k,v in self.vars.items()})
        except Exception as e:
            messagebox.showerror("Check your input",str(e),parent=self)
            return
        self.destroy()

class Plot(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent)
        self.canvas=tk.Canvas(self,background="white",highlightthickness=1,highlightbackground="#d6e0e8",height=330)
        self.canvas.pack(fill="both",expand=True)
        self.data=None; self.canvas.bind("<Configure>",lambda _:self.draw())
    def set_data(self,x,ys,xlabel,ylabel):
        self.data=(np.asarray(x),[(label,np.asarray(y)) for label,y in ys],xlabel,ylabel)
        self.draw()
    def clear(self):
        self.data=None; self.draw()
    def draw(self):
        c=self.canvas; c.delete("all"); w=max(c.winfo_width(),300); h=max(c.winfo_height(),180)
        if self.data is None:
            c.create_text(w/2,h/2,text="Run an analysis to see a plot here.",fill="#60778b",font=("Segoe UI",11)); return
        x,ys,xlabel,ylabel=self.data
        valid=[y[np.isfinite(y)] for _,y in ys if np.any(np.isfinite(y))]
        if not len(x) or not valid: return
        xmin,xmax=float(np.min(x)),float(np.max(x)); ymin=min(float(np.min(y)) for y in valid); ymax=max(float(np.max(y)) for y in valid)
        if xmax==xmin: xmax=xmin+1
        if ymax==ymin: ymax=ymin+max(1,abs(ymin)*.1)
        pad=(ymax-ymin)*.05; ymin-=pad; ymax+=pad
        left,right,top,bottom=72,w-22,28,h-68
        px=lambda xx:left+(xx-xmin)/(xmax-xmin)*(right-left)
        py=lambda yy:bottom-(yy-ymin)/(ymax-ymin)*(bottom-top)
        for i in range(6):
            xx=xmin+(xmax-xmin)*i/5; yy=ymin+(ymax-ymin)*i/5
            c.create_line(left,py(yy),right,py(yy),fill="#e3eaf0")
            c.create_text(left-7,py(yy),anchor="e",text=f"{yy:.4g}",fill=INK,font=("Segoe UI",9))
            c.create_text(px(xx),bottom+14,text=f"{xx:.4g}",fill=INK,font=("Segoe UI",9))
        c.create_line(left,top,left,bottom,right,bottom,fill=INK,width=1)
        c.create_text(left,12,text=ylabel,anchor="w",fill=INK,font=("Segoe UI",9,"bold"))
        c.create_text((left+right)/2,bottom+33,text=xlabel,fill=INK,font=("Segoe UI",9))
        lx=left
        for j,(label,y) in enumerate(ys):
            col=COLORS[j%len(COLORS)]
            prev=None
            for xx,yy in zip(x,y):
                if not np.isfinite(yy): prev=None; continue
                p=(px(xx),py(yy))
                if prev: c.create_line(*prev,*p,fill=col,width=2)
                prev=p
            if lx+len(label)*7+25<right:
                c.create_line(lx,bottom+52,lx+14,bottom+52,fill=col,width=3)
                c.create_text(lx+18,bottom+52,text=label,anchor="w",fill=INK,font=("Segoe UI",9))
                lx+=len(label)*7+35

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"CSTR Designer {__version__}")
        self.window_icon_applied=False
        icon=Path(__file__).resolve().parents[1]/"build-assets"/"cstr.ico"
        if sys.platform=="win32" and icon.is_file():
            # Apply to this window AND as the default for child dialogs.
            # PyInstaller bundles the same ICO used by Explorer and the installer.
            self.iconbitmap(str(icon))
            self.iconbitmap(default=str(icon))
            self.window_icon_applied=True
        self.geometry("1120x780"); self.minsize(860,650)
        self.configure(bg=BG)
        style=ttk.Style(self)
        if "vista" in style.theme_names(): style.theme_use("vista")
        else: style.theme_use("clam")
        style.configure(".",font=("Segoe UI",10))
        style.configure("TNotebook.Tab",padding=(14,9))
        style.configure("Title.TLabel",font=("Segoe UI",16,"bold"),foreground=INK)
        style.configure("Hint.TLabel",foreground="#5c7184",font=("Segoe UI",9))
        style.configure("Primary.TButton",font=("Segoe UI",10,"bold"),padding=(12,6))
        style.configure("Treeview",rowheight=28)
        style.configure("Treeview.Heading",font=("Segoe UI",10,"bold"))
        self.case=get_example(); self.results=[]; self.solved_case=None; self.chart_export=None
        self.active_benchmark=None; self.solved_benchmark=None; self.loading_case=False
        self.vars={}; self.inputs={}; self.executor=ThreadPoolExecutor(max_workers=1); self.running=False
        self.protocol("WM_DELETE_WINDOW",self.close)
        self.make_menu(); self.make_header()
        self.notebook=ttk.Notebook(self,padding=4)
        self.notebook.pack(fill="both",expand=True,padx=16,pady=(8,6))
        self.pages=[]
        for name in ("1  Setup","2  Components","3  Reactions","4  Results","5  Analysis"):
            p=ttk.Frame(self.notebook,padding=18); self.notebook.add(p,text=name); self.pages.append(p)
        self.setup_page(); self.component_page(); self.reaction_page(); self.result_page(); self.analysis_page()
        footer=ttk.Frame(self,padding=(16,5,16,10)); footer.pack(fill="x")
        self.status=tk.StringVar(value="Ready — example loaded.")
        ttk.Label(footer,textvariable=self.status,style="Hint.TLabel").pack(side="left",fill="x",expand=True)
        self.progress=ttk.Progressbar(footer,mode="indeterminate",length=120)
        self.solve_button=ttk.Button(footer,text="Solve reactor",style="Primary.TButton",command=self.solve)
        self.solve_button.pack(side="right",padx=(8,0))
        self.load_case(self.case,DEFAULT_EXAMPLE)

    def close(self):
        if self.running and not messagebox.askyesno("Calculation running","Close the application? The calculation will stop when its current task completes.",parent=self): return
        self.executor.shutdown(wait=False,cancel_futures=True); self.destroy()

    def make_menu(self):
        menu=tk.Menu(self); file=tk.Menu(menu,tearoff=False)
        file.add_command(label="New example",command=self.load_example); file.add_command(label="Open project…",command=self.open_project)
        file.add_command(label="Save project…",command=self.save_project)
        file.add_separator(); file.add_command(label="Export calculation report…",command=self.export_report); file.add_command(label="Exit",command=self.close)
        menu.add_cascade(label="File",menu=file)
        from .advanced import add_tools
        tools= tk.Menu(menu,tearoff=False); add_tools(self,tools); menu.add_cascade(label="Tools",menu=tools)
        helpmenu=tk.Menu(menu,tearoff=False); helpmenu.add_command(label="Quick start",command=self.help)
        helpmenu.add_command(label="About and limitations",command=lambda:messagebox.showinfo("CSTR Designer",f"Version {__version__}\nPublisher: Fritz Wolfram\nPreliminary single-phase ideal CSTR modeling.\nNot a mechanical design or process safety tool.\nRead the included README for methods and assumptions.",parent=self))
        menu.add_cascade(label="Help",menu=helpmenu); self.config(menu=menu)

    def make_header(self):
        top=tk.Frame(self,bg="#18384f",padx=20,pady=15); top.pack(fill="x")
        tk.Label(top,text="CSTR Designer",bg="#18384f",fg="white",font=("Segoe UI",22,"bold")).pack(anchor="w")
        tk.Label(top,text="Continuous stirred-tank reactor design and simulation",bg="#18384f",fg="#c6dce8",font=("Segoe UI",10)).pack(anchor="w")
        ttk.Frame(self).pack()

    def heading(self,p,text,description):
        ttk.Label(p,text=text,style="Title.TLabel").pack(anchor="w")
        ttk.Label(p,text=description,style="Hint.TLabel",wraplength=800).pack(anchor="w",pady=(4,14))

    def field(self,parent,row,key,label,default,hint="",options=None):
        ttk.Label(parent,text=label).grid(row=row,column=0,sticky="w",pady=4,padx=(0,10))
        var=tk.StringVar(value=str(default)); self.vars[key]=var
        if options:
            entry=ttk.Combobox(parent,values=options,textvariable=var,state="readonly",width=21)
            entry.bind("<<ComboboxSelected>>",lambda _:self.refresh_states())
        else: entry=ttk.Entry(parent,textvariable=var,width=24)
        entry.grid(row=row,column=1,sticky="ew",pady=4)
        self.inputs[key]=entry
        if hint: ttk.Label(parent,text=hint,style="Hint.TLabel",wraplength=230).grid(row=row,column=2,sticky="w",padx=(10,0))
        parent.columnconfigure(1,weight=1)
        var.trace_add("write",lambda *_:self.mark_dirty())
        return entry

    def setup_page(self):
        p=self.pages[0]
        self.heading(p,"Set your design objective","Start with an example, choose what you want to calculate, then review the feed and reaction tabs.")
        ex=ttk.LabelFrame(p,text="Load a worked example",padding=10); ex.pack(fill="x",pady=(0,10))
        self.example_var=tk.StringVar(value=DEFAULT_EXAMPLE)
        ttk.Combobox(ex,textvariable=self.example_var,values=ALL_EXAMPLES,state="readonly",width=46).pack(side="left",padx=(0,8))
        ttk.Button(ex,text="Load example",command=self.load_example).pack(side="left")
        self.benchmark_info=ttk.Label(p,text="",style="Hint.TLabel",wraplength=860,justify="left")
        self.benchmark_info.pack(anchor="w",pady=(0,7))
        grid=ttk.Frame(p); grid.pack(fill="x"); grid.columnconfigure((0,1),weight=1)
        a=ttk.LabelFrame(grid,text="Calculation",padding=10); a.grid(row=0,column=0,sticky="nsew",padx=(0,6))
        b=ttk.LabelFrame(grid,text="Operating conditions",padding=10); b.grid(row=0,column=1,sticky="nsew",padx=(6,0))
        self.field(a,0,"mode","Calculation mode","Design",options=("Design","Rating"))
        self.field(a,1,"target_species","Track species","A",options=("A","B"))
        self.field(a,2,"conversion","Target conversion (%)",80,"Design only")
        self.field(a,3,"volume","Reactor volume (L)",4,"Rating only")
        self.field(a,4,"vmax","Maximum volume (L)",1e7,"Numerical search bound")
        self.field(b,0,"phase","Fluid model","Liquid",options=("Liquid","Ideal gas",*EOS_NAMES))
        self.field(b,1,"flow","Liquid feed flow (L/s)",1,"Constant volumetric flow")
        self.field(b,2,"pressure","Pressure (bar abs)",1,"Gas only")
        self.field(b,3,"tin","Feed temperature (K)",298.15)
        self.field(b,4,"thermal","Thermal mode","Isothermal",options=("Isothermal","Adiabatic","Jacketed"))
        self.field(b,5,"temperature","Reactor temperature (K)",298.15,"Isothermal only")
        self.field(b,6,"jacket","Jacket temperature (K)",298.15,"Fixed utility temperature")
        self.field(b,7,"ua","Heat transfer UA (W/K)",0,"Jacketed only")
        adv=ttk.LabelFrame(p,text="Solver limits — leave defaults unless needed",padding=10); adv.pack(fill="x",pady=(10,0))
        self.field(adv,0,"tmin","Minimum temperature (K)",200)
        self.field(adv,1,"tmax","Maximum temperature (K)",1500,"Not a safety limit")
        ttk.Label(p,text="Design computes the volume for a target conversion. Rating computes the outlet state at a specified volume.",style="Hint.TLabel",wraplength=780).pack(anchor="w",pady=(8,0))

    def table(self,parent,columns,height=8):
        frame=ttk.Frame(parent); frame.pack(fill="both",expand=True)
        tree=ttk.Treeview(frame,columns=[k for k,_,_ in columns],show="headings",height=height,selectmode="browse")
        for key,label,width in columns:
            tree.heading(key,text=label); tree.column(key,width=width,minwidth=70,anchor="w")
        vs=ttk.Scrollbar(frame,orient="vertical",command=tree.yview); hs=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview)
        tree.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
        tree.grid(row=0,column=0,sticky="nsew"); vs.grid(row=0,column=1,sticky="ns"); hs.grid(row=1,column=0,sticky="ew")
        frame.rowconfigure(0,weight=1); frame.columnconfigure(0,weight=1)
        return tree

    def component_page(self):
        p=self.pages[1]; self.heading(p,"Feed and chemical species","Add every reactant, product and inert. Enter zero feed for products absent from the inlet.")
        self.species_tree=self.table(p,[("name","Species",140),("feed","Inlet (mol/s)",140),("cp","Cp (J/mol K)",160),("h","Reference H (kJ/mol)",200),("tc","Tc (K)",100),("pc","Pc (bar)",100),("omega","Acentric factor",110)])
        box=ttk.Frame(p); box.pack(fill="x",pady=10)
        ttk.Button(box,text="Add species",command=lambda:self.edit_species(None)).pack(side="left")
        ttk.Button(box,text="Edit selected",command=lambda:self.selected_edit("species")).pack(side="left",padx=5)
        ttk.Button(box,text="Remove",command=lambda:self.remove("species")).pack(side="left")
        self.species_tree.bind("<Double-1>",lambda _:self.selected_edit("species"))
        ttk.Label(p,text="For energy balances, use consistent species reference enthalpies (normally standard formation enthalpies at 298.15 K) and positive constant molar heat capacities. All-zero enthalpies imply zero reference reaction heat. For cubic gas models enter critical temperature, pressure and acentric factor for every species.",style="Hint.TLabel",wraplength=800).pack(anchor="w")

    def reaction_page(self):
        p=self.pages[2]; self.heading(p,"Define your reaction network","Power-law kinetics with forward and optional reverse rates. Use multiple reactions for series and parallel chemistry.")
        self.rx_tree=self.table(p,[("name","Reaction",130),("stoich","Stoichiometry",210),("k","Forward k",95),("ea","Ea (kJ/mol)",100),("tref","Tref (K)",85),("kr","Reverse k",100)])
        box=ttk.Frame(p); box.pack(fill="x",pady=10)
        ttk.Button(box,text="Add reaction",command=lambda:self.edit_reaction(None)).pack(side="left")
        ttk.Button(box,text="Edit selected",command=lambda:self.selected_edit("reaction")).pack(side="left",padx=5)
        ttk.Button(box,text="Remove",command=lambda:self.remove("reaction")).pack(side="left")
        self.rx_tree.bind("<Double-1>",lambda _:self.selected_edit("reaction"))
        ttk.Label(p,text="Example: A: -1; B: 1 represents A → B. For 2 A → B use A: -2; B: 1. Blank orders use stoichiometric exponents. Apparent zero-order consumed species must remain in excess; startup is disabled for these cases. Rates use mol/L and mol/(L·s). Enter k in units consistent with your order.",style="Hint.TLabel",wraplength=800).pack(anchor="w")

    def result_page(self):
        p=self.pages[3]; self.heading(p,"Steady-state results","Review the calculated reactor conditions, outlet composition and conservation residual.")
        bar=ttk.Frame(p); bar.pack(fill="x",pady=(0,8))
        ttk.Label(bar,text="Candidate solution").pack(side="left")
        self.branch=tk.StringVar()
        self.branch_box=ttk.Combobox(bar,textvariable=self.branch,state="readonly",width=44)
        self.branch_box.pack(side="left",padx=10); self.branch_box.bind("<<ComboboxSelected>>",lambda _:self.display_result())
        ttk.Button(bar,text="Export report…",command=self.export_report).pack(side="right")
        self.summary=ttk.Label(p,text="No results yet. Click Solve reactor.",font=("Segoe UI",12),wraplength=800,justify="left")
        self.summary.pack(anchor="w",pady=(0,12))
        self.out_tree=self.table(p,[("species","Species",130),("in","Inlet (mol/s)",125),("out","Outlet (mol/s)",125),("conc","Outlet (mol/L)",145),("net","Net (mol/s)",120),("y","Mole fraction",110)],height=7)
        self.rate_label=ttk.Label(p,text="",wraplength=800,justify="left"); self.rate_label.pack(anchor="w",pady=(10,0))
        self.warning=ttk.Label(p,text="Steady-state candidates are not a guarantee of uniqueness or dynamic stability.",style="Hint.TLabel",wraplength=800)
        self.warning.pack(anchor="w",pady=(5,0))
        self.benchmark_result=ttk.Label(p,text="",style="Hint.TLabel",wraplength=860,justify="left")
        self.benchmark_result.pack(anchor="w",pady=(5,0))

    def analysis_page(self):
        p=self.pages[4]; self.heading(p,"Explore reactor behavior","Use the selected steady-state volume to simulate liquid startup or map the effect of volume.")
        controls=ttk.Frame(p); controls.pack(fill="x",pady=(0,8))
        self.duration=tk.StringVar(value="30")
        ttk.Label(controls,text="Startup duration (s)").pack(side="left")
        ttk.Entry(controls,textvariable=self.duration,width=9).pack(side="left",padx=5)
        ttk.Button(controls,text="Simulate startup",command=self.startup).pack(side="left",padx=4)
        ttk.Button(controls,text="Volume sweep",command=self.sweep).pack(side="left",padx=4)
        ttk.Button(controls,text="Export CSV…",command=self.export_chart).pack(side="right")
        self.analysis_var=tk.StringVar(value="Run a steady-state calculation first.")
        ttk.Label(p,textvariable=self.analysis_var,style="Hint.TLabel",wraplength=800).pack(anchor="w",pady=(0,8))
        self.temp_toggle=tk.StringVar(value="Concentrations")
        self.plot_choice=ttk.Combobox(p,textvariable=self.temp_toggle,values=("Concentrations","Temperature"),state="disabled",width=18)
        self.plot_choice.pack(anchor="w",pady=(0,5)); self.plot_choice.bind("<<ComboboxSelected>>",lambda _:self.show_chart())
        self.plot=Plot(p); self.plot.pack(fill="both",expand=True)

    def mark_dirty(self):
        if self.loading_case: return
        if self.active_benchmark:
            self.active_benchmark=None
            self.benchmark_info.configure(text="Inputs modified — the original published comparison no longer applies.")
        if hasattr(self,"status") and self.results:
            self.status.set("Inputs changed — results still show the last solved case. Solve again to update.")

    def refresh_states(self):
        if not all(k in self.inputs for k in ("phase","thermal","mode","jacket","ua","temperature","flow","pressure","volume","conversion")): return
        phase=self.vars["phase"].get(); thermal=self.vars["thermal"].get(); mode=self.vars["mode"].get()
        for key,enabled in {"flow":phase=="Liquid","pressure":phase!="Liquid","jacket":thermal=="Jacketed","ua":thermal=="Jacketed","temperature":thermal=="Isothermal","volume":mode=="Rating","conversion":mode=="Design"}.items():
            self.inputs[key].configure(state="normal" if enabled else "disabled")

    def refresh_tables(self):
        for t in (self.species_tree,self.rx_tree):
            for item in t.get_children(): t.delete(item)
        for i,s in enumerate(self.case.species):
            self.species_tree.insert("", "end",iid=str(i),values=(s.name,fmt(s.feed),fmt(s.cp),fmt(s.href),fmt(s.tc),fmt(s.pc),fmt(s.omega)))
        for i,r in enumerate(self.case.reactions):
            self.rx_tree.insert("", "end",iid=str(i),values=(r.name,pairs(r.stoich),fmt(r.k),fmt(r.ea),fmt(r.tref),fmt(r.kr)))
        names=[s.name for s in self.case.species]; self.inputs["target_species"].configure(values=names)
        if self.vars["target_species"].get() not in names and names: self.vars["target_species"].set(names[0])

    def load_case(self,c,benchmark=None):
        self.loading_case=True
        self.case=deepcopy(c); self.results=[]; self.solved_case=None; self.solved_benchmark=None
        for k,v in self.vars.items():
            value=getattr(c,k); v.set(f"{value*100:.12g}" if k=="conversion" else (f"{value:.12g}" if isinstance(value,(float,int)) else value))
        self.refresh_tables(); self.refresh_states()
        self.loading_case=False
        self.active_benchmark=benchmark if benchmark in BENCHMARKS else None
        self.benchmark_info.configure(text=self.reference_text(self.active_benchmark))
        self.benchmark_result.configure(text="")
        self.branch_box.configure(values=()); self.branch.set("")
        self.summary.configure(text="No results yet. Click Solve reactor.")
        for i in self.out_tree.get_children(): self.out_tree.delete(i)
        self.rate_label.configure(text=""); self.chart_export=None; self.plot.clear()
        self.analysis_var.set("Run a steady-state calculation first."); self.plot_choice.configure(state="disabled")
        self.notebook.select(0); self.status.set("Ready — review the setup and solve.")

    def load_example(self):
        if self.running: return
        if messagebox.askyesno("Load example","Replace the current inputs with this example?",parent=self):
            self.load_case(get_example(self.example_var.get()), self.example_var.get())

    def reference_text(self,benchmark):
        if benchmark not in BENCHMARKS: return ""
        ref,answer=BENCHMARKS[benchmark]
        return f"Published benchmark — {FOGLER}, {ref}. Expected: {answer}"
    
    def current_case(self):
        c=deepcopy(self.case)
        for k,v in self.vars.items():
            text=v.get().strip()
            if k in ("phase","thermal","mode","target_species"): setattr(c,k,text)
            elif str(self.inputs[k].cget("state"))=="disabled":
                continue
            else:
                try: setattr(c,k,float(text)/(100 if k=="conversion" else 1))
                except ValueError: raise ValueError(f"Enter a valid number for {k.replace('_',' ')}.")
        return c

    def selected_edit(self,kind):
        if self.running: return
        tree=self.species_tree if kind=="species" else self.rx_tree; sel=tree.selection()
        if not sel: messagebox.showinfo("Select a row","Select an item in the table first.",parent=self); return
        (self.edit_species if kind=="species" else self.edit_reaction)(int(sel[0]))

    def edit_species(self,i):
        if self.running: return
        s=Species("") if i is None else self.case.species[i]
        fields=[("name","Name",s.name,"Unique identifier, e.g. A or Water"),("feed","Inlet (mol/s)",s.feed,"Zero for species absent in feed"),("cp","Cp (J/mol K)",s.cp,"Constant molar heat capacity"),("href","Reference H (kJ/mol)",s.href,"Consistent reference enthalpy at 298.15 K"),("tc","Critical T (K)",s.tc,"Required for cubic gas models"),("pc","Critical P (bar)",s.pc,"Required for cubic gas models"),("omega","Acentric factor",s.omega,"Required for cubic gas models")]
        def save(d):
            n=d["name"]
            if not n or ":" in n or ";" in n or any(x.name==n for j,x in enumerate(self.case.species) if j!=i): raise ValueError("Use a unique name without ':' or ';'.")
            new=Species(n,float(d["feed"]),float(d["cp"]),float(d["href"]),float(d["tc"]),float(d["pc"]),float(d["omega"]))
            if not all(math.isfinite(x) for x in (new.feed,new.cp,new.href,new.tc,new.pc,new.omega)) or new.feed<0 or new.cp<=0 or min(new.tc,new.pc)<0: raise ValueError("Feed must be nonnegative and Cp positive.")
            if i is None: self.case.species.append(new)
            else:
                self.case.species[i]=new
                if s.name!=n:
                    for r in self.case.reactions:
                        for dic in (r.stoich,r.orders,r.reverse_orders):
                            if dic is not None and s.name in dic: dic[n]=dic.pop(s.name)
                    if self.vars["target_species"].get()==s.name: self.vars["target_species"].set(n)
            self.refresh_tables(); self.mark_dirty()
        Editor(self,"Species properties",fields,save)

    def edit_reaction(self,i):
        if self.running: return
        r=Reaction("",{},1) if i is None else self.case.reactions[i]
        fields=[("name","Reaction name",r.name,"Descriptive label"),("stoich","Stoichiometry",pairs(r.stoich),"A: -1; B: 1 (reactants negative)"),("k","Forward k at Tref",r.k,"Units based on mol/L and mol/(L·s)"),("ea","Forward Ea (kJ/mol)",r.ea,"0 for temperature-independent rate"),("tref","Reference T (K)",r.tref,"Temperature at which k is specified"),("orders","Forward orders",pairs(r.orders),"Blank = reactant coefficients; e.g. A: 1"),("kr","Reverse k at Tref",r.kr,"0 for irreversible reaction"),("ear","Reverse Ea (kJ/mol)",r.ear,"0 for temperature-independent rate"),("reverse_orders","Reverse orders",pairs(r.reverse_orders),"Blank = product coefficients")]
        def save(d):
            new=Reaction(d["name"] or "Reaction",parse_pairs(d["stoich"]),float(d["k"]),float(d["ea"]),float(d["tref"]),parse_pairs(d["orders"],True),float(d["kr"]),float(d["ear"]),parse_pairs(d["reverse_orders"],True))
            known={s.name for s in self.case.species}
            for dic in (new.stoich,new.orders or {},new.reverse_orders or {}):
                if not set(dic)<=known: raise ValueError("Every species in the reaction must be on the Components tab.")
                if not all(math.isfinite(v) for v in dic.values()): raise ValueError("Coefficients must be finite.")
            if not any(v<0 for v in new.stoich.values()) or not any(v>0 for v in new.stoich.values()): raise ValueError("Enter both a reactant and a product.")
            if not all(math.isfinite(x) for x in (new.k,new.ea,new.tref,new.kr,new.ear)) or min(new.k,new.ea,new.kr,new.ear)<0 or new.tref<=0: raise ValueError("Rate data must be nonnegative and reference T positive.")
            if i is None: self.case.reactions.append(new)
            else: self.case.reactions[i]=new
            self.refresh_tables(); self.mark_dirty()
        Editor(self,"Reaction kinetics",fields,save)

    def remove(self,kind):
        if self.running: return
        tree=self.species_tree if kind=="species" else self.rx_tree; sel=tree.selection()
        if not sel: return
        i=int(sel[0])
        if kind=="species":
            n=self.case.species[i].name
            if any(n in dic for r in self.case.reactions for dic in (r.stoich,r.orders or {},r.reverse_orders or {})):
                messagebox.showerror("Species in use","Remove references to this species from the reactions first.",parent=self); return
            del self.case.species[i]
        else: del self.case.reactions[i]
        self.refresh_tables(); self.mark_dirty()

    def run(self,work,done,label):
        if self.running: return
        self.running=True; self.solve_button.configure(state="disabled")
        self.progress.pack(side="right"); self.progress.start(10); self.status.set(label)
        future=self.executor.submit(work)
        def poll():
            if not future.done(): self.after(80,poll); return
            self.running=False; self.progress.stop(); self.progress.pack_forget(); self.solve_button.configure(state="normal")
            try: done(future.result()); self.status.set("Calculation complete.")
            except Exception as e:
                self.status.set("Calculation failed — review inputs; previous results may remain.")
                messagebox.showerror("Calculation unsuccessful",str(e),parent=self)
        self.after(80,poll)

    def solve(self):
        if self.running: return
        try: c=self.current_case(); m=Model(c)
        except Exception as e: messagebox.showerror("Check setup",str(e),parent=self); return
        benchmark=self.active_benchmark
        def done(rs):
            self.solved_case=c; self.results=rs; self.solved_benchmark=benchmark
            self.benchmark_result.configure(text=self.reference_text(benchmark))
            self.branch_box.configure(values=[f"{i+1}. {r.temperature:.3f} K  |  {r.volume:.6g} L" for i,r in enumerate(rs)])
            self.branch_box.current(0); self.display_result()
            self.chart_export=None; self.plot.clear(); self.analysis_var.set("Select an analysis above."); self.plot_choice.configure(state="disabled")
            self.notebook.select(3)
        self.run(m.solve,done,"Solving coupled balances…")

    def result(self):
        if not self.results: raise ValueError("Solve the reactor first.")
        return self.results[max(0,self.branch_box.current())]

    def display_result(self):
        r=self.result(); case=self.solved_case
        conv=fmt(r.conversion*100 if r.conversion is not None else None)
        self.summary.configure(text=f"Volume: {r.volume:,.6g} L ({r.volume/1000:,.6g} m³)     Temperature: {r.temperature:.4f} K\nConversion of {case.target_species}: {conv}%     Space time (inlet basis): {r.space_time:.6g} s\nHeat duty: {r.heat_kw:+.6g} kW (positive = heating)     Outlet flow: {r.outlet_flow:.6g} L/s")
        for row in self.out_tree.get_children(): self.out_tree.delete(row)
        for i,s in enumerate(case.species):
            f=r.flows[i]
            self.out_tree.insert("","end",values=(s.name,fmt(s.feed),fmt(f),fmt(r.concentrations[i]),fmt(f-s.feed),fmt(f/sum(r.flows))))
        rates="     ".join(f"{rx.name}: {val:.5g}" for rx,val in zip(case.reactions,r.rates))
        extra=""
        if case.phase in EOS_NAMES:
            g=gas_state(case.phase,r.temperature,case.pressure,r.flows,case.species)
            extra=f"\nVapor-root Z: {g.z:.6g}; H departure: {g.h_departure:.6g} J/mol; admissible roots: {len(g.roots)} (phase stability not checked)"
        self.rate_label.configure(text=f"Net rates (mol/L/s): {rates}\nMaximum scaled balance residual: {r.residual:.3g}"+extra)
        self.warning.configure(text=f"{len(self.results)} candidate(s) found. Search is not exhaustive; dynamic stability is not established. Verify stoichiometry, property data, model assumptions and units.")

    def startup(self):
        if self.running: return
        try:
            r=self.result(); c=deepcopy(self.solved_case); m=Model(c); duration=float(self.duration.get())
        except Exception as e: messagebox.showerror("Check analysis",str(e),parent=self); return
        def done(data):
            t,y,temp,stop=data
            self.chart_export=("startup",t,[(s.name,y[:,i]) for i,s in enumerate(c.species)],temp)
            self.analysis_var.set("Tank starts filled with feed composition; initial T = inlet T (or isothermal setpoint)."+(" Integration stopped at a temperature search limit." if stop else ""))
            self.plot_choice.configure(state="readonly"); self.temp_toggle.set("Concentrations"); self.show_chart()
        self.run(lambda:m.startup(r.volume,duration),done,"Integrating liquid startup…")

    def sweep(self):
        if self.running: return
        try: r=self.result(); c=deepcopy(self.solved_case)
        except Exception as e: messagebox.showerror("Check analysis",str(e),parent=self); return
        def work():
            volumes=np.geomspace(max(r.volume*.1,1e-9),min(r.volume*10,c.vmax),30)
            results=[]; prev=r.temperature
            for v in volumes:
                try:
                    candidates=Model(replace(c,mode="Rating",volume=float(v))).solve(multistart=c.thermal!="Isothermal")
                    selected=min(candidates,key=lambda x:abs(x.temperature-prev))
                    results.append((selected.conversion*100 if selected.conversion is not None else np.nan,selected.temperature))
                    prev=selected.temperature
                except ValueError: results.append((np.nan,np.nan))
            return volumes,np.array(results)
        def done(data):
            x,y=data; self.chart_export=("sweep",x,[(f"{c.target_species} conversion (%)",y[:,0])],y[:,1])
            self.analysis_var.set("Volume sweep: nearest-temperature candidate tracked; gaps are failed solves. Branches can be missed or jump. Not a stability map.")
            self.plot_choice.configure(state="readonly",values=("Conversion","Temperature")); self.temp_toggle.set("Conversion"); self.show_chart()
        self.run(work,done,"Calculating volume sensitivity…")

    def show_chart(self):
        if self.chart_export is None: return
        kind,x,ys,t=self.chart_export
        self.plot_choice.configure(values=("Concentrations","Temperature") if kind=="startup" else ("Conversion","Temperature"))
        xlabel="Time (s)" if kind=="startup" else "Reactor volume (L)"
        if self.temp_toggle.get()=="Temperature": self.plot.set_data(x,[("Temperature",t)],xlabel,"Temperature (K)")
        else: self.plot.set_data(x,ys,xlabel,"Concentration (mol/L)" if kind=="startup" else "Conversion (%)")

    def open_project(self):
        if self.running: return
        path=filedialog.askopenfilename(parent=self,filetypes=[("CSTR project","*.json"),("All files","*.*")])
        if not path: return
        try:
            with open(path,encoding="utf-8") as f: c=Case.from_dict(json.load(f))
            Model(c); self.load_case(c)
        except Exception as e: messagebox.showerror("Cannot open project",str(e),parent=self)

    def save_project(self):
        try: data=self.current_case().to_dict()
        except Exception as e: messagebox.showerror("Cannot save project",str(e),parent=self); return
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".json",filetypes=[("CSTR project","*.json")])
        if not path: return
        try:
            with open(path,"w",encoding="utf-8") as f: json.dump(data,f,indent=2,allow_nan=False)
            self.status.set("Project saved.")
        except Exception as e: messagebox.showerror("Save failed",str(e),parent=self)

    def export_report(self):
        try: r=self.result(); c=self.solved_case
        except Exception as e: messagebox.showerror("No results",str(e),parent=self); return
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".txt",filetypes=[("Text calculation report","*.txt")])
        if not path: return
        lines=[f"CSTR Designer {__version__} — calculation report","PRELIMINARY MODEL — independently verify before engineering use.",self.summary.cget("text"),self.rate_label.cget("text"),self.warning.cget("text"),"", "Outlet species: name, inlet mol/s, outlet mol/s, concentration mol/L"]
        lines.extend(f"{s.name}, {s.feed:.10g}, {r.flows[i]:.10g}, {r.concentrations[i]:.10g}" for i,s in enumerate(c.species))
        if self.solved_benchmark:
            lines.extend(["",self.reference_text(self.solved_benchmark)])
        lines.extend(["","Solved case inputs (JSON)",json.dumps(c.to_dict(),indent=2,ensure_ascii=False),"","Model: ideal mixing, single phase, constant Cp, constant liquid volume flow or selected single-phase gas EOS at fixed pressure; no shaft work.","References: Fogler, Essentials of Chemical Reaction Engineering (2e), chapters 1–6, 8, 11–13; Smith et al., Introduction to Chemical Engineering Thermodynamics (8e), chapters 2–4."])
        try:
            with open(path,"w",encoding="utf-8") as f: f.write("\n".join(lines))
            self.status.set("Report exported.")
        except Exception as e: messagebox.showerror("Export failed",str(e),parent=self)

    def export_chart(self):
        if self.chart_export is None:
            messagebox.showinfo("No analysis","Run startup or a sweep first.",parent=self); return
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".csv",filetypes=[("CSV","*.csv")])
        if not path: return
        kind,x,ys,t=self.chart_export
        try:
            with open(path,"w",newline="",encoding="utf-8") as f:
                w=csv.writer(f); w.writerow(["Time (s)" if kind=="startup" else "Volume (L)"]+[name+(" (mol/L)" if kind=="startup" else "") for name,y in ys]+["Temperature (K)"])
                w.writerows(zip(x,*(y for name,y in ys),t))
            self.status.set("Analysis exported.")
        except Exception as e: messagebox.showerror("Export failed",str(e),parent=self)

    def help(self):
        messagebox.showinfo("Quick start","1. Choose an example on Setup.\n2. Define feed species under Components.\n3. Enter reactions and kinetics under Reactions.\n4. Choose Design (volume for target conversion) or Rating (outlet at a given volume).\n5. Click Solve reactor. Review Results and select a candidate if several were found.\n6. Run startup or a volume sweep under Analysis.\n\nConcentrations are mol/L; temperatures are absolute K. Heat duty > 0 means heating. Always check the assumptions and units.",parent=self)

def main():
    App().mainloop()
