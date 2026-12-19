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
    app.update()
    app.solve()
    deadline=time.monotonic()+25
    while app.running and time.monotonic()<deadline:
        app.update()
        time.sleep(.03)
    passed=(not app.running and len(app.results)==1 and abs(app.results[0].volume-4)<1e-6)
    app.executor.shutdown(wait=False)
    app.destroy()
    return 0 if passed else 1

if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        sys.exit(smoke_test())
    App().mainloop()
