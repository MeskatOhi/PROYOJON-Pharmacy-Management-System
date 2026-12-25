import tkinter as tk
from tkinter import simpledialog
from tkinter import messagebox, ttk
from datetime import date, datetime
import uuid

from database import get_connection, transaction
from services.calculation import sale_total


def show_screen(root):
    for widget in root.winfo_children():
        widget.destroy()
    root.title("PROYOJON - Point of Sale")
    frame = tk.Frame(root, bg="#F3F6FC")
    frame.pack(fill="both", expand=True, padx=22, pady=18)
    tk.Label(frame, text="Point of Sale", font=("Arial", 22, "bold"), bg="#F3F6FC", fg="#1E293B").pack(anchor="w", pady=(0, 12))
    toolbar = tk.Frame(frame, bg="#F3F6FC")
    toolbar.pack(fill="x", pady=(0, 10))
    search_var = tk.StringVar()
    search = tk.Entry(toolbar, textvariable=search_var, width=36)
    search.pack(side="left", ipady=6)
    tk.Label(toolbar, text="Search medicine", bg="#F3F6FC").pack(side="left", padx=8)
    results = tk.Listbox(frame, height=5, font=("Arial", 10))
    results.pack(fill="x", pady=(0, 10))
    cart_table = ttk.Treeview(frame, columns=("medicine", "batch", "qty", "price", "line"), show="headings", height=10)
    for key, label in zip(("medicine", "batch", "qty", "price", "line"), ("Medicine", "Batch", "Qty", "Price ৳", "Line total ৳")):
        cart_table.heading(key, text=label)
    cart_table.pack(fill="both", expand=True)
    cart = []
    customer_var = tk.StringVar(value="Walk-in")
    payment_var = tk.StringVar(value="Cash")
    discount_var = tk.StringVar(value="0")
    paid_var = tk.StringVar(value="")
    footer = tk.Frame(frame, bg="#F3F6FC")
    footer.pack(fill="x", pady=10)
    customers = {"Walk-in": None}
    with get_connection() as connection:
        for row in connection.execute("SELECT id,name,phone FROM customers ORDER BY name"):
            customers[f"{row['name']} ({row['phone']})"] = row["id"]
    ttk.Combobox(footer, textvariable=customer_var, values=list(customers), state="readonly", width=24).grid(row=0, column=0, padx=4, pady=4)
    ttk.Combobox(footer, textvariable=payment_var, values=("Cash", "Mobile Banking", "Bank", "Other"), state="readonly", width=18).grid(row=0, column=1, padx=4, pady=4)
    tk.Label(footer, text="Discount ৳", bg="#F3F6FC").grid(row=0, column=2)
    tk.Entry(footer, textvariable=discount_var, width=10).grid(row=0, column=3, padx=4)
    tk.Label(footer, text="Paid ৳ (blank = full)", bg="#F3F6FC").grid(row=0, column=4)
    tk.Entry(footer, textvariable=paid_var, width=12).grid(row=0, column=5, padx=4)
    total_label = tk.Label(footer, text="Total: ৳0", font=("Arial", 14, "bold"), bg="#F3F6FC", fg="#1E293B")
    total_label.grid(row=1, column=0, columnspan=4, sticky="w", padx=6, pady=7)

    def find_medicines(*_args):
        results.delete(0, tk.END)
        with get_connection() as connection:
            rows = connection.execute("""SELECT m.id,m.name,m.barcode,COALESCE(SUM(b.quantity),0) stock
                FROM medicines m LEFT JOIN batches b ON b.medicine_id=m.id AND b.expiry_date>=date('now','localtime')
                WHERE m.name LIKE ? OR m.barcode LIKE ? GROUP BY m.id ORDER BY m.name LIMIT 30""",
                (f"%{search_var.get().strip()}%", f"%{search_var.get().strip()}%")).fetchall()
        for row in rows:
            results.insert(tk.END, f"{row['id']} | {row['name']} | Stock {row['stock']}")

    def render_cart():
        cart_table.delete(*cart_table.get_children())
        for item in cart:
            cart_table.insert("", "end", values=(item["name"], item["batch"], item["quantity"], item["unit_price"], item["quantity"] * item["unit_price"]))
        subtotal = sum(item["quantity"] * item["unit_price"] for item in cart)
        try:
            discount = max(0, int(discount_var.get() or 0))
        except ValueError:
            discount = 0
        total_label.config(text=f"Total: ৳{max(0, subtotal-discount):,}")

    def add_selected():
        chosen = results.curselection()
        if not chosen:
            return
        medicine_id = int(results.get(chosen[0]).split(" | ", 1)[0])
        try:
            quantity = int(simpledialog.askinteger("Quantity", "Quantity to sell:", parent=root, minvalue=1) or 0)
        except (ValueError, TypeError):
            return
        if not quantity:
            return
        with get_connection() as connection:
            batches = connection.execute("""SELECT b.id,b.batch_number,b.quantity,b.selling_price,b.purchase_price
                FROM batches b WHERE b.medicine_id=? AND b.quantity>0 AND b.expiry_date>=date('now','localtime')
                ORDER BY b.expiry_date,b.id""", (medicine_id,)).fetchall()
            name = connection.execute("SELECT name FROM medicines WHERE id=?", (medicine_id,)).fetchone()[0]
        left = quantity
        allocations = []
        for batch in batches:
            take = min(left, batch["quantity"])
            if take:
                allocations.append({"batch_id": batch["id"], "batch": batch["batch_number"], "quantity": take, "unit_price": batch["selling_price"], "unit_cost": batch["purchase_price"], "name": name})
                left -= take
            if left == 0:
                break
        if left:
            messagebox.showerror("Insufficient stock", f"Only {quantity-left} unexpired units are available.", parent=root)
            return
        cart.extend(allocations)
        render_cart()

    def remove_selected():
        chosen = cart_table.selection()
        if chosen:
            cart.pop(cart_table.index(chosen[0]))
            render_cart()

    def complete_sale():
        if not cart:
            messagebox.showerror("Empty cart", "Add an item before completing the sale.", parent=root)
            return
        try:
            discount = int(discount_var.get() or 0)
            subtotal, total = sale_total(cart, discount)
            paid = total if not paid_var.get().strip() else int(paid_var.get())
            if paid < 0 or paid > total:
                raise ValueError("Paid amount must be between zero and the sale total")
            customer_id = customers[customer_var.get()]
            if paid < total and customer_id is None:
                raise ValueError("Choose a customer to record a due balance")
            if total == 0:
                raise ValueError("Sale total must be greater than zero")
            invoice = f"PR-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"
            with transaction() as connection:
                cursor = connection.execute("""INSERT INTO sales(invoice_number,customer_id,subtotal,discount,total,payment_method,paid_amount)
                    VALUES(?,?,?,?,?,?,?)""", (invoice, customer_id, subtotal, discount, total, payment_var.get(), paid))
                sale_id = cursor.lastrowid
                for item in cart:
                    current = connection.execute("SELECT quantity FROM batches WHERE id=?", (item["batch_id"],)).fetchone()
                    if not current or current[0] < item["quantity"]:
                        raise ValueError("Stock changed during this sale. Review the cart and retry.")
                    connection.execute("UPDATE batches SET quantity=quantity-? WHERE id=?", (item["quantity"], item["batch_id"]))
                    connection.execute("INSERT INTO sale_items(sale_id,batch_id,medicine_id,quantity,unit_price,unit_cost) VALUES(?,?,?,?,?,?)", (sale_id, item["batch_id"], connection.execute("SELECT medicine_id FROM batches WHERE id=?", (item["batch_id"],)).fetchone()[0], item["quantity"], item["unit_price"], item["unit_cost"]))
                    connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason,reference_id) VALUES(?,?,'Sale',?)", (item["batch_id"], -item["quantity"], sale_id))
                if customer_id and paid:
                    connection.execute("INSERT INTO customer_payments(customer_id,sale_id,amount,payment_method,note) VALUES(?,?,?,?,?)", (customer_id, sale_id, paid, payment_var.get(), "Sale payment"))
            messagebox.showinfo("Sale complete", f"Invoice {invoice}\nTotal: ৳{total:,}\nPaid: ৳{paid:,}\nDue: ৳{total-paid:,}", parent=root)
            cart.clear()
            render_cart()
            find_medicines()
        except (ValueError, TypeError) as error:
            messagebox.showerror("Sale not completed", str(error), parent=root)
        except Exception as error:
            messagebox.showerror("Sale not completed", f"Database error; no stock was changed.\n\n{error}", parent=root)

    search_var.trace_add("write", find_medicines)
    results.bind("<Double-1>", lambda _event: add_selected())
    tk.Button(toolbar, text="Add selected", command=add_selected, bg="#2563EB", fg="white", relief="flat", padx=10, pady=6).pack(side="left", padx=6)
    tk.Button(footer, text="Remove item", command=remove_selected, padx=10, pady=7).grid(row=1, column=4, padx=4)
    tk.Button(footer, text="Complete sale", command=complete_sale, bg="#16A34A", fg="white", relief="flat", padx=14, pady=8).grid(row=1, column=5, padx=4)
    find_medicines()
