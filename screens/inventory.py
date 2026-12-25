import tkinter as tk
from tkinter import messagebox, ttk
from datetime import date

from database import get_connection, transaction


def show_screen(root):
    for widget in root.winfo_children():
        widget.destroy()
    root.title("PROYOJON - Inventory")
    frame = tk.Frame(root, bg="#F3F6FC")
    frame.pack(fill="both", expand=True, padx=24, pady=20)
    tk.Label(frame, text="Inventory and Batches", font=("Arial", 22, "bold"), bg="#F3F6FC", fg="#1E293B").pack(anchor="w", pady=(0, 15))
    form = tk.LabelFrame(frame, text="Receive stock", bg="white", padx=12, pady=10)
    form.pack(fill="x", pady=(0, 14))
    fields = ("Medicine", "Batch number", "Expiry (YYYY-MM-DD)", "Purchase price ৳", "Selling price ৳", "Quantity", "Supplier ID (optional)")
    entries = []
    for index, label in enumerate(fields):
        col = index % 4
        row = index // 4
        tk.Label(form, text=label, bg="white", fg="#334155").grid(row=row * 2, column=col, sticky="w", padx=8, pady=(2, 1))
        entry = tk.Entry(form, width=24)
        entry.grid(row=row * 2 + 1, column=col, sticky="ew", padx=8, pady=(0, 6))
        entries.append(entry)
    for col in range(4):
        form.grid_columnconfigure(col, weight=1)
    with get_connection() as connection:
        medicines = connection.execute("SELECT id,name FROM medicines ORDER BY name COLLATE NOCASE").fetchall()
    medicine_map = {f"{row['id']} - {row['name']}": row["id"] for row in medicines}
    entries[0].destroy()
    medicine_var = tk.StringVar()
    medicine_box = ttk.Combobox(form, textvariable=medicine_var, values=list(medicine_map), state="readonly", width=22)
    medicine_box.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))

    columns = ("medicine", "batch", "expiry", "quantity", "purchase", "selling", "supplier")
    table = ttk.Treeview(frame, columns=columns, show="headings")
    for key, label in zip(columns, ("Medicine", "Batch", "Expiry", "Quantity", "Cost ৳", "Price ৳", "Supplier")):
        table.heading(key, text=label)
    table.pack(fill="both", expand=True)

    def refresh():
        table.delete(*table.get_children())
        with get_connection() as connection:
            rows = connection.execute("""SELECT m.name,b.batch_number,b.expiry_date,b.quantity,b.purchase_price,b.selling_price,
                COALESCE(s.name,'') FROM batches b JOIN medicines m ON m.id=b.medicine_id
                LEFT JOIN suppliers s ON s.id=b.supplier_id ORDER BY b.expiry_date""").fetchall()
        for row in rows:
            table.insert("", "end", values=tuple(row))

    def add_batch():
        medicine_key = medicine_var.get()
        if not medicine_key:
            messagebox.showerror("Validation", "Add a medicine first and select it.", parent=root)
            return
        try:
            batch, expiry = entries[1].get().strip(), entries[2].get().strip()
            date.fromisoformat(expiry)
            cost, price, quantity = (int(entries[index].get()) for index in (3, 4, 5))
            supplier = int(entries[6].get()) if entries[6].get().strip() else None
            if not batch or min(cost, price) < 0 or quantity <= 0:
                raise ValueError
            with transaction() as connection:
                cursor = connection.execute("""INSERT INTO batches(medicine_id,batch_number,expiry_date,purchase_price,selling_price,quantity,supplier_id,purchase_date)
                    VALUES(?,?,?,?,?,?,?,?)""", (medicine_map[medicine_key], batch, expiry, cost, price, quantity, supplier, date.today().isoformat()))
                connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason) VALUES(?,?,'Stock received')", (cursor.lastrowid, quantity))
            for entry in entries[1:]:
                entry.delete(0, tk.END)
            refresh()
        except ValueError:
            messagebox.showerror("Validation", "Enter a valid expiry date, non-negative prices, and positive whole quantity.", parent=root)
        except Exception as error:
            messagebox.showerror("Save failed", f"Could not receive this batch. Check batch number and supplier.\n\n{error}", parent=root)

    tk.Button(form, text="Receive batch", command=add_batch, bg="#2563EB", fg="white", relief="flat", padx=14, pady=8).grid(row=3, column=3, sticky="e", padx=8)
    refresh()
