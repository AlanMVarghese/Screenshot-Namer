from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from app.config.settings import Settings, apply_startup, save


def configure(settings: Settings, initial: bool = False) -> bool:
    root = tk.Tk()
    root.title("Screenshot Namer setup" if initial else "Screenshot Namer settings")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    folder_var = tk.StringVar(value=settings.folder)
    enabled_var = tk.BooleanVar(value=settings.enabled)
    startup_var = tk.BooleanVar(value=settings.launch_at_login)
    ttk.Label(root, text="Screenshot folder").grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")
    ttk.Entry(root, textvariable=folder_var, width=48).grid(row=1, column=0, padx=12, sticky="ew")
    def browse():
        selected = filedialog.askdirectory(initialdir=folder_var.get() or str(Path.home() / "Pictures"))
        if selected:
            folder_var.set(selected)
    ttk.Button(root, text="Choose folder…", command=browse).grid(row=1, column=1, padx=(0, 12))
    ttk.Checkbutton(root, text="Automatically rename new screenshots", variable=enabled_var).grid(row=2, column=0, padx=12, pady=8, sticky="w")
    ttk.Checkbutton(root, text="Start automatically at Windows sign-in", variable=startup_var).grid(row=3, column=0, padx=12, pady=4, sticky="w")
    accepted = False
    def save_and_close():
        nonlocal accepted
        folder = folder_var.get().strip()
        if not folder or not Path(folder).is_dir():
            messagebox.showerror("Choose a folder", "Select an existing screenshot folder.", parent=root)
            return
        settings.folder = folder
        settings.enabled = enabled_var.get()
        settings.launch_at_login = startup_var.get()
        settings.configured = True
        save(settings)
        try:
            apply_startup(settings.launch_at_login)
        except OSError as exc:
            messagebox.showwarning("Startup setting", str(exc), parent=root)
        accepted = True
        root.destroy()
    ttk.Button(root, text="Save", command=save_and_close).grid(row=4, column=0, padx=12, pady=12, sticky="e")
    ttk.Button(root, text="Cancel", command=root.destroy).grid(row=4, column=1, padx=12, pady=12, sticky="e")
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
    return accepted
