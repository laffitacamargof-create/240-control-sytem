from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "desktop_sync" / "writer_guard.py"
SPEC = importlib.util.spec_from_file_location("cs240_writer_guard", MODULE_PATH)
guard = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(guard)


def test_access_lock_detection_checks_jet_and_ace_files(tmp_path):
    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"cab")
    assert guard.access_lock_present(cab) is False

    jet_lock = tmp_path / "data.ldb"
    jet_lock.write_bytes(b"lock")
    assert guard.access_lock_present(cab) is True
    jet_lock.unlink()

    ace_lock = tmp_path / "data.laccdb"
    ace_lock.write_bytes(b"lock")
    assert guard.access_lock_present(cab) is True


def test_legacy_process_detection_is_false_on_non_windows():
    if guard.os.name != "nt":
        assert guard.legacy_process_running() is False
