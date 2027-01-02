from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from app import exchange_rates
from app.exchange_rates import daily_due, parse_public_rates, parse_trmi_payload

PAGE = """
<html><body>
<table>
<tr><td>1 USD Dólar Estadounidense</td><td>970.00 CUP</td></tr>
<tr><td>1 EUR Euro</td><td>1010.00 CUP</td></tr>
<tr><td>1 MLC Moneda Libremente Convertible</td><td>300.50 CUP</td></tr>
</table>
</body></html>
"""


def test_parse_eltoque_public_page_usd_eur_mlc():
    assert parse_public_rates(PAGE) == (970.0, 1010.0, 300.5)


def test_parse_eltoque_without_mlc_row():
    page = PAGE.replace("1 MLC Moneda Libremente Convertible</td><td>300.50 CUP", "sin fila")
    assert parse_public_rates(page) == (970.0, 1010.0, None)


@pytest.mark.parametrize("page", ["", "<p>sin tasas</p>", "<p>1 USD 970 CUP</p>"])
def test_parse_eltoque_rejects_incomplete_page(page):
    with pytest.raises(ValueError):
        parse_public_rates(page)


def test_daily_check_due_at_6am_cuba(monkeypatch):
    monkeypatch.setitem(exchange_rates._state, "status", "stale")
    monkeypatch.setitem(exchange_rates._state, "checked_at", None)
    monkeypatch.setitem(exchange_rates._state, "source_cut", None)
    cuba = ZoneInfo("America/Havana")
    assert daily_due(datetime(2026, 12, 15, 5, 59, tzinfo=cuba)) is False
    assert daily_due(datetime(2026, 12, 15, 6, 0, tzinfo=cuba)) is True
    assert daily_due(datetime(2026, 12, 15, 18, 30, tzinfo=cuba)) is True


def test_daily_check_not_repeated_after_ok_today(monkeypatch):
    monkeypatch.setitem(exchange_rates._state, "status", "ok")
    # Aislar de una recogida real en segundo plano: con fuente espejo
    # a las 09:00 sí toca reintento del corte de las 08:00.
    monkeypatch.setitem(exchange_rates._state, "source",
                        exchange_rates.SOURCE_URL)
    monkeypatch.setitem(exchange_rates._state, "source_cut", None)
    # 11:05 UTC = 06:05 en Cuba (UTC-5 en diciembre).
    monkeypatch.setitem(exchange_rates._state, "checked_at", "2026-12-15T11:05:00+00:00")
    cuba = ZoneInfo("America/Havana")
    assert daily_due(datetime(2026, 12, 15, 9, 0, tzinfo=cuba)) is False
    assert daily_due(datetime(2026, 12, 16, 6, 0, tzinfo=cuba)) is True


def test_rates_payload_explains_cuc_manual():
    rates = exchange_rates.get_rates()
    assert rates["schedule"]["hour"] == 6
    assert rates["schedule"]["timezone"] == "America/Havana"
    assert "CUC" in rates["cuc_note"]


def test_settings_ui_has_currency_section_and_help():
    index = (Path(__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="currencyPanel"' in index
    assert "Automática · elTOQUE (diaria 6:00 a. m.)" in index
    for field in ("rateUSD", "rateEUR", "rateCUC", "rateMLC"):
        assert f'id="{field}"' in index
    assert "<h3>Tasas de cambio</h3>" in index
    assert "loadCurrencySettings()" in index


def test_parse_trmi_api_payload_nested_medians():
    payload = {"tasas": {"USD": {"median": 970}, "EUR": {"mediana": "1010.5"}, "MLC": 554}}
    assert parse_trmi_payload(payload) == (970.0, 1010.5, 554.0)


def test_parse_trmi_api_payload_without_mlc_and_rejects_incomplete():
    assert parse_trmi_payload({"USD": 970, "EUR": 1010}) == (970.0, 1010.0, None)
    with pytest.raises(ValueError):
        parse_trmi_payload({"USD": 970})


def test_ai_exchange_settings_logic_present():
    main = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    assert "cs240_get_ai_exchange_settings" in main
    assert "_effective_exchange_settings" in main
    assert '"cuc_manual": True' in main
    migration = (
        Path(__file__).resolve().parents[2]
        / "supabase" / "migrations" / "20261216093000_cs240_ai_exchange_settings.sql"
    ).read_text(encoding="utf-8")
    assert "'read:finance' = any(scopes)" in migration
    assert "revoked_at is null" in migration


def test_parse_mirror_rates_puente90_eltoque_sin_clave():
    from app.exchange_rates import parse_mirror_rates
    page = """
    <p>Mercado informal · último corte Fuente: elTOQUE 1 USD = 970 CUP</p>
    <p>Dólar estadounidense USD en efectivo 970 CUP sin cambio</p>
    <p>Euro EUR en efectivo 1.013,70 CUP −1,30</p>
    <p>MLC Saldo en tarjeta 701,41 CUP en revisión</p>
    """
    assert parse_mirror_rates(page) == (970.0, 1013.7, None)


def test_parse_mirror_rates_exige_fuente_eltoque():
    from app.exchange_rates import parse_mirror_rates
    with pytest.raises(ValueError):
        parse_mirror_rates("<p>USD en efectivo 970 CUP EUR en efectivo 1010 CUP</p>")


def test_parse_mirror2_echale_eltoque_sin_clave():
    from app.exchange_rates import parse_mirror2_rates
    page = ("HOY Dólar 1 USD 970 CUP Euro 1 EUR 1.010 CUP "
            "MLC 1 MLC 554,00 CUP Fuente: elTOQUE")
    assert parse_mirror2_rates(page) == (970.0, 1010.0, 554.0)


def test_parse_mirror3_mediana_informal():
    from app.exchange_rates import parse_mirror3_rates
    page = "mercado informal 1 USD = 970,00 CUP 1 EUR 1005,00 CUP"
    assert parse_mirror3_rates(page) == (970.0, 1005.0, None)


def test_source_cut_date_formatos_espejos():
    from app.exchange_rates import source_cut_date
    assert source_cut_date(
        "Último corte publicado: 28-dic, 8:00 p.m. (hora de La Habana)"
    ).endswith("-12-28")
    assert source_cut_date(
        "Mercado informal · jueves 31 de diciembre de 2026 Dólar 1 USD 970 CUP"
    ) == "2026-12-31"
    assert source_cut_date("sin fecha declarada") is None


def test_parse_mirror3_formato_en_vivo():
    from app.exchange_rates import parse_mirror3_rates
    page = ("1 USD = 970,00 CUP · mediana del mercado informal "
             "EUR · euro 1000,00 CUP")
    assert parse_mirror3_rates(page) == (970.0, 1000.0, None)


def test_daily_due_con_corte_viejo_reintenta(monkeypatch):
    monkeypatch.setitem(exchange_rates._state, "status", "ok")
    monkeypatch.setitem(exchange_rates._state, "source",
                        "https://www.puente90.com/tasa-de-cambio/")
    monkeypatch.setitem(exchange_rates._state, "source_cut", "2026-12-28")
    # Consultado hoy 16:00 Cuba: corte viejo, no fresco. La hora UTC se
    # deriva de la zona para no depender del tzdata del runner.
    cuba = ZoneInfo("America/Havana")
    from datetime import timezone as _tz
    monkeypatch.setitem(
        exchange_rates._state, "checked_at",
        datetime(2026, 12, 31, 16, 0, tzinfo=cuba).astimezone(_tz.utc).isoformat())
    assert daily_due(datetime(2026, 12, 31, 16, 30, tzinfo=cuba)) is False
    assert daily_due(datetime(2026, 12, 31, 17, 5, tzinfo=cuba)) is True
    monkeypatch.setitem(exchange_rates._state, "source_cut", "2026-12-31")
    assert daily_due(datetime(2026, 12, 31, 17, 5, tzinfo=cuba)) is False
