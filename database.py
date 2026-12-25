
import sqlite3
import os


# Database File Path
DB_PATH = os.path.join(
    os.path.dirname(__file__),
    "database",
    "proyojon.db"
)


# Database Connection
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    return connection


# Create Users Table
def create_users_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# Create or Update Admin User
def create_admin_user(username, password_hash):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash)
        VALUES (?, ?)
        ON CONFLICT(username)
        DO UPDATE SET password_hash = excluded.password_hash
    """, (username, password_hash))

    connection.commit()
    connection.close()


# Get User By Username
def get_user_by_username(username):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    )

    user = cursor.fetchone()
    connection.close()

    return user
