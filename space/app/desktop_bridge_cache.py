"""Durable cached read model for the last completed desktop POS query."""
from __future__ import annotations

import json
from datetime import datetime, timezone


def latest_pos_snapshot(connection, business_id: str, department_id: int | None = None,
                        now: datetime | None = None) -> dict:
    if department_id is None:
        row = connection.execute("""SELECT id,result_json,payload_json,updated_at
            FROM desktop_bridge_commands
            WHERE business_id=? AND command_type='pull_pos_sales' AND status='completed'
            ORDER BY updated_at DESC LIMIT 1""", (business_id,)).fetchone()
    else:
        row = connection.execute("""SELECT id,result_json,payload_json,updated_at
            FROM desktop_bridge_commands
            WHERE business_id=? AND command_type='pull_pos_sales' AND status='completed'
              AND CAST(json_extract(payload_json,'$.department_id') AS INTEGER)=?
            ORDER BY updated_at DESC LIMIT 1""", (business_id, department_id)).fetchone()
    if not row:
        raise LookupError("No existe una lectura completada para este negocio/departamento.")
    result = json.loads(row["result_json"] or "{}")
    payload = json.loads(row["payload_json"] or "{}")
    stamp = row["updated_at"]
    try:
        captured = datetime.fromisoformat(stamp)
        current = now or datetime.now(timezone.utc)
        age_seconds = max(0, int((current - captured).total_seconds()))
    except (TypeError, ValueError):
        age_seconds = None
    return {"id": row["id"], "status": "cached", "department_id": payload.get("department_id"),
            "caja_ids": payload.get("caja_ids", []), "snapshot_at": stamp,
            "age_seconds": age_seconds, "is_stale": age_seconds is None or age_seconds > 900,
            "source": "last_completed_desktop_pos_read", "result": result}
