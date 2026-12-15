"""Listas con familia, departamento y código (pedido de Franci).

En Productos y Stock de productos la columna Departamento muestra la
existencia en cada departamento; el Submayor identifica código,
producto, familia y departamento en cada movimiento.
"""
import sqlite3
from pathlib import Path

from app.original_logic import list_original_products
from app.original_reports import inventory_ledger

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
MAIN = (ROOT / "app" / "main.py").read_text(encoding="utf-8")


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__UM(IdUM,UM);
    CREATE TABLE legacy__Productos(Codigo,Nombre,UM,PCosto,StockMin,Activo,IdFamilia);
    CREATE TABLE legacy__Recepciones(IdRecepcion,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion,Codigo,Cantidad,PCosto);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO DE VENTA 1'),(2,'ALMACEN');
    INSERT INTO legacy__Familias VALUES(1,'LIQUIDOS');
    INSERT INTO legacy__UM VALUES(1,'UNIDAD');
    INSERT INTO legacy__Productos VALUES(10,'AGUA 500 ML SUELTA',1,202,0,'true',1);
    INSERT INTO legacy__Recepciones VALUES(1,'08/11/26',1,'true');
    INSERT INTO legacy__Recepciones_Detalle VALUES(1,10,1198,202);
    """)
    return c


def test_productos_muestra_familia_departamento_codigo():
    rows = list_original_products(_db())
    assert rows[0]["code"] == 10
    assert rows[0]["family"] == "LIQUIDOS"
    assert "PISO DE VENTA 1: 1198" in rows[0]["departments"]
    assert "ALMACEN: 0" in rows[0]["departments"]


def test_submayor_identifica_producto_familia_departamento():
    events = inventory_ledger(_db(), code=10, department_id=1)
    assert events and events[0]["Código"] == 10
    assert events[0]["Producto"] == "AGUA 500 ML SUELTA"
    assert events[0]["Familia"] == "LIQUIDOS"
    assert events[0]["Departamento"] == "PISO DE VENTA 1"
    assert list(events[0])[:4] == ["Código", "Producto", "Familia", "Departamento"]


def test_interfaz_listas_con_departamento_y_ayuda():
    assert "<th>Código</th><th>Nombre</th><th>Familia</th><th>Departamento</th>" in INDEX
    assert "x.Departamento=x._dept.join" in INDEX
    assert "código, familia y departamento" in INDEX
    assert '"department": "Todos"' not in MAIN
    assert "_departments" in MAIN
