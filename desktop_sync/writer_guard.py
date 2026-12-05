"""Single-writer coordination for the Windows desktop client.

The new desktop application must hold the named mutex for its entire database
session. The legacy OptimaVentas process is detected conservatively; it cannot
be made cooperative without changing that executable, so this module fails
closed whenever it is running or Jet/ACE lock files exist.
"""
from __future__ import annotations

import csv
import io
import os
import subprocess
from pathlib import Path

MUTEX_NAME = r"Global\ControlSystem240_DataCab_Writer"
LEGACY_PROCESS_NAMES = {"optimaventas.exe", "sistemaventas.exe"}


def legacy_process_running() -> bool:
    if os.name != "nt":
        return False
    try:
        output = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            check=True, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=10,
        ).stdout
        for row in csv.reader(io.StringIO(output)):
            if row and row[0].strip().lower().replace(" ", "").replace("_", "") in {"optimaventas.exe", "sistemaventas.exe"}:
                return True
    except (OSError, subprocess.SubprocessError):
        # Fail closed: inability to inspect processes is not proof of safety.
        return True
    return False


def access_lock_present(path: str | Path) -> bool:
    cab = Path(path)
    return cab.with_suffix(".ldb").exists() or cab.with_suffix(".laccdb").exists()


def new_writer_active() -> bool:
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.OpenMutexW.restype = wintypes.HANDLE
    handle = kernel32.OpenMutexW(0x00100001, False, MUTEX_NAME)
    if not handle:
        return False
    try:
        result = kernel32.WaitForSingleObject(handle, 0)
        # WAIT_TIMEOUT means another process currently owns the mutex.
        if result == 0x00000102:
            return True
        if result == 0:
            kernel32.ReleaseMutex(handle)
            return False
        if result == 0x00000080:  # WAIT_ABANDONED: previous writer crashed.
            # We acquired ownership, but treat the CAB as unsafe until reviewed.
            kernel32.ReleaseMutex(handle)
            return True
        return True
    finally:
        kernel32.CloseHandle(handle)


class NewWriterLease:
    """Acquire and retain the exclusive writer mutex until close()/context exit."""

    def __init__(self, cab_path: str | Path):
        self.cab_path = Path(cab_path)
        self.handle = None

    def acquire(self) -> "NewWriterLease":
        if os.name != "nt":
            raise RuntimeError("El modo escritor local solo está disponible en Windows.")
        if legacy_process_running() or access_lock_present(self.cab_path):
            raise RuntimeError(
                "Sistema Ventas.exe/Jet está usando data.CAB. Cierra el programa antiguo "
                "y espera a que desaparezcan los bloqueos antes de abrir el modo nuevo."
            )
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        ctypes.set_last_error(0)
        handle = kernel32.CreateMutexW(None, True, MUTEX_NAME)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(handle)
            raise RuntimeError("Otra instancia del modo nuevo ya controla data.CAB.")
        self.handle = handle
        # Re-check after taking the mutex to close the race with a legacy launch.
        if legacy_process_running() or access_lock_present(self.cab_path):
            self.close()
            raise RuntimeError("Se detectó el programa antiguo o un bloqueo Jet/ACE.")
        return self

    def close(self) -> None:
        if self.handle:
            import ctypes
            ctypes.windll.kernel32.ReleaseMutex(self.handle)
            ctypes.windll.kernel32.CloseHandle(self.handle)
            self.handle = None

    def __enter__(self) -> "NewWriterLease":
        return self.acquire()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
