from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_onboarding_uses_single_server_transaction_and_no_generated_owner_password():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    complete = source[source.index("    def complete(self):"):source.index("\ndef main():")]
    assert 'api("/api/platform/desktop-onboard"' in complete
    assert '"activation_token": self.session["activation_token"]' in complete
    assert "owner_user" not in complete
    assert "owner_pass" not in complete
    assert "secrets.token_urlsafe" not in complete
    assert "secrets.token_hex" not in complete


def test_onboarding_never_persists_platform_password_or_license():
    source = (ROOT / "onboarding.py").read_text(encoding="utf-8")
    assert 'self.password.set("")' in source
    assert 'self.license.set("")' in source
    assert '"manager_password_hash": digest' in source
