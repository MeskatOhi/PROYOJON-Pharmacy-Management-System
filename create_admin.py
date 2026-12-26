
from database import create_users_table, create_admin_user
from services.backup import create_backup
from services.security import hash_password
from getpass import getpass


# Create Users Table
create_backup()
create_users_table()

print("=== PROYOJON ADMIN SETUP ===")

# Get Username
username = input("Enter Admin Username: ").strip()

# Get Password
password = getpass("Enter New Admin Password: ")
confirm_password = getpass("Confirm New Admin Password: ")


if not username or not password:

    print("Username and Password cannot be empty!")

elif password != confirm_password:

    print("Passwords do not match!")

else:

    password_hash = hash_password(password)

    create_admin_user(username, password_hash)

    print("Admin Account Setup Completed!")
    print("You can now login with your new password.")
