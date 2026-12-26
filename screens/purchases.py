import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
from datetime import date

from database import get_connection, transaction
from components.sidebar import screen_frame


def show_screen(root):
    frame = screen_frame(root, "Purchases")
    supplier_form = tk.LabelFrame(frame, text="Supplier details", bg="white", padx=10, pady=8)
    supplier_form.pack(fill="x", pady=(0, 10))
    supplier_entries = []
    for label in ("Supplier name", "Phone", "Address"):
        tk.Label(supplier_form, text=label, bg="white").pack(side="left", padx=5)
        entry = tk.Entry(supplier_form, width=25)
        entry.pack(side="left", padx=5, ipady=4)
        supplier_entries.append(entry)
    columns = ("id", "supplier", "date", "total", "paid", "due")
    table = ttk.Treeview(frame, columns=columns, show="headings")
    for key, label in zip(columns, ("ID", "Supplier", "Date", "Total ৳", "Paid ৳", "Due ৳")):
        table.heading(key, text=label)
    table.pack(fill="both", expand=True, pady=10)

    def refresh():
        table.delete(*table.get_children())
        with get_connection() as connection:
            rows = connection.execute("""SELECT p.id,COALESCE(s.name,'Unassigned'),p.purchased_at,p.total,p.paid_amount,
                p.total-p.paid_amount FROM purchases p LEFT JOIN suppliers s ON s.id=p.supplier_id ORDER BY p.id DESC""").fetchall()
        for row in rows:
            table.insert("", "end", values=tuple(row))
        refresh_suppliers()

    def add_supplier():
        name = supplier_entries[0].get().strip()
        if not name:
            messagebox.showerror("Validation", "Supplier name is required.", parent=root)
            return
        with transaction() as connection:
            connection.execute("INSERT INTO suppliers(name,phone,address) VALUES(?,?,?)", (name, supplier_entries[1].get().strip(), supplier_entries[2].get().strip()))
        for entry in supplier_entries:
            entry.delete(0, tk.END)
        refresh()

    def record_purchase():
        with get_connection() as connection:
            suppliers = connection.execute("SELECT id,name FROM suppliers ORDER BY name").fetchall()
            medicines = connection.execute("SELECT id,name FROM medicines ORDER BY name").fetchall()
        if not medicines:
            messagebox.showinfo("No medicines", "Add a medicine before recording a purchase.", parent=root)
            return
        dialog = tk.Toplevel(root)
        dialog.title("Record purchase")
        dialog.transient(root)
        dialog.grab_set()
        supplier_names = [f"{s['id']} - {s['name']}" for s in suppliers]
        med_names = [f"{m['id']} - {m['name']}" for m in medicines]
        supplier = tk.StringVar(value=supplier_names[0] if supplier_names else "")
        med = tk.StringVar(value=med_names[0])
        ttk.Combobox(dialog, textvariable=supplier, values=supplier_names, state="readonly", width=32).pack(padx=16, pady=8)
        ttk.Combobox(dialog, textvariable=med, values=med_names, state="readonly", width=32).pack(padx=16, pady=8)
        fields = {}
        for label in ("Batch number", "Expiry (YYYY-MM-DD)", "Quantity", "Unit cost ৳", "Selling price ৳", "Paid ৳"):
            row = tk.Frame(dialog)
            row.pack(fill="x", padx=16, pady=3)
            tk.Label(row, text=label, width=20, anchor="w").pack(side="left")
            entry = tk.Entry(row)
            entry.pack(side="right", fill="x", expand=True)
            fields[label] = entry
        fields["Expiry (YYYY-MM-DD)"].insert(0, date.today().isoformat())
        fields["Quantity"].insert(0, "1")
        line_items = []
        items_table = ttk.Treeview(dialog, columns=("medicine", "batch", "expiry", "qty", "cost", "price"), show="headings", height=5)
        for key, label in zip(("medicine", "batch", "expiry", "qty", "cost", "price"), ("Medicine", "Batch", "Expiry", "Qty", "Cost ৳", "Price ৳")):
            items_table.heading(key, text=label)
        items_table.pack(fill="x", padx=16, pady=8)

        def add_line():
            try:
                medicine_id = int(med.get().split(" - ", 1)[0])
                batch_number = fields["Batch number"].get().strip()
                expiry = date.fromisoformat(fields["Expiry (YYYY-MM-DD)"].get().strip()).isoformat()
                quantity = int(fields["Quantity"].get())
                cost = int(fields["Unit cost ৳"].get())
                price = int(fields["Selling price ৳"].get())
                if not batch_number or quantity <= 0 or min(cost, price) < 0:
                    raise ValueError
                line = {"medicine_id": medicine_id, "medicine": med.get().split(" - ", 1)[1], "batch": batch_number, "expiry": expiry, "quantity": quantity, "cost": cost, "price": price}
                line_items.append(line)
                items_table.insert("", "end", values=(line["medicine"], batch_number, expiry, quantity, cost, price))
                fields["Batch number"].delete(0, tk.END)
                fields["Quantity"].delete(0, tk.END)
                fields["Quantity"].insert(0, "1")
            except ValueError:
                messagebox.showerror("Validation", "Enter a valid batch, expiry, quantity, and prices.", parent=dialog)

        tk.Button(dialog, text="Add item to purchase", command=add_line, padx=10, pady=6).pack(pady=4)

        def save():
            try:
                supplier_id = int(supplier.get().split(" - ", 1)[0]) if supplier.get() else None
                paid = int(fields["Paid ৳"].get() or 0)
                if not line_items:
                    add_line()
                if not line_items:
                    raise ValueError("Add at least one purchase item")
                total = sum(line["quantity"] * line["cost"] for line in line_items)
                if paid < 0 or paid > total:
                    raise ValueError("Paid amount must be between zero and purchase total")
                with transaction() as connection:
                    cursor = connection.execute("INSERT INTO purchases(supplier_id,total,paid_amount) VALUES(?,?,?)", (supplier_id, total, paid))
                    purchase_id = cursor.lastrowid
                    for line in line_items:
                        batch = connection.execute("""INSERT INTO batches(medicine_id,batch_number,expiry_date,purchase_price,selling_price,quantity,supplier_id,purchase_date)
                            VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(medicine_id,batch_number) DO UPDATE SET quantity=batches.quantity+excluded.quantity,
                            expiry_date=excluded.expiry_date,purchase_price=excluded.purchase_price,selling_price=excluded.selling_price,supplier_id=excluded.supplier_id""",
                            (line["medicine_id"], line["batch"], line["expiry"], line["cost"], line["price"], line["quantity"], supplier_id, date.today().isoformat()))
                        batch_id = connection.execute("SELECT id FROM batches WHERE medicine_id=? AND batch_number=?", (line["medicine_id"], line["batch"])).fetchone()[0]
                        connection.execute("UPDATE medicines SET purchase_price=?,selling_price=? WHERE id=?", (line["cost"], line["price"], line["medicine_id"]))
                        connection.execute("INSERT INTO purchase_items(purchase_id,batch_id,medicine_id,quantity,unit_cost) VALUES(?,?,?,?,?)", (purchase_id, batch_id, line["medicine_id"], line["quantity"], line["cost"]))
                        connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason,reference_id) VALUES(?,?,'Purchase',?)", (batch_id, line["quantity"], purchase_id))
                    if supplier_id and paid:
                        connection.execute("INSERT INTO supplier_payments(supplier_id,purchase_id,amount,note) VALUES(?,?,?,'Initial purchase payment')", (supplier_id, purchase_id, paid))
                    connection.execute("INSERT INTO activity_log(action,details) VALUES('purchase_recorded',?)", (f"Purchase {purchase_id}; total {total}; paid {paid}; items {len(line_items)}",))
                dialog.destroy()
                refresh()
            except Exception as error:
                messagebox.showerror("Purchase not saved", str(error), parent=dialog)
        tk.Button(dialog, text="Save purchase", command=save, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(pady=12)

    def supplier_payment():
        chosen = table.selection()
        if not chosen:
            messagebox.showinfo("Select purchase", "Select a purchase row first.", parent=root)
            return
        purchase_id = table.item(chosen[0], "values")[0]
        amount = simpledialog.askinteger("Supplier payment", "Payment amount in taka:", parent=root, minvalue=1)
        if amount is None:
            return
        with transaction() as connection:
            purchase = connection.execute("SELECT supplier_id,total,paid_amount FROM purchases WHERE id=?", (purchase_id,)).fetchone()
            if not purchase[0] or amount > purchase[1] - purchase[2]:
                messagebox.showerror("Payment invalid", "This payment exceeds the remaining balance or purchase has no supplier.", parent=root)
                return
            connection.execute("UPDATE purchases SET paid_amount=paid_amount+? WHERE id=?", (amount, purchase_id))
            connection.execute("INSERT INTO supplier_payments(supplier_id,purchase_id,amount,note) VALUES(?,?,?,'Purchase repayment')", (purchase[0], purchase_id, amount))
            connection.execute("INSERT INTO activity_log(action,details) VALUES('supplier_payment',?)", (f"Purchase {purchase_id}; payment {amount}",))
        refresh()

    def supplier_balance_payment():
        chosen = supplier_table.selection()
        if not chosen:
            messagebox.showinfo("Select supplier", "Select a supplier first.", parent=root)
            return
        supplier_id = supplier_table.item(chosen[0], "values")[0]
        amount = simpledialog.askinteger("Supplier payment", "Payment amount in taka:", parent=root, minvalue=1)
        if amount is None:
            return
        with transaction() as connection:
            due = connection.execute("SELECT COALESCE(SUM(total-paid_amount),0) FROM purchases WHERE supplier_id=?", (supplier_id,)).fetchone()[0]
            if amount > due:
                messagebox.showerror("Payment too high", "Payment exceeds this supplier's outstanding balance.", parent=root)
                return
            remaining = amount
            rows = connection.execute("SELECT id,total,paid_amount FROM purchases WHERE supplier_id=? AND total>paid_amount ORDER BY purchased_at,id", (supplier_id,)).fetchall()
            for purchase in rows:
                applied = min(remaining, purchase["total"] - purchase["paid_amount"])
                if applied:
                    connection.execute("UPDATE purchases SET paid_amount=paid_amount+? WHERE id=?", (applied, purchase["id"]))
                    connection.execute("INSERT INTO supplier_payments(supplier_id,purchase_id,amount,note) VALUES(?,?,?,'Supplier repayment')", (supplier_id, purchase["id"], applied))
                    connection.execute("INSERT INTO activity_log(action,details) VALUES('supplier_payment',?)", (f"Purchase {purchase['id']}; payment {applied}",))
                    remaining -= applied
                if not remaining:
                    break
        refresh()

    def edit_supplier():
        chosen = supplier_table.selection()
        if not chosen:
            messagebox.showinfo("Select supplier", "Select a supplier first.", parent=root)
            return
        values = supplier_table.item(chosen[0], "values")
        supplier_id = values[0]
        for entry, value in zip(supplier_entries, values[1:4]):
            entry.delete(0, tk.END)
            entry.insert(0, value)
        def save():
            if not supplier_entries[0].get().strip():
                messagebox.showerror("Validation", "Supplier name is required.", parent=root)
                return
            with transaction() as connection:
                connection.execute("UPDATE suppliers SET name=?,phone=?,address=? WHERE id=?", (supplier_entries[0].get().strip(), supplier_entries[1].get().strip(), supplier_entries[2].get().strip(), supplier_id))
            refresh()
            supplier_edit_button.config(text="Edit supplier", command=edit_supplier)
        supplier_edit_button.config(text="Save supplier", command=save)

    supplier_table = ttk.Treeview(frame, columns=("id", "name", "phone", "address"), show="headings", height=4)
    for key, label in zip(("id", "name", "phone", "address"), ("Supplier ID", "Supplier", "Phone", "Address")):
        supplier_table.heading(key, text=label)
    supplier_table.pack(fill="x", pady=(0, 8))

    def refresh_suppliers():
        supplier_table.delete(*supplier_table.get_children())
        with get_connection() as connection:
            for row in connection.execute("SELECT id,name,phone,address FROM suppliers ORDER BY name"):
                supplier_table.insert("", "end", values=tuple(row))

    actions = tk.Frame(frame, bg="#F3F6FC")
    actions.pack(fill="x")
    tk.Button(actions, text="Add supplier", command=add_supplier, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Record purchase", command=record_purchase, padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Pay supplier", command=supplier_payment, padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Pay supplier balance", command=supplier_balance_payment, padx=12, pady=7).pack(side="left", padx=4)
    supplier_edit_button = tk.Button(actions, text="Edit supplier", command=edit_supplier, padx=12, pady=7)
    supplier_edit_button.pack(side="left", padx=4)
    refresh()
    refresh_suppliers()
