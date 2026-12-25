"""El health publico no debe exponer rutas internas ni huellas de la base."""
import pathlib

MAIN = pathlib.Path(__file__).resolve().parents[1] / "app" / "main.py"


def test_health_no_expone_import_crudo():
    text = MAIN.read_text(encoding="utf-8")
    assert '"import":LEGACY_IMPORT_STATUS' not in text
    assert '"persistence":dict(PERSISTENCE_STATUS)' not in text
    assert '"available","table_count","already_current","imported"' in text
