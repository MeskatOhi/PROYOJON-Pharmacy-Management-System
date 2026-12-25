import tkinter as tk
from tkinter import messagebox, ttk

from database import get_connection, transaction


def show_screen(root):
    for widget in root.winfo_children():
        widget.destroy()
    root.title("PROYOJON - Medicines")
    frame = tk.Frame(root, bg="#F3F6FC")
    frame.pack(fill="both", expand=True, padx=24, pady=20)
    tk.Label(frame, text="Medicine Management", font=("Arial", 22, "bold"), bg="#F3F6FC", fg="#1E293B").pack(anchor="w", pady=(0, 16))

    form = tk.LabelFrame(frame, text="Medicine details", bg="white", padx=12, pady=10)
    form.pack(fill="x", pady=(0, 14))
    fields = [("Name", "name"), ("Generic", "generic_name"), ("Manufacturer", "manufacturer"), ("Category", "category"), ("Unit", "unit"), ("Purchase price ৳", "purchase_price"), ("Selling price ৳", "selling_price"), ("Minimum stock", "min_stock"), ("Barcode", "barcode")]
    entries = {}
    for index, (label, key) in enumerate(fields):
        row, col = divmod(index, 3)
        tk.Label(form, text=label, bg="white", fg="#334155").grid(row=row * 2, column=col, sticky="w", padx=8, pady=(3, 1))
        entry = tk.Entry(form, width=28)
        entry.grid(row=row * 2 + 1, column=col, sticky="ew", padx=8, pady=(0, 6))
        entries[key] = entry
    for col in range(3):
        form.grid_columnconfigure(col, weight=1)

    table_wrap = tk.Frame(frame, bg="white")
    table_wrap.pack(fill="both", expand=True)
    columns = ("id", "name", "generic_name", "manufacturer", "category", "stock", "purchase_price", "selling_price")
    table = ttk.Treeview(table_wrap, columns=columns, show="headings", height=16)
    labels = ("ID", "Medicine", "Generic", "Manufacturer", "Category", "Stock", "Cost ৳", "Price ৳")
    for key, label, width in zip(columns, labels, (50, 170, 150, 140, 110, 70, 90, 90)):
        table.heading(key, text=label)
        table.column(key, width=width, anchor="w")
    table.pack(fill="both", expand=True, padx=8, pady=8)
    selected_id = {"value": None}

    def refresh():
        table.delete(*table.get_children())
        search = search_entry.get().strip()
        with get_connection() as connection:
            rows = connection.execute("""SELECT m.id, m.name, m.generic_name, m.manufacturer, m.category,
                COALESCE(SUM(b.quantity),0), m.purchase_price, m.selling_price
                FROM medicines m LEFT JOIN batches b ON b.medicine_id=m.id
                WHERE m.name LIKE ? OR m.generic_name LIKE ? OR m.barcode LIKE ?
                GROUP BY m.id ORDER BY m.name COLLATE NOCASE""", (f"%{search}%",) * 3).fetchall()
        for row in rows:
            table.insert("", "end", values=tuple(row))

    def clear_form():
        selected_id["value"] = None
        for entry in entries.values():
            entry.delete(0, tk.END)
        entries["unit"].insert(0, "Unit")

    def save():
        name = entries["name"].get().strip()
        if not name:
            messagebox.showerror("Validation", "Medicine name is required.", parent=root)
            return
        try:
            values = {key: entries[key].get().strip() for key in entries}
            numeric = [int(values[key] or 0) for key in ("purchase_price", "selling_price", "min_stock")]
            if min(numeric) < 0:
                raise ValueError
            with transaction() as connection:
                if selected_id["value"]:
                    connection.execute("""UPDATE medicines SET name=?, generic_name=?, manufacturer=?, category=?, unit=?,
                        purchase_price=?, selling_price=?, min_stock=?, barcode=? WHERE id=?""",
                        (name, values["generic_name"], values["manufacturer"], values["category"], values["unit"] or "Unit", *numeric, values["barcode"] or None, selected_id["value"]))
                else:
                    connection.execute("""INSERT INTO medicines(name,generic_name,manufacturer,category,unit,purchase_price,selling_price,min_stock,barcode)
                        VALUES(?,?,?,?,?,?,?,?,?)""", (name, values["generic_name"], values["manufacturer"], values["category"], values["unit"] or "Unit", *numeric, values["barcode"] or None))
            refresh()
            clear_form()
        except ValueError:
            messagebox.showerror("Validation", "Prices and minimum stock must be non-negative whole numbers.", parent=root)
        except Exception as error:
            messagebox.showerror("Save failed", f"Could not save medicine. Check for a duplicate barcode.\n\n{error}", parent=root)

    def select_row(_event=None):
        selection = table.selection()
        if not selection:
            return
        values = table.item(selection[0], "values")
        selected_id["value"] = int(values[0])
        with get_connection() as connection:
            row = connection.execute("SELECT * FROM medicines WHERE id=?", (selected_id["value"],)).fetchone()
        for key in entries:
            entries[key].delete(0, tk.END)
            entries[key].insert(0, str(row[key] if row[key] is not None else ""))

    def delete():
        if not selected_id["value"]:
            messagebox.showinfo("Select a medicine", "Select a medicine row first.", parent=root)
            return
        if not messagebox.askyesno("Confirm delete", "Delete this medicine? Medicines with stock or sales history cannot be deleted.", parent=root):
            return
        try:
            with transaction() as connection:
                connection.execute("DELETE FROM medicines WHERE id=?", (selected_id["value"],))
            clear_form()
            refresh()
        except Exception as error:
            messagebox.showerror("Delete failed", f"Medicine is referenced by inventory or transaction history.\n\n{error}", parent=root)

    controls = tk.Frame(frame, bg="#F3F6FC")
    controls.pack(fill="x", pady=(0, 10))
    tk.Button(controls, text="Save medicine", command=save, bg="#2563EB", fg="white", relief="flat", padx=14, pady=8).pack(side="left", padx=(0, 8))
    tk.Button(controls, text="Clear", command=clear_form, padx=14, pady=8).pack(side="left")
    tk.Button(controls, text="Delete selected", command=delete, padx=14, pady=8).pack(side="left", padx=8)
    search_entry = tk.Entry(controls, width=30)
    search_entry.pack(side="right", ipady=5)
    search_entry.bind("<KeyRelease>", lambda _event: refresh())
    tk.Label(controls, text="Search", bg="#F3F6FC").pack(side="right", padx=8)
    table.bind("<<TreeviewSelect>>", select_row)
    refresh()
