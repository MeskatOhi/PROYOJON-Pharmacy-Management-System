
import tkinter as tk

from database import get_user_by_username
from services.security import verify_password
from screens.dashboard import show_dashboard
from database import transaction


def show_login(root):

    # Main Window
    root.title("PROYOJON")
    root.geometry("1200x750")
    root.minsize(850, 550)
    root.configure(bg="#F3F6FC")

    # Main Frame
    main_frame = tk.Frame(
        root,
        bg="#F3F6FC"
    )
    main_frame.pack(fill="both", expand=True)

    # Login Card
    login_card = tk.Frame(
        main_frame,
        bg="white",
        width=420,
        height=500
    )
    login_card.place(relx=0.5, rely=0.5, anchor="center")
    login_card.pack_propagate(False)

    # Pharmacy Title
    title = tk.Label(
        login_card,
        text="PROYOJON",
        font=("Arial", 27, "bold"),
        fg="#2563EB",
        bg="white"
    )
    title.pack(pady=(45, 5))

    # Username Label
    username_label = tk.Label(
        login_card,
        text="Username",
        font=("Arial", 11, "bold"),
        fg="#334155",
        bg="white",
        anchor="w"
    )
    username_label.pack(fill="x", padx=45)

    # Username Entry
    username_entry = tk.Entry(
        login_card,
        font=("Arial", 12),
        bg="white",
        fg="#1C1E21",
        relief="solid",
        bd=1,
        insertbackground="#1C1E21",
        highlightthickness=1,
        highlightbackground="#CBD5E1",
        highlightcolor="#2563EB"
    )
    username_entry.pack(
        fill="x",
        padx=45,
        ipady=10,
        pady=(8, 20)
    )

    # Password Label
    password_label = tk.Label(
        login_card,
        text="Password",
        font=("Arial", 11, "bold"),
        fg="#334155",
        bg="white",
        anchor="w"
    )
    password_label.pack(fill="x", padx=45)

    # Password Entry
    password_entry = tk.Entry(
        login_card,
        font=("Arial", 12),
        bg="white",
        fg="#334155",
        relief="solid",
        bd=1,
        insertbackground="#1C1E21",
        highlightthickness=1,
        highlightbackground="#CBD5E1",
        highlightcolor="#2563EB",
        show="*"
    )
    password_entry.pack(
        fill="x",
        padx=45,
        ipady=10,
        pady=(8, 25)
    )

    # Show Password Variable
    show_password = tk.BooleanVar(value=False)

    # Toggle Password Visibility
    def toggle_password():
        if show_password.get():
            password_entry.config(show="*")
            show_password.set(False)
        else:
            password_entry.config(show="")
            show_password.set(True)

    # Show Password Checkbox
    show_button = tk.Checkbutton(
        login_card,
        text="Show Password",
        variable=show_password,
        command=toggle_password,
        bg="white",
        fg="#64748B",
        activebackground="white",
        relief="flat"
    )
    show_button.pack(
        anchor="e",
        padx=45,
        pady=(5, 15)
    )

    # Login Message
    message_label = tk.Label(
        login_card,
        text="",
        font=("Arial", 10),
        bg="white"
    )
    message_label.pack(pady=10)

    # Login Function
    def login():

        username = username_entry.get().strip()
        password = password_entry.get()

        if not username and not password:
            message_label.config(
                text="Please enter username and password!",
                fg="#DC2626"
            )

        elif not username:
            message_label.config(
                text="Please enter your username!",
                fg="#DC2626"
            )

        elif not password:
            message_label.config(
                text="Please enter your password!",
                fg="#DC2626"
            )

        else:
            user = get_user_by_username(username)

            if user and verify_password(password, user[2]):
                with transaction() as connection:
                    connection.execute("INSERT INTO activity_log(user_id,action,details) VALUES(?,?,?)", (user[0], "login", "Successful login"))
                root.unbind("<Return>")
                show_dashboard(root)

            else:
                message_label.config(
                    text="Invalid Username or Password!",
                    fg="#DC2626"
                )

                password_entry.delete(0, tk.END)
                password_entry.focus_set()

    # Login Button
    login_button = tk.Button(
        login_card,
        text="LOGIN",
        font=("Arial", 12, "bold"),
        bg="white",
        fg="black",
        activebackground="black",
        activeforeground="white",
        relief="flat",
        bd=0,
        height=2,
        command=login
    )
    login_button.pack(fill="x", padx=45)

    # Enter Key Login
    root.bind("<Return>", lambda event: login())

    # Focus Username Entry
    username_entry.focus_set()
