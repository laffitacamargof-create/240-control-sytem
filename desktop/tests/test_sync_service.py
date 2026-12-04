import hashlib
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYNC = runpy.run_path(str(ROOT / "desktop" / "src" / "240sync_service.py"))


def test_access_database_lock_files_prevent_snapshot(tmp_path):
    database = tmp_path / "business.CAB"
    database.write_bytes(b"demo-access-data")
    SYNC["QUIET_SECONDS"] = 0
    assert SYNC["stable_file"](database) == hashlib.sha256(b"demo-access-data").hexdigest()
    lock = tmp_path / "business.laccdb"
    lock.write_text("locked", encoding="utf-8")
    assert SYNC["access_database_is_locked"](database) is True
    assert SYNC["stable_file"](database) is None
    lock.unlink()
    legacy_lock = tmp_path / "business.ldb"
    legacy_lock.write_text("locked", encoding="utf-8")
    assert SYNC["stable_file"](database) is None


def test_access_lock_check_uses_same_basename_for_cab_and_mdb(tmp_path):
    for suffix in (".CAB", ".mdb", ".accdb"):
        database = tmp_path / ("tenant" + suffix)
        database.write_bytes(b"content")
        (tmp_path / "tenant.ldb").write_text("lock", encoding="utf-8")
        assert SYNC["access_database_is_locked"](database) is True
        (tmp_path / "tenant.ldb").unlink()
