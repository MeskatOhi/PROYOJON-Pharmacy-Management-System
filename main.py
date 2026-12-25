import tkinter as tk
from tkinter import messagebox
from database import initialize_database
from screens.login import show_login

root = tk.Tk()
try:
    initialize_database()
except Exception as error:
    root.withdraw()
    messagebox.showerror("Database Error", f"PROYOJON could not open its database.\n\n{error}")
    raise

show_login(root)

root.mainloop()
