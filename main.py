import tkinter as tk
from tkinter import messagebox
from database import initialize_database
from screens.login import show_login
from services.backup import create_daily_backup

root = tk.Tk()
try:
    create_daily_backup()
    initialize_database()
except Exception as error:
    root.withdraw()
    messagebox.showerror("Database Error", f"PROYOJON could not open its database.\n\n{error}")
    raise

show_login(root)

root.mainloop()
