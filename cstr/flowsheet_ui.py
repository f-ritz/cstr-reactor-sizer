"""Native graphical flowsheet editor for the supported network topology."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import json
from dataclasses import replace
from .flowsheet import Flowsheet
from .network import Bank

class FlowsheetWindow(tk.Toplevel):
    def __init__(self,app):
        super().__init__(app)
        self.app=app
        self.title("CSTR Designer | Flowsheet")
        self.geometry("1120x760"); self.minsize(800,620)
        self.transient(app)
        self.sheet=Flowsheet([Bank((2.,)),Bank((2.,))]); self.selection=(0,0)
        self.result=None; self.result_case=None
        self.recycle=tk.StringVar(value="0"); self.info=tk.StringVar(value="Select a reactor or bank to edit; uses current Setup and chemistry.")
        body=ttk.Frame(self,padding=12);body.pack(fill="both",expand=True)
        ttk.Label(body,text="Reactor flowsheet",style="Title.TLabel").pack(anchor="w")
        ttk.Label(body,text="Build series banks with parallel branches; mixed outlet recycle is optional. Select a reactor to inspect its volume, inlet split and temperature.",style="Hint.TLabel",wraplength=970).pack(anchor="w",pady=(4,10))
        bar=ttk.Frame(body);bar.pack(fill="x",pady=(0,8))
        for label,action in [("Add series bank",self.add_bank),("Add parallel reactor",self.add_branch),("Remove selected",self.remove),("Move bank left",lambda:self.move(-1)),("Move bank right",lambda:self.move(1))]:
            ttk.Button(bar,text=label,command=action).pack(side="left",padx=(0,4))
        io=ttk.Frame(body);io.pack(fill="x",pady=(0,8))
        ttk.Button(io,text="Open flowsheet…",command=self.open).pack(side="left",padx=(0,4))
        ttk.Button(io,text="Save flowsheet…",command=self.save).pack(side="left",padx=(0,4))
        ttk.Button(io,text="Export report…",command=self.export).pack(side="left",padx=(0,12))
        ttk.Label(io,text="Recycle (%)").pack(side="left")
        entry=ttk.Entry(io,textvariable=self.recycle,width=8);entry.pack(side="left",padx=5)
        self.recycle.trace_add("write",lambda *_:self.invalidate())
        ttk.Button(io,text="Solve flowsheet",style="Primary.TButton",command=self.solve).pack(side="right")
        split=ttk.Panedwindow(body,orient="vertical");split.pack(fill="both",expand=True)
        view=ttk.Frame(split);split.add(view,weight=3)
        self.canvas=tk.Canvas(view,bg="#ffffff",height=330,highlightthickness=1,highlightbackground="#c5d4df")
        h=ttk.Scrollbar(view,orient="horizontal",command=self.canvas.xview);v=ttk.Scrollbar(view,orient="vertical",command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=h.set,yscrollcommand=v.set);self.canvas.grid(row=0,column=0,sticky="nsew");h.grid(row=1,column=0,sticky="ew");v.grid(row=0,column=1,sticky="ns")
        view.columnconfigure(0,weight=1);view.rowconfigure(0,weight=1)
        details=ttk.Frame(split);split.add(details,weight=2)
        editor=ttk.LabelFrame(details,text="Selected reactor / bank",padding=8);editor.pack(fill="x",pady=5)
        self.selected_label=tk.StringVar();self.volume=tk.StringVar();self.splits=tk.StringVar();self.temps=tk.StringVar()
        ttk.Label(editor,textvariable=self.selected_label).grid(row=0,column=0,columnspan=6,sticky="w")
        for col,label,var,width in [(0,"Volume (L)",self.volume,12),(2,"Bank splits (comma list)",self.splits,19),(4,"Branch temperatures (K)",self.temps,20)]:
            ttk.Label(editor,text=label).grid(row=1,column=col,sticky="w",padx=(0,5))
            ttk.Entry(editor,textvariable=var,width=width).grid(row=1,column=col+1,sticky="ew",padx=(0,8))
        ttk.Button(editor,text="Apply changes",command=self.apply).grid(row=2,column=5,sticky="e",pady=(5,0))
        editor.columnconfigure(3,weight=1);editor.columnconfigure(5,weight=1)
        cols=("reactor","volume","temp","flow","conversion")
        table=ttk.Frame(details);table.pack(fill="both",expand=True)
        self.tree=ttk.Treeview(table,columns=cols,show="headings",height=5)
        for k,p,w in zip(cols,("Reactor","Volume (L)","Temperature (K)","Outlet mol/s","Local conversion (%)"),(100,110,130,150,160)):
            self.tree.heading(k,text=p);self.tree.column(k,width=w,anchor="w")
        vs=ttk.Scrollbar(table,orient="vertical",command=self.tree.yview);self.tree.configure(yscrollcommand=vs.set)
        self.tree.grid(row=0,column=0,sticky="nsew");vs.grid(row=0,column=1,sticky="ns");table.columnconfigure(0,weight=1);table.rowconfigure(0,weight=1)
        ttk.Label(body,textvariable=self.info,style="Hint.TLabel",wraplength=1000).pack(anchor="w",pady=(5,0))
        self.refresh()
    def invalidate(self):
        self.result=None; self.result_case=None
        if hasattr(self,"tree"):
            for x in self.tree.get_children(): self.tree.delete(x)
            self.info.set("Flowsheet changed — solve to update results.")
        if hasattr(self,"canvas"): self.draw()
    def refresh(self):
        b,i=self.selection; bank=self.sheet.banks[b]
        self.selected_label.set(f"Bank {b+1} · Reactor {i+1} of {len(bank.volumes)}")
        self.volume.set(f"{bank.volumes[i]:g}")
        self.splits.set(", ".join(f"{x:.10g}" for x in bank.splits))
        self.temps.set(", ".join(f"{x:g}" for x in bank.temperatures))
        self.draw()
    def select(self,b,i):
        self.selection=(b,i);self.refresh()
    def draw(self):
        c=self.canvas;c.delete("all")
        rows=max(len(b.volumes) for b in self.sheet.banks)
        mid=max(150,70+(rows-1)*65); bottom=mid+(rows-1)*52+100
        x0=105; stride=215; last=x0+len(self.sheet.banks)*stride+90
        c.configure(scrollregion=(0,0,last+100,bottom+45))
        def line(*points,**kw): c.create_line(*points,fill="#5f768b",width=2,**kw)
        def block(x,y,w,h,text,fill="#e7eef4",outline="#8298a8",tag=None):
            tags=(tag,) if tag else ()
            c.create_rectangle(x-w/2,y-h/2,x+w/2,y+h/2,fill=fill,outline=outline,width=2,tags=tags)
            c.create_text(x,y,text=text,fill="#17374c",font=("Segoe UI",10),tags=tags)
        block(48,mid,76,40,"Fresh feed")
        line(86,mid,x0,mid,arrow="last")
        for b,bank in enumerate(self.sheet.banks):
            start=x0+b*stride; end=start+195; center=start+98
            c.create_text(center,26,text=f"BANK {b+1}",font=("Segoe UI",10,"bold"),fill="#476171")
            yy=[mid+(i-(len(bank.volumes)-1)/2)*106 for i in range(len(bank.volumes))]
            line(start,yy[0],start,yy[-1]);line(end,yy[0],end,yy[-1])
            for i,(y,vol) in enumerate(zip(yy,bank.volumes)):
                frac=bank.splits[i] if bank.splits else 1/len(bank.volumes)
                line(start,y,center-55,y,arrow="last");line(center+55,y,end,y)
                tag=f"r{b}_{i}"
                label=f"R{b+1}.{i+1}\n{vol:g} L · {frac*100:.4g}%"
                if self.result: label+=f"\n{self.result.banks[b][i].temperature:.3f} K"
                selected=(b,i)==self.selection
                block(center,y,110,78,label,"#d5e9ed" if selected else "#e7eef4","#166b80" if selected else "#8298a8",tag)
                c.tag_bind(tag,"<Button-1>",lambda _,b=b,i=i:self.select(b,i))
            line(end,mid,start+stride,mid,arrow="last")
        product_x=x0+len(self.sheet.banks)*stride+42
        block(product_x,mid,80,40,"Product")
        try: recycle=float(self.recycle.get())
        except ValueError: recycle=0
        if recycle>0:
            endpoint=x0+len(self.sheet.banks)*stride-12
            line(endpoint,mid,endpoint,bottom,x0-9,bottom,x0-9,mid,arrow="last",dash=(6,3))
            c.create_text((endpoint+x0)/2,bottom+16,text=f"Recycle {recycle:g}%",fill="#476171")
    def modify(self,banks,selection):
        if self.app.running:return
        try: Flowsheet(banks,self.sheet.recycle).validate()
        except ValueError as e: messagebox.showerror("Check flowsheet",str(e),parent=self);return
        self.sheet.banks=banks;self.selection=selection;self.invalidate();self.refresh()
    def add_bank(self):
        b=self.selection[0]+1;banks=list(self.sheet.banks);banks.insert(b,Bank((2.,)));self.modify(banks,(b,0))
    def add_branch(self):
        b,i=self.selection;banks=list(self.sheet.banks);old=banks[b]
        banks[b]=Bank(old.volumes+(old.volumes[i],))
        self.modify(banks,(b,len(old.volumes)))
        self.info.set("Parallel bank expanded; split fractions reset to equal and branch temperatures to common case settings.")
    def remove(self):
        b,i=self.selection;banks=list(self.sheet.banks);old=banks[b];vol=list(old.volumes);vol.pop(i)
        if vol: banks[b]=Bank(tuple(vol));sel=(b,min(i,len(vol)-1))
        elif len(banks)>1: banks.pop(b);sel=(max(0,b-1),0)
        else: messagebox.showinfo("Keep one reactor","A flowsheet must contain at least one reactor.",parent=self);return
        self.modify(banks,sel)
        self.info.set("Reactor removed; remaining branches in that bank use equal splits and common case temperature.")
    def move(self,step):
        b,i=self.selection;j=b+step
        if not 0<=j<len(self.sheet.banks):return
        banks=list(self.sheet.banks);banks[b],banks[j]=banks[j],banks[b];self.modify(banks,(j,i))
    def apply(self):
        from .advanced import numbers
        b,i=self.selection;banks=list(self.sheet.banks);bank=banks[b];vol=list(bank.volumes)
        try:
            vol[i]=float(self.volume.get()); banks[b]=Bank(tuple(vol),numbers(self.splits.get()),numbers(self.temps.get()))
            Flowsheet(banks,self.sheet.recycle).validate()
        except ValueError as e:messagebox.showerror("Check reactor",str(e),parent=self);return
        self.modify(banks,(b,i))
    def snapshot(self):
        f=Flowsheet(list(self.sheet.banks),float(self.recycle.get())/100).validate()
        c=self.app.current_case();return f,c
    def solve(self):
        if self.app.running:return
        try:f,c=self.snapshot()
        except Exception as e:messagebox.showerror("Check flowsheet",str(e),parent=self);return
        self.info.set("Solving connected material and energy balances…")
        def done(r):
            if not self.winfo_exists():return
            try: same_recycle=f.recycle==float(self.recycle.get())/100
            except ValueError: same_recycle=False
            if f.banks!=self.sheet.banks or not same_recycle:
                self.info.set("Inputs changed during calculation; solve again.");return
            self.result=r;self.result_case=c
            for x in self.tree.get_children():self.tree.delete(x)
            for b,rs in enumerate(r.banks):
                for i,x in enumerate(rs):
                    self.tree.insert("","end",values=(f"R{b+1}.{i+1}",f"{x.volume:.6g}",f"{x.temperature:.6g}",f"{sum(x.flows):.6g}","—" if x.conversion is None else f"{100*x.conversion:.6g}"))
            conv="undefined" if r.conversion is None else f"{100*r.conversion:.5g}%"
            self.info.set(f"Total volume {r.volume:.6g} L · Overall conversion {conv} · Product {r.product.temperature:.6g} K · Heat duty {r.heat_kw:.6g} kW · Recycle residual {r.recycle_residual:.2g}")
            self.draw()
        self.app.run(lambda:f.solve(c),done,"Solving flowsheet…")
    def save(self):
        try:f,c=self.snapshot();data=f.to_dict(c)
        except Exception as e:messagebox.showerror("Check flowsheet",str(e),parent=self);return
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".json",filetypes=[("CSTR flowsheet","*.json")])
        if path:
            try:
                with open(path,"w",encoding="utf-8") as file:json.dump(data,file,indent=2,allow_nan=False)
            except OSError as e:messagebox.showerror("Save failed",str(e),parent=self)
    def open(self):
        if self.app.running:return
        path=filedialog.askopenfilename(parent=self,filetypes=[("CSTR flowsheet","*.json")])
        if not path:return
        try:
            with open(path,encoding="utf-8") as file:f,c=Flowsheet.from_dict(json.load(file))
        except Exception as e:messagebox.showerror("Open failed",str(e),parent=self);return
        self.app.load_case(c);self.sheet=f;self.selection=(0,0);self.recycle.set(f"{100*f.recycle:g}");self.invalidate();self.refresh()
    def export(self):
        if self.result is None:messagebox.showinfo("No results","Solve the flowsheet first.",parent=self);return
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".txt",filetypes=[("Text report","*.txt")])
        if not path:return
        try:
            r=self.result;c=self.result_case
            with open(path,"w",encoding="utf-8") as f:
                f.write("CSTR Designer flowsheet — preliminary model\n"+self.info.get()+"\n\n")
                for b,rs in enumerate(r.banks):
                    for i,x in enumerate(rs):
                        f.write(f"R{b+1}.{i+1}: V={x.volume:.8g} L, T={x.temperature:.8g} K, Q={x.heat_kw:.8g} kW\n")
                        for s,v in zip(c.species,x.flows):f.write(f"  {s.name}: {v:.10g} mol/s\n")
                f.write("\nNet product:\n")
                for s,v in zip(c.species,r.product.flows):f.write(f"  {s.name}: {v:.10g} mol/s\n")
        except OSError as e:messagebox.showerror("Export failed",str(e),parent=self)
