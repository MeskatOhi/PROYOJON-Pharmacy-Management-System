"""SQLite access and additive schema migrations for PROYOJON."""

from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3


PROJECT_DIR = Path(__file__).resolve().parent
_configured_path = os.environ.get("PROYOJON_DB_PATH")
if _configured_path:
    DB_PATH = Path(_configured_path).expanduser()
elif os.name == "nt":
    DB_PATH = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PROYOJON" / "proyojon.db"
else:
    DB_PATH = PROJECT_DIR / "database" / "proyojon.db"


def get_connection():
    """Return a configured connection; callers own and must close it."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    return connection


@contextmanager
def transaction():
    connection = get_connection()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database():
    """Apply additive, versioned schema changes without replacing user data."""
    with transaction() as connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS medicines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE,
            generic_name TEXT NOT NULL DEFAULT '',
            manufacturer TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT '',
            unit TEXT NOT NULL DEFAULT 'Unit',
            purchase_price INTEGER NOT NULL DEFAULT 0 CHECK(purchase_price >= 0),
            selling_price INTEGER NOT NULL DEFAULT 0 CHECK(selling_price >= 0),
            min_stock INTEGER NOT NULL DEFAULT 0 CHECK(min_stock >= 0),
            barcode TEXT UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medicine_id INTEGER NOT NULL REFERENCES medicines(id),
            batch_number TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            purchase_price INTEGER NOT NULL CHECK(purchase_price >= 0),
            selling_price INTEGER NOT NULL CHECK(selling_price >= 0),
            quantity INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
            supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
            purchase_date TEXT NOT NULL,
            UNIQUE(medicine_id, batch_number)
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT NOT NULL UNIQUE,
            customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
            sold_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            subtotal INTEGER NOT NULL CHECK(subtotal >= 0),
            discount INTEGER NOT NULL DEFAULT 0 CHECK(discount >= 0),
            total INTEGER NOT NULL CHECK(total >= 0),
            payment_method TEXT NOT NULL DEFAULT 'Cash',
            paid_amount INTEGER NOT NULL DEFAULT 0 CHECK(paid_amount >= 0),
            is_free INTEGER NOT NULL DEFAULT 0 CHECK(is_free IN (0, 1))
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
            batch_id INTEGER NOT NULL REFERENCES batches(id),
            medicine_id INTEGER NOT NULL REFERENCES medicines(id),
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price INTEGER NOT NULL CHECK(unit_price >= 0),
            unit_cost INTEGER NOT NULL CHECK(unit_cost >= 0)
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS customer_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL REFERENCES customers(id),
            sale_id INTEGER REFERENCES sales(id) ON DELETE SET NULL,
            amount INTEGER NOT NULL CHECK(amount > 0),
            payment_method TEXT NOT NULL DEFAULT 'Cash',
            paid_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            note TEXT NOT NULL DEFAULT ''
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
            purchased_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            total INTEGER NOT NULL CHECK(total >= 0),
            paid_amount INTEGER NOT NULL DEFAULT 0 CHECK(paid_amount >= 0),
            note TEXT NOT NULL DEFAULT ''
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS purchase_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL REFERENCES purchases(id) ON DELETE CASCADE,
            batch_id INTEGER NOT NULL REFERENCES batches(id),
            medicine_id INTEGER NOT NULL REFERENCES medicines(id),
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_cost INTEGER NOT NULL CHECK(unit_cost >= 0)
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS supplier_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
            purchase_id INTEGER REFERENCES purchases(id) ON DELETE SET NULL,
            amount INTEGER NOT NULL CHECK(amount > 0),
            paid_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            note TEXT NOT NULL DEFAULT ''
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS inventory_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL REFERENCES batches(id),
            change_quantity INTEGER NOT NULL,
            reason TEXT NOT NULL,
            reference_id INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount INTEGER NOT NULL CHECK(amount > 0),
            spent_at TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT ''
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        medicine_columns = {row[1] for row in connection.execute("PRAGMA table_info(medicines)")}
        for column in ("catalog_source", "catalog_reference"):
            if column not in medicine_columns:
                connection.execute(f"ALTER TABLE medicines ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
        for statement in (
            "CREATE INDEX IF NOT EXISTS idx_batches_medicine_expiry ON batches(medicine_id, expiry_date)",
            "CREATE INDEX IF NOT EXISTS idx_batches_expiry ON batches(expiry_date)",
            "CREATE INDEX IF NOT EXISTS idx_sales_sold_at ON sales(sold_at)",
            "CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales(customer_id)",
            "CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id)",
            "CREATE INDEX IF NOT EXISTS idx_inventory_batch_date ON inventory_transactions(batch_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(spent_at)",
        ):
            connection.execute(statement)
        connection.execute("PRAGMA user_version = 2")


def create_users_table():
    initialize_database()


def create_admin_user(username, password_hash):
    with transaction() as connection:
        connection.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?) "
            "ON CONFLICT(username) DO UPDATE SET password_hash = excluded.password_hash",
            (username, password_hash),
        )


def get_user_by_username(username):
    with get_connection() as connection:
        return connection.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()


def get_dashboard_summary():
    """Return live totals using integer currency units (minor units)."""
    with get_connection() as connection:
        total_medicines = connection.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
        total_stock = connection.execute("SELECT COALESCE(SUM(quantity), 0) FROM batches").fetchone()[0]
        low_stock = connection.execute("""SELECT COUNT(*) FROM (
            SELECT m.id FROM medicines m LEFT JOIN batches b ON b.medicine_id = m.id
            GROUP BY m.id HAVING m.min_stock > 0 AND COALESCE(SUM(b.quantity), 0) <= m.min_stock
        )""").fetchone()[0]
        expiring = connection.execute("""SELECT COUNT(*) FROM batches
            WHERE quantity > 0 AND expiry_date >= date('now','localtime')
            AND expiry_date <= date('now','localtime','+90 days')""").fetchone()[0]
        today_sales, today_profit = connection.execute("""SELECT
            COALESCE(SUM(s.total), 0),
            COALESCE(SUM(s.total-(SELECT COALESCE(SUM(si.unit_cost*si.quantity),0)
                                  FROM sale_items si WHERE si.sale_id=s.id)), 0)
            FROM sales s WHERE date(s.sold_at,'localtime')=date('now','localtime')""").fetchone()
        customer_due = connection.execute("""SELECT
            COALESCE((SELECT SUM(total-paid_amount) FROM sales WHERE customer_id IS NOT NULL AND is_free=0),0)
            - COALESCE((SELECT SUM(amount) FROM customer_payments WHERE sale_id IS NULL),0)""").fetchone()[0]
        recent_sales = connection.execute("""SELECT datetime(s.sold_at,'localtime') AS sold_at, s.invoice_number,
            COALESCE(c.name, 'Walk-in') AS customer, s.total, s.payment_method
            FROM sales s LEFT JOIN customers c ON c.id=s.customer_id
            ORDER BY s.id DESC LIMIT 8""").fetchall()
    return {
        "total_medicines": total_medicines,
        "total_stock": total_stock,
        "low_stock": low_stock,
        "expiring": expiring,
        "today_sales": today_sales,
        "today_profit": today_profit,
        "customer_due": max(0, customer_due),
        "recent_sales": recent_sales,
    }
