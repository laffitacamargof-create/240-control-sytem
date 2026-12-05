"""Read-only importer for the original Microsoft Jet/Access data.CAB database.

The source database is never modified. Tables are copied into SQLite with their
original table/column names (stored under legacy__ prefixes) for web access.
"""
from __future__ import annotations
import csv
import hashlib
import io
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

def _run(args: list[str], timeout: int = 180) -> str:
    p = subprocess.run(args, check=True, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return p.stdout

def inspect_access(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    if not source.is_file():
        return {"available": False, "reason": "database_file_missing", "path": str(source)}
    if not shutil.which("mdb-tables"):
        return {"available": False, "reason": "mdbtools_not_installed", "path": str(source)}
    tables = [x.strip() for x in _run(["mdb-tables", "-1", str(source)]).splitlines() if x.strip()]
    return {
        "available": True,
        "path": str(source),
        "size_bytes": source.stat().st_size,
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "tables": tables,
        "table_count": len(tables),
    }

def import_access(path: str | Path, connection) -> dict[str, Any]:
    """Import all user tables transactionally. Does not export records to logs."""
    source = Path(path)
    info = inspect_access(source)
    if not info.get("available"):
        return info
    fingerprint = info["sha256"]
    connection.execute("""CREATE TABLE IF NOT EXISTS _legacy_import_state (
        id INTEGER PRIMARY KEY CHECK(id=1), sha256 TEXT NOT NULL,
        source_name TEXT NOT NULL, imported_at TEXT NOT NULL, table_count INTEGER NOT NULL
    )""")
    prior = connection.execute("SELECT sha256 FROM _legacy_import_state WHERE id=1").fetchone()
    if prior and prior[0] == fingerprint:
        return {**info, "imported": False, "already_current": True}

    staged = []
    try:
        for original_name in info["tables"]:
            csv_text = _run(["mdb-export", str(source), original_name], timeout=300)
            reader = csv.reader(io.StringIO(csv_text))
            try:
                headers = next(reader)
            except StopIteration:
                headers = []
            if not headers:
                continue
            safe_name = "legacy__" + original_name
            cols = [str(c or f"column_{i+1}") for i, c in enumerate(headers)]
            quoted = [ '"' + c.replace('"', '""') + '"' for c in cols ]
            table_sql = '"' + safe_name.replace('"', '""') + '"'
            connection.execute(f"DROP TABLE IF EXISTS {table_sql}")
            connection.execute(
                f"CREATE TABLE {table_sql} (" +
                ", ".join(f"{c} TEXT" for c in quoted) + ")"
            )
            placeholders = ",".join("?" for _ in cols)
            insert_sql = f"INSERT INTO {table_sql} ({','.join(quoted)}) VALUES ({placeholders})"
            count = 0
            batch = []
            for row in reader:
                if len(row) < len(cols):
                    row += [""] * (len(cols)-len(row))
                elif len(row) > len(cols):
                    row = row[:len(cols)]
                batch.append(row)
                if len(batch) >= 500:
                    connection.executemany(insert_sql, batch)
                    count += len(batch)
                    batch.clear()
            if batch:
                connection.executemany(insert_sql, batch)
                count += len(batch)
            staged.append({"name": original_name, "rows": count, "columns": len(cols)})
        from datetime import datetime, timezone
        connection.execute("DELETE FROM _legacy_import_state")
        connection.execute(
            "INSERT INTO _legacy_import_state(id,sha256,source_name,imported_at,table_count) VALUES(1,?,?,?,?)",
            (fingerprint, source.name, datetime.now(timezone.utc).isoformat(), len(staged))
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return {**info, "imported": True, "already_current": False, "tables_imported": staged}

def read_legacy_tables(connection) -> list[dict[str, Any]]:
    exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='_legacy_import_state'"
    ).fetchone()
    if not exists:
        return []
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%' ORDER BY name"
    ).fetchall()
    result = []
    for (name,) in rows:
        count = connection.execute('SELECT COUNT(*) FROM "' + name.replace('"','""') + '"').fetchone()[0]
        cols = [r[1] for r in connection.execute('PRAGMA table_info("' + name.replace('"','""') + '")')]
        result.append({"name": name.removeprefix("legacy__"), "rows": count, "columns": cols})
    return result
