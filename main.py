import sys
from cstr.ui import App

def smoke_test():
    """Exercise the actual GUI and first example before packaging."""
    import time
    from tkinter import messagebox
    def fail(title, message, **kwargs):
        raise RuntimeError(f"{title}: {message}")
    messagebox.showerror=fail
    app=App()
    def solve_gui():
        app.update()
        app.solve()
        deadline=time.monotonic()+25
        while app.running and time.monotonic()<deadline:
            app.update()
            time.sleep(.03)
        return not app.running
    passed=(solve_gui() and len(app.results)==1
            and abs(app.results[0].volume-5538.461538)<1e-3
            and app.solved_benchmark is not None
            and (sys.platform!="win32" or app.window_icon_applied))
    if passed:
        from cstr.benchmarks import F126, get_example
        app.load_case(get_example(F126),F126)
        passed=solve_gui() and len(app.results)==5 and app.solved_benchmark==F126
        if passed:
            app.branch_box.current(4)
            app.display_result()
            passed=abs(app.result().temperature-677)<2
    if passed:
        from cstr.advanced import (network_window, stability_window, eos_window,
                                   rtd_window, tracer_window, optimization_window)
        from cstr.flowsheet_ui import FlowsheetWindow
        app.load_case(get_example("First-order liquid"))
        for factory in (network_window, stability_window, eos_window, rtd_window,
                        tracer_window, optimization_window):
            window=factory(app); window.update_idletasks(); window.destroy()
        sheet=FlowsheetWindow(app)
        sheet.add_branch()
        app.update()
        sheet.solve()
        deadline=time.monotonic()+25
        while app.running and time.monotonic()<deadline:
            app.update()
            time.sleep(.03)
        passed=(not app.running and sheet.result is not None
                and abs(sheet.result.conversion-(1-1/15))<1e-7
                and len(sheet.tree.get_children())==3)
        sheet.destroy()
    app.executor.shutdown(wait=False)
    app.destroy()
    return 0 if passed else 1

if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        sys.exit(smoke_test())
    App().mainloop()
