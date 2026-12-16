"""Regresiones del ciclo extremo IA/usuario 2026-12-15."""
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import main
from app.original_reports import (
    general_report, outputs_period, purchases_period, sales_detail,
    sales_period, sales_quantity_timeseries, top_sales,
)

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "space/static/index.html").read_text(encoding="utf-8")


def _incomplete_db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE legacy__Ventas(IdVenta INTEGER, Fecha TEXT);
        CREATE TABLE legacy__Ventas_Detalle(IdVenta INTEGER, IdCartaTecnica INTEGER, Cantidad REAL, PVenta REAL);
        CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica INTEGER, Codigo INTEGER, Nombre TEXT);
        CREATE TABLE legacy__Recepciones(IdRecepcion INTEGER, Fecha TEXT);
        CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion INTEGER, Codigo INTEGER, Cantidad REAL, PCosto REAL);
        CREATE TABLE legacy__Salidas(IdSalida INTEGER, Fecha TEXT);
        CREATE TABLE legacy__Salidas_Detalle(IdSalida INTEGER, Codigo INTEGER, Cantidad REAL, PCosto REAL);
        INSERT INTO legacy__Ventas VALUES(1,'2026-08-11');
        INSERT INTO legacy__Ventas_Detalle VALUES(1,10,2,50);
        INSERT INTO legacy__CartasTecnicas VALUES(10,10,'AGUA 500 ML');
        INSERT INTO legacy__CartasTecnicas VALUES(11,11,'SIN VENTAS');
        INSERT INTO legacy__Recepciones VALUES(1,'2026-08-11');
        INSERT INTO legacy__Recepciones_Detalle VALUES(1,10,5,20);
        INSERT INTO legacy__Salidas VALUES(1,'2026-08-11');
        INSERT INTO legacy__Salidas_Detalle VALUES(1,10,1,20);
    """)
    return c


def test_reports_tolerate_incomplete_access_database():
    c = _incomplete_db()
    assert sales_period(c)[0]["Importe"] == 100
    assert sales_period(c)[0]["Extracciones"] == 0
    assert purchases_period(c)[0]["Importe"] == 100
    assert outputs_period(c)[0]["Valor"] == 20
    assert top_sales(c)[0]["Nombre"] == "AGUA 500 ML"
    assert sales_detail(c)[0]["Importe"] == 100
    assert sales_quantity_timeseries(c, group_by="product")[0]["Cantidad"] == 2
    report = general_report(c, "2026-08-11")
    assert report["today"]["sales"]["Importe"] == 100
    assert report["fingerprint"]


def test_zero_sales_series_keeps_code_and_name():
    c = _incomplete_db()
    rows = sales_quantity_timeseries(c, group_by="product", recipe_ids=[11])
    assert rows[0]["Serie"] == "11 · SIN VENTAS"
    assert rows[0]["Cantidad"] == 0


def test_mcp_tools_include_rates_series_and_general_report():
    names = {tool["name"] for tool in main._mcp_tools()}
    assert {"get_exchange_rates", "get_sales_quantity_series",
            "get_general_report"} <= names
    assert main._table_scope("Transferencias") == "read:operations"
    assert main._table_scope("CuentasCasa") == "read:operations"
    assert main._table_scope("Ventas_BilletesMonedas") == "read:finance"


def test_expired_ai_connection_is_inactive():
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert main._ai_token_inactive({"expires_at": past}) is True
    assert main._ai_token_inactive({"expires_at": future}) is False
    assert main._ai_token_inactive({"expires_at": None}) is False
    assert main._ai_token_inactive({"status": "expired"}) is True


def test_submayor_totals_exclude_opening_balance(monkeypatch):
    rows = [
        {"Tipo": "Saldo inicial", "Cantidad": 10, "Saldo": 10},
        {"Tipo": "Recepción", "Cantidad": 5, "Saldo": 15},
        {"Tipo": "Venta", "Cantidad": -3, "Saldo": 12},
    ]
    monkeypatch.setattr(main, "original_report", lambda *a, **k: rows)
    page = main._original_report_page("submayor", code=10, department_id=1)
    assert page["totals"] == {"Cantidad": 2, "Saldo": 12}


def test_frontend_retry_race_pagination_and_business_cache():
    assert "function markFresh(){retryAction=null;" in HTML
    assert "if(seq!==loadSeq)return;" in HTML
    assert "chartSeq!==salesChartLoadSeq" in HTML
    assert "offset=Math.floor((total-1)/pageSize)*pageSize" in HTML
    assert "currentBusinessCacheKey" in HTML
    assert "dataCacheKey(path)" in HTML
    assert "original/recipes?active_only=false" in HTML
    assert "normalizeSearchText(el.textContent)" in HTML
    assert "recuperación de la pantalla de acceso" not in HTML
    assert "item.status==='expired'" in HTML
    assert "loadSalesCatalogs(true)" in HTML
