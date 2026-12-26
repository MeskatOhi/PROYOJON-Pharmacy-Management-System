"""Offline import of medicine/product names from a user supplied CSV."""

import csv
import re
from pathlib import Path

from database import transaction


def _normalize(value):
    return re.sub(r"\s+", " ", value.strip()).casefold()


def import_catalog_csv(path, source_name="User-provided CSV", source_reference=""):
    """Import validated brand, manufacturer and generic rows without updating records.

    Returns counts and row-level rejections. Duplicate identity is the normalized
    (brand, manufacturer, generic) tuple, both within the file and in SQLite.
    """
    path = Path(path)
    source_name = str(source_name or "").strip()
    source_reference = str(source_reference or "").strip()
    if not source_name:
        raise ValueError("A source name is required for provenance tracking.")
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError("CSV must include Brand/Medicine Name, Manufacturer, and Generic Name headers.")
        headers = {_normalize(header): header for header in reader.fieldnames if header}
        aliases = {
            "name": ("brand/medicine name", "brand name", "medicine name", "product name", "brand", "name"),
            "manufacturer": ("manufacturer", "pharmaceutical company", "company", "maker"),
            "generic_name": ("generic name", "generic", "generic composition", "active ingredients"),
        }
        selected = {}
        for field, options in aliases.items():
            match = next((headers[option] for option in options if option in headers), None)
            if match is None:
                raise ValueError(f"Missing required CSV column for {field.replace('_', ' ')}.")
            selected[field] = match

        accepted = []
        rejected = []
        file_seen = set()
        duplicate_rows = 0
        for line_number, row in enumerate(reader, start=2):
            values = {field: (row.get(column) or "").strip() for field, column in selected.items()}
            missing = [field.replace("_", " ") for field, value in values.items() if not value]
            if missing:
                rejected.append({"line": line_number, **values, "reason": "Missing: " + ", ".join(missing)})
                continue
            identity = tuple(_normalize(values[field]) for field in ("name", "manufacturer", "generic_name"))
            if identity in file_seen:
                duplicate_rows += 1
                continue
            file_seen.add(identity)
            accepted.append((line_number, values, identity))

    imported = 0
    skipped = duplicate_rows
    with transaction() as connection:
        existing = {
            tuple(_normalize(row[key]) for key in ("name", "manufacturer", "generic_name"))
            for row in connection.execute("SELECT name,manufacturer,generic_name FROM medicines")
        }
        for line_number, values, identity in accepted:
            if identity in existing:
                skipped += 1
                continue
            connection.execute("""INSERT INTO medicines(name,manufacturer,generic_name,catalog_source,catalog_reference)
                VALUES(?,?,?,?,?)""", (values["name"], values["manufacturer"], values["generic_name"], source_name, source_reference))
            existing.add(identity)
            imported += 1
    return {"imported": imported, "skipped": skipped, "rejected": len(rejected), "rejected_rows": rejected}


def write_catalog_template(path):
    """Write an editable three-column CSV template."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as destination:
        writer = csv.writer(destination)
        writer.writerow(("Brand/Medicine Name", "Manufacturer", "Generic Name"))
    return path
