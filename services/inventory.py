"""Transactional inventory operations shared by the UI and tests."""

from datetime import date

from database import get_connection, transaction


def receive_batch(medicine_id, batch_number, expiry_date, purchase_price, selling_price, quantity, supplier_id=None, purchase_date=None):
    batch_number = str(batch_number).strip()
    try:
        expiry_date = date.fromisoformat(str(expiry_date)).isoformat()
        purchase_date = date.fromisoformat(str(purchase_date or date.today().isoformat())).isoformat()
    except ValueError as error:
        raise ValueError("Expiry and purchase dates must use YYYY-MM-DD.") from error
    if not batch_number or int(quantity) <= 0 or min(int(purchase_price), int(selling_price)) < 0:
        raise ValueError("Batch number, positive quantity, and non-negative prices are required.")
    with transaction() as connection:
        existing = connection.execute("SELECT id FROM batches WHERE medicine_id=? AND batch_number=?", (medicine_id, batch_number)).fetchone()
        if existing:
            batch_id = existing[0]
            connection.execute("""UPDATE batches SET quantity=quantity+?,expiry_date=?,purchase_price=?,selling_price=?,supplier_id=? WHERE id=?""",
                               (int(quantity), expiry_date, int(purchase_price), int(selling_price), supplier_id, batch_id))
        else:
            cursor = connection.execute("""INSERT INTO batches(medicine_id,batch_number,expiry_date,purchase_price,selling_price,quantity,supplier_id,purchase_date)
                VALUES(?,?,?,?,?,?,?,?)""", (medicine_id, batch_number, expiry_date, int(purchase_price), int(selling_price), int(quantity), supplier_id, purchase_date))
            batch_id = cursor.lastrowid
        connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason) VALUES(?,?,'Stock received')", (batch_id, int(quantity)))
        connection.execute("UPDATE medicines SET purchase_price=?,selling_price=? WHERE id=?", (int(purchase_price), int(selling_price), medicine_id))
        connection.execute("INSERT INTO activity_log(action,details) VALUES('inventory_receive',?)", (f"Batch {batch_number}: +{int(quantity)} units",))
    return batch_id


def adjust_batch_stock(batch_id, delta, reason):
    delta = int(delta)
    reason = str(reason).strip()
    if delta == 0 or not reason:
        raise ValueError("Enter a non-zero quantity change and a reason.")
    with transaction() as connection:
        updated = connection.execute("UPDATE batches SET quantity=quantity+? WHERE id=? AND quantity+?>=0", (delta, batch_id, delta))
        if updated.rowcount != 1:
            exists = connection.execute("SELECT 1 FROM batches WHERE id=?", (batch_id,)).fetchone()
            if not exists:
                raise ValueError("Batch no longer exists.")
            raise ValueError("Stock adjustment would make quantity negative.")
        connection.execute("INSERT INTO inventory_transactions(batch_id,change_quantity,reason) VALUES(?,?,?)", (batch_id, delta, f"Manual adjustment: {reason}"))
        connection.execute("INSERT INTO activity_log(action,details) VALUES('inventory_adjustment',?)", (f"Batch {batch_id}: {delta:+d} units; {reason}",))


def get_batch_movements(batch_id):
    with get_connection() as connection:
        return connection.execute("SELECT created_at,change_quantity,reason FROM inventory_transactions WHERE batch_id=? ORDER BY id DESC", (batch_id,)).fetchall()
