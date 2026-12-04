import sqlite3
from app.original_reports import (
    purchase_period_summary, outbound_period_summary,
    sales_period_summary, detailed_sales_period,
)


def _db():
    c=sqlite3.connect(":memory:")
    c.row_factory=sqlite3.Row
    c.executescript("""
      CREATE TABLE legacy__Departamentos(IdDpto TEXT,Departamento TEXT);
      CREATE TABLE legacy__Productos(Codigo TEXT,Nombre TEXT,PCosto TEXT,UM TEXT);
      CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica TEXT,Codigo TEXT,Nombre TEXT,Departamento TEXT,IdFamilia TEXT);
      CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica TEXT,Departamento TEXT,Codigo TEXT,Cantidad TEXT);
      CREATE TABLE legacy__Recepciones(IdRecepcion TEXT,Fecha TEXT,Departamento TEXT,Inventariada TEXT);
      CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion TEXT,Codigo TEXT,Cantidad TEXT,PCosto TEXT);
      CREATE TABLE legacy__Salidas(IdSalida TEXT,Fecha TEXT,Departamento TEXT,Inventariada TEXT);
      CREATE TABLE legacy__Salidas_Detalle(IdSalida TEXT,Codigo TEXT,Cantidad TEXT,PCosto TEXT);
      CREATE TABLE legacy__Ventas(IdVenta TEXT,Fecha TEXT,Departamento TEXT,Inventariada TEXT);
      CREATE TABLE legacy__Ventas_Detalle(IdVenta TEXT,IdCartaTecnica TEXT,Cantidad TEXT,PVenta TEXT);
      CREATE TABLE legacy__Ventas_Extracciones(IdVenta TEXT,Fecha TEXT,Cantidad TEXT);
      CREATE TABLE legacy__OtrosGastos(IdGastos TEXT,Fecha TEXT,Monto TEXT);
      CREATE TABLE legacy__Familias(IdFamilia TEXT,Familia TEXT);
      INSERT INTO legacy__Departamentos VALUES('1','Almacén'),('2','Tienda');
      INSERT INTO legacy__Productos VALUES('10','Harina','2','1');
      INSERT INTO legacy__Familias VALUES('1','Alimentos');
      INSERT INTO legacy__CartasTecnicas VALUES('100','A100','Producto A','1','1');
      INSERT INTO legacy__CartasTecnicas_Detalle VALUES('100','1','10','1.5');
      INSERT INTO legacy__Recepciones VALUES('1','2026-12-02','1','True'),('2','2026-12-03','2','True'),('3','2026-12-04','1','False');
      INSERT INTO legacy__Recepciones_Detalle VALUES('1','10','2','3'),('2','10','5','4'),('3','10','100','1');
      INSERT INTO legacy__Salidas VALUES('1','2026-12-05','1','True'),('2','2026-11-30','1','True');
      INSERT INTO legacy__Salidas_Detalle VALUES('1','10','2','3'),('2','10','9','3');
      INSERT INTO legacy__Ventas VALUES('1','2026-12-06','2','True'),('2','2026-12-07','1','False');
      INSERT INTO legacy__Ventas_Detalle VALUES('1','100','2','10'),('2','100','100','10');
      INSERT INTO legacy__Ventas_Extracciones VALUES('1','2026-12-06','2');
      INSERT INTO legacy__OtrosGastos VALUES('1','2026-12-06','1');
    """)
    return c


def test_purchase_and_outbound_period_reports_match_original_filters():
    c=_db()
    purchases=purchase_period_summary(c,"2026-12-01","2026-12-31",1,10)
    assert purchases["ImporteCoste"]==6
    assert purchases["PromedioDePCosto"]==3
    assert purchases["SumaDeCantidad"]==2
    all_purchases=purchase_period_summary(c,"2026-12-01","2026-12-31",0,0)
    assert all_purchases["ImporteCoste"]==26
    outbound=outbound_period_summary(c,"2026-12-01","2026-12-31",1,10)
    assert outbound["ImporteCoste"]==6
    assert outbound["PromedioDePCosto"]==3
    assert outbound["SumaDeCantidad"]==2


def test_sales_period_calculates_cost_revenue_extractions_expenses_and_profit():
    c=_db()
    result=sales_period_summary(c,"2026-12-01","2026-12-31",2,0)
    assert result["ImporteCoste"]==6
    assert result["ImporteVenta"]==20
    assert result["Gastos"]==1
    assert result["Extracciones"]==2
    assert result["Ganancia"]==11
    assert result["MargenComercial"]==0.3
    product=sales_period_summary(c,"2026-12-01","2026-12-31",2,100)
    assert product["Gastos"]==0
    assert product["Extracciones"]==0
    assert product["Ganancia"]==14


def test_detailed_sales_period_filters_by_recipe_department_and_groups_lines():
    c=_db()
    c.execute("INSERT INTO legacy__Ventas_Detalle VALUES('1','100','1','10')")
    rows=detailed_sales_period(c,"2026-12-01","2026-12-31",1)
    assert len(rows)==1
    assert rows[0]["Departamento"]=="Tienda"
    assert rows[0]["Cantidad"]==3
    assert rows[0]["Importe"]==30
    assert detailed_sales_period(c,"2026-12-01","2026-12-31",2)==[]
