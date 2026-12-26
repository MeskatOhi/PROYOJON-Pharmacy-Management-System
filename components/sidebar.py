"""Shared navigation used by application screens."""

import tkinter as tk
from tkinter import messagebox
from tkinter import ttk


MENU_ITEMS = ("Dashboard", "Medicines", "Inventory", "Sales", "Customers", "Purchases", "Reports", "Expenses", "Settings")


def add_sidebar(root, parent, active=None):
    sidebar = tk.Frame(parent, bg="white", width=220)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)
    tk.Label(sidebar, text="PROYOJON", font=("Arial", 21, "bold"), fg="#2563EB", bg="white").pack(pady=(28, 30))

    def navigate(name):
        if name == "Dashboard":
            from screens.dashboard import show_dashboard
            show_dashboard(root)
            return
        files = {"Medicines": "medicines", "Inventory": "inventory", "Sales": "sales", "Customers": "customers", "Purchases": "purchases", "Reports": "reports", "Expenses": "expenses", "Settings": "settings"}
        try:
            module = __import__(f"screens.{files[name]}", fromlist=["show_screen"])
            module.show_screen(root)
        except (ImportError, AttributeError) as error:
            messagebox.showerror("Screen unavailable", f"Could not open {name}.\n\n{error}", parent=root)

    for name in MENU_ITEMS:
        color = "#2563EB" if name == active else "white"
        fg = "white" if name == active else "#1E293B"
        button = tk.Button(sidebar, text=name, command=lambda n=name: navigate(n), anchor="w", padx=18, pady=10, bg=color, fg=fg, activebackground="#EFF6FF", relief="flat", font=("Arial", 10, "bold"))
        button.pack(fill="x", padx=10, pady=2)
    return sidebar


def screen_frame(root, title):
    for widget in root.winfo_children():
        widget.destroy()
    root.title(f"PROYOJON - {title}")
    root.configure(bg="#F3F6FC")
    layout = tk.Frame(root, bg="#F3F6FC")
    layout.pack(fill="both", expand=True)
    add_sidebar(root, layout, title)
    shell = tk.Frame(layout, bg="#F3F6FC")
    shell.pack(side="left", fill="both", expand=True)
    canvas = tk.Canvas(shell, bg="#F3F6FC", highlightthickness=0)
    scrollbar = ttk.Scrollbar(shell, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    content = tk.Frame(canvas, bg="#F3F6FC", padx=24, pady=20)
    window = canvas.create_window((0, 0), window=content, anchor="nw")
    content.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
    def scroll_content(event):
        if event.delta:
            canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    canvas.bind_all("<MouseWheel>", scroll_content)
    tk.Label(content, text=title, font=("Arial", 22, "bold"), bg="#F3F6FC", fg="#1E293B").pack(anchor="w", pady=(0, 15))
    return content
