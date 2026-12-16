"""Regresión: en Top ventas el nombre del producto va primero.

Franci pidió invertir Nombre y Departamento sin modificar nada más:
Nombre, Familia, Código, Códigos de producto, Departamento y el resto
de columnas en el mismo orden de siempre.
"""
import sqlite3
from pathlib import Path

from app.original_reports import top_sales

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
EXPECTED = ["Nombre", "Familia", "Codigo", "CodigosProducto", "Departamento",
            "Cantidad", "Importe", "Ventas", "PrecioMaximo", "PrecioPromedio"]


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Departamento,Familia,Nombre,PVenta);
    CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica,Codigo);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO DE VENTA 1');
    INSERT INTO legacy__Familias VALUES(1,'LIQUIDOS');
    INSERT INTO legacy__CartasTecnicas VALUES(100,'438703',1,1,'AGUA MINERAL 500ML BLISTER',20);
    INSERT INTO legacy__CartasTecnicas_Detalle VALUES(100,10);
    INSERT INTO legacy__Ventas VALUES(1,'08/11/26',1,'true');
    INSERT INTO legacy__Ventas_Detalle VALUES(1,100,2,20);
    """)
    return c


def test_top_ventas_backend_producto_primero_departamento_despues():
    rows = top_sales(_db())
    assert len(rows) == 1
    assert list(rows[0]) == EXPECTED
    assert rows[0]["Nombre"] == "AGUA MINERAL 500ML BLISTER"
    assert rows[0]["Departamento"] == "PISO DE VENTA 1"


def test_top_ventas_interfaz_producto_primero_departamento_despues():
    assert "'top-ventas':['Nombre','Familia','Codigo','CodigosProducto','Departamento'" in INDEX
    assert "if(type==='top-ventas'){return {'Nombre':r.Nombre,'Familia':r.Familia,'Codigo':r.Codigo,'CodigosProducto':r.CodigosProducto,'Departamento':r.Departamento" in INDEX
