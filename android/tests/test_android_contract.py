"""Contrato Android 240: interfaz en APK, servidor, solo consulta y avisos."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = (ROOT / "android/app/src/main/java/com/laffitacamargof/create/controlsystem240/MainActivity.kt").read_text()
NOTIF = (ROOT / "android/app/src/main/java/com/laffitacamargof/create/controlsystem240/Notifications.kt").read_text()
RESILIENT = (ROOT / "android/app/src/main/java/com/laffitacamargof/create/controlsystem240/ResilientHttp.kt").read_text()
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

def test_launcher_icon_is_lock_with_key_not_240():
    icon=(ROOT/"space/static/icon.svg").read_text()
    asset=(ROOT/"android/app/src/main/assets/icon.svg").read_text()
    fg=(ROOT/"android/app/src/main/res/drawable/ic_launcher_foreground.xml").read_text()
    assert ">240<" not in icon and ">240<" not in asset
    assert "#F6B928" in icon and "#F6B928" in fg  # llave dorada
    assert "versionCode 12" in GRADLE


def test_universal_recent_android_and_exact_web():
    # Todos los Android recientes: minSdk 23 (Android 6+), sin librerías
    # nativas (toda ABI), tabletas y pantallas redimensionables.
    assert "minSdk 23" in GRADLE
    assert "abiFilters" not in GRADLE and "ndk" not in GRADLE.lower()
    assert 'android.hardware.touchscreen" android:required="false"' in MANIFEST
    assert "resizeableActivity" in MANIFEST
    # Exactamente la web: mismo HTML, viewport, copiar y atrás.
    assert "useWideViewPort = false" in MAIN
    assert "loadWithOverviewMode = false" in MAIN
    assert "fontScale" in MAIN
    assert "adjustResize" in MANIFEST
    assert "MIXED_CONTENT_NEVER_ALLOW" in MAIN
    assert "copyText" in MAIN and "onShowFileChooser" in MAIN
    web = (ROOT / "space/static/index.html").read_bytes()
    asset = (ROOT / "android/app/src/main/assets/index.html").read_bytes()
    assert web == asset


def test_autoupdate_never_reinstalls_or_interrupts():
    # Cada cambio del servidor llega solo: al abrir, al volver, cada
    # 30 minutos y con reintento si no hay conexión; sin reinstalar y
    # sin interrumpir si el usuario está escribiendo.
    assert "UPDATE_RETRY_MS" in MAIN
    assert "applyPendingInterfaceUpdate" in MAIN
    assert "pendingInterfaceUpdate" in MAIN
    assert "buildNumber" in MAIN
    assert "sin reinstalar" in MAIN


def test_apk_update_never_rolls_back_interface_or_notifications():
    # APK nuevo: la interfaz empaquetada manda sobre la guardada vieja;
    # una descarga con Build menor no degrada; los avisos no se pisan y
    # cambiar de establecimiento del negocio limpia la foto de notificaciones anterior.
    assert "interface_version_code" in MAIN
    assert "downloadedBuild in 1 until currentInterfaceBuild" in MAIN
    assert "resetBusinessState" in MAIN and "resetBusinessState" in NOTIF
    assert "uniqueId" in NOTIF
    assert ".edit().clear().apply()" in NOTIF


def test_unexpected_end_of_stream_retry_and_persistence():
    # OkHttp corta («unexpected end of stream»): reintento por conexión
    # nueva solo en peticiones seguras; nunca se muestra el error en
    # inglés ni se pisa la última interfaz/datos guardados.
    assert "ProtocolException" in RESILIENT
    assert '"Connection", "close"' in RESILIENT
    assert "conn?.disconnect()" in RESILIENT
    assert "setFixedLengthStreamingMode" in RESILIENT
    assert "contentLengthLong" in RESILIENT
    assert "fun isRetryableRequest" in RESILIENT
    for seguro in ("/api/auth/login", "/api/auth/select-business", "/revoke"):
        assert seguro in RESILIENT
    for no_repetir in ("change-chain-password", "ai-tokens\"", "/api/platform/chains"):
        assert no_repetir not in RESILIENT
    assert "ResilientHttp.isRetryableRequest(method, apiPath)" in MAIN
    assert "e.message ?: \"Sin conexión" not in MAIN
    assert "Se mantiene" in MAIN and "última actualización" in MAIN
    # Interfaz descargada truncada no se guarda; persistencia atómica y
    # un solo reintento en cola.
    assert "isCompleteInterface" in MAIN
    assert "out.fd.sync()" in MAIN
    assert "interfaceFile().writeText" not in MAIN
    assert "updateRetryScheduled" in MAIN
    assert "scheduleInterfaceRetry()" in MAIN
    assert "ResilientHttp.execute" in NOTIF
