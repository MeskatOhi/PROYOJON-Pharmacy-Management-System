
import tkinter as tk
from tkinter import messagebox

from database import get_dashboard_summary
from components.sidebar import add_sidebar


BLUE = "#2563EB"
BG = "#F3F6FC"
LIGHT_BLUE = "#EFF6FF"
TEXT = "#1E293B"
MUTED = "#64748B"


def _format_money(amount):
    return f"৳{amount:,.0f}"


def _open_module(root, module_name):
    if module_name == "Dashboard":
        show_dashboard(root)
        return
    if module_name == "Settings":
        from screens.settings import show_screen
        show_screen(root)
        return
    module_files = {
        "Medicines": "medicines",
        "Inventory": "inventory",
        "Sales": "sales",
        "Customers": "customers",
        "Purchases": "purchases",
        "Reports": "reports",
        "Expenses": "expenses",
    }
    try:
        module = __import__(f"screens.{module_files[module_name]}", fromlist=["show_screen"])
        module.show_screen(root)
    except (AttributeError, ImportError):
        messagebox.showinfo(module_name, f"{module_name} is not available yet.", parent=root)


def show_dashboard(root):

    summary = get_dashboard_summary()

    # Clear Previous Screen
    for widget in root.winfo_children():
        widget.destroy()

    # Dashboard Window
    root.title("PROYOJON - Dashboard")
    root.geometry("1200x750")
    root.configure(bg=BG)

 
    # Main Dashboard Frame
    dashboard_frame = tk.Frame(
        root,
        bg=BG
    )

    dashboard_frame.pack(fill="both", expand=True)

    add_sidebar(root, dashboard_frame, "Dashboard")

    # Main Content Area
    content_area = tk.Frame(
        dashboard_frame,
        bg=LIGHT_BLUE
    )

    content_area.pack(
        side="left",
        fill="both",
        expand=True
    )

    # Top Header
    header = tk.Frame(
        content_area,
        bg="white",
        height=75
    )

    header.pack(fill="x")
    header.pack_propagate(False)

    # Header Title
    header_title = tk.Label(
        header,
        text="Dashboard",
        font=("Arial", 20, "bold"),
        fg=BLUE,
        bg="white"
    )

    header_title.pack(
        side="left",
        padx=30
    )

    # User Profile
    user_label = tk.Label(
        header,
        text="Admin",
        font=("Arial", 12, "bold"),
        fg="white",
        bg="#2563EB",
        padx=20,
        pady=8
    )

    user_label.pack(
        side="right",
        padx=30
    )

    # Welcome Section
    welcome_frame = tk.Frame(
        content_area,
        bg=LIGHT_BLUE
    )
    welcome_frame.pack(
        fill="x",
        padx=30,
        pady=30
    )

    # Welcome Title
    welcome_title = tk.Label(
        welcome_frame,
        text="Welcome to PROYOJON!",
        font=("Arial", 22, "bold"),
        fg="#1E293B",
        bg=LIGHT_BLUE
    )
    welcome_title.pack(anchor="w", padx=20, pady=(20, 5))

    # Welcome Subtitle
    welcome_subtitle = tk.Label(
        welcome_frame,
        text="Manage your pharmacy easily and efficiently.",
        font=("Arial", 11),
        fg="#64748B",
        bg=LIGHT_BLUE
    )
    welcome_subtitle.pack(anchor="w", padx=20, pady=(0, 20))

    # Summary Cards Section
    cards_frame = tk.Frame(
        content_area,
        bg="#EFF6FF"
    )
    cards_frame.pack(
        fill="x",
        padx=30,
        pady=(0, 20)
    )

    card_values = [
        ("Total Medicines", f"{summary['total_medicines']:,}"),
        ("Total Stock", f"{summary['total_stock']:,}"),
        ("Low Stock", f"{summary['low_stock']:,}"),
        ("Expiring Soon", f"{summary['expiring']:,}"),
        ("Today's Sales", _format_money(summary["today_sales"])),
        ("Today's Profit", _format_money(summary["today_profit"])),
        ("Customer Due", _format_money(summary["customer_due"])),
    ]
    for index, (label, value) in enumerate(card_values):
        card = tk.Frame(cards_frame, bg="white", highlightbackground="#E2E8F0", highlightthickness=1)
        card.grid(row=index // 4, column=index % 4, sticky="nsew", padx=6, pady=6, ipady=12)
        tk.Label(card, text=label, font=("Arial", 10), fg=MUTED, bg="white").pack(anchor="w", padx=14, pady=(10, 4))
        tk.Label(card, text=value, font=("Arial", 19, "bold"), fg=TEXT, bg="white").pack(anchor="w", padx=14, pady=(0, 10))
    for column in range(4):
        cards_frame.grid_columnconfigure(column, weight=1, uniform="dashboard_card")

    # Recent Sales Section
    recent_frame = tk.Frame(
        content_area,
        bg="white"
    )
    recent_frame.pack(
        fill="both",
        expand=True,
        padx=38,
        pady=(10, 25)
    )

    # Recent Sales Title
    recent_title = tk.Label(
        recent_frame,
        text="Recent Sales",
        font=("Arial", 16, "bold"),
        fg=TEXT,
        bg="white"
    )
    recent_title.pack(anchor="w", padx=20, pady=20)

    # Table Header Frame
    table_frame = tk.Frame(
        recent_frame,
        bg="white"
    )
    table_frame.pack(fill="x", padx=20)

    # Table Columns
    columns = [
        "Date",
        "Invoice",
        "Customer",
        "Amount",
        "Payment"
    ]

    for index, column in enumerate(columns):
        table_frame.grid_columnconfigure(index, weight=1)

        tk.Label(
            table_frame,
            text=column,
            font=("Arial", 10, "bold"),
            fg="#64748B",
            bg=LIGHT_BLUE,
            anchor="w",
            padx=12,
            pady=12
        ).grid(
            row=0,
            column=index,
            sticky="ew",
            padx=1
        )

    if not summary["recent_sales"]:
        tk.Label(table_frame, text="No sales records available yet.", font=("Arial", 11), fg="#94A3B8", bg="white", pady=35).grid(row=1, column=0, columnspan=5, sticky="ew")
    else:
        for row_index, sale in enumerate(summary["recent_sales"], start=1):
            values = (sale["sold_at"], sale["invoice_number"], sale["customer"], _format_money(sale["total"]), sale["payment_method"])
            for column_index, value in enumerate(values):
                tk.Label(table_frame, text=value, font=("Arial", 10), fg=TEXT, bg="white", anchor="w", padx=12, pady=10).grid(row=row_index, column=column_index, sticky="ew")

    # Quick Actions Section
    quick_frame = tk.Frame(
        content_area,
        bg="#EFF6FF"
    )
    quick_frame.pack(
        fill="x",
        padx=30,
        pady=(0, 25)
    )

    # Quick Actions Title
    quick_title = tk.Label(
        quick_frame,
        text="Quick Actions",
        font=("Arial", 16, "bold"),
        fg="#1E293B",
        bg="#EFF6FF"
    )
    quick_title.pack(anchor="w", padx=10, pady=(10, 15))

    # Quick Action Buttons Frame
    actions_frame = tk.Frame(
        quick_frame,
        bg="#EFF6FF"
    )
    actions_frame.pack(fill="x", padx=5)

    # Quick Action Buttons
    actions = [
        ("Add Medicine", "Medicines"),
        ("New Sale", "Sales"),
        ("Add Customer", "Customers"),
        ("Add Purchase", "Purchases"),
    ]

    for action, module_name in actions:
        action_button = tk.Button(
            actions_frame,
            text=action,
            command=lambda name=module_name: _open_module(root, name),
            font=("Arial", 10, "bold"),
            bg="#2563EB",
            fg="white",
            activebackground="#1D4ED8",
            activeforeground="white",
            relief="flat",
            bd=0,
            padx=18,
            pady=12
        )
        action_button.pack(
            side="left",
            expand=True,
            fill="x",
            padx=5
        )
