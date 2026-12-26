import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import date, timedelta

from database import get_connection
from components.sidebar import screen_frame


def show_screen(root):
    content = screen_frame(root, "Reports")
    controls = tk.Frame(content, bg="#F3F6FC")
    controls.pack(fill="x", pady=(0, 12))
    start_var = tk.StringVar(value=(date.today() - timedelta(days=6)).isoformat())
    end_var = tk.StringVar(value=date.today().isoformat())
    report_var = tk.StringVar(value="Sales")
    ttk.Combobox(controls, textvariable=report_var, values=("Sales", "Purchases", "Profit", "Stock", "Low Stock", "Expiring", "Customer Due", "Supplier Due", "Expenses"), state="readonly", width=18).pack(side="left", padx=4)
    tk.Label(controls, text="From", bg="#F3F6FC").pack(side="left")
    tk.Entry(controls, textvariable=start_var, width=12).pack(side="left", padx=4, ipady=4)
    tk.Label(controls, text="To", bg="#F3F6FC").pack(side="left")
    tk.Entry(controls, textvariable=end_var, width=12).pack(side="left", padx=4, ipady=4)
    columns = ("a", "b", "c", "d", "e")
    table = ttk.Treeview(content, columns=columns, show="headings")
    table.pack(fill="both", expand=True)
    data = []

    def refresh():
        nonlocal data
        try:
            start = date.fromisoformat(start_var.get()).isoformat()
            end = date.fromisoformat(end_var.get()).isoformat()
            if start > end:
                raise ValueError("Start date must be on or before end date")
        except ValueError as error:
            messagebox.showerror("Invalid date", str(error), parent=root)
            return
        kind = report_var.get()
        with get_connection() as connection:
            if kind == "Sales":
                headers = ("Date", "Invoice", "Customer", "Total ৳", "Paid ৳")
                rows = connection.execute("SELECT datetime(s.sold_at,'localtime'),s.invoice_number,COALESCE(c.name,'Walk-in'),s.total,s.paid_amount FROM sales s LEFT JOIN customers c ON c.id=s.customer_id WHERE date(s.sold_at,'localtime') BETWEEN ? AND ? ORDER BY s.id DESC", (start, end)).fetchall()
            elif kind == "Purchases":
                headers = ("Date", "Supplier", "Total ৳", "Paid ৳", "Due ৳")
                rows = connection.execute("SELECT datetime(p.purchased_at,'localtime'),COALESCE(s.name,'Unassigned'),p.total,p.paid_amount,p.total-p.paid_amount FROM purchases p LEFT JOIN suppliers s ON s.id=p.supplier_id WHERE date(p.purchased_at,'localtime') BETWEEN ? AND ? ORDER BY p.id DESC", (start, end)).fetchall()
            elif kind == "Profit":
                headers = ("Date", "Sales ৳", "COGS ৳", "Expenses ৳", "Net ৳")
                rows = connection.execute("""SELECT dates.day,COALESCE(s.total,0),COALESCE(c.cost,0),COALESCE(e.amount,0),
                    COALESCE(s.total,0)-COALESCE(c.cost,0)-COALESCE(e.amount,0)
                    FROM (SELECT date(sold_at,'localtime') day FROM sales WHERE date(sold_at,'localtime') BETWEEN ? AND ? UNION SELECT spent_at FROM expenses WHERE spent_at BETWEEN ? AND ?) dates
                    LEFT JOIN (SELECT date(sold_at,'localtime') day,SUM(total) total FROM sales GROUP BY date(sold_at,'localtime')) s ON s.day=dates.day
                    LEFT JOIN (SELECT date(sa.sold_at,'localtime') day,SUM((si.unit_cost*si.quantity)) cost FROM sales sa JOIN sale_items si ON si.sale_id=sa.id GROUP BY date(sa.sold_at,'localtime')) c ON c.day=dates.day
                    LEFT JOIN (SELECT spent_at day,SUM(amount) amount FROM expenses GROUP BY spent_at) e ON e.day=dates.day
                    ORDER BY dates.day DESC""", (start, end, start, end)).fetchall()
            elif kind == "Stock":
                headers = ("Medicine", "Batch", "Expiry", "Quantity", "Price ৳")
                rows = connection.execute("SELECT m.name,b.batch_number,b.expiry_date,b.quantity,b.selling_price FROM batches b JOIN medicines m ON m.id=b.medicine_id ORDER BY m.name,b.expiry_date").fetchall()
            elif kind == "Low Stock":
                headers = ("Medicine", "Category", "Stock", "Minimum", "Unit")
                rows = connection.execute("SELECT m.name,m.category,COALESCE(SUM(b.quantity),0),m.min_stock,m.unit FROM medicines m LEFT JOIN batches b ON b.medicine_id=m.id GROUP BY m.id HAVING m.min_stock>0 AND COALESCE(SUM(b.quantity),0)<=m.min_stock ORDER BY m.name").fetchall()
            elif kind == "Expiring":
                headers = ("Medicine", "Batch", "Expiry", "Quantity", "Days left")
                rows = connection.execute("SELECT m.name,b.batch_number,b.expiry_date,b.quantity,julianday(b.expiry_date)-julianday(date('now','localtime')) FROM batches b JOIN medicines m ON m.id=b.medicine_id WHERE b.quantity>0 AND b.expiry_date<=date('now','localtime','+90 days') ORDER BY b.expiry_date").fetchall()
            elif kind == "Customer Due":
                headers = ("Customer", "Phone", "Sales ৳", "Paid ৳", "Due ৳")
                rows = connection.execute("""SELECT c.name,c.phone,
                    COALESCE((SELECT SUM(s.total) FROM sales s WHERE s.customer_id=c.id),0),
                    COALESCE((SELECT SUM(s.paid_amount) FROM sales s WHERE s.customer_id=c.id),0),
                    COALESCE((SELECT SUM(CASE WHEN s.is_free=0 THEN s.total-s.paid_amount ELSE 0 END) FROM sales s WHERE s.customer_id=c.id),0)
                    -COALESCE((SELECT SUM(p.amount) FROM customer_payments p WHERE p.customer_id=c.id AND p.sale_id IS NULL),0)
                    FROM customers c WHERE EXISTS(SELECT 1 FROM sales s WHERE s.customer_id=c.id)
                    ORDER BY c.name""").fetchall()
                rows = [row for row in rows if row[4] > 0]
            elif kind == "Supplier Due":
                headers = ("Supplier", "Phone", "Purchases ৳", "Paid ৳", "Due ৳")
                rows = connection.execute("SELECT s.name,s.phone,COALESCE(SUM(p.total),0),COALESCE(SUM(p.paid_amount),0),COALESCE(SUM(p.total-p.paid_amount),0) FROM suppliers s LEFT JOIN purchases p ON p.supplier_id=s.id GROUP BY s.id HAVING COALESCE(SUM(p.total-p.paid_amount),0)>0 ORDER BY s.name").fetchall()
            else:
                headers = ("Date", "Category", "Amount ৳", "Description", "")
                rows = connection.execute("SELECT spent_at,category,amount,description,'' FROM expenses WHERE spent_at BETWEEN ? AND ? ORDER BY spent_at DESC", (start, end)).fetchall()
        data = [headers] + [tuple(row) for row in rows]
        table.delete(*table.get_children())
        for column, heading in zip(columns, headers):
            table.heading(column, text=heading)
        for row in rows:
            table.insert("", "end", values=tuple(row))

    def export_csv():
        if not data:
            refresh()
        path = filedialog.asksaveasfilename(parent=root, defaultextension=".csv", filetypes=(("CSV files", "*.csv"),))
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerows(data)
            messagebox.showinfo("Export complete", f"Report saved to:\n{path}", parent=root)
        except OSError as error:
            messagebox.showerror("Export failed", str(error), parent=root)

    tk.Button(controls, text="Run report", command=refresh, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(side="left", padx=8)
    tk.Button(controls, text="Export CSV", command=export_csv, padx=12, pady=7).pack(side="left")
    refresh()
