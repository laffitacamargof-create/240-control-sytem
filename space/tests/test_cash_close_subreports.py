import sqlite3
from app.original_reports import (
    cash_transfer_details, cash_voucher_details,
    cash_refund_details, cash_inventory_check,
)


def test_cash_close_transfer_voucher_and_refund_views_match_original_filters():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
      CREATE TABLE legacy__POS(IdVenta TEXT,Fecha TEXT,TotalEfectivo TEXT,TotalTransferencia TEXT);
      CREATE TABLE legacy__POS_Detalle(IdVenta TEXT,Codigo TEXT,PVenta TEXT,Cantidad TEXT);
      CREATE TABLE legacy__CartasTecnicas(Codigo TEXT,Nombre TEXT);
      CREATE TABLE legacy__POS_Devolucion(IdVenta TEXT,Fecha TEXT,TotalEfectivo TEXT,TotalTransferencia TEXT);
      INSERT INTO legacy__POS VALUES('1','2026-12-01', '10','0'),('2','2026-12-02','5','20');
      INSERT INTO legacy__POS_Detalle VALUES('1','A','10','1'),('2','A','10','2');
      INSERT INTO legacy__CartasTecnicas VALUES('A','Artículo A');
      INSERT INTO legacy__POS_Devolucion VALUES('2','2026-12-03','1','2');
    """)
    transfers = cash_transfer_details(c)
    assert [row["IdVenta"] for row in transfers] == ["2"]
    assert len(cash_transfer_details(c, show_all=True)) == 2
    vouchers = cash_voucher_details(c)
    assert len(vouchers) == 2
    assert vouchers[1]["Importe"] == 20
    refunds = cash_refund_details(c)
    assert refunds[0]["TotalTransferencia"] == "2"


def test_cash_close_inventory_uses_department_two_and_positive_pos_quantities():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
      CREATE TABLE legacy__Departamentos(IdDpto TEXT,Departamento TEXT);
      CREATE TABLE legacy__Productos(Codigo TEXT,Nombre TEXT,UM TEXT,PCosto TEXT,StockMin TEXT,Activo TEXT,IdFamilia TEXT);
      CREATE TABLE legacy__UM(IdUM TEXT,UM TEXT);
      CREATE TABLE legacy__Familias(IdFamilia TEXT,Familia TEXT);
      CREATE TABLE legacy__TEMP(Codigo TEXT,Cant TEXT);
      CREATE TABLE legacy__POS(IdVenta TEXT);
      CREATE TABLE legacy__POS_Detalle(IdVenta TEXT,Codigo TEXT,PVenta TEXT,Cantidad TEXT);
      INSERT INTO legacy__Departamentos VALUES('1','Uno'),('2','Dos');
      INSERT INTO legacy__Productos VALUES('10','Producto','1','2','0','True','1');
      INSERT INTO legacy__UM VALUES('1','unidad');
      INSERT INTO legacy__Familias VALUES('1','familia');
      INSERT INTO legacy__POS VALUES('1');
      INSERT INTO legacy__POS_Detalle VALUES('1','10','5','3');
      INSERT INTO legacy__TEMP VALUES('10','99');
    """)
    rows = cash_inventory_check(c, 2)
    assert len(rows) == 1
    assert rows[0]["code"] == 10
    assert rows[0]["existencia"] == 0
    assert rows[0]["vendido"] == 3
    assert rows[0]["final"] == -3


def _stock_connection():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
      CREATE TABLE legacy__Departamentos(IdDpto TEXT,Departamento TEXT);
      CREATE TABLE legacy__Productos(Codigo TEXT,Nombre TEXT,UM TEXT,PCosto TEXT,StockMin TEXT,Activo TEXT,IdFamilia TEXT);
      CREATE TABLE legacy__UM(IdUM TEXT,UM TEXT);
      CREATE TABLE legacy__Familias(IdFamilia TEXT,Familia TEXT);
      CREATE TABLE legacy__Recepciones(IdRecepcion TEXT,Fecha TEXT,Departamento TEXT,Inventariada TEXT);
      CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion TEXT,Codigo TEXT,Cantidad TEXT,PCosto TEXT);
      CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica TEXT,Codigo TEXT,Nombre TEXT,Activa TEXT);
      CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica TEXT,Codigo TEXT,Cantidad TEXT);
      INSERT INTO legacy__Departamentos VALUES('2','Almacén');
      INSERT INTO legacy__Productos VALUES('10','Producto','1','2','1','True','1');
      INSERT INTO legacy__UM VALUES('1','unidad');
      INSERT INTO legacy__Familias VALUES('1','familia');
      INSERT INTO legacy__Recepciones VALUES('1','2026-12-01','2','True');
      INSERT INTO legacy__Recepciones_Detalle VALUES('1','10','5','4');
      INSERT INTO legacy__CartasTecnicas VALUES('1','100','Caja de producto','True');
      INSERT INTO legacy__CartasTecnicas_Detalle VALUES('1','10','2');
    """)
    return c


def test_existencias_filters_active_nonzero_and_reconstructs_box_remainder():
    from app.original_reports import existencias_report
    c = _stock_connection()
    rows = existencias_report(c)
    assert len(rows) == 1
    assert rows[0]["stock"] == 5
    boxed = existencias_report(c, show_boxes=True)
    assert len(boxed) == 1
    assert boxed[0]["boxes"] == 2
    assert boxed[0]["remainder"] == 1


def test_stock_products_uses_catalog_cost_and_aggregates_departments():
    from app.original_reports import stock_products
    c = _stock_connection()
    rows = stock_products(c)
    assert len(rows) == 1
    assert rows[0]["stock"] == 5
    assert rows[0]["unit_cost"] == 2
