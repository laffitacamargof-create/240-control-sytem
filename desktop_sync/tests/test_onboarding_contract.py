from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent


def _source(name="onboarding.py"):
    return (ROOT / name).read_text(encoding="utf-8")


def test_onboarding_is_three_separate_screens():
    source = _source()
    assert "Pantalla 1 de 3 · Licencia general" in source
    assert "Pantalla 2 de 3 · Crear establecimiento del negocio" in source
    assert "Pantalla 3 de 3 · Negocio" in source
    assert "_screen_license" in source
    assert "_screen_business" in source
    assert "_screen_chain" in source


def test_screen1_asks_only_general_license():
    source = _source()
    screen = source[source.index("def _screen_license"):source.index("def _screen_business")]
    assert '"Licencia general"' in screen
    assert "Usuario de plataforma" not in source
    assert "Contraseña de plataforma" not in source
    assert "/api/platform/login" not in source
    assert "platform" not in source.lower().replace("plataforma", "")


def test_screen2_business_and_cab_no_local_password():
    # 0.3.8: sin cuenta ni contrasena local; unica contrasena, la del negocio.
    source = _source()
    screen = source[source.index("def _screen_business"):source.index("def _screen_chain")]
    for label in ('"Nombre del establecimiento del negocio"', '"Archivo data.CAB"'):
        assert label in screen
    for gone in ("cuenta local", "Contraseña local", "local_password", "manager_password"):
        assert gone not in source
    assert "Código del establecimiento del negocio" not in source


def test_screen3_chain_search_or_create_and_automatic_token():
    source = _source()
    screen = source[source.index("def _screen_chain"):source.index("def _mode")]
    assert '"Buscar negocio"' in screen
    assert "Escoger un negocio existente" in screen
    assert "Crear un negocio nuevo" in screen
    assert 'api("/api/desktop/onboard/chains"' in source
    assert 'api("/api/desktop/onboard", "POST", activation' in source
    assert '"business_code": ""' in source  # lo genera el servidor
    assert "sincronizar automáticamente" in source


def test_onboarding_never_persists_license():
    source = _source()
    assert 'self.license.set("")' in source
    assert 'self.chain_password.set("")' in source
    assert "sync_client.clear_pending_activation()" in source


def test_verification_worker_does_not_read_tk_variables_from_background_thread():
    source = _source()
    verify = source[source.index("def verify_license(self):"):source.index("def _validate_business")]
    worker = verify[verify.index("def worker():"):]
    assert "self.license.get()" not in worker
    complete = source[source.index("def complete(self):"):]
    worker = complete[complete.index("def worker():"):]
    assert ".get()" not in worker


def test_failed_attempt_can_retry_without_redeeming_license_again():
    source = _source()
    assert "pending_activation = self.activation_token" in source
    assert "activation = pending_activation" in source
    assert "save_pending_activation" in source


def test_api_requests_include_publishable_key_and_activation_header():
    source = _source()
    api_helper = source[source.index("def api("):source.index("\n\ndef activate_license")]
    assert '"apikey": SUPABASE_PUBLISHABLE_KEY' in api_helper
    assert 'headers["X-CS240-Install-Activation"] = activation_token' in api_helper
    assert 'api_path = path if path.startswith("/") else "/" + path' in api_helper


def test_sync_client_uses_header_forwarded_by_cs240_api_edge_function():
    source = _source("sync_client.py")
    assert '"X-CS240-Install-Activation": activation_token' in source
    assert '"apikey": SUPABASE_PUBLISHABLE_KEY' in source


def test_onboarding_uses_exponential_retry_with_a_hard_cap():
    import sys
    sys.path.insert(0, str(ROOT))
    from sync_client import next_retry_delay
    assert next_retry_delay(30, 30) == 60
    assert next_retry_delay(60, 30) == 120
    assert next_retry_delay(900, 30) == 900
    assert next_retry_delay(5, 30) == 30


def test_pending_activation_is_saved_encrypted_and_reused_until_expiry(tmp_path, monkeypatch):
    import sys
    sys.path.insert(0, str(ROOT))
    import sync_client
    from datetime import datetime, timedelta, timezone
    config_file = tmp_path / "sync-config.dpapi"
    monkeypatch.setattr(sync_client, "config_path", lambda: config_file)
    monkeypatch.setattr(sync_client, "protect", lambda data: b"encrypted:" + data)
    monkeypatch.setattr(sync_client, "unprotect", lambda data: data.removeprefix(b"encrypted:"))
    token = "a" * 64
    expiry = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    sync_client.save_pending_activation(token, expiry)
    pending_path = tmp_path / "pending-activation.dpapi"
    assert pending_path.read_bytes().startswith(b"encrypted:")
    assert sync_client.load_pending_activation() == token
    sync_client.clear_pending_activation()
    assert sync_client.load_pending_activation() is None
    expired = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    sync_client.save_pending_activation(token, expired)
    assert sync_client.load_pending_activation() is None


def test_existing_chain_selection_sends_uuid_not_display_label():
    source = _source()
    assert "self.chain_list.bind(\"<<ListboxSelect>>\", self._select_chain)" in source
    assert 'self.chain_id.set(self.chain_options.get(selected, ""))' not in source
    assert 'self.chain_id.set(self.chain_options.get(label, ""))' in source
    assert '"chain_id": chain_id if mode == "existing" else None' in source


def test_summary_before_remote_business_creation():
    source = _source()
    complete = source[source.index("def complete(self):"):]
    assert "messagebox.askokcancel" in complete
    assert "Negocio: {chain_summary" in complete
    assert complete.index("messagebox.askokcancel") < complete.index('api("/api/desktop/onboard"')


def test_silent_install_uses_full_dpapi_configuration_validation():
    source = _source()
    installer = _source("installer.c")
    assert "--validate-config" in source
    assert "validate_existing_configuration()" in source
    assert 'uuid.UUID(str(config.get("business_id") or ""))' in source
    assert "--validate-config" in installer


def test_installer_is_native_x64_and_keeps_silent_flags():
    installer = _source("installer.c")
    for flag in ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS", "/uninstall"):
        assert flag in installer
    assert "unins000.exe" in installer
    workflow = (REPO / ".github/workflows/build-windows-installer.yml").read_text(encoding="utf-8")
    assert "innosetup" not in workflow.lower()
    assert "ControlSystem240.iss" not in workflow
    assert 'architecture: "x64"' in workflow
    assert "build-installer.ps1" in workflow
    assert "0x8664" in workflow
    assert "ControlSystem240-Portable-x64.zip" in workflow


def test_manager_no_local_password_no_optima_no_log_automatic_sync_only():
    # 0.3.8: fuera contrasena local, Abrir OptimaVentas y Ver registro.
    manager = _source("manager.py")
    for gone in ("manager_account_name", "manager_password", "cuenta local",
                 "Abrir OptimaVentas", "Ver registro", "OptimaVentas.exe (opcional)"):
        assert gone not in manager
    assert "Sincronizar ahora" not in manager
    assert "La sincronización es automática" in manager
    assert "apply_brand_icon" in manager  # candado, no pluma


def test_backend_onboard_endpoints_authorize_by_license_only():
    main = (REPO / "space/app/main.py").read_text(encoding="utf-8")
    assert '@app.get("/api/desktop/onboard/chains")' in main
    assert '@app.post("/api/desktop/onboard")' in main
    assert "cs240_desktop_list_chains" in main
    assert "cs240_desktop_onboard_license" in main
    migration = (REPO / "supabase/migrations/20261214090000_cs240_desktop_onboard_license_only.sql").read_text(encoding="utf-8")
    assert "cs240_desktop_onboard_license" in migration
    assert "platform_admin" not in migration
    assert "p_business_code := 'B-'" in migration


def test_chain_password_uses_own_grid_frame():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    assert "box3 = ttk.Frame(frame)" in source
    assert 'self._entry(frame, "Contraseña del negocio"' not in source


def test_installer_stops_resident_before_onboarding_and_retries_write():
    installer = (ROOT / "installer.c").read_text(encoding="utf-8")
    assert "stop_sync_tasks" in installer
    assert 'schtasks.exe /End /TN \\"240 Control System - Desktop Sync\\"' in installer
    # Parar residente antes del alta y siempre, tambien interactivo.
    assert installer.index("stop_sync_tasks();") < installer.index("RES_ONBOARD, onboarding")
    assert "if (g_close_apps || g_silent) close_running_apps" not in installer
    assert "extract_with_retry" in installer
    assert "MoveFileW(dest, old_path)" in installer
    assert "restart_sync_tasks" in installer


def test_first_sync_verified_and_once_is_honest():
    install = (ROOT / "install.ps1").read_text(encoding="utf-8")
    assert "& $Exe --once" in install
    assert install.index("& $Exe --once") < install.index("Start-ScheduledTask -TaskName $TaskName")
    assert "exit 2" in install
    client = (ROOT / "sync_client.py").read_text(encoding="utf-8")
    assert "La primera sincronización no se confirmó" in client


def test_onboard_migration_is_idempotent():
    migration = (REPO / "supabase/migrations/20270102050000_cs240_desktop_onboard_idempotent.sql").read_text(encoding="utf-8")
    assert "mismo establecimiento dentro del mismo negocio" in migration
    assert "order by created_at limit 1" in migration


def test_038_persistence_and_silent_autoupdate():
    installer = _source("installer.c")
    assert 'CS240_VERSION L"0.3.8"' in installer
    # Instalacion silenciosa (autoactualizacion) tambien registra tareas
    # y rearranca el residente, sin repetir el alta.
    assert "-SkipUpdateCheckStart" in installer
    assert "if (!g_silent) {\n        status" not in installer
    install = _source("install.ps1")
    assert "SkipUpdateCheckStart" in install
    update = _source("update.ps1")
    assert "ControlSystem240-Setup-panel-$Latest.exe" in update
