import sqlite3, sys
from app.original_logic import list_original_products, calculate_stock
def test_productos_sin_idfamilia():
    c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Productos(Codigo,Nombre,UM,PCosto,StockMin,Activo);
    INSERT INTO legacy__Productos VALUES(1,'ABSORVENTE',1,0.9,0,1),(2,'ACEITE',7,2500,0,0);
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento); INSERT INTO legacy__Departamentos VALUES(1,'Cocina');
    CREATE TABLE legacy__Familias(IdFamilia,Familia); INSERT INTO legacy__Familias VALUES(1,'Varios');
    CREATE TABLE legacy__UM(IdUM,UM); INSERT INTO legacy__UM VALUES(1,'u'),(7,'ltr');
    """)
    rows=list_original_products(c)
    assert [r["name"] for r in rows]==["ABSORVENTE","ACEITE"], rows
    assert rows[0]["family"] is None and rows[0]["family_id"] is None and rows[0]["active"] is True
    stock=calculate_stock(c); assert len(stock)==2, stock
    print("OK productos sin IdFamilia", rows[0]["name"], rows[0]["unit"])
