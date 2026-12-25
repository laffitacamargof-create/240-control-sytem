from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "space/static/index.html").read_text()
MAIN = (ROOT / "space/app/main.py").read_text()
MIGRATION = (ROOT / "supabase/migrations/20261214150000_cs240_manage_account.sql").read_text()


def test_ajustes_restaura_administrador_y_sincronizador():
    assert "Administrador de cuentas, negocios y establecimientos del negocio" in HTML
    assert "Abrir panel de control" not in HTML
    assert "cs240PlatformLauncher" in HTML
    assert "Abrir sincronizador de escritorio" in HTML
    assert "cs240DesktopLink" in HTML


def test_administrar_cuenta_cadena_negocio_y_contrasena():
    for marker in ("accountChainName", "accountBusinessName",
                   "accountCurrentPassword", "accountNewPassword",
                   "renameAccountChain", "renameAccountBusiness",
                   "changeAccountChainPassword", "loadAccountAdmin"):
        assert marker in HTML
    for route in ('"/api/account"', '"/api/account/rename-chain"',
                  '"/api/account/rename-business"',
                  '"/api/account/change-chain-password"'):
        assert route in MAIN
    assert "cs240_manage_account" in MAIN


def test_rpc_solo_dueno_y_contrasena_actual():
    assert "v_can_chain" in MIGRATION
    assert "current_password_invalid" in MIGRATION
    assert "extensions.crypt" in MIGRATION
    assert "security definer" in MIGRATION


def test_ayuda_explica_administrador():
    assert "Administrador de cuentas, negocios y establecimientos del negocio" in HTML
    assert "sincronizador de escritorio" in HTML
