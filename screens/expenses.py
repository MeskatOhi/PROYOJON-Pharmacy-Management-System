import tkinter as tk
from tkinter import messagebox, ttk
from datetime import date

from database import get_connection, transaction
from components.sidebar import screen_frame


def show_screen(root):
    content = screen_frame(root, "Expenses")
    form = tk.Frame(content, bg="#F3F6FC")
    form.pack(fill="x", pady=(0, 12))
    fields = {}
    for label, default in (("Category", "General"), ("Amount ৳", ""), ("Date YYYY-MM-DD", date.today().isoformat()), ("Description", "")):
        tk.Label(form, text=label, bg="#F3F6FC").pack(side="left", padx=(0, 5))
        entry = tk.Entry(form, width=20)
        entry.insert(0, default)
        entry.pack(side="left", padx=(0, 8), ipady=5)
        fields[label] = entry
    table = ttk.Treeview(content, columns=("id", "date", "category", "amount", "description"), show="headings")
    for key, label in zip(("id", "date", "category", "amount", "description"), ("ID", "Date", "Category", "Amount ৳", "Description")):
        table.heading(key, text=label)
    table.pack(fill="both", expand=True)

    def refresh():
        table.delete(*table.get_children())
        with get_connection() as connection:
            rows = connection.execute("SELECT id,spent_at,category,amount,description FROM expenses ORDER BY spent_at DESC,id DESC").fetchall()
        for row in rows:
            table.insert("", "end", values=tuple(row))

    def save():
        try:
            category = fields["Category"].get().strip()
            amount = int(fields["Amount ৳"].get())
            spent = date.fromisoformat(fields["Date YYYY-MM-DD"].get().strip()).isoformat()
            if not category or amount <= 0:
                raise ValueError
            description = fields["Description"].get().strip()
            selected = table.selection()
            with transaction() as connection:
                if selected:
                    expense_id = table.item(selected[0], "values")[0]
                    connection.execute("UPDATE expenses SET category=?,amount=?,spent_at=?,description=? WHERE id=?", (category, amount, spent, description, expense_id))
                    action = "expense_updated"
                else:
                    connection.execute("INSERT INTO expenses(category,amount,spent_at,description) VALUES(?,?,?,?)", (category, amount, spent, description))
                    action = "expense_created"
                connection.execute("INSERT INTO activity_log(action,details) VALUES(?,?)", (action, f"{category}; {amount}; {spent}"))
            refresh()
        except ValueError:
            messagebox.showerror("Validation", "Enter a category, positive whole taka amount, and valid date.", parent=root)

    def edit():
        selected = table.selection()
        if not selected:
            return
        values = table.item(selected[0], "values")
        for key, value in zip(("Date YYYY-MM-DD", "Category", "Amount ৳", "Description"), values[1:]):
            fields[key].delete(0, tk.END)
            fields[key].insert(0, value)

    def delete():
        selected = table.selection()
        if selected and messagebox.askyesno("Delete expense", "Delete selected expense?", parent=root):
            with transaction() as connection:
                expense_id = table.item(selected[0], "values")[0]
                connection.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
                connection.execute("INSERT INTO activity_log(action,details) VALUES('expense_deleted',?)", (f"Expense {expense_id}",))
            refresh()

    actions = tk.Frame(content, bg="#F3F6FC")
    actions.pack(fill="x", pady=8)
    tk.Button(actions, text="Save / update", command=save, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Load selected", command=edit, padx=12, pady=7).pack(side="left", padx=4)
    tk.Button(actions, text="Delete selected", command=delete, padx=12, pady=7).pack(side="left", padx=4)
    refresh()
