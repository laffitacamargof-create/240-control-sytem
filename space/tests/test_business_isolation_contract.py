from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def test_backend_secret_is_not_embedded():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    assert 'CS240_APP_AUTH_KEY = os.getenv("CS240_APP_AUTH_KEY", "")' in source
    assert "6HcYQru0dHhaMW2yfJDsvKCxTOxG9ICM9tD37-N7-oU" not in source

def test_business_selection_never_imports_one_global_access_file():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    assert 'business_access = DATA_DIR / "businesses" / payload.business_id / "data.CAB"' in source
    start = source.index('@app.post("/api/auth/select-business")')
    end = source.index('@app.post("/api/admin/businesses"', start)
    selection_route = source[start:end]
    assert 'import_access(ACCESS_DB_PATH, connection)' not in selection_route

def test_local_database_sync_is_scoped_to_selected_business():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    assert '@app.post("/api/local/database/import")' in source
    assert 'business_id = user.get("selected_business_id")' in source
    assert 'persisted = persist_database(token, force=True)' in source

def test_chain_and_business_provisioning_routes_exist():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    assert '@app.post("/api/admin/businesses", status_code=201)' in source
    assert '@app.post("/api/admin/chains", status_code=201)' in source
    assert 'supabase_rpc("cs240_create_business"' in source
    assert 'supabase_rpc("cs240_create_chain"' in source

def test_desktop_source_has_per_account_local_passwords_and_private_sync():
    source = (ROOT / "desktop" / "src" / "control_system_desktop.py").resolve().read_text(encoding="utf-8")
    assert "def load_local_accounts():" in source
    assert "PBKDF2_ROUNDS = 310_000" in source
    assert "def sync_database(self, token, business_id):" in source
    assert "master-recovery" in source

def test_access_import_sets_and_resets_per_business_database_context():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    start = source.index('@app.post("/api/local/database/import")')
    end = source.index('@app.get("/api/auth/me")', start)
    route = source[start:end]
    assert 'db_path = business_dir / "controlsystem240.sqlite3"' in route
    assert 'context_token = _REQUEST_DB_PATH.set(db_path)' in route
    assert 'with db() as connection:' in route
    assert 'finally:' in route
    assert '_REQUEST_DB_PATH.reset(context_token)' in route

def test_background_sync_is_installed_with_desktop_application():
    source = (ROOT / "desktop" / "installer" / "240-Control-System.iss").read_text(encoding="utf-8")
    assert 'dist\\\\240Sync.exe' in source or 'dist\\240Sync.exe' in source
    assert '{userstartup}' in source

def test_shared_auth_database_never_receives_demo_access_import():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    startup = source[source.index('@app.on_event("startup)") if '@app.on_event("startup")' in source else source.index('@app.on_event("startup")'):]
    startup = startup[:startup.index("class OriginalProductIn")]
    assert 'init_db()  # Auth/session metadata only' in startup
    assert 'CS240_DEMO_BUSINESS_ID' in startup
    assert '_REQUEST_DB_PATH.set(demo_path)' in startup
    assert 'import_access(ACCESS_DB_PATH, demo_connection)' in startup
    assert 'import_access(ACCESS_DB_PATH, connection)' not in startup

def test_business_selection_updates_auth_session_outside_tenant_context():
    source = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    start = source.index('@app.post("/api/auth/select-business)") if '@app.post("/api/auth/select-business")' in source else source.index('@app.post("/api/auth/select-business")')
    end = source.index('@app.post("/api/admin/businesses"', start)
    route = source[start:end]
    assert 'auth_context_token = _REQUEST_DB_PATH.set(None)' in route
    assert '_REQUEST_DB_PATH.reset(auth_context_token)' in route
    assert 'controlsystem240.sqlite3' in route
