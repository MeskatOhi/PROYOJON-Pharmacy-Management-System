# PROYOJON Pharmacy Management System

PROYOJON is an offline Tkinter desktop application backed by SQLite. It uses whole Bangladeshi taka values and stores its database locally.

## Run on macOS

1. Install Python 3.10 or newer.
2. From this folder, run `python3 main.py`.
3. If no account exists, run `python3 create_admin.py` to create one.

The macOS development database is `database/proyojon.db`. Before migrations, the application ensures a validated automatic backup exists for the local day in `database/backups/`, then applies additive schema updates.

## Windows 11

1. Install Python 3.10 or newer and select **Add Python to PATH**.
2. Open PowerShell in the project folder.
3. Run `py -m venv .venv`, then `.venv\Scripts\Activate.ps1`.
4. Run `py main.py`.
5. On first run, use `py create_admin.py` to create a login account.

On Windows, the active database is stored under `%LOCALAPPDATA%\PROYOJON\proyojon.db`, so it is writable without administrator access. The application does not require internet access.

## Backup and recovery

Use **Settings → Create backup** to save a backup somewhere safe. Use **Settings → Restore backup** to validate and restore a SQLite backup. Restore creates a validated backup of the current database first and asks for confirmation before replacing it.

Keep backup copies on a separate device. Do not email or commit the database, backups, or credentials to source control.

## Current modules

- Dashboard summary and recent sales
- Medicine catalog and batch inventory
- FEFO point of sale, free medicine records, due sales, and invoice history
- Customer records, repayments, and transaction history
- Supplier records, multi-item purchases, and payments
- Sales, purchase, profit, stock, due, expiry, and expense reports with CSV export
- Expenses, pharmacy settings, user accounts, and database backup/restore

## Windows executable build

Build and smoke test the app on a Windows machine before distributing it. With Python active, install PyInstaller and build with:

```powershell
py -m pip install pyinstaller
py -m PyInstaller --noconsole --name PROYOJON main.py
```

The generated executable is under `dist\PROYOJON`. Keep the writable database in `%LOCALAPPDATA%`; do not bundle a live pharmacy database into the executable.

## Verification

Python syntax and isolated SQLite workflow checks are run during development. GUI interaction and Windows packaging must also be checked on the target Windows 11 computer before operational use.

## Medicine catalog snapshot

The project includes `catalog/bdmeddata_allopathic_v5.csv`, a three-field allopathic catalog derived from the BDMedData Kaggle version 5 archive. It contains 32,552 complete unique Human/Veterinary rows. Unclassified source rows are kept in `catalog/review_unclassified_use_v5.csv`. Provenance and deduplication counts are recorded in `catalog/catalog-source.md`. The current live database was imported from this catalog with no batches, quantities, supplier links, or prices. This is a sourced snapshot, not a guarantee that the catalog is complete or current; validate changes against current DGDA and company information before use.
