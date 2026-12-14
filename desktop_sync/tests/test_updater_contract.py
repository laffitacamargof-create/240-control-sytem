"""Contrato de autoactualizacion del sincronizador (estatico, sin red).

El sincronizador debe actualizarse solo al conectarse segun el servidor:
sin instalador manual por usuario en cada cambio.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_updater_uses_desktop_channel_not_latest():
    text = read("update.ps1")
    assert "releases?per_page=30" in text
    assert r"^desktop-v(\d+\.\d+\.\d+)$" in text
    assert "releases/latest" not in text
    assert "draft" in text and "prerelease" in text


def test_updater_checksum_is_mandatory():
    text = read("update.ps1")
    assert "no se instala sin verificar" in text
    assert "SHA256SUMS.txt" in text
    assert "Get-FileHash" in text


def test_updater_single_instance_and_throttle():
    text = read("update.ps1")
    assert "Global\\ControlSystem240-Updater" in text
    assert "MinIntervalHours = 6" in text
    assert "last-update-check.txt" in text


def test_update_triggers_logon_daily_and_periodic():
    text = read("install.ps1")
    assert "-AtLogOn" in text
    assert "-Daily -At 3:15am" in text
    assert "-RepetitionInterval (New-TimeSpan -Hours 6)" in text
    assert 'Start-ScheduledTask -TaskName "240 Control System - Actualizaciones"' in text


def test_sync_start_checks_update_first():
    text = read("run-sync.ps1")
    assert text.index("update.ps1") < text.index("--interval 30")


def test_agent_rechecks_while_connected():
    text = read("sync_client.py")
    assert "UPDATE_CHECK_SECONDS = 6 * 60 * 60" in text
    assert "maybe_launch_updater" in text
    assert "update.ps1" in text
