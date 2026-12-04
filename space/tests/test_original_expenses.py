import sqlite3
from fastapi.testclient import TestClient
from app import main
from datetime import date
from app.original_operations import save_automatic_expense_config, generate_automatic_expenses, get_automatic_expense_config


def _connection():
    c=sqlite3.connect(":memory:")
    c.row_factory=sqlite3.Row
    c.executescript("""
      CREATE TABLE legacy__ConfigGastosAuto(
        FechaInicial TEXT,IdRazon TEXT,Monto TEXT,Lunes TEXT,Martes TEXT,
        Miercoles TEXT,Jueves TEXT,Viernes TEXT,Sabado TEXT,Domingo TEXT,
        Activo TEXT,IdRazon2 TEXT,Porciento2 TEXT,Activo2 TEXT
      );
      CREATE TABLE legacy__RazonGastos(IdRazon TEXT,Razon TEXT);
      CREATE TABLE legacy__OtrosGastos(IdGastos TEXT,Fecha TEXT,Razon TEXT,Monto TEXT,Observaciones TEXT,Auto TEXT);
      INSERT INTO legacy__RazonGastos VALUES('1','Gasto diario'),('2','Gasto secundario');
    """)
    return c


def test_automatic_expenses_follow_enabled_weekdays_and_resume_without_duplicates():
    c=_connection()
    save_automatic_expense_config(
        c,start_date="2026-12-01",reason_id=1,amount=25,
        weekdays={"tuesday":True,"thursday":True},active=True,
        reason2_id=2,percent2=12.5,active2=True
    )
    assert generate_automatic_expenses(c,today=date(2026,12,7))==2
    rows=c.execute("SELECT Fecha,Razon,Monto,Observaciones,Auto FROM legacy__OtrosGastos ORDER BY Fecha").fetchall()
    assert [(x["Fecha"],x["Razon"]) for x in rows]==[("2026-12-01","1"),("2026-12-03","1")]
    assert all(x["Observaciones"]=="Gasto Automático Diario" and x["Auto"]=="True" for x in rows)
    assert generate_automatic_expenses(c,today=date(2026,12,7))==0
    config=get_automatic_expense_config(c)
    assert config["IdRazon2"]=="2"
    assert float(config["Porciento2"])==12.5
    assert config["Activo2"] in ("True","1","-1")


def test_automatic_expenses_can_be_disabled_and_reject_invalid_configuration():
    c=_connection()
    save_automatic_expense_config(
        c,start_date="2026-12-01",reason_id=1,amount=10,
        weekdays={"monday":True},active=False
    )
    assert generate_automatic_expenses(c,today=date(2026,12,7))==0
    try:
        save_automatic_expense_config(
            c,start_date="2026-12-01",reason_id=999,amount=10,
            weekdays={"monday":True},active=True
        )
    except ValueError as exc:
        assert "razón" in str(exc).lower()
    else:
        raise AssertionError("Unknown expense reason must be rejected")


def test_expense_create_edit_and_delete_preserve_auto_marker(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "expense-crud.sqlite3")
    with TestClient(main.app) as client:
        with main.db() as connection:
            connection.execute("INSERT INTO legacy__RazonGastos(IdRazon,Razon) VALUES('987654','CI gasto')")
        reasons=client.get("/api/original/expense-reasons").json()
        assert reasons
        reason_id=987654
        created=client.post("/api/original/expenses",json={
            "reason_id":reason_id,"amount":10,"date":"2026-12-01",
            "notes":"original note","auto":True
        })
        assert created.status_code==201,created.text
        expense_id=created.json()["id"]
        detail=client.get("/api/original/expenses/"+str(expense_id))
        assert detail.status_code==200
        assert str(detail.json()["Auto"]).lower() in ("true","1","-1")
        updated=client.put("/api/original/expenses/"+str(expense_id),json={
            "reason_id":reason_id,"amount":15,"date":"2026-12-02",
            "notes":"edited note","auto":False
        })
        assert updated.status_code==200,updated.text
        detail=client.get("/api/original/expenses/"+str(expense_id)).json()
        assert float(detail["Monto"])==15
        assert detail["Observaciones"]=="edited note"
        assert str(detail["Auto"]).lower() in ("true","1","-1")
        deleted=client.delete("/api/original/expenses/"+str(expense_id))
        assert deleted.status_code==200,deleted.text
        assert client.get("/api/original/expenses/"+str(expense_id)).status_code==404
