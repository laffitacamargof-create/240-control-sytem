"""LEGACY: el historial global vive en Supabase (triggers + sync events,
20270102130000). Este modulo HF ya no se usa en el panel.

Immutable global platform-administrator audit records in the private HF dataset.

Only non-secret metadata is accepted. Each event is a separate immutable JSON
object so concurrent administrators do not overwrite a shared append-only file.
"""
from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
import json
import os
import re
import uuid
from typing import Any


_ALLOWED_DETAIL_KEYS = {
    "name", "code", "chain_id", "business_id", "business_name",
    "business_code", "login_username", "owner_username", "label",
    "target_id", "target_type", "active",
}


def _config():
    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    if not repo_id or not token:
        raise RuntimeError("El almacenamiento privado de auditoría no está configurado.")
    return repo_id, token


def _safe_details(details: dict[str, Any] | None) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in (details or {}).items():
        safe_key = key[2:] if key.startswith("p_") else key
        if safe_key not in _ALLOWED_DETAIL_KEYS or value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            clean[safe_key] = str(value)[:200] if isinstance(value, str) else value
    return clean


def write_platform_audit(
    actor_id: str,
    actor_name: str,
    action: str,
    details: dict[str, Any] | None = None,
    *,
    api_factory=None,
    now: datetime | None = None,
) -> dict[str, Any]:
    repo_id, token = _config()
    from huggingface_hub import HfApi
    api = (api_factory or HfApi)(token=token)
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    event_id = uuid.uuid4().hex
    event = {
        "event_id": event_id,
        "created_at": stamp.isoformat(),
        "actor_id": str(actor_id or "")[:100],
        "actor_name": str(actor_name or "")[:100],
        "action": re.sub(r"[^a-z0-9_.-]", "", str(action).lower())[:80],
        "details": _safe_details(details),
    }
    path = f"platform/audit/{stamp:%Y/%m/%d}/{stamp:%H%M%S%f}_{event_id}.json"
    api.upload_file(
        path_or_fileobj=BytesIO(json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode("utf-8")),
        path_in_repo=path,
        repo_id=repo_id,
        repo_type="dataset",
        commit_message=f"Platform audit event {event_id}",
    )
    return {"event_id": event_id, "created_at": event["created_at"], "persisted": True}


def list_platform_audit(
    limit: int = 100,
    offset: int = 0,
    *,
    api_factory=None,
    download_fn=None,
) -> dict[str, Any]:
    repo_id, token = _config()
    from huggingface_hub import HfApi, hf_hub_download
    api = (api_factory or HfApi)(token=token)
    files = api.list_repo_files(repo_id=repo_id, repo_type="dataset", token=token)
    paths = sorted(
        (p for p in files if p.startswith("platform/audit/") and p.endswith(".json")),
        reverse=True,
    )
    safe_limit = max(1, min(int(limit), 500))
    safe_offset = max(0, int(offset))
    page = paths[safe_offset:safe_offset + safe_limit]
    downloader = download_fn or hf_hub_download
    items = []
    for path in page:
        local_path = downloader(
            repo_id=repo_id, repo_type="dataset", filename=path, token=token
        )
        with open(local_path, "r", encoding="utf-8") as handle:
            event = json.load(handle)
        items.append(event)
    return {"items": items, "total": len(paths), "limit": safe_limit, "offset": safe_offset}
