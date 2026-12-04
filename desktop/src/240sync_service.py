"""240Sync: per-user Windows background watcher for a demo or business Access file.

Credentials stay in Windows Credential Manager (keyring); config/state contain no tokens.
The watcher uploads only after the file is stable and readable, and retries offline failures.
"""
from __future__ import annotations
import hashlib
import json
import os
import signal
import time
from pathlib import Path

import keyring
import requests

APP_NAME = "240 Control System"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "ControlSystem240"
CONFIG = APP_DIR / "sync-config.json"
STATE = APP_DIR / "sync-state.json"
GATEWAY = os.getenv(
    "CS240_API_GATEWAY",
    "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api",
)
POLL_SECONDS = max(5, int(os.getenv("CS240_SYNC_POLL_SECONDS", "10")))
QUIET_SECONDS = max(3, int(os.getenv("CS240_SYNC_QUIET_SECONDS", "8")))
MAX_BYTES = 64 * 1024 * 1024
RUNNING = True


def stop(*_args):
    global RUNNING
    RUNNING = False


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return default


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def access_database_is_locked(path: Path) -> bool:
    # Jet/ACE creates a sibling lock file while an Access database is open.
    # Do not snapshot a live CAB/MDB even when its size has been quiet briefly.
    return path.with_suffix(".laccdb").exists() or path.with_suffix(".ldb").exists()


def stable_file(path: Path):
    if access_database_is_locked(path):
        return None
    first = path.stat()
    time.sleep(QUIET_SECONDS)
    second = path.stat()
    if access_database_is_locked(path):
        return None
    if first.st_size != second.st_size or first.st_mtime_ns != second.st_mtime_ns:
        return None
    if second.st_size <= 0 or second.st_size > MAX_BYTES:
        return None
    try:
        digest = sha256_file(path)
        third = path.stat()
        if access_database_is_locked(path):
            return None
        if third.st_size != second.st_size or third.st_mtime_ns != second.st_mtime_ns:
            return None
        return digest
    except (OSError, PermissionError):
        return None


def upload(path: Path, token: str, business_id: str):
    url = GATEWAY + "?path=%2Fapi%2Flocal%2Fdatabase%2Fimport"
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/octet-stream", "X-CS240-Business-ID": business_id}
    with path.open("rb") as stream:
        response = requests.post(url, headers=headers, data=stream, timeout=(20, 240))
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise RuntimeError(f"HTTP {response.status_code}: {str(detail)[:300]}")
    result = response.json()
    if result.get("business_id") and str(result["business_id"]) != str(business_id):
        raise RuntimeError("El servidor confirmó un negocio distinto al configurado.")
    return result


def run():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    last_hash = read_json(STATE, {}).get("sha256", "")
    retry_at = 0.0
    backoff = 15
    while RUNNING:
        try:
            config = read_json(CONFIG, {})
            raw_path = config.get("database_path")
            business_id = str(config.get("business_id") or "")
            if not raw_path or not business_id:
                time.sleep(POLL_SECONDS)
                continue
            path = Path(raw_path).expanduser()
            token = keyring.get_password(APP_NAME, "sync-session:" + business_id)
            if not token or not path.is_file():
                time.sleep(POLL_SECONDS)
                continue
            if time.time() < retry_at:
                time.sleep(POLL_SECONDS)
                continue
            digest = stable_file(path)
            if not digest or digest == last_hash:
                time.sleep(POLL_SECONDS)
                continue
            result = upload(path, token, business_id)
            state = {
                "sha256": digest,
                "business_id": business_id,
                "synced_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "server_result": {k: result.get(k) for k in ("success", "imported", "tables", "persisted") if k in result},
            }
            tmp = STATE.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
            tmp.replace(STATE)
            last_hash = digest
            retry_at = 0.0
            backoff = 15
        except Exception as exc:
            retry_at = time.time() + backoff
            backoff = min(backoff * 2, 900)
            error_state = read_json(STATE, {})
            error_state["last_error"] = str(exc)[:400]
            error_state["retry_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(retry_at))
            tmp = STATE.with_suffix(".tmp")
            tmp.write_text(json.dumps(error_state, ensure_ascii=False), encoding="utf-8")
            tmp.replace(STATE)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, stop)
    run()
