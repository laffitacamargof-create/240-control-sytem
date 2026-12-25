from pathlib import Path
SQL=(Path(__file__).resolve().parents[2]/"supabase/migrations/20261225220000_cs240_panel_rename_login.sql").read_text()
def test_rename_cambia_usuario():
    assert "login_username=v_login" in SQL and "set username=v_login" in SQL
def test_reset_falla_sin_credenciales():
    assert "credentials_not_found" in SQL and "v_count=0" in SQL
