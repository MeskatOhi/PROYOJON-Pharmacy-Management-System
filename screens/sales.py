import tkinter as tk
from tkinter import simpledialog
from tkinter import messagebox, ttk, filedialog
from datetime import date, datetime
import uuid

from database import get_connection, transaction
from services.calculation import sale_total
from components.sidebar import screen_frame


def show_screen(root):
    frame = screen_frame(root, "Sales")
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
    free_var = tk.BooleanVar(value=False)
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
    tk.Checkbutton(footer, text="Free medicine / no debt", variable=free_var, bg="#F3F6FC", command=lambda: paid_var.set("0") if free_var.get() else paid_var.set("")).grid(row=2, column=0, columnspan=3, sticky="w", padx=5)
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

    def update_total(*_args):
        render_cart()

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
                allocations.append({"medicine_id": medicine_id, "batch_id": batch["id"], "batch": batch["batch_number"], "quantity": take, "unit_price": batch["selling_price"], "unit_cost": batch["purchase_price"], "name": name})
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

    def change_quantity():
        chosen = cart_table.selection()
        if not chosen:
            messagebox.showinfo("Select cart item", "Select an item in the cart first.", parent=root)
            return
        selected_item = cart[cart_table.index(chosen[0])]
        medicine_id = selected_item["medicine_id"]
        current_quantity = sum(item["quantity"] for item in cart if item["medicine_id"] == medicine_id)
        quantity = simpledialog.askinteger("Change quantity", "New total quantity for this medicine:", parent=root, initialvalue=current_quantity, minvalue=1)
        if quantity is None:
            return
        reserved_elsewhere = {}
        for item in cart:
            if item["medicine_id"] != medicine_id:
                reserved_elsewhere[item["batch_id"]] = reserved_elsewhere.get(item["batch_id"], 0) + item["quantity"]
        with get_connection() as connection:
            batches = connection.execute("""SELECT id,batch_number,quantity,selling_price,purchase_price FROM batches
                WHERE medicine_id=? AND quantity>0 AND expiry_date>=date('now','localtime') ORDER BY expiry_date,id""", (medicine_id,)).fetchall()
        left = quantity
        replacement = []
        for batch in batches:
            available = max(0, batch["quantity"] - reserved_elsewhere.get(batch["id"], 0))
            take = min(left, available)
            if take:
                replacement.append({"medicine_id": medicine_id, "batch_id": batch["id"], "batch": batch["batch_number"], "quantity": take, "unit_price": batch["selling_price"], "unit_cost": batch["purchase_price"], "name": selected_item["name"]})
                left -= take
            if left == 0:
                break
        if left:
            messagebox.showerror("Insufficient stock", f"Only {quantity-left} unexpired units are available.", parent=root)
            return
        cart[:] = [item for item in cart if item["medicine_id"] != medicine_id] + replacement
        render_cart()

    def complete_sale():
        if not cart:
            messagebox.showerror("Empty cart", "Add an item before completing the sale.", parent=root)
            return
        try:
            discount = int(discount_var.get() or 0)
            subtotal, total = sale_total(cart, discount)
            if free_var.get():
                discount, total, paid = subtotal, 0, 0
            else:
                paid = total if not paid_var.get().strip() else int(paid_var.get())
            if paid < 0 or paid > total:
                raise ValueError("Paid amount must be between zero and the sale total")
            customer_id = customers[customer_var.get()]
            if paid < total and customer_id is None and not free_var.get():
                raise ValueError("Choose a customer to record a due balance")
            if total == 0 and not free_var.get():
                raise ValueError("Sale total must be greater than zero")
            invoice = f"PR-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"
            with transaction() as connection:
                cursor = connection.execute("""INSERT INTO sales(invoice_number,customer_id,subtotal,discount,total,payment_method,paid_amount,is_free)
                    VALUES(?,?,?,?,?,?,?,?)""", (invoice, customer_id, subtotal, discount, total, payment_var.get(), paid, int(free_var.get())))
                sale_id = cursor.lastrowid
                for item in cart:
                    current = connection.execute("SELECT quantity FROM batches WHERE id=?", (item["batch_id"],)).fetchone()
                    if not current or current[0] < item["quantity"]:
                        raise ValueError("Stock changed during this sale. Review the cart and retry.")
                    connection.execute("UPDATE batches SET quantity=quantity-? WHERE id=? AND quantity>=?", (item["quantity"], item["batch_id"], item["quantity"]))
                    connection.execute("INSERT INTO sale_items(sale_id,batch_id,medicine_id,quantity,unit_price,unit_cost) VALUES(?,?,?,?,?,?)", (sale_id, item["batch_id"], connection.execute("SELECT medicine_id FROM batches WHERE id=?", (item["batch_id"],)).fetchone()[0], item["quantity"], 0 if free_var.get() else item["unit_price"], item["unit_cost"]))
                    connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason,reference_id) VALUES(?,?,'Sale',?)", (item["batch_id"], -item["quantity"], sale_id))
                if customer_id and paid:
                    connection.execute("INSERT INTO customer_payments(customer_id,sale_id,amount,payment_method,note) VALUES(?,?,?,?,?)", (customer_id, sale_id, paid, payment_var.get(), "Sale payment"))
                connection.execute("INSERT INTO activity_log(action,details) VALUES('sale_complete',?)", (f"Invoice {invoice}; total {total}; paid {paid}; free={int(free_var.get())}",))
            messagebox.showinfo("Sale complete", f"Invoice {invoice}\nTotal: ৳{total:,}\nPaid: ৳{paid:,}\nDue: ৳{total-paid:,}", parent=root)
            cart.clear()
            free_var.set(False)
            paid_var.set("")
            render_cart()
            find_medicines()
        except (ValueError, TypeError) as error:
            messagebox.showerror("Sale not completed", str(error), parent=root)
        except Exception as error:
            messagebox.showerror("Sale not completed", f"Database error; no stock was changed.\n\n{error}", parent=root)

    def sale_history():
        dialog = tk.Toplevel(root)
        dialog.title("Sales history")
        dialog.geometry("850x500")
        search_history = tk.StringVar()
        tk.Entry(dialog, textvariable=search_history, width=42).pack(anchor="w", padx=12, pady=10, ipady=4)
        history = ttk.Treeview(dialog, columns=("id", "invoice", "date", "customer", "total", "paid", "due"), show="headings")
        for key, label in zip(("id", "invoice", "date", "customer", "total", "paid", "due"), ("ID", "Invoice", "Date", "Customer", "Total ৳", "Paid ৳", "Due ৳")):
            history.heading(key, text=label)
        history.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        def refresh_history(*_args):
            history.delete(*history.get_children())
            term = f"%{search_history.get().strip()}%"
            with get_connection() as connection:
                rows = connection.execute("""SELECT s.id,s.invoice_number,datetime(s.sold_at,'localtime'),COALESCE(c.name,'Walk-in'),s.total,s.paid_amount,
                    CASE WHEN s.is_free=1 THEN 0 ELSE s.total-s.paid_amount END
                    FROM sales s LEFT JOIN customers c ON c.id=s.customer_id
                    WHERE s.invoice_number LIKE ? OR c.name LIKE ? ORDER BY s.id DESC LIMIT 500""", (term, term)).fetchall()
            for row in rows:
                history.insert("", "end", values=tuple(row))

        def invoice_detail(_event=None):
            selected = history.selection()
            if not selected:
                return
            sale_id = history.item(selected[0], "values")[0]
            with get_connection() as connection:
                sale = connection.execute("""SELECT s.invoice_number,datetime(s.sold_at,'localtime'),COALESCE(c.name,'Walk-in'),s.subtotal,s.discount,s.total,s.paid_amount,s.payment_method,s.is_free
                    FROM sales s LEFT JOIN customers c ON c.id=s.customer_id WHERE s.id=?""", (sale_id,)).fetchone()
                items = connection.execute("""SELECT m.name,si.quantity,si.unit_price,si.quantity*si.unit_price,b.batch_number
                    FROM sale_items si JOIN medicines m ON m.id=si.medicine_id JOIN batches b ON b.id=si.batch_id WHERE si.sale_id=?""", (sale_id,)).fetchall()
            lines = ["PROYOJON PHARMACY", f"Invoice: {sale[0]}", f"Date: {sale[1]}", f"Customer: {sale[2]}", "", "Medicine | Qty | Price | Total | Batch"]
            lines.extend(f"{item[0]} | {item[1]} | ৳{item[2]} | ৳{item[3]} | {item[4]}" for item in items)
            lines.extend(("", f"Subtotal: ৳{sale[3]}", f"Discount: ৳{sale[4]}", f"Total: ৳{sale[5]}", f"Paid: ৳{sale[6]}", f"Due: ৳{0 if sale[8] else sale[5]-sale[6]}", f"Payment: {sale[7]}"))
            detail = tk.Toplevel(dialog)
            detail.title(f"Invoice {sale[0]}")
            text = tk.Text(detail, width=76, height=min(32, len(lines)+2), font=("Courier New", 10))
            text.pack(fill="both", expand=True, padx=12, pady=12)
            text.insert("1.0", "\n".join(lines))
            text.configure(state="disabled")
            def save_invoice():
                path = filedialog.asksaveasfilename(parent=detail, defaultextension=".txt", filetypes=(("Text invoice", "*.txt"),))
                if path:
                    with open(path, "w", encoding="utf-8") as invoice_file:
                        invoice_file.write("\n".join(lines))
                    messagebox.showinfo("Invoice saved", f"Invoice saved to:\n{path}", parent=detail)
            tk.Button(detail, text="Save invoice", command=save_invoice).pack(pady=(0, 10))

        history.bind("<Double-1>", invoice_detail)
        search_history.trace_add("write", refresh_history)
        refresh_history()

    search_var.trace_add("write", find_medicines)
    discount_var.trace_add("write", update_total)
    results.bind("<Double-1>", lambda _event: add_selected())
    tk.Button(toolbar, text="Add selected", command=add_selected, bg="#2563EB", fg="white", relief="flat", padx=10, pady=6).pack(side="left", padx=6)
    tk.Button(footer, text="Remove item", command=remove_selected, padx=10, pady=7).grid(row=1, column=4, padx=4)
    tk.Button(footer, text="Change quantity", command=change_quantity, padx=10, pady=7).grid(row=2, column=3, padx=4)
    tk.Button(footer, text="Complete sale", command=complete_sale, bg="#16A34A", fg="white", relief="flat", padx=14, pady=8).grid(row=1, column=5, padx=4)
    tk.Button(footer, text="Sales history / invoice", command=sale_history, padx=10, pady=7).grid(row=2, column=4, columnspan=2, padx=4)
    find_medicines()
