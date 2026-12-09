from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_onboarding_uses_single_server_transaction_and_no_generated_owner_password():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    complete = source[source.index("    def complete(self):"):source.index("\ndef main():")]
    assert 'api("/api/platform/desktop-onboard"' in complete
    assert '"activation_token": self.session["activation_token"]' in complete
    assert "owner_user" not in complete
    assert "owner_pass" not in complete
    assert "secrets.token_urlsafe" not in complete
    assert "secrets.token_hex" not in complete
    assert "login_username" not in complete
    assert "business_login_username" not in source


def test_onboarding_never_persists_platform_password_or_license():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    complete = source[source.index("    def complete(self):"):source.index("\ndef main():")]
    assert 'self.password.set("")' in source
    assert 'self.license.set("")' in source
    assert '"manager_password_hash": digest' in source
    assert "sync_client.clear_pending_activation()" in complete
    assert "owner_user" not in source
    assert "owner_pass" not in source



def test_onboarding_uses_exponential_retry_with_a_hard_cap():
    import sys
    sys.path.insert(0, str(ROOT))
    from sync_client import next_retry_delay

    assert next_retry_delay(30, 30) == 60
    assert next_retry_delay(60, 30) == 120
    assert next_retry_delay(900, 30) == 900
    assert next_retry_delay(5, 30) == 30



def test_platform_api_requests_include_supabase_publishable_key():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    api_helper = source[source.index("def api("):source.index("\nclass Onboarding")]
    assert '"apikey":SUPABASE_PUBLISHABLE_KEY' in api_helper



def test_verification_worker_does_not_read_tk_variables_from_background_thread():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    verify = source[source.index("    def verify(self):"):source.index("    def complete(self):")]
    worker = verify[verify.index("        def worker():"):]
    assert "self.license.get()" not in worker
    assert "self.username.get()" not in worker
    assert "self.password.get()" not in worker



def test_failed_platform_login_can_retry_without_redeeming_the_general_license_again():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    verify = source[source.index("    def verify(self):"):source.index("    def complete(self):")]
    assert "pending_activation = self.pending_activation" in verify
    assert "activation = pending_activation" in verify
    assert "self.pending_activation = activation" in verify



def test_edge_function_api_paths_keep_the_required_leading_slash():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    api_helper = source[source.index("def api("):source.index("\nclass Onboarding")]
    assert 'api_path = path if path.startswith("/") else "/" + path' in api_helper



def test_sync_client_uses_header_forwarded_by_cs240_api_edge_function():
    source = (ROOT / "sync_client.py").read_text(encoding="utf-8")
    assert '"X-CS240-Install-Activation": activation_token' in source



def test_sync_client_includes_supabase_publishable_key():
    source = (ROOT / "sync_client.py").read_text(encoding="utf-8")
    assert '"apikey": SUPABASE_PUBLISHABLE_KEY' in source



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
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    assert "textvariable=self.chain_choice" in source
    assert 'self.chain_combo.bind("<<ComboboxSelected>>", self._select_chain)' in source
    assert 'self.chain_id.set(self.chain_options.get(selected, ""))' in source
    assert '"chain_id": self.chain_id.get().strip() if self.mode.get() == "existing" else None' in source


def test_onboarding_shows_summary_before_remote_business_creation():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    complete = source[source.index("    def complete(self):"):source.index("\\ndef main():")]
    assert "messagebox.askokcancel" in complete
    assert r"\\n" not in complete
    assert "Cadena: {chain_summary}" in complete
    assert "Archivo local: {cab}" in complete
    assert complete.index("messagebox.askokcancel") < complete.index('api("/api/platform/desktop-onboard"')


def test_silent_install_uses_full_dpapi_configuration_validation():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    installer = (ROOT / "ControlSystem240.iss").read_text(encoding="utf-8")
    assert "--validate-config" in source
    assert "validate_existing_configuration()" in source
    assert 'uuid.UUID(str(config.get("business_id") or ""))' in source
    assert "--validate-config" in installer


def test_onboarding_propagates_silent_config_validation_exit_code():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    assert 'if __name__=="__main__": raise SystemExit(main())' in source
