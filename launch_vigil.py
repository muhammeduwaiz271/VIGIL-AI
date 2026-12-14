"""Lightweight splash before loading the monitoring libraries."""
import os
import sys
import time
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
from identity import mark,icon,ROOT


def main():
    start = time.perf_counter()
    root = tk.Tk()
    root.withdraw()
    splash = tk.Toplevel(root,bg="#080808")
    splash.overrideredirect(True)
    splash.geometry(f"440x252+{(root.winfo_screenwidth()-440)//2}+{(root.winfo_screenheight()-252)//2}")
    mark(splash,86).pack(pady=(25,4))
    tk.Label(splash,text="VIGIL AI",font=("Segoe UI",23,"bold"),bg="#080808",fg="white").pack()
    tk.Label(splash,text="See beyond. React sooner.",font=("Segoe UI",12),bg="#080808",fg="#c0c0c0").pack()
    tk.Label(splash,text="PERCEIVE.    PREDICT.    PROTECT.",font=("Segoe UI",9),bg="#080808",fg="#ffb547").pack(pady=12)
    splash.update()
    try:
        icon(root)
        os.environ.setdefault("MPLCONFIGDIR",str(Path(os.environ["LOCALAPPDATA"])/"VigilAI"/"fonts"))
        from dashboard import Dashboard
        splash.destroy()
        if "--check" in sys.argv:
            from tempfile import TemporaryDirectory
            temp = TemporaryDirectory()
            from unittest.mock import patch
            from sos import Vault
            vault_patch = patch("sos_ui.Vault",return_value=Vault(Path(temp.name)/"test.dat"))
            vault_patch.start()
        app = Dashboard(root)
        root.deiconify()
        if "--check" in sys.argv:
            from verify_portable import run
            run(root,app,start)
        else:
            from preferences import welcome
            welcome(app)
            root.mainloop()
    except Exception as exc:
        if "--check" in sys.argv:
            raise
        messagebox.showerror("VIGIL AI",f"Startup failed ({type(exc).__name__}). Keep the entire folder together. Check the runtime and camera permissions. See USER_GUIDE.md.",parent=root)
        raise


if __name__=="__main__":
    main()
