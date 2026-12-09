from desktop_sync import sync_client


def test_sync_snapshot_waits_while_legacy_writer_is_running(monkeypatch, tmp_path):
    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"x" * 2048)
    monkeypatch.setattr(sync_client, "legacy_process_running", lambda: True)
    monkeypatch.setattr(sync_client, "new_writer_active", lambda: False)
    monkeypatch.setattr(sync_client, "is_exclusively_available", lambda path: True)
    assert sync_client.stable_closed_snapshot(cab) is None


def test_sync_snapshot_waits_while_new_writer_mutex_is_active(monkeypatch, tmp_path):
    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"x" * 2048)
    monkeypatch.setattr(sync_client, "legacy_process_running", lambda: False)
    monkeypatch.setattr(sync_client, "new_writer_active", lambda: True)
    monkeypatch.setattr(sync_client, "is_exclusively_available", lambda path: True)
    assert sync_client.stable_closed_snapshot(cab) is None
