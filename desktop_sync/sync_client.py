#!/usr/bin/env python3
"""Read-only Windows companion that uploads a stable, closed Access data.CAB.

It never opens the database for writing and never downloads/replaces a CAB.
The original OptimaVentas application remains the only local database writer.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import logging
import os
import sys
import time
from pathlib import Path

import requests

APP_NAME = "ControlSystem240"
APP_VERSION = "0.1.0"


def app_version() -> str:
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    version_file = base / "version.txt"
    try:
        value = version_file.read_text(encoding="utf-8").strip()
        return value or APP_VERSION
    except OSError:
        return APP_VERSION


DEFAULT_ENDPOINT = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Fsync"
DEFAULT_ACTIVATION_ENDPOINT = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Flicense%2Factivate"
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


def save_config(config: dict) -> None:
    raw = json.dumps(config, ensure_ascii=False).encode("utf-8")
    config_path().write_bytes(protect(raw))


def load_config() -> dict:
    path = config_path()
    if not path.exists():
        raise RuntimeError("No existe configuración. Ejecuta primero con --setup.")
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


def access_lock_present(path: Path) -> bool:
    # Jet/ACE lock files are a second conservative signal that the app is open.
    return path.with_suffix(".ldb").exists() or path.with_suffix(".laccdb").exists()


def stable_closed_snapshot(path: Path) -> Path | None:
    if not path.is_file() or path.stat().st_size < 1024 or path.stat().st_size > MAX_BYTES:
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
    shutil.copy2(path, snapshot)
    if snapshot.stat().st_size != second.st_size:
        snapshot.unlink(missing_ok=True)
        return None
    if sha256_file(path) != sha256_file(snapshot):
        snapshot.unlink(missing_ok=True)
        return None
    return snapshot


def activate_license(license_value: str, endpoint: str = DEFAULT_ACTIVATION_ENDPOINT) -> str:
    """Exchange the one-time installation license for a revocable activation token."""
    license_value = str(license_value or "").strip()
    if not license_value:
        raise RuntimeError("La licencia de instalación es obligatoria.")
    response = requests.post(
        endpoint,
        json={"license": license_value},
        headers={"Content-Type": "application/json"},
        timeout=(10, 30),
    )
    if not response.ok:
        raise RuntimeError(f"No se pudo activar esta instalación (HTTP {response.status_code}).")
    try:
        result = response.json()
    except ValueError as exc:
        raise RuntimeError("El servicio de activación no devolvió JSON válido.") from exc
    activation_token = result.get("activation_token") if result.get("success") else None
    if not activation_token or len(str(activation_token)) < 32:
        raise RuntimeError("La licencia no produjo un token de activación válido.")
    return str(activation_token)


def upload(endpoint: str, token: str, activation_token: str, snapshot: Path) -> dict:
    if not activation_token:
        raise RuntimeError("Falta el token de activación. Ejecuta de nuevo la configuración --setup.")
    with snapshot.open("rb") as stream:
        response = requests.post(
            endpoint,
            data=stream,
            headers={
                "Authorization": "Bearer " + token,
                "X-CS240-Install-Activation": activation_token,
                "Content-Type": "application/octet-stream",
                "X-Content-SHA256": sha256_file(snapshot),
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


def setup(args) -> None:
    cab = Path(args.cab).expanduser().resolve()
    if not cab.is_file():
        raise RuntimeError(f"No se encontró el archivo: {cab}")
    endpoint = args.endpoint or DEFAULT_ENDPOINT
    activation_endpoint = args.activation_endpoint or DEFAULT_ACTIVATION_ENDPOINT
    token = getpass.getpass("Token de sincronización (no se mostrará): ").strip()
    if len(token) < 32:
        raise RuntimeError("El token de sincronización no tiene el formato esperado.")
    license_value = getpass.getpass("Licencia de instalación (no se mostrará): ").strip()
    activation_token = activate_license(license_value, activation_endpoint)
    # Never persist the license itself; only the short-lived activation credential is DPAPI-protected.
    license_value = ""
    save_config({
        "cab": str(cab), "endpoint": endpoint, "activation_endpoint": activation_endpoint,
        "token": token, "activation_token": activation_token, "last_sha256": ""
    })
    print("Configuración y activación guardadas cifradas con DPAPI para este usuario de Windows.")
    print(f"Archivo vigilado: {cab}")
    print("No se modificará ni reemplazará data.CAB.")


def run(args) -> None:
    config = load_config()
    cab = Path(config["cab"])
    endpoint = config["endpoint"]
    activation_token = str(config.get("activation_token") or "").strip()
    if not activation_token:
        raise RuntimeError("Esta instalación no tiene activación. Ejecuta de nuevo con --setup.")
    if not cab.is_file():
        raise RuntimeError(f"No se encontró el archivo vigilado: {cab}")
    logging.info("Vigilando %s", cab)
    while True:
        snapshot = None
        try:
            snapshot = stable_closed_snapshot(cab)
            if snapshot is None:
                logging.info("Base abierta, bloqueada o cambiando; se reintentará.")
            else:
                digest = sha256_file(snapshot)
                if digest == config.get("last_sha256"):
                    logging.info("Sin cambios en data.CAB.")
                else:
                    result = upload(endpoint, config["token"], activation_token, snapshot)
                    config["last_sha256"] = digest
                    save_config(config)
                    logging.info(
                        "Sincronización confirmada. Versión %s; SHA-256 %s",
                        result.get("sync_version", "?"), digest
                    )
        except Exception:
            logging.exception("Falló la sincronización; se reintentará sin borrar datos.")
        finally:
            if snapshot is not None:
                snapshot.unlink(missing_ok=True)
        if args.once:
            return
        time.sleep(max(10, args.interval))


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincronizador seguro de data.CAB para Windows")
    parser.add_argument("--setup", action="store_true", help="Configurar CAB, endpoint y token cifrado")
    parser.add_argument("--version", action="store_true", help="Mostrar versión instalada")
    parser.add_argument("--cab", default="C:\\OptimaVentas\\data.CAB", help="Ruta del data.CAB local")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="Endpoint HTTPS de sincronización")
    parser.add_argument("--activation-endpoint", default=DEFAULT_ACTIVATION_ENDPOINT, help="Endpoint HTTPS de activación de instalación")
    parser.add_argument("--once", action="store_true", help="Ejecutar una comprobación y salir")
    parser.add_argument("--interval", type=int, default=POLL_SECONDS, help="Intervalo entre comprobaciones")
    args = parser.parse_args()
    if args.version:
        print(app_version())
        return 0
    log_path = config_path().parent / "sync.log"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler(log_path, encoding="utf-8")])
    try:
        if args.setup:
            setup(args)
        else:
            run(args)
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        logging.error("%s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
