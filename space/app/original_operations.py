"""Transactional operations mapped from the original OptimaVentas tables."""
from __future__ import annotations
from datetime import date
from typing import Any

def exists(c, table: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", ("legacy__"+table,)).fetchone() is not None

def next_id(c, table: str, column: str) -> int:
    if not exists(c, table):
        raise ValueError(f"Falta la tabla original {table}.")
    qtable='"legacy__'+table.replace('"','""')+'"'
    qcol='"'+column.replace('"','""')+'"'
    return int(c.execute(f"SELECT COALESCE(MAX(CAST({qcol} AS INTEGER)),0)+1 FROM {qtable}").fetchone()[0])

def as_true(value: Any) -> bool:
    return str(value).strip().lower() in {"true","1","-1","yes","si","sí"}

def create_product(c, *, name: str, unit_id: int, cost: float, stock_min: float, family_id: int, active: bool=True) -> dict:
    if not exists(c,"Productos") or not exists(c,"UM") or not exists(c,"Familias"):
        raise ValueError("No está cargado el catálogo original.")
    if not c.execute("SELECT 1 FROM legacy__UM WHERE CAST(IdUM AS TEXT)=?",(str(unit_id),)).fetchone():
        raise ValueError("La unidad de medida no existe.")
    if not c.execute("SELECT 1 FROM legacy__Familias WHERE CAST(IdFamilia AS TEXT)=?",(str(family_id),)).fetchone():
        raise ValueError("La familia no existe.")
    if c.execute("SELECT 1 FROM legacy__Productos WHERE lower(Nombre)=lower(?)",(name.strip(),)).fetchone():
        raise ValueError("Ya existe un producto con ese nombre.")
    code=next_id(c,"Productos","Codigo")
    c.execute('''INSERT INTO legacy__Productos(Codigo,Nombre,UM,PCosto,StockMin,Activo,IdFamilia)
                 VALUES(?,?,?,?,?,?,?)''',(code,name.strip(),unit_id,cost,stock_min,"True" if active else "False",family_id))
    row=c.execute('SELECT * FROM legacy__Productos WHERE Codigo=?',(str(code),)).fetchone()
    return dict(row)

def update_product(c, code: int, *, name: str, unit_id: int, cost: float, stock_min: float, family_id: int, active: bool) -> dict:
    current=c.execute('SELECT * FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?',(code,)).fetchone()
    if not current:
        raise LookupError("Producto no encontrado.")
    if not c.execute("SELECT 1 FROM legacy__UM WHERE CAST(IdUM AS TEXT)=?",(str(unit_id),)).fetchone():
        raise ValueError("La unidad de medida no existe.")
    if not c.execute("SELECT 1 FROM legacy__Familias WHERE CAST(IdFamilia AS TEXT)=?",(str(family_id),)).fetchone():
        raise ValueError("La familia no existe.")
    duplicate=c.execute("SELECT 1 FROM legacy__Productos WHERE lower(Nombre)=lower(?) AND CAST(Codigo AS INTEGER)<>?",(name.strip(),code)).fetchone()
    if duplicate:
        raise ValueError("Ya existe otro producto con ese nombre.")
    c.execute('''UPDATE legacy__Productos SET Nombre=?,UM=?,PCosto=?,StockMin=?,Activo=?,IdFamilia=?
                 WHERE CAST(Codigo AS INTEGER)=?''',
              (name.strip(),unit_id,cost,stock_min,"True" if active else "False",family_id,code))
    return dict(c.execute('SELECT * FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?',(code,)).fetchone())

def delete_product(c, code: int) -> None:
    refs = [
        ("CartasTecnicas_Detalle","Codigo"),("Elaboraciones","Codigo"),("Elaboraciones_Detalle","Codigo"),
        ("Elaboraciones_Hechas","Codigo"),("Elaboraciones_Hechas_Detalle","Codigo"),
        ("Mermas_Detalle","Codigo"),("Recepciones_Detalle","Codigo"),("Salidas_Detalle","Codigo"),
        ("Transferencias_Detalle","Codigo"),("Ventas_Detalle_Codigos","Codigo"),
        ("MermasCT_Detalle_Codigos","Codigo"),("CuentasCasa_Detalle_Codigos","Codigo")
    ]
    for table,column in refs:
        if exists(c,table):
            q='"legacy__'+table+'"'
            n=c.execute(f'SELECT COUNT(*) FROM {q} WHERE CAST("{column}" AS INTEGER)=?',(code,)).fetchone()[0]
            if n:
                raise ValueError(f"No se puede eliminar: el producto está utilizado en {table}.")
    cur=c.execute("DELETE FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,))
    if not cur.rowcount:
        raise LookupError("Producto no encontrado.")

def create_receipt(c, *, department_id: int, supplier: str, notes: str, doc_date: str, items: list[dict]) -> int:
    if not exists(c,"Recepciones") or not exists(c,"Recepciones_Detalle"):
        raise ValueError("No están cargadas las tablas originales de recepciones.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone():
        raise ValueError("El departamento no existe.")
    if not items:
        raise ValueError("La recepción debe contener al menos un producto.")
    for item in items:
        if float(item["quantity"]) <= 0 or float(item["unit_cost"]) < 0:
            raise ValueError("Las cantidades deben ser positivas y los costos no negativos.")
        if not c.execute("SELECT 1 FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(int(item["code"]),)).fetchone():
            raise ValueError(f"El producto {item['code']} no existe.")
    receipt_id=next_id(c,"Recepciones","IdRecepcion")
    c.execute('''INSERT INTO legacy__Recepciones(IdRecepcion,Fecha,Inventariada,Departamento,Observaciones,Proveedor)
                 VALUES(?,?,?,?,?,?)''',(receipt_id,doc_date or date.today().isoformat(),"False",department_id,notes,supplier))
    c.executemany('''INSERT INTO legacy__Recepciones_Detalle(IdRecepcion,Codigo,PCosto,Cantidad)
                     VALUES(?,?,?,?)''',[(receipt_id,int(x["code"]),float(x["unit_cost"]),float(x["quantity"])) for x in items])
    return receipt_id

def post_receipt(c, receipt_id: int) -> None:
    header=c.execute("SELECT * FROM legacy__Recepciones WHERE CAST(IdRecepcion AS INTEGER)=?",(receipt_id,)).fetchone()
    if not header:
        raise LookupError("Recepción no encontrada.")
    if as_true(header["Inventariada"]):
        raise ValueError("La recepción ya fue inventariada y no puede modificarse.")
    details=c.execute("SELECT Codigo,PCosto,Cantidad FROM legacy__Recepciones_Detalle WHERE CAST(IdRecepcion AS INTEGER)=?",(receipt_id,)).fetchall()
    if not details:
        raise ValueError("No se puede inventariar una recepción vacía.")
    for item in details:
        if float(item["Cantidad"] or 0)<=0:
            raise ValueError("La recepción contiene cantidades no válidas.")
        c.execute("UPDATE legacy__Productos SET PCosto=? WHERE CAST(Codigo AS INTEGER)=?",
                  (float(item["PCosto"] or 0),int(item["Codigo"])))
    c.execute("UPDATE legacy__Recepciones SET Inventariada='True' WHERE CAST(IdRecepcion AS INTEGER)=?",(receipt_id,))
