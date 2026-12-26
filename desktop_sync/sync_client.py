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
from pathlib import Path

import requests

try:
    from .writer_guard import legacy_process_running, new_writer_active
except ImportError:
    from writer_guard import legacy_process_running, new_writer_active

APP_NAME = "ControlSystem240"
APP_VERSION = "0.3.0"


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


DEFAULT_ENDPOINT = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Fsync"
DEFAULT_LICENSE_ENDPOINT = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Flicense%2Factivate"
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
        raise RuntimeError("No existe configuración. Abre el asistente del sincronizador para configurarlo.")
    config = json.loads(unprotect(path.read_bytes()).decode("utf-8"))
    if not config.get("activation_token"):
        raise RuntimeError("Esta instalación no tiene una licencia en la nube. Ejecuta --setup para activarla.")
    return config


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
    if legacy_process_running() or new_writer_active():
        return None
    if access_lock_present(path) or not is_exclusively_available(path):
        return None
    first = path.stat()
    time.sleep(STABLE_SECONDS)
    second = path.stat()
    if (first.st_size, first.st_mtime_ns) != (second.st_size, second.st_mtime_ns):
        return None
    if legacy_process_running() or new_writer_active():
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


def upload(endpoint: str, token: str, activation_token: str, snapshot: Path) -> dict:
    if not str(activation_token or "").strip():
        raise RuntimeError("Falta el token de activación. Ejecuta de nuevo la configuración --setup.")
    if not str(token or "").strip():
        raise RuntimeError("Falta el token de sincronización del establecimiento del negocio.")
    expected_sha256 = sha256_file(snapshot)
    expected_size = snapshot.stat().st_size
    with snapshot.open("rb") as stream:
        response = requests.post(
            endpoint,
            data=stream,
            headers={
                "Authorization": "Bearer " + token,
                "X-CS240-Install-Activation": activation_token,
                "Content-Type": "application/octet-stream",
                "X-Content-SHA256": expected_sha256,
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
    if result.get("sha256") != expected_sha256:
        raise RuntimeError("El servidor confirmó un SHA-256 distinto al archivo enviado; se reintentará.")
    if result.get("size_bytes") != expected_size:
        raise RuntimeError("El servidor confirmó un tamaño distinto al archivo enviado; se reintentará.")
    return result


def activate_license(license_value: str, endpoint: str = DEFAULT_LICENSE_ENDPOINT) -> str:
    response = requests.post(
        endpoint,
        json={"license": license_value},
        headers={"Content-Type": "application/json"},
        timeout=(10, 30),
    )
    if not response.ok:
        if response.status_code == 429:
            raise RuntimeError("Demasiados intentos de activación. Espera 15 minutos y vuelve a intentarlo.")
        raise RuntimeError("La licencia no pudo verificarse en la nube.")
    try:
        result = response.json()
    except ValueError as exc:
        raise RuntimeError("El servicio de licencias no devolvió una respuesta válida.") from exc
    activation_token = str(result.get("activation_token") or "").strip()
    if not result.get("success") or len(activation_token) < 32:
        raise RuntimeError("La nube no autorizó esta instalación.")
    return activation_token


def setup(args) -> None:
    # The wizard asks only for the general cloud license, then guides chain
    # selection/creation and business creation. Sync credentials are provisioned
    # by the server and never copied or typed by the installer user.
    try:
        from .setup_wizard import run_setup_wizard
    except ImportError:
        from setup_wizard import run_setup_wizard
    license_endpoint = getattr(args, "license_endpoint", None) or DEFAULT_LICENSE_ENDPOINT
    config = run_setup_wizard(license_endpoint, activate_license)
    if args.endpoint:
        config["endpoint"] = args.endpoint
    cab = Path(config["cab"]).expanduser().resolve()
    if not cab.is_file():
        raise RuntimeError(f"No se encontró el archivo: {cab}")
    save_config(config)
    if sys.stdout is not None:
        print("Alta de negocio y establecimiento completada. Token de sincronización guardado cifrado con DPAPI.")
        print(f"Base vigilada: {cab}")
        print("La primera sincronización comenzará automáticamente al iniciar el agente.")
        print("OptimaVentas conserva el control de escritura de data.CAB.")


def change_cab(args) -> None:
    """Change only the local source path; never create another cloud business."""
    config = load_config()
    import tkinter as tk
    from tkinter import filedialog, messagebox
    root = tk.Tk()
    root.withdraw()
    try:
        selected = filedialog.askopenfilename(
            parent=root,
            title="Selecciona el data.CAB del establecimiento del negocio ya vinculado",
            filetypes=[("Base Access", "*.CAB *.mdb"), ("Todos los archivos", "*.*")]
        )
        if not selected:
            return
        path = Path(selected).expanduser().resolve()
        if not path.is_file():
            raise RuntimeError("No se encontró el archivo seleccionado.")
        config["cab"] = str(path)
        config["last_sha256"] = ""
        save_config(config)
        messagebox.showinfo("240 Control System", "Archivo local actualizado. El establecimiento del negocio y su token permanecen iguales; la sincronización automática detectará la base y la enviará.")
    finally:
        root.destroy()


def run(args) -> None:
    config = load_config()
    cab = Path(config["cab"])
    endpoint = config["endpoint"]
    if not cab.is_file():
        raise RuntimeError(f"No se encontró el archivo vigilado: {cab}")
    logging.info("Vigilando %s", cab)
    last_update_check = None
    while True:
        if last_update_check is None or time.monotonic() - last_update_check >= UPDATE_CHECK_SECONDS:
            last_update_check = time.monotonic()
            maybe_launch_updater()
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
                    result = upload(endpoint, config["token"], config["activation_token"], snapshot)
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
    parser.add_argument("--setup", action="store_true", help="Abrir asistente de licencia, negocio y establecimiento")
    parser.add_argument("--change-cab", action="store_true", help="Cambiar el archivo local del establecimiento del negocio ya vinculado")
    parser.add_argument("--version", action="store_true", help="Mostrar versión instalada")
    parser.add_argument("--cab", default="C:\\OptimaVentas\\data.CAB", help="Ruta del data.CAB local")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="Endpoint HTTPS de sincronización")
    parser.add_argument("--license-endpoint", default=DEFAULT_LICENSE_ENDPOINT, help="Endpoint HTTPS de activación de licencia")
    parser.add_argument("--once", action="store_true", help="Ejecutar una comprobación y salir")
    parser.add_argument("--interval", type=int, default=POLL_SECONDS, help="Intervalo entre comprobaciones")
    args = parser.parse_args()
    if args.version:
        if sys.stdout is not None:
            print(app_version())
        return 0
    log_path = config_path().parent / "sync.log"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[logging.FileHandler(log_path, encoding="utf-8")])
    try:
        if args.setup:
            setup(args)
        elif args.change_cab:
            change_cab(args)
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
