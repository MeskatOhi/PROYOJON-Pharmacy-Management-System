import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
from datetime import date

from database import get_connection, transaction


def show_screen(root):
    for widget in root.winfo_children():
        widget.destroy()
    root.title("PROYOJON - Purchases")
    frame = tk.Frame(root, bg="#F3F6FC")
    frame.pack(fill="both", expand=True, padx=24, pady=20)
    tk.Label(frame, text="Purchases and Suppliers", font=("Arial", 22, "bold"), bg="#F3F6FC", fg="#1E293B").pack(anchor="w", pady=(0, 15))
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

        def save():
            try:
                medicine_id = int(med.get().split(" - ", 1)[0])
                supplier_id = int(supplier.get().split(" - ", 1)[0]) if supplier.get() else None
                batch_number = fields["Batch number"].get().strip()
                expiry = date.fromisoformat(fields["Expiry (YYYY-MM-DD)"].get().strip()).isoformat()
                quantity = int(fields["Quantity"].get())
                cost = int(fields["Unit cost ৳"].get())
                price = int(fields["Selling price ৳"].get())
                paid = int(fields["Paid ৳"].get() or 0)
                total = quantity * cost
                if not batch_number or quantity <= 0 or min(cost, price, paid) < 0 or paid > total:
                    raise ValueError("Check batch, quantity, prices and paid amount")
                with transaction() as connection:
                    cursor = connection.execute("INSERT INTO purchases(supplier_id,total,paid_amount) VALUES(?,?,?)", (supplier_id, total, paid))
                    purchase_id = cursor.lastrowid
                    batch = connection.execute("""INSERT INTO batches(medicine_id,batch_number,expiry_date,purchase_price,selling_price,quantity,supplier_id,purchase_date)
                        VALUES(?,?,?,?,?,?,?,?)""", (medicine_id, batch_number, expiry, cost, price, quantity, supplier_id, date.today().isoformat()))
                    connection.execute("INSERT INTO purchase_items(purchase_id,batch_id,medicine_id,quantity,unit_cost) VALUES(?,?,?,?,?)", (purchase_id, batch.lastrowid, medicine_id, quantity, cost))
                    connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason,reference_id) VALUES(?,?,'Purchase',?)", (batch.lastrowid, quantity, purchase_id))
                    if supplier_id and paid:
                        connection.execute("INSERT INTO supplier_payments(supplier_id,purchase_id,amount,note) VALUES(?,?,?,'Initial purchase payment')", (supplier_id, purchase_id, paid))
                dialog.destroy()
                refresh()
            except (ValueError, Exception) as error:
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
        refresh()

    actions = tk.Frame(frame, bg="#F3F6FC")
    actions.pack(fill="x")
    tk.Button(actions, text="Add supplier", command=add_supplier, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Record purchase", command=record_purchase, padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Pay supplier", command=supplier_payment, padx=12, pady=7).pack(side="left", padx=4)
    refresh()
