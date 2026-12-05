import sqlite3
from pathlib import Path

from app import enterprise_extensions as extensions


def test_tenant_snapshot_roundtrip_isolated_and_scrubbed(monkeypatch, tmp_path):
    business_id = "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0"
    source = tmp_path / "source.sqlite3"
    con = sqlite3.connect(source)
    con.execute("CREATE TABLE legacy__Productos (Codigo TEXT PRIMARY KEY, Nombre TEXT)")
    con.execute("INSERT INTO legacy__Productos VALUES ('P-1', 'Producto de prueba')")
    con.execute("CREATE TABLE web_sessions (token_hash TEXT)")
    con.execute("INSERT INTO web_sessions VALUES ('must-not-be-uploaded')")
    con.execute("CREATE TABLE legacy__Usuarios (Usuario TEXT)")
    con.execute("INSERT INTO legacy__Usuarios VALUES ('private-user')")
    con.commit()
    con.close()

    objects = {}
    class FakeHfApi:
        def __init__(self, token=None):
            assert token == "test-token"

        def upload_file(self, path_or_fileobj, path_in_repo, **kwargs):
            objects[path_in_repo] = Path(path_or_fileobj).read_bytes()

    import huggingface_hub
    def fake_download(repo_id, repo_type, filename, token):
        assert repo_id == "owner/private-dataset"
        assert repo_type == "dataset"
        assert token == "test-token"
        target = tmp_path / ("download-" + filename.rsplit("/", 1)[-1])
        target.write_bytes(objects[filename])
        return str(target)

    monkeypatch.setattr(huggingface_hub, "HfApi", FakeHfApi)
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fake_download)
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "test-token")
    monkeypatch.setenv("CS240_DATA_REPO_ID", "owner/private-dataset")

    published = extensions.archive_business_database_to_hf(business_id, source)
    assert published["persisted"] is True
    assert published["sha256"]
    assert f"businesses/{business_id}/database/manifest.json" in objects

    restored = tmp_path / "restored" / "controlsystem240.sqlite3"
    assert extensions.restore_business_database_from_hf(business_id, restored) is True
    check = sqlite3.connect(restored)
    try:
        assert check.execute("SELECT Nombre FROM legacy__Productos WHERE Codigo='P-1'").fetchone()[0] == "Producto de prueba"
        names = {row[0] for row in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "web_sessions" not in names
        assert "legacy__Usuarios" not in names
        assert check.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        check.close()
