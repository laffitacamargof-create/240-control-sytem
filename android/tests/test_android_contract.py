"""Contrato Android 240: interfaz en APK, servidor, solo consulta y avisos."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = (ROOT / "android/app/src/main/java/com/laffitacamargof/create/controlsystem240/MainActivity.kt").read_text()
NOTIF = (ROOT / "android/app/src/main/java/com/laffitacamargof/create/controlsystem240/Notifications.kt").read_text()
MANIFEST = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text()
GRADLE = (ROOT / "android/app/build.gradle").read_text()


def test_interface_inside_apk_and_server_actions():
    assert 'assets.open("index.html")' in MAIN
    assert "syncWebInterface" in GRADLE
    assert "cs240-api" in MAIN
    assert "validatedApiPath" in MAIN
    assert 'uri.host == "mpejkdzuofwsbdjitonr.supabase.co"' in MAIN


def test_business_data_read_only_bridge():
    for denied in ("/api/original/", "/api/products", "/api/sales"):
        assert denied in MAIN
    assert "solo de consulta" in MAIN


def test_autoupdate_and_offline_persistence():
    assert "checkInterfaceUpdate(force = true)" in MAIN
    assert "periodicUpdateCheck" in MAIN
    assert "interface.html.tmp" in MAIN
    assert "onRenderProcessGone" in MAIN


def test_notifications_mini_report_and_stock_transitions():
    assert "/api/general-report" in NOTIF
    assert "mini informe" in NOTIF
    assert "KEY_REPORT_STOCK_STATE" in NOTIF
    assert "newLow" in NOTIF and "newOut" in NOTIF
    assert "POST_NOTIFICATIONS" in MANIFEST
    assert "RECEIVE_BOOT_COMPLETED" in MANIFEST


def test_no_pdf_download_bridge():
    assert "AndroidPrint" not in MAIN
    assert "PrintManager" not in MAIN
    assert "Descargar PDF" not in MAIN


def test_session_cleared_on_logout_or_401():
    assert "clearAuth" in MAIN and "clearAuth" in NOTIF
    assert "/api/auth/logout" in MAIN
    assert "status == 401" in MAIN
