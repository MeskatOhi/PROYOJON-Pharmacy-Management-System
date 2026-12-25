
import tkinter as tk


def show_dashboard(root):

    # Clear Previous Screen
    for widget in root.winfo_children():
        widget.destroy()

    # Dashboard Window
    root.title("PROYOJON - Dashboard")
    root.geometry("1200x750")
    root.configure(bg="#F3F6FC")

 
    # Main Dashboard Frame
    dashboard_frame = tk.Frame(
        root,
        bg="#F3F6FC"
    )

    dashboard_frame.pack(fill="both", expand=True)

    # Left Sidebar
    sidebar = tk.Frame(
        dashboard_frame,
        bg="#FFFFFF",
        width=250
    )

    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    # Pharmacy Name
    logo_label = tk.Label(
        sidebar,
        text="PROYOJON",
        font=("Arial", 22, "bold"),
        fg="#2563EB",
        bg="white"
    )

    logo_label.pack(pady=(35, 45))

 
  
   
 
  
    # Sidebar Menu
    menu_items = [
        "Dashboard",
        "Medicines",
        "Inventory",
        "Sales",
        "Customers",
        "Purchases",
        "Reports",
        "Settings"
    ]

    for item in menu_items:

        menu_button = tk.Frame(
            sidebar,
            bg="#2563EB",
            height=45
        )

        menu_button.pack(
            fill="x",
            padx=10,
            pady=4
        )

        menu_button.pack_propagate(False)

        menu_label = tk.Label(
            menu_button,
            text=item,
            font=("Arial", 12, "bold"),
            bg="#2563EB",
            fg="white",
            anchor="w"
        )

        menu_label.pack(
            fill="both",
            expand=True,
            padx=20
        )

    # Main Content Area
    content_area = tk.Frame(
        dashboard_frame,
        bg="#EFF6FF"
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
        fg="#2563EB",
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
        bg="#EFF6FF"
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
        bg="#EFF6FF"
    )
    welcome_title.pack(anchor="w", padx=20, pady=(20, 5))

    # Welcome Subtitle
    welcome_subtitle = tk.Label(
        welcome_frame,
        text="Manage your pharmacy easily and efficiently.",
        font=("Arial", 11),
        fg="#64748B",
        bg="#EFF6FF"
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

    # Card Layout
    cards_frame.grid_columnconfigure(
        (0, 1, 2, 3),
        weight=1
    )

    # Total Medicines Card
    total_card = tk.Frame(
        cards_frame,
        bg="white",
        height=130
    )
    total_card.grid(row=0, column=0, sticky="nsew", padx=8)
    total_card.pack_propagate(False)

    tk.Label(
        total_card,
        text="Total Medicines",
        font=("Arial", 11),
        fg="#64748B",
        bg="white"
    ).pack(anchor="w", padx=15, pady=(20, 10))

    tk.Label(
        total_card,
        text="--",
        font=("Arial", 25, "bold"),
        fg="#2563EB",
        bg="white"
    ).pack(anchor="w", padx=15)

    # Low Stock Card
    low_stock_card = tk.Frame(
        cards_frame,
        bg="white",
        height=130
    )
    low_stock_card.grid(row=0, column=1, sticky="nsew", padx=8)
    low_stock_card.pack_propagate(False)

    tk.Label(
        low_stock_card,
        text="Low Stock",
        font=("Arial", 11),
        fg="#64748B",
        bg="white"
    ).pack(anchor="w", padx=15, pady=(20, 10))

    tk.Label(
        low_stock_card,
        text="--",
        font=("Arial", 25, "bold"),
        fg="#DC2626",
        bg="white"
    ).pack(anchor="w", padx=15)

    # Today's Sales Card
    sales_card = tk.Frame(
        cards_frame,
        bg="white",
        height=130
    )
    sales_card.grid(row=0, column=2, sticky="nsew", padx=8)
    sales_card.pack_propagate(False)

    tk.Label(
        sales_card,
        text="Today's Sales",
        font=("Arial", 11),
        fg="#64748B",
        bg="white"
    ).pack(anchor="w", padx=15, pady=(20, 10))

    tk.Label(
        sales_card,
        text="৳ --",
        font=("Arial", 25, "bold"),
        fg="#16A34A",
        bg="white"
    ).pack(anchor="w", padx=15)

    # Customer Due Card
    due_card = tk.Frame(
        cards_frame,
        bg="white",
        height=130
    )
    due_card.grid(row=0, column=3, sticky="nsew", padx=8)
    due_card.pack_propagate(False)

    tk.Label(
        due_card,
        text="Customer Due",
        font=("Arial", 11),
        fg="#64748B",
        bg="white"
    ).pack(anchor="w", padx=15, pady=(20, 10))

    tk.Label(
        due_card,
        text="৳ --",
        font=("Arial", 25, "bold"),
        fg="#D97706",
        bg="white"
    ).pack(anchor="w", padx=15)
