"""Filtros de período/búsqueda: acentos, LIKE literal, Documentos,
fechas inválidas en top-ventas, paginación determinista, rango
invertido en ventas detallado (página/IA) y submayor tolerante."""
import sqlite3

import pytest
from fastapi import HTTPException

import app.main as main
from app.original_reports import (
    inventory_ledger,
    outputs_period,
    purchases_period,
    sales_period,
    top_sales,
)


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(
        """
        CREATE TABLE legacy__Departamentos (IdDpto TEXT, Departamento TEXT);
        CREATE TABLE legacy__Familias (IdFamilia TEXT, Familia TEXT);
        CREATE TABLE legacy__Productos (Codigo TEXT, Nombre TEXT);
        CREATE TABLE legacy__CartasTecnicas
            (IdCartaTecnica TEXT, Codigo TEXT, Nombre TEXT,
             Departamento TEXT, IdFamilia TEXT);
        CREATE TABLE legacy__CartasTecnicas_Detalle
            (IdCartaTecnica TEXT, Codigo TEXT, Cantidad TEXT);
        CREATE TABLE legacy__Ventas
            (IdVenta TEXT, Fecha TEXT, Departamento TEXT, Inventariada TEXT);
        CREATE TABLE legacy__Ventas_Detalle
            (IdVenta TEXT, IdCartaTecnica TEXT, Cantidad TEXT, PVenta TEXT);
        CREATE TABLE legacy__Recepciones
            (IdRecepcion TEXT, Fecha TEXT, Departamento TEXT, Inventariada TEXT);
        CREATE TABLE legacy__Recepciones_Detalle
            (IdRecepcion TEXT, Codigo TEXT, Cantidad TEXT, PCosto TEXT);
        CREATE TABLE legacy__Salidas
            (IdSalida TEXT, Fecha TEXT, Departamento TEXT, Inventariada TEXT);
        CREATE TABLE legacy__Salidas_Detalle
            (IdSalida TEXT, Codigo TEXT, Cantidad TEXT, PCosto TEXT);
        INSERT INTO legacy__Departamentos VALUES ('1', 'Principal');
        INSERT INTO legacy__Familias VALUES ('1', 'General');
        INSERT INTO legacy__Productos VALUES
            ('10', 'CAFÉ EN GRANO'), ('11', 'TÉ VERDE'),
            ('12', 'OFERTA 100% REAL'), ('13', 'PAN_CUBANO');
        INSERT INTO legacy__CartasTecnicas VALUES
            ('1', '501', 'CAFÉ MOLIDO', '1', '1'),
            ('2', '502', 'TÉ VERDE', '1', '1'),
            ('3', '503', 'OFERTA 100% REAL', '1', '1'),
            ('4', '504', 'PAN_CUBANO', '1', '1');
        INSERT INTO legacy__CartasTecnicas_Detalle VALUES
            ('1', '10', '1'), ('2', '11', '1'),
            ('3', '12', '1'), ('4', '13', '1');
        -- Diciembre: venta 1 (café+té), venta 2 (solo té), venta 3 (café).
        INSERT INTO legacy__Ventas VALUES
            ('1', '2026-12-01', '1', 'True'),
            ('2', '2026-12-01', '1', 'True'),
            ('3', '2026-12-02', '1', 'True'),
            ('4', '2026-11-05', '1', 'True'),
            ('5', '2026-11-06', '1', 'True'),
            ('6', '', '1', 'True'),
            ('7', 'basura', '1', 'True');
        INSERT INTO legacy__Ventas_Detalle VALUES
            ('1', '1', '2', '10'), ('1', '2', '1', '5'),
            ('2', '2', '3', '5'),
            ('3', '1', '1', '10'),
            ('4', '3', '1', '7'),
            ('5', '4', '1', '3'),
            ('6', '1', '100', '10'),
            ('7', '1', '100', '10');
        INSERT INTO legacy__Recepciones VALUES
            ('1', '2026-12-01', '1', 'True'),
            ('2', '2026-12-01', '1', 'True'),
            ('3', '2026-11-05', '1', 'True');
        INSERT INTO legacy__Recepciones_Detalle VALUES
            ('1', '10', '2', '4'), ('1', '11', '1', '5'),
            ('2', '11', '3', '5'),
            ('3', '12', '1', '7');
        INSERT INTO legacy__Salidas VALUES
            ('1', '2026-12-01', '1', 'True'),
            ('2', '2026-12-01', '1', 'True'),
            ('3', '2026-11-06', '1', 'True');
        INSERT INTO legacy__Salidas_Detalle VALUES
            ('1', '10', '2', '4'), ('1', '11', '1', '5'),
            ('2', '11', '3', '5'),
            ('3', '13', '1', '3');
        """
    )
    return c


def _only(rows, periodo):
    match = [r for r in rows if r["Periodo"] == periodo]
    assert len(match) == 1, rows
    return match[0]


def test_sales_period_texto_cuenta_solo_documentos_coincidentes():
    c = _db()
    for q in ("cafe", "café", "CAFÉ", "Cafe"):
        row = _only(sales_period(c, q=q), "2026-12")
        # Ventas 1 y 3 tienen café; la 2 (solo té) no cuenta.
        assert row["Documentos"] == 2, (q, row)
        assert row["Importe"] == 30.0, (q, row)


def test_sales_period_sin_filtro_no_cambia_baseline():
    c = _db()
    row = _only(sales_period(c), "2026-12")
    assert row["Documentos"] == 3
    assert row["Importe"] == 50.0


def test_like_porcentaje_y_guion_bajo_son_literales():
    c = _db()
    row = _only(sales_period(c, q="%"), "2026-11")
    assert row["Documentos"] == 1 and row["Importe"] == 7.0
    row = _only(sales_period(c, q="_"), "2026-11")
    assert row["Documentos"] == 1 and row["Importe"] == 3.0
    assert sales_period(c, q="100_") == []


def test_compras_y_salidas_acentos_y_like_literal():
    c = _db()
    for q in ("cafe", "café"):
        row = _only(purchases_period(c, q=q), "2026-12")
        assert row["Documentos"] == 1 and row["Importe"] == 8.0, (q, row)
        row = _only(outputs_period(c, q=q), "2026-12")
        assert row["Documentos"] == 1 and row["Valor"] == 8.0, (q, row)
    row = _only(purchases_period(c, q="%"), "2026-11")
    assert row["Documentos"] == 1 and row["Importe"] == 7.0
    row = _only(outputs_period(c, q="_"), "2026-11")
    assert row["Documentos"] == 1 and row["Valor"] == 3.0


def test_top_sales_excluye_fecha_vacia_o_invalida_sin_filtro():
    c = _db()
    rows = top_sales(c, limit=20)
    cafe = [r for r in rows if r["Nombre"] == "CAFÉ MOLIDO"]
    assert len(cafe) == 1, rows
    # Solo ventas con fecha válida: 2+1 unidades, 30 de importe.
    # Las ventas 6/7 (100 uds. c/u, fecha vacía/basura) quedan fuera.
    assert cafe[0]["Cantidad"] == 3.0
    assert cafe[0]["Importe"] == 30.0


def test_detallado_pagina_rango_invertido_es_400():
    with pytest.raises(HTTPException) as exc:
        main._original_report_page(
            "ventas-periodo-detallado",
            date_from="2026-12-31",
            date_to="2026-12-01",
        )
    assert exc.value.status_code == 400


def _main_db(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "filtros.sqlite3")
    if hasattr(main, "_REQUEST_DB_PATH"):
        main._REQUEST_DB_PATH.set(None)
    main.init_db()
    with main.db() as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS _legacy_import_state "
            "(id INTEGER PRIMARY KEY, sha256 TEXT, source_name TEXT, "
            "imported_at TEXT, table_count INTEGER)"
        )
        connection.execute(
            "CREATE TABLE legacy__Filtro_Test (Id TEXT, Nombre TEXT)"
        )
        connection.executemany(
            "INSERT INTO legacy__Filtro_Test VALUES (?, ?)",
            [
                ("30", "CAFÉ MOLIDO"),
                ("10", "TÉ VERDE"),
                ("20", "OFERTA 100% REAL"),
                ("50", "PAN_CUBANO"),
                ("40", "ARROZ"),
            ],
        )


def test_legacy_y_mcp_paginacion_determinista_y_busqueda(monkeypatch, tmp_path):
    _main_db(monkeypatch, tmp_path)
    esperado = ["30", "10", "20", "50", "40"]  # orden de la base (rowid)
    for query in (main._mcp_query_table, main.legacy_table_rows):
        ids = []
        for offset in (0, 2, 4):
            page = query("Filtro_Test", offset=offset, limit=2)
            ids += [row["Id"] for row in page["rows"]]
        assert ids == esperado, query
        # Búsqueda general sin acentos y con %/_ literales.
        assert [r["Id"] for r in query("Filtro_Test", q="cafe")["rows"]] == ["30"]
        assert [r["Id"] for r in query("Filtro_Test", q="café")["rows"]] == ["30"]
        assert [r["Id"] for r in query("Filtro_Test", q="%")["rows"]] == ["20"]
        assert [r["Id"] for r in query("Filtro_Test", q="_")["rows"]] == ["50"]


def test_submayor_valores_no_numericos_no_explotan():
    c = _db()
    c.executescript(
        """
        INSERT INTO legacy__Recepciones VALUES
            ('9', '2026-12-03', 'ABC', 'True'),
            ('10', '2026-12-04', '1', 'True');
        INSERT INTO legacy__Recepciones_Detalle VALUES
            ('9', '10', '5', '4'),
            ('10', '10', 'no-numero', 'tampoco');
        """
    )
    rows = inventory_ledger(c, code=10, department_id=1)
    # La recepción de departamento no numérico no entra; la de cantidad
    # no numérica aporta 0 sin romper el submayor.
    cantidades = [r["Cantidad"] for r in rows]
    assert 5.0 not in cantidades
    assert rows[-1]["Saldo"] == sum(cantidades)
    # Código/departamento no numéricos (vía IA/MCP) tampoco explotan.
    assert inventory_ledger(c, code="abc", department_id=1) == []
    assert inventory_ledger(c, code=10, department_id="xyz") == []
