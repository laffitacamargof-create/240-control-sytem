from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "desktop_sync" / "sync_client.py"
sys.path.insert(0, str(MODULE_PATH.parent))
SPEC = importlib.util.spec_from_file_location("cs240_sync_client_test", MODULE_PATH)
sync = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(sync)


def _make_safe(monkeypatch):
    monkeypatch.setattr(sync, "legacy_process_running", lambda: False)
    monkeypatch.setattr(sync, "new_writer_active", lambda: False)
    monkeypatch.setattr(sync, "is_exclusively_available", lambda path: True)
    monkeypatch.setattr(sync.time, "sleep", lambda seconds: None)


def test_snapshot_is_created_only_for_stable_unlocked_cab(tmp_path, monkeypatch):
    _make_safe(monkeypatch)
    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"x" * 4096)
    snapshot = sync.stable_closed_snapshot(cab)
    assert snapshot is not None
    assert snapshot.read_bytes() == cab.read_bytes()
    snapshot.unlink()


def test_snapshot_waits_while_legacy_process_is_open(tmp_path, monkeypatch):
    _make_safe(monkeypatch)
    monkeypatch.setattr(sync, "legacy_process_running", lambda: True)
    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"x" * 4096)
    assert sync.stable_closed_snapshot(cab) is None


def test_snapshot_waits_for_jet_lock_file(tmp_path, monkeypatch):
    _make_safe(monkeypatch)
    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"x" * 4096)
    cab.with_suffix(".ldb").write_bytes(b"lock")
    assert sync.stable_closed_snapshot(cab) is None
