import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
from datetime import date, timedelta

from database import get_connection
from components.sidebar import screen_frame
from services.inventory import adjust_batch_stock, get_batch_movements, receive_batch


def show_screen(root):
    frame = screen_frame(root, "Inventory")
    form = tk.LabelFrame(frame, text="Receive stock", bg="white", padx=12, pady=10)
    form.pack(fill="x", pady=(0, 14))
    fields = ("Medicine", "Batch number", "Expiry (YYYY-MM-DD)", "Purchase price ৳", "Selling price ৳", "Quantity", "Supplier")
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
        suppliers = connection.execute("SELECT id,name FROM suppliers ORDER BY name COLLATE NOCASE").fetchall()
    medicine_map = {f"{row['id']} - {row['name']}": row["id"] for row in medicines}
    supplier_map = {"": None, **{f"{row['id']} - {row['name']}": row["id"] for row in suppliers}}
    entries[0].destroy()
    medicine_var = tk.StringVar()
    medicine_box = ttk.Combobox(form, textvariable=medicine_var, values=list(medicine_map), state="readonly", width=22)
    medicine_box.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))
    entries[6].destroy()
    supplier_var = tk.StringVar()
    supplier_box = ttk.Combobox(form, textvariable=supplier_var, values=list(supplier_map), state="readonly", width=22)
    supplier_box.grid(row=3, column=2, sticky="ew", padx=8, pady=(0, 6))

    columns = ("medicine", "batch", "expiry", "quantity", "purchase", "selling", "supplier")
    table = ttk.Treeview(frame, columns=columns, show="headings")
    for key, label in zip(columns, ("Medicine", "Batch", "Expiry", "Quantity", "Cost ৳", "Price ৳", "Supplier")):
        table.heading(key, text=label)
    table.tag_configure("expired", background="#FEE2E2", foreground="#991B1B")
    table.tag_configure("soon", background="#FEF3C7", foreground="#92400E")
    table.pack(fill="both", expand=True)
    alert_label = tk.Label(frame, text="", bg="#F3F6FC", fg="#B91C1C", anchor="w")
    alert_label.pack(fill="x", pady=(8, 0))

    def refresh():
        table.delete(*table.get_children())
        with get_connection() as connection:
            rows = connection.execute("""SELECT b.id,m.name,b.batch_number,b.expiry_date,b.quantity,b.purchase_price,b.selling_price,
                COALESCE(s.name,'') AS supplier_name FROM batches b JOIN medicines m ON m.id=b.medicine_id
                LEFT JOIN suppliers s ON s.id=b.supplier_id ORDER BY b.expiry_date""").fetchall()
        expired = 0
        soon = 0
        for row in rows:
            expiry = date.fromisoformat(row["expiry_date"])
            tag = ()
            if row["quantity"] > 0 and expiry < date.today():
                tag = ("expired",)
                expired += 1
            elif row["quantity"] > 0 and expiry <= date.today() + timedelta(days=90):
                tag = ("soon",)
                soon += 1
            table.insert("", "end", iid=str(row["id"]), values=tuple(row[key] for key in ("name", "batch_number", "expiry_date", "quantity", "purchase_price", "selling_price", "supplier_name")), tags=tag)
        alert_label.config(text=f"Expiry alerts: {expired} expired batch(es), {soon} batch(es) expiring within 90 days.")

    def add_batch():
        medicine_key = medicine_var.get()
        if not medicine_key:
            messagebox.showerror("Validation", "Add a medicine first and select it.", parent=root)
            return
        try:
            batch, expiry = entries[1].get().strip(), entries[2].get().strip()
            cost, price, quantity = (int(entries[index].get()) for index in (3, 4, 5))
            supplier = supplier_map.get(supplier_var.get())
            receive_batch(medicine_map[medicine_key], batch, expiry, cost, price, quantity, supplier)
            for entry in entries[1:6]:
                entry.delete(0, tk.END)
            supplier_var.set("")
            refresh()
        except ValueError:
            messagebox.showerror("Validation", "Enter a valid expiry date, non-negative prices, and positive whole quantity.", parent=root)
        except Exception as error:
            messagebox.showerror("Save failed", f"Could not receive this batch. Check batch number and supplier.\n\n{error}", parent=root)

    actions = tk.Frame(frame, bg="#F3F6FC")
    actions.pack(fill="x", pady=8)

    def adjust_stock():
        selected = table.selection()
        if not selected:
            messagebox.showinfo("Select batch", "Select a batch first.", parent=root)
            return
        batch_id = int(selected[0])
        delta = simpledialog.askinteger("Adjust stock", "Enter a positive number to add or negative number to remove:", parent=root)
        if delta is None:
            return
        if delta == 0:
            messagebox.showerror("Invalid adjustment", "Adjustment must not be zero.", parent=root)
            return
        reason = simpledialog.askstring("Adjustment reason", "Reason (damage, correction, return, etc.):", parent=root)
        if not reason or not reason.strip():
            return
        try:
            adjust_batch_stock(batch_id, delta, reason)
            refresh()
        except Exception as error:
            messagebox.showerror("Adjustment failed", str(error), parent=root)

    def show_history():
        selected = table.selection()
        if not selected:
            messagebox.showinfo("Select batch", "Select a batch first.", parent=root)
            return
        batch_id = int(selected[0])
        history = get_batch_movements(batch_id)
        window = tk.Toplevel(root)
        window.title("Inventory movement history")
        movement_table = ttk.Treeview(window, columns=("date", "change", "reason"), show="headings")
        for key, label in zip(("date", "change", "reason"), ("Date", "Quantity change", "Reason")):
            movement_table.heading(key, text=label)
        movement_table.pack(fill="both", expand=True, padx=12, pady=12)
        for row in history:
            movement_table.insert("", "end", values=tuple(row))

    tk.Button(actions, text="Receive batch", command=add_batch, bg="#2563EB", fg="white", relief="flat", padx=14, pady=8).pack(side="left", padx=4)
    tk.Button(actions, text="Adjust selected stock", command=adjust_stock, padx=14, pady=8).pack(side="left", padx=4)
    tk.Button(actions, text="Movement history", command=show_history, padx=14, pady=8).pack(side="left", padx=4)
    refresh()
