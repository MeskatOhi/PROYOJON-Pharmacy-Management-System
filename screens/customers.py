import tkinter as tk
from tkinter import messagebox, ttk, simpledialog

from database import get_connection, transaction


def show_screen(root):
    for widget in root.winfo_children():
        widget.destroy()
    root.title("PROYOJON - Customers")
    frame = tk.Frame(root, bg="#F3F6FC")
    frame.pack(fill="both", expand=True, padx=24, pady=20)
    tk.Label(frame, text="Customers and Due Payments", font=("Arial", 22, "bold"), bg="#F3F6FC", fg="#1E293B").pack(anchor="w", pady=(0, 14))
    form = tk.Frame(frame, bg="#F3F6FC")
    form.pack(fill="x", pady=(0, 10))
    entries = []
    for label in ("Name", "Phone", "Address"):
        tk.Label(form, text=label, bg="#F3F6FC").pack(side="left", padx=(0, 5))
        entry = tk.Entry(form, width=25)
        entry.pack(side="left", padx=(0, 12), ipady=5)
        entries.append(entry)
    columns = ("id", "name", "phone", "address", "purchases", "due")
    table = ttk.Treeview(frame, columns=columns, show="headings")
    for key, label, width in zip(columns, ("ID", "Customer", "Phone", "Address", "Purchases ৳", "Due ৳"), (50, 190, 130, 280, 120, 100)):
        table.heading(key, text=label)
        table.column(key, width=width)
    table.pack(fill="both", expand=True)

    def refresh():
        table.delete(*table.get_children())
        search = search_entry.get().strip()
        with get_connection() as connection:
            rows = connection.execute("""SELECT c.id,c.name,c.phone,c.address,
                COALESCE((SELECT SUM(s.total) FROM sales s WHERE s.customer_id=c.id),0),
                COALESCE((SELECT SUM(s.total-s.paid_amount) FROM sales s WHERE s.customer_id=c.id AND s.is_free=0),0)
                - COALESCE((SELECT SUM(p.amount) FROM customer_payments p WHERE p.customer_id=c.id AND p.sale_id IS NULL),0)
                FROM customers c WHERE c.name LIKE ? OR c.phone LIKE ? ORDER BY c.name COLLATE NOCASE""", (f"%{search}%",) * 2).fetchall()
        for row in rows:
            values = list(row)
            values[5] = max(0, values[5])
            table.insert("", "end", values=values)

    def add_customer():
        name = entries[0].get().strip()
        if not name:
            messagebox.showerror("Validation", "Customer name is required.", parent=root)
            return
        with transaction() as connection:
            connection.execute("INSERT INTO customers(name,phone,address) VALUES(?,?,?)", (name, entries[1].get().strip(), entries[2].get().strip()))
        for entry in entries:
            entry.delete(0, tk.END)
        refresh()

    def payment():
        chosen = table.selection()
        if not chosen:
            messagebox.showinfo("Select customer", "Select a customer first.", parent=root)
            return
        customer_id = table.item(chosen[0], "values")[0]
        amount = simpledialog.askinteger("Receive payment", "Payment amount in taka:", parent=root, minvalue=1)
        if amount is None:
            return
        with transaction() as connection:
            due = connection.execute("SELECT COALESCE(SUM(total-paid_amount),0) FROM sales WHERE customer_id=? AND is_free=0", (customer_id,)).fetchone()[0]
            other_payments = connection.execute("SELECT COALESCE(SUM(amount),0) FROM customer_payments WHERE customer_id=? AND sale_id IS NULL", (customer_id,)).fetchone()[0]
            if amount > due - other_payments:
                messagebox.showerror("Payment too high", "Payment exceeds the customer's remaining due.", parent=root)
                return
            connection.execute("INSERT INTO customer_payments(customer_id,amount,note) VALUES(?,?,'Due repayment')", (customer_id, amount))
        refresh()

    def edit_customer():
        chosen = table.selection()
        if not chosen:
            return
        values = table.item(chosen[0], "values")
        customer_id = values[0]
        for entry, value in zip(entries, values[1:4]):
            entry.delete(0, tk.END)
            entry.insert(0, value)
        def save_edit():
            with transaction() as connection:
                connection.execute("UPDATE customers SET name=?,phone=?,address=? WHERE id=?", (entries[0].get().strip(), entries[1].get().strip(), entries[2].get().strip(), customer_id))
            refresh()
        edit_button.config(command=save_edit, text="Save edit")

    actions = tk.Frame(frame, bg="#F3F6FC")
    actions.pack(fill="x", pady=10)
    tk.Button(actions, text="Add customer", command=add_customer, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(side="left", padx=4)
    edit_button = tk.Button(actions, text="Edit selected", command=edit_customer, padx=12, pady=7)
    edit_button.pack(side="left", padx=4)
    tk.Button(actions, text="Record repayment", command=payment, padx=12, pady=7).pack(side="left", padx=4)
    search_entry = tk.Entry(actions, width=30)
    search_entry.pack(side="right", ipady=5)
    search_entry.bind("<KeyRelease>", lambda _event: refresh())
    tk.Label(actions, text="Search", bg="#F3F6FC").pack(side="right", padx=8)
    refresh()
