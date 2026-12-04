from app import main


def test_unauthenticated_ci_uses_only_the_demo_tenant(monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", main.AUTH_DB_PATH)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    assert main.active_db_path() == main.DEMO_DB_PATH


def test_authentication_store_remains_separate(monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", main.AUTH_DB_PATH)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    assert main.active_db_path() == main.AUTH_DB_PATH


def test_temporary_test_database_gets_tenant_schema_only(tmp_path, monkeypatch):
    test_db = tmp_path / "tenant.sqlite3"
    monkeypatch.setattr(main, "DB_PATH", test_db)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    assert main.active_db_path() == test_db
    main.init_db()
    with main.db() as connection:
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
    assert {"products", "sales", "sale_items"} <= tables
    assert "web_sessions" not in tables
