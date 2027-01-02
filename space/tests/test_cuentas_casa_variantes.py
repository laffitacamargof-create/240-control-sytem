"""Variante gastronómica: Cuentas casa/Mermas CT/Submayor por IdProducto."""
import sqlite3
from fastapi.testclient import TestClient
from app import main
from app.module_catalog import get_modules

def _client(tmp_path, monkeypatch):
    db = tmp_path / "business.sqlite3"
    con = sqlite3.connect(db)
    con.executescript("""
        CREATE TABLE legacy__Departamentos(IdDpto INTEGER, Departamento TEXT);
        CREATE TABLE legacy__Familias(IdFamilia INTEGER, Familia TEXT);
        CREATE TABLE legacy__Productos(IdProducto INTEGER, Codigo TEXT, Nombre TEXT, IdFamilia INTEGER, IdUM INTEGER, PCosto REAL, PVenta REAL, Departamento INTEGER);
        CREATE TABLE legacy__CuentasCasa(IdCuentaCasa INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__CuentasCasa_Detalle(IdCuentaCasa INTEGER, IdProducto INTEGER, Cantidad REAL, PVenta REAL);
        CREATE TABLE legacy__MermasCT(IdMermaCT INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__MermasCT_Detalle(IdMermaCT INTEGER, IdProducto INTEGER, Cantidad REAL, PVenta REAL);
        CREATE TABLE legacy__Ventas(IdVenta INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Ventas_Detalle(IdVenta INTEGER, IdProducto INTEGER, Cantidad REAL, PVenta REAL);
        CREATE TABLE legacy__Recepciones(IdRecepcion INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion INTEGER, IdProducto INTEGER, Cantidad REAL, PCosto REAL);
        CREATE TABLE legacy__OtrosGastos(IdGastos INTEGER, Fecha TEXT, Razon INTEGER, Monto REAL, Observaciones TEXT);
        INSERT INTO legacy__Departamentos VALUES(1,'PISO');
        INSERT INTO legacy__Familias VALUES(3,'Dulces');
        INSERT INTO legacy__Productos VALUES(7,'0007','TARTA',3,1,10,50,1);
        INSERT INTO legacy__CuentasCasa VALUES(9,'2026-08-10','True',1);
        INSERT INTO legacy__CuentasCasa_Detalle VALUES(9,7,2,50);
        INSERT INTO legacy__MermasCT VALUES(4,'2026-08-10','True',1);
        INSERT INTO legacy__MermasCT_Detalle VALUES(4,7,1,50);
        INSERT INTO legacy__Ventas VALUES(1,'2026-08-10','True',1);
        INSERT INTO legacy__Ventas_Detalle VALUES(1,7,3,50);
        INSERT INTO legacy__Recepciones VALUES(2,'2026-08-09','True',1);
        INSERT INTO legacy__Recepciones_Detalle VALUES(2,7,10,10);
        INSERT INTO legacy__OtrosGastos VALUES(1,'2026-08-10',1,500,'luz');
    """)
    con.commit(); con.close()
    monkeypatch.setattr(main, "DB_PATH", db)
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "no-data.CAB")
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    return TestClient(main.app)

def test_variante_directa(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        cc = client.get("/api/original/recipe-docs/cuentas-casa").json()
        assert cc[0]["Importe"] == 100 and cc[0]["Productos"] == "TARTA"
        det = client.get("/api/original/recipe-docs/cuentas-casa/9").json()
        assert det["items"][0]["Nombre"] == "TARTA"
        assert det["items"][0]["Importe"] == 100
        mct = client.get("/api/original/recipe-docs/mermas-ct").json()
        assert mct[0]["Importe"] == 50
        gastos = client.get("/api/original/expenses").json()
        assert gastos[0]["Monto"] == 500
        sub = client.get("/api/original/reports/submayor/page?code=7&department_id=1").json()
        tipos = [r["Tipo"] for r in sub["rows"]]
        assert "Recepción" in tipos and "Venta" in tipos
        assert "Cuenta casa" in tipos and "Merma carta técnica" in tipos

def test_sin_ajustes_en_movimientos():
    mov = [g for g in get_modules() if g["name"] == "Movimientos"][0]
    assert "ajustes" not in [i["id"] for i in mov["items"]]

# despliegue 2027-01-02
