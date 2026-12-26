import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from database import DB_PATH, get_connection, transaction
from services.backup import create_backup, restore_backup, validate_backup
from services.security import hash_password
from components.sidebar import screen_frame


def show_screen(root):
    content = screen_frame(root, "Settings")
    pharmacy = tk.LabelFrame(content, text="Pharmacy information", bg="white", padx=12, pady=12)
    pharmacy.pack(fill="x", pady=(0, 14))
    entries = {}
    for key, label in (("pharmacy_name", "Pharmacy name"), ("phone", "Phone"), ("address", "Address")):
        tk.Label(pharmacy, text=label, bg="white").pack(anchor="w", pady=(5, 2))
        entry = tk.Entry(pharmacy, width=60)
        entry.pack(fill="x", ipady=5)
        entries[key] = entry
    with get_connection() as connection:
        stored = {row["key"]: row["value"] for row in connection.execute("SELECT key,value FROM settings")}
    for key, entry in entries.items():
        entry.insert(0, stored.get(key, ""))

    def save_settings():
        with transaction() as connection:
            for key, entry in entries.items():
                connection.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, entry.get().strip()))
        messagebox.showinfo("Saved", "Pharmacy information saved.", parent=root)

    tk.Button(pharmacy, text="Save information", command=save_settings, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(anchor="w", pady=10)
    account = tk.LabelFrame(content, text="User accounts", bg="white", padx=12, pady=12)
    account.pack(fill="x", pady=(0, 14))
    username = tk.Entry(account, width=28)
    password = tk.Entry(account, width=28, show="*")
    tk.Label(account, text="Username", bg="white").grid(row=0, column=0, sticky="w", padx=5)
    username.grid(row=1, column=0, padx=5, pady=5, ipady=5)
    tk.Label(account, text="New password", bg="white").grid(row=0, column=1, sticky="w", padx=5)
    password.grid(row=1, column=1, padx=5, pady=5, ipady=5)

    def update_user():
        name, secret = username.get().strip(), password.get()
        if not name or len(secret) < 8:
            messagebox.showerror("Validation", "Enter a username and a password of at least 8 characters.", parent=root)
            return
        with transaction() as connection:
            connection.execute("INSERT INTO users(username,password_hash) VALUES(?,?) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash", (name, hash_password(secret)))
        password.delete(0, tk.END)
        messagebox.showinfo("Account saved", "User password saved securely.", parent=root)

    tk.Button(account, text="Create / reset account", command=update_user, padx=12, pady=7).grid(row=1, column=2, padx=8)
    user_table = ttk.Treeview(account, columns=("id", "username", "created"), show="headings", height=4)
    for key, label in zip(("id", "username", "created"), ("ID", "Username", "Created")):
        user_table.heading(key, text=label)
    user_table.grid(row=2, column=0, columnspan=3, sticky="ew", padx=5, pady=8)

    def refresh_users():
        user_table.delete(*user_table.get_children())
        with get_connection() as connection:
            for row in connection.execute("SELECT id,username,created_at FROM users ORDER BY username"):
                user_table.insert("", "end", values=tuple(row))

    def delete_user():
        chosen = user_table.selection()
        if not chosen:
            messagebox.showinfo("Select user", "Select a user account first.", parent=root)
            return
        user_id, name = user_table.item(chosen[0], "values")[:2]
        if not messagebox.askyesno("Delete user", f"Delete account '{name}'?", parent=root):
            return
        with transaction() as connection:
            if connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] <= 1:
                messagebox.showerror("Cannot delete", "At least one user account must remain.", parent=root)
                return
            connection.execute("DELETE FROM users WHERE id=?", (user_id,))
        refresh_users()

    tk.Button(account, text="Delete selected account", command=delete_user, padx=12, pady=7).grid(row=3, column=0, sticky="w", padx=5)
    refresh_users()
    backup = tk.LabelFrame(content, text="Database backup and restore", bg="white", padx=12, pady=12)
    backup.pack(fill="x", pady=(0, 14))
    tk.Label(backup, text=f"Active database: {DB_PATH}", bg="white", anchor="w", wraplength=800).pack(fill="x", pady=(0, 8))

    def do_backup():
        path = filedialog.asksaveasfilename(parent=root, initialdir=str(DB_PATH.parent / "backups"), initialfile="proyojon-backup.db", defaultextension=".db", filetypes=(("SQLite database", "*.db"),))
        if path:
            try:
                created = create_backup(path)
                messagebox.showinfo("Backup complete", f"Validated backup saved to:\n{created}", parent=root)
            except Exception as error:
                messagebox.showerror("Backup failed", str(error), parent=root)

    def do_restore():
        path = filedialog.askopenfilename(parent=root, filetypes=(("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")))
        if not path:
            return
        if not validate_backup(path, require_application=True):
            messagebox.showerror("Invalid backup", "The selected file is not a valid PROYOJON SQLite backup.", parent=root)
            return
        if messagebox.askyesno("Confirm restore", "Restore this backup? A validated backup of the active database will be created first. The application will close after restoring.", parent=root):
            try:
                restore_backup(path, confirmed=True)
                messagebox.showinfo("Restore complete", "Database restored. Restart PROYOJON to continue.", parent=root)
                root.destroy()
            except Exception as error:
                messagebox.showerror("Restore failed", str(error), parent=root)

    buttons = tk.Frame(backup, bg="white")
    buttons.pack(anchor="w")
    tk.Button(buttons, text="Create backup", command=do_backup, bg="#2563EB", fg="white", relief="flat", padx=12, pady=7).pack(side="left", padx=(0, 8))
    tk.Button(buttons, text="Restore backup", command=do_restore, padx=12, pady=7).pack(side="left")
    tk.Label(content, text="PROYOJON Offline Pharmacy Management System", fg="#64748B", bg="#F3F6FC").pack(anchor="w", pady=8)
