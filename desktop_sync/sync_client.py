#!/usr/bin/env python3
"""Read-only Windows companion that uploads a stable, closed Access data.CAB.

It never opens the database for writing and never downloads/replaces a CAB.
The original OptimaVentas application remains the only local database writer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests
from writer_guard import access_lock_present, legacy_process_running, new_writer_active

APP_NAME = "ControlSystem240"
APP_VERSION = "0.1.0"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d"


def app_version() -> str:
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    version_file = base / "version.txt"
    try:
        value = version_file.read_text(encoding="utf-8").strip()
        return value or APP_VERSION
    except OSError:
        return APP_VERSION


UPDATE_CHECK_SECONDS = 6 * 60 * 60


def maybe_launch_updater() -> None:
    """Ask the server for a newer synchronizer and self-update silently.

    Runs detached and throttled inside update.ps1 (mutex + 6 h minimum
    interval), so the user never installs updates by hand. Any failure is
    logged and synchronization continues with the current version.
    """
    if os.name != "nt":
        return
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    updater = base / "update.ps1"
    if not updater.is_file():
        return
    try:
        subprocess.Popen(
            [
                "powershell.exe", "-NoProfile", "-WindowStyle", "Hidden",
                "-ExecutionPolicy", "Bypass", "-File", str(updater),
            ],
            creationflags=0x08000000,  # CREATE_NO_WINDOW
            close_fds=True,
        )
    except Exception:
        logging.exception("No se pudo lanzar la comprobacion de actualizaciones.")



LOCAL_PASSWORD_ITERATIONS = 210000
LOCAL_PASSWORD_API = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path="

def make_local_password(password: str) -> dict:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, LOCAL_PASSWORD_ITERATIONS)
    return {"local_password_salt": salt.hex(), "local_password_hash": digest.hex(),
            "local_password_iterations": LOCAL_PASSWORD_ITERATIONS, "local_password_version": 0}

def local_password_fields(config: dict) -> dict:
    # Configs antiguas guardaban manager_password_*; se aceptan como local v0.
    return {
        "local_password_salt": str(config.get("local_password_salt") or config.get("manager_password_salt") or ""),
        "local_password_hash": str(config.get("local_password_hash") or config.get("manager_password_hash") or ""),
        "local_password_iterations": int(config.get("local_password_iterations") or LOCAL_PASSWORD_ITERATIONS),
        "local_password_version": int(config.get("local_password_version") or 0),
    }

def verify_local_password(password: str, config: dict) -> bool:
    fields = local_password_fields(config)
    if not fields["local_password_salt"] or not fields["local_password_hash"]:
        return True
    try:
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
            bytes.fromhex(fields["local_password_salt"]), fields["local_password_iterations"])
    except Exception:
        return False
    import hmac
    return hmac.compare_digest(digest.hex(), fields["local_password_hash"])

def _local_password_api(config: dict, path: str, payload: dict | None = None) -> dict:
    response = requests.post(LOCAL_PASSWORD_API + path, json=payload or {}, headers={
        "Authorization": "Bearer " + str(config.get("token") or ""),
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "X-CS240-Install-Activation": str(config.get("activation_token") or ""),
    }, timeout=(15, 45))
    if not response.ok:
        raise RuntimeError(f"Servidor HTTP {response.status_code}: {response.text[:200]}")
    return response.json()

def refresh_local_password(config: dict) -> bool:
    """Recoge la contrasena local del negocio desde el servidor.

    Si el panel la cambio, la version mayor reemplaza la cacheada; si el
    servidor aun no tiene y este equipo si (alta nueva o config antigua),
    se sube como version 1. Devuelve True si la config cambio.
    """
    fields = local_password_fields(config)
    remote = _local_password_api(config, "/api/desktop/local-password/get")
    if remote.get("error"):
        raise RuntimeError(str(remote["error"]))
    remote_version = int(remote.get("local_password_version") or 0)
    if remote_version == 0 and fields["local_password_hash"]:
        _local_password_api(config, "/api/desktop/local-password/set-if-missing", {
            "salt": fields["local_password_salt"], "hash": fields["local_password_hash"],
            "iterations": fields["local_password_iterations"]})
        remote = _local_password_api(config, "/api/desktop/local-password/get")
        remote_version = int(remote.get("local_password_version") or 0)
    if remote_version > fields["local_password_version"] and remote.get("local_password_hash"):
        config.update({
            "local_password_salt": remote["local_password_salt"],
            "local_password_hash": remote["local_password_hash"],
            "local_password_iterations": int(remote["local_password_iterations"]),
            "local_password_version": remote_version,
        })
        config.pop("manager_password_salt", None)
        config.pop("manager_password_hash", None)
        return True
    return False

DEFAULT_ENDPOINT = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Fsync"
POLL_SECONDS = 30
STABLE_SECONDS = 15
MAX_BYTES = 100 * 1024 * 1024


def config_path() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root / "sync-config.dpapi"


def protect(data: bytes) -> bytes:
    try:
        import win32crypt
    except ImportError as exc:
        raise RuntimeError("Instala pywin32: python -m pip install pywin32") from exc
    return win32crypt.CryptProtectData(data, APP_NAME, None, None, None, 0)


def unprotect(data: bytes) -> bytes:
    import win32crypt
    return win32crypt.CryptUnprotectData(data, None, None, None, 0)[1]


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    finally:
        try:
            Path(temporary_name).unlink(missing_ok=True)
        except OSError:
            pass


def save_config(config: dict) -> None:
    raw = json.dumps(config, ensure_ascii=False).encode("utf-8")
    _atomic_write(config_path(), protect(raw))


def pending_activation_path() -> Path:
    return config_path().with_name("pending-activation.dpapi")


def save_pending_activation(token: str, expires_at: str | None = None) -> None:
    if len(str(token or "")) < 32:
        raise ValueError("Invalid pending activation token.")
    payload = json.dumps({
        "activation_token": token,
        "expires_at": expires_at,
    }).encode("utf-8")
    _atomic_write(pending_activation_path(), protect(payload))


def load_pending_activation() -> str | None:
    path = pending_activation_path()
    if not path.is_file():
        return None
    try:
        payload = json.loads(unprotect(path.read_bytes()).decode("utf-8"))
        token = str(payload.get("activation_token") or "")
        if len(token) < 32:
            return None
        expires_at = payload.get("expires_at")
        if expires_at:
            expiry = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
            if expiry <= datetime.now(timezone.utc):
                clear_pending_activation()
                return None
        return token
    except Exception:
        return None


def clear_pending_activation() -> None:
    pending_activation_path().unlink(missing_ok=True)


def load_config() -> dict:
    path = config_path()
    if not path.exists():
        raise RuntimeError("No existe configuración. Abre el asistente del sincronizador para configurarlo.")
    return json.loads(unprotect(path.read_bytes()).decode("utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_exclusively_available(path: Path) -> bool:
    """Try opening the file with no sharing; fail closed while Jet has it open."""
    if os.name != "nt":
        raise RuntimeError("Este sincronizador solo se ejecuta en Windows.")
    import ctypes
    from ctypes import wintypes
    create_file = ctypes.windll.kernel32.CreateFileW
    create_file.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE
    ]
    create_file.restype = wintypes.HANDLE
    handle = create_file(str(path), 0x80000000, 0, None, 3, 0x80, None)
    invalid = ctypes.c_void_p(-1).value
    if handle == invalid:
        return False
    ctypes.windll.kernel32.CloseHandle(handle)
    return True


def stable_closed_snapshot(path: Path) -> Path | None:
    if not path.is_file() or path.stat().st_size < 1024 or path.stat().st_size > MAX_BYTES:
        return None
    if legacy_process_running() or new_writer_active():
        return None
    if access_lock_present(path) or not is_exclusively_available(path):
        return None
    first = path.stat()
    time.sleep(STABLE_SECONDS)
    second = path.stat()
    if (first.st_size, first.st_mtime_ns) != (second.st_size, second.st_mtime_ns):
        return None
    if access_lock_present(path) or not is_exclusively_available(path):
        return None
    snapshot = path.with_name(path.name + ".sync-snapshot")
    # Copy only after exclusive availability and a stable metadata interval.
    import shutil
    try:
        shutil.copy2(path, snapshot)
        if snapshot.stat().st_size != second.st_size:
            snapshot.unlink(missing_ok=True)
            return None
        if sha256_file(path) != sha256_file(snapshot):
            snapshot.unlink(missing_ok=True)
            return None
        return snapshot
    except Exception:
        snapshot.unlink(missing_ok=True)
        raise


def upload(endpoint: str, token: str, snapshot: Path, activation_token: str) -> dict:
    with snapshot.open("rb") as stream:
        response = requests.post(
            endpoint,
            data=stream,
            headers={
                "Authorization": "Bearer " + token,
                "apikey": SUPABASE_PUBLISHABLE_KEY,
                "Content-Type": "application/octet-stream",
                "X-Content-SHA256": sha256_file(snapshot),
                "X-CS240-Install-Activation": activation_token,
            },
            timeout=(20, 900),
        )
    if not response.ok:
        raise RuntimeError(f"El servidor respondió HTTP {response.status_code}: {response.text[:300]}")
    try:
        result = response.json()
    except ValueError as exc:
        raise RuntimeError("El servidor no devolvió una confirmación JSON válida.") from exc
    if not result.get("success"):
        raise RuntimeError("El servidor no confirmó el registro de la versión.")
    return result


def next_retry_delay(current_delay: int, base_delay: int, max_delay: int = 900) -> int:
    """Exponential retry delay, bounded between the poll interval and 15 minutes."""
    base = max(10, min(max_delay, int(base_delay)))
    return min(max_delay, max(base, int(current_delay) * 2))


def run(args) -> None:
    config = load_config()
    cab = Path(config["cab"])
    endpoint = config["endpoint"]
    activation_token = str(config.get("activation_token") or "")
    if len(activation_token) < 32:
        raise RuntimeError("Falta el comprobante de activación. Reconfigura este equipo.")
    if not cab.is_file():
        raise RuntimeError(f"No se encontró el archivo vigilado: {cab}")
    base_interval = max(10, min(900, int(args.interval)))
    retry_delay = base_interval
    logging.info("Vigilando %s", cab)
    last_update_check = None
    while True:
        if not args.once and (last_update_check is None or time.monotonic() - last_update_check >= UPDATE_CHECK_SECONDS):
            last_update_check = time.monotonic()
            maybe_launch_updater()
        snapshot = None
        failed = False
        try:
            if refresh_local_password(config):
                save_config(config)
                logging.info("Contrasena local actualizada desde el panel de control.")
        except Exception:
            logging.exception("No se pudo recoger la contrasena local; se usa la cacheada.")
        try:
            snapshot = stable_closed_snapshot(cab)
            if snapshot is None:
                logging.info("Base abierta, bloqueada o cambiando; se reintentará.")
            else:
                digest = sha256_file(snapshot)
                if digest == config.get("last_sha256"):
                    logging.info("Sin cambios en data.CAB.")
                else:
                    result = upload(endpoint, config["token"], snapshot, activation_token)
                    config["last_sha256"] = digest
                    save_config(config)
                    logging.info(
                        "Sincronización confirmada. Versión %s; SHA-256 %s",
                        result.get("sync_version", "?"), digest
                    )
        except Exception:
            failed = True
            logging.exception("Falló la sincronización; se reintentará sin borrar datos.")
        finally:
            if snapshot is not None:
                snapshot.unlink(missing_ok=True)
        if args.once:
            if failed:
                raise RuntimeError("La primera sincronización no se confirmó; el residente reintentará.")
            if snapshot is None:
                raise RuntimeError("data.CAB abierto o cambiando; el residente reintentará.")
            return
        retry_delay = next_retry_delay(retry_delay, base_interval) if failed else base_interval
        time.sleep(retry_delay)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincronizador seguro de data.CAB para Windows")
    parser.add_argument("--version", action="store_true", help="Mostrar versión instalada")
    parser.add_argument("--once", action="store_true", help="Ejecutar una comprobación y salir")
    parser.add_argument("--interval", type=int, default=POLL_SECONDS, help="Intervalo entre comprobaciones")
    args = parser.parse_args()
    if args.version:
        print(app_version())
        return 0
    log_path = config_path().parent / "sync.log"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler(log_path, encoding="utf-8")])
    try:
        run(args)
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        logging.error("%s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
