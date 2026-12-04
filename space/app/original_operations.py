"""Transactional operations mapped from the original OptimaVentas tables."""
from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import Any
from .original_logic import calculate_stock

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
    if cost <= 0:
        raise ValueError("El precio de costo debe ser mayor que cero.")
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
    if cost <= 0:
        raise ValueError("El precio de costo debe ser mayor que cero.")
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
            columns={r[1] for r in c.execute(f"PRAGMA table_info({q})")}
            if column not in columns:
                continue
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
    # A draft receipt must not mutate the active product cost. The original
    # cost is applied atomically only when the receipt is inventoried.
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

def list_recipes(c, department_id: int | None = None) -> list[dict]:
    if not exists(c,"CartasTecnicas"):
        return []
    sql='''SELECT r.IdCartaTecnica,r.Codigo,r.Departamento,d.Departamento AS DepartamentoNombre,
      r.Familia,f.Familia AS FamiliaNombre,r.Nombre,r.PVenta,r.SalarioUnidad,r.SalarioPorciento,
      r.Cocina,r.Activa
      FROM legacy__CartasTecnicas r
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT)
      LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.Familia AS TEXT)
      ORDER BY r.Codigo'''
    rows=[dict(x) for x in c.execute(sql)]
    if department_id is not None:
        rows=[r for r in rows if int(float(r["Departamento"] or 0))==int(department_id)]
    return rows

def create_sale(c, *, department_id: int, doc_date: str, notes: str,
                total_cash: float, total_transfer: float, consignment: bool,
                client: str, delivered_to: str, cashier: str, items: list[dict],
                extractions: list[dict] | None = None) -> int:
    if not exists(c,"Ventas") or not exists(c,"Ventas_Detalle"):
        raise ValueError("No están cargadas las tablas originales de ventas.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone():
        raise ValueError("El departamento no existe.")
    if not items:
        raise ValueError("La venta debe contener al menos una carta técnica.")
    if consignment and (not client.strip() or not delivered_to.strip()):
        raise ValueError("Las ventas por consignación requieren Cliente y Entregado.")
    prepared=[]
    for item in items:
        recipe=c.execute("SELECT * FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?",(int(item["recipe_id"]),)).fetchone()
        if not recipe:
            raise ValueError(f"La carta técnica {item['recipe_id']} no existe.")
        if not as_true(recipe["Activa"]):
            raise ValueError(f"La carta técnica {item['recipe_id']} está inactiva.")
        qty=float(item["quantity"])
        if qty<=0:
            raise ValueError("Ningún producto puede tener una cantidad menor o igual que cero.")
        price=float(item.get("unit_price") if item.get("unit_price") is not None else recipe["PVenta"] or 0)
        if price<0:
            raise ValueError("El precio de venta no puede ser negativo.")
        salary_unit=float(recipe["SalarioUnidad"] or 0)
        salary_percent=float(recipe["SalarioPorciento"] or 0)
        salary=salary_unit*qty if salary_unit>0 else (price*qty*salary_percent/100 if salary_percent>0 else 0)
        prepared.append({"recipe_id":int(item["recipe_id"]),"price":price,"quantity":qty,"salary":salary})
    sale_id=next_id(c,"Ventas","IdVenta")
    c.execute('''INSERT INTO legacy__Ventas
      (IdVenta,Departamento,Fecha,Inventariada,Observaciones,TotalEfectivo,TotalTransferencia,
       Consignacion,Pagado,Cliente,Entregado,Cajero)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
      (sale_id,department_id,doc_date or date.today().isoformat(),"False",notes,
       total_cash,total_transfer,"True" if consignment else "False",0,
       client,delivered_to,cashier))
    c.executemany('''INSERT INTO legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,PVenta,Cantidad,Salario)
      VALUES(?,?,?,?,?)''',[(sale_id,x["recipe_id"],x["price"],x["quantity"],x["salary"]) for x in prepared])
    for item in (extractions or []):
        amount=float(item.get("amount",0))
        if amount<0:
            raise ValueError("Las extracciones no pueden ser negativas.")
        c.execute('''INSERT INTO legacy__Ventas_Extracciones(IdVenta,Fecha,Tipo,Cantidad,Observaciones)
          VALUES(?,?,?,?,?)''',(sale_id,doc_date or date.today().isoformat(),item.get("type",""),amount,item.get("notes","")))
    return sale_id

def post_sale(c, sale_id: int) -> list[dict]:
    header=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
    if not header:
        raise LookupError("Venta no encontrada.")
    if as_true(header["Inventariada"]):
        raise ValueError("La venta ya fue inventariada y no puede modificarse.")
    details=c.execute("SELECT IdCartaTecnica,Cantidad FROM legacy__Ventas_Detalle WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchall()
    if not details:
        raise ValueError("No se puede inventariar una venta vacía.")
    stock={(x["department_id"],x["code"]):x["stock"] for x in calculate_stock(c)}
    required={}
    for line in details:
        components=c.execute('''SELECT Departamento,Codigo,Cantidad FROM legacy__CartasTecnicas_Detalle
          WHERE CAST(IdCartaTecnica AS INTEGER)=?''',(int(line["IdCartaTecnica"]),)).fetchall()
        if not components:
            raise ValueError(f"La carta técnica {line['IdCartaTecnica']} no tiene composición.")
        for component in components:
            key=(int(float(component["Departamento"] or 0)),int(float(component["Codigo"] or 0)))
            required[key]=required.get(key,0.0)+float(line["Cantidad"] or 0)*float(component["Cantidad"] or 0)
    missing=[]
    for (dept,code),qty in required.items():
        available=stock.get((dept,code),0.0)
        if available+1e-8<qty:
            product=c.execute("SELECT Nombre FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,)).fetchone()
            deptrow=c.execute("SELECT Departamento FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(dept,)).fetchone()
            missing.append({"department_id":dept,"department":deptrow[0] if deptrow else str(dept),
                "code":code,"product":product[0] if product else str(code),
                "required":qty,"available":available,"difference":available-qty})
    if missing:
        raise ValueError("Existencia insuficiente: " + "; ".join(
            f"{x['product']} ({x['department']}): necesita {x['required']:.4f}, disponible {x['available']:.4f}"
            for x in missing))
    c.execute("DELETE FROM legacy__Ventas_Detalle_Codigos WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,))
    # The code bridge is keyed by sale + recipe. Insert each recipe's component
    # list once, even when the sale contains multiple price/quantity lines for it.
    for recipe_id in sorted({int(line["IdCartaTecnica"]) for line in details}):
        c.execute('''INSERT INTO legacy__Ventas_Detalle_Codigos
          (IdVenta,IdCartaTecnica,Departamento,Codigo,Cantidad)
          SELECT ?,IdCartaTecnica,Departamento,Codigo,Cantidad
          FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?''',
          (sale_id,recipe_id))
    c.execute("UPDATE legacy__Ventas SET Inventariada='True' WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,))
    return []

def create_stock_doc(c, doc_type: str, *, department_id: int, origin_department_id: int | None,
                     client: str, notes: str, doc_date: str, items: list[dict]) -> int:
    config={
      "salidas":("Salidas","IdSalida","Salidas_Detalle","IdSalida"),
      "mermas":("Mermas","IdMerma","Mermas_Detalle","IdMerma"),
      "transferencias":("Transferencias","IdTransferencia","Transferencias_Detalle","IdTransferencia")
    }
    if doc_type not in config:
        raise ValueError("Tipo de movimiento no válido.")
    header_table,id_col,detail_table,detail_fk=config[doc_type]
    if not exists(c,header_table) or not exists(c,detail_table):
        raise ValueError(f"No están cargadas las tablas de {doc_type}.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone():
        raise ValueError("El departamento no existe.")
    source_dept=origin_department_id if doc_type=="transferencias" else department_id
    if doc_type=="transferencias":
        if source_dept is None or source_dept==department_id:
            raise ValueError("El origen y el destino deben ser departamentos diferentes.")
        if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(source_dept,)).fetchone():
            raise ValueError("El departamento de origen no existe.")
    if not items:
        raise ValueError("El movimiento debe contener al menos un producto.")
    stock={(x["department_id"],x["code"]):x for x in calculate_stock(c)}
    totals={}
    for item in items:
        code=int(item["code"]); qty=float(item["quantity"])
        if qty<=0:
            raise ValueError("Ningún producto puede tener una cantidad menor o igual a cero.")
        if not c.execute("SELECT 1 FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,)).fetchone():
            raise ValueError(f"El producto {code} no existe.")
        key=(source_dept,code); totals[key]=totals.get(key,0.0)+qty
    for (dept,code),qty in totals.items():
        available=stock.get((dept,code),{}).get("stock",0.0)
        if qty>available+1e-8:
            raise ValueError(f"Existencia insuficiente para el producto {code}: disponible {available:.4f}, solicitado {qty:.4f}.")
    doc_id=next_id(c,header_table,id_col)
    if doc_type=="salidas":
        c.execute('''INSERT INTO legacy__Salidas(IdSalida,Departamento,Cliente,Fecha,Inventariada,Observaciones)
          VALUES(?,?,?,?,?,?)''',(doc_id,department_id,client,doc_date or date.today().isoformat(),"False",notes))
    elif doc_type=="mermas":
        c.execute('''INSERT INTO legacy__Mermas(IdMerma,Departamento,Fecha,Inventariada,Observaciones)
          VALUES(?,?,?,?,?)''',(doc_id,department_id,doc_date or date.today().isoformat(),"False",notes))
    else:
        c.execute('''INSERT INTO legacy__Transferencias(IdTransferencia,Fecha,Origen,Departamento,Inventariada,Observaciones)
          VALUES(?,?,?,?,?,?)''',(doc_id,doc_date or date.today().isoformat(),source_dept,department_id,"False",notes))
    for item in items:
        code=int(item["code"]); qty=float(item["quantity"])
        cost=stock.get((source_dept,code),{}).get("unit_cost",0.0)
        c.execute(f'''INSERT INTO legacy__{detail_table}({detail_fk},Codigo,PCosto,Cantidad)
          VALUES(?,?,?,?)''',(doc_id,code,cost,qty))
    return doc_id

def post_stock_doc(c, doc_type: str, doc_id: int) -> None:
    config={
      "salidas":("Salidas","IdSalida","Salidas_Detalle","IdSalida","Departamento"),
      "mermas":("Mermas","IdMerma","Mermas_Detalle","IdMerma","Departamento"),
      "transferencias":("Transferencias","IdTransferencia","Transferencias_Detalle","IdTransferencia","Origen")
    }
    if doc_type not in config:
        raise ValueError("Tipo de movimiento no válido.")
    header_table,id_col,detail_table,detail_fk,dept_col=config[doc_type]
    header=c.execute(f'SELECT * FROM legacy__{header_table} WHERE CAST("{id_col}" AS INTEGER)=?',(doc_id,)).fetchone()
    if not header:
        raise LookupError("Documento no encontrado.")
    if as_true(header["Inventariada"]):
        raise ValueError("El documento ya fue inventariado y no puede modificarse.")
    details=c.execute(f'SELECT Codigo,Cantidad FROM legacy__{detail_table} WHERE CAST("{detail_fk}" AS INTEGER)=?',(doc_id,)).fetchall()
    if not details:
        raise ValueError("No se puede inventariar un documento vacío.")
    dept=int(float(header[dept_col] or 0))
    required={}
    for item in details:
        key=(dept,int(float(item["Codigo"] or 0)))
        required[key]=required.get(key,0.0)+float(item["Cantidad"] or 0)
    stock={(x["department_id"],x["code"]):x["stock"] for x in calculate_stock(c)}
    missing=[]
    for (department,code),qty in required.items():
        available=stock.get((department,code),0.0)
        if qty<=0 or qty>available+1e-8:
            missing.append((code,qty,available))
    if missing:
        raise ValueError("Existencia insuficiente al inventariar: "+", ".join(
            f"producto {code}: solicitado {qty:.4f}, disponible {available:.4f}" for code,qty,available in missing))
    c.execute(f'UPDATE legacy__{header_table} SET Inventariada="True" WHERE CAST("{id_col}" AS INTEGER)=?',(doc_id,))

def create_recipe_consumption_doc(c, doc_type: str, *, department_id: int, doc_date: str,
                                  notes: str, items: list[dict]) -> int:
    config={
      "cuentas-casa":("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","IdCuentaCasa","CuentasCasa_Detalle_Codigos","IdCuentaCasa"),
      "mermas-ct":("MermasCT","IdMermaCT","MermasCT_Detalle","IdMermaCT","MermasCT_Detalle_Codigos","IdMermaCT")
    }
    if doc_type not in config:
        raise ValueError("Tipo de documento no válido.")
    header_table,id_col,detail_table,detail_fk,codes_table,codes_fk=config[doc_type]
    for table in (header_table,detail_table,codes_table):
        if not exists(c,table):
            raise ValueError(f"Falta la tabla original {table}.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone():
        raise ValueError("El departamento no existe.")
    if not items:
        raise ValueError("El documento debe contener al menos una carta técnica.")
    prepared=[]
    for item in items:
        recipe=c.execute("SELECT * FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?",(int(item["recipe_id"]),)).fetchone()
        if not recipe or not as_true(recipe["Activa"]):
            raise ValueError(f"La carta técnica {item['recipe_id']} no existe o está inactiva.")
        qty=float(item["quantity"])
        if qty<=0:
            raise ValueError("Las cantidades deben ser mayores que cero.")
        if not c.execute("SELECT 1 FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?",(int(item["recipe_id"]),)).fetchone():
            raise ValueError(f"La carta técnica {item['recipe_id']} no tiene composición.")
        price=item.get("unit_price")
        if price is None:
            price=recipe["PVenta"] or 0
        prepared.append((int(item["recipe_id"]),float(price),qty))
    # The original component-code bridge is unique per document and recipe.
    # Collapse repeated recipe lines here; for CuentasCasa preserve the gross
    # line value through a quantity-weighted unit price.
    grouped={}
    for recipe_id,price,qty in prepared:
        if recipe_id in grouped:
            old_price,old_qty=grouped[recipe_id]
            new_qty=old_qty+qty
            weighted_price=(old_price*old_qty+price*qty)/new_qty
            grouped[recipe_id]=(weighted_price,new_qty)
        else:
            grouped[recipe_id]=(price,qty)
    prepared=[(recipe_id,price,qty) for recipe_id,(price,qty) in sorted(grouped.items())]
    doc_id=next_id(c,header_table,id_col)
    c.execute(f'''INSERT INTO legacy__{header_table}({id_col},Fecha,Departamento,Inventariada,Observaciones)
      VALUES(?,?,?,?,?)''',(doc_id,doc_date or date.today().isoformat(),department_id,"False",notes))
    if doc_type=="cuentas-casa":
        c.executemany(f'''INSERT INTO legacy__{detail_table}({detail_fk},IdCartaTecnica,PVenta,Cantidad)
          VALUES(?,?,?,?)''',[(doc_id,recipe_id,price,qty) for recipe_id,price,qty in prepared])
    else:
        c.executemany(f'''INSERT INTO legacy__{detail_table}({detail_fk},IdCartaTecnica,Cantidad)
          VALUES(?,?,?)''',[(doc_id,recipe_id,qty) for recipe_id,price,qty in prepared])
    return doc_id

def post_recipe_consumption_doc(c, doc_type: str, doc_id: int) -> None:
    config={
      "cuentas-casa":("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","IdCuentaCasa","CuentasCasa_Detalle_Codigos"),
      "mermas-ct":("MermasCT","IdMermaCT","MermasCT_Detalle","IdMermaCT","MermasCT_Detalle_Codigos")
    }
    if doc_type not in config:
        raise ValueError("Tipo de documento no válido.")
    header_table,id_col,detail_table,detail_fk,codes_table=config[doc_type]
    header=c.execute(f'SELECT * FROM legacy__{header_table} WHERE CAST("{id_col}" AS INTEGER)=?',(doc_id,)).fetchone()
    if not header:
        raise LookupError("Documento no encontrado.")
    if as_true(header["Inventariada"]):
        raise ValueError("El documento ya fue inventariado y no puede modificarse.")
    details=c.execute(f'SELECT IdCartaTecnica,Cantidad FROM legacy__{detail_table} WHERE CAST("{detail_fk}" AS INTEGER)=?',(doc_id,)).fetchall()
    if not details:
        raise ValueError("No se puede inventariar un documento vacío.")
    stock={(x["department_id"],x["code"]):x["stock"] for x in calculate_stock(c)}
    required={}
    for line in details:
        components=c.execute('''SELECT Departamento,Codigo,Cantidad FROM legacy__CartasTecnicas_Detalle
          WHERE CAST(IdCartaTecnica AS INTEGER)=?''',(int(line["IdCartaTecnica"]),)).fetchall()
        for component in components:
            key=(int(float(component["Departamento"] or 0)),int(float(component["Codigo"] or 0)))
            required[key]=required.get(key,0.0)+float(line["Cantidad"] or 0)*float(component["Cantidad"] or 0)
    missing=[]
    for (dept,code),qty in required.items():
        available=stock.get((dept,code),0.0)
        if qty>available+1e-8:
            product=c.execute("SELECT Nombre FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,)).fetchone()
            missing.append(f"{product[0] if product else code}: necesita {qty:.4f}, disponible {available:.4f}")
    if missing:
        raise ValueError("Existencia insuficiente: "+ "; ".join(missing))
    c.execute(f'DELETE FROM legacy__{codes_table} WHERE CAST("{id_col}" AS INTEGER)=?',(doc_id,))
    c.execute(f'''INSERT INTO legacy__{codes_table}({id_col},IdCartaTecnica,Departamento,Codigo,Cantidad)
      SELECT d.{detail_fk},d.IdCartaTecnica,c.Departamento,c.Codigo,c.Cantidad
      FROM legacy__{detail_table} d INNER JOIN legacy__CartasTecnicas_Detalle c
      ON CAST(c.IdCartaTecnica AS INTEGER)=CAST(d.IdCartaTecnica AS INTEGER)
      WHERE CAST(d.{detail_fk} AS INTEGER)=?''',(doc_id,))
    c.execute(f'UPDATE legacy__{header_table} SET Inventariada="True" WHERE CAST("{id_col}" AS INTEGER)=?',(doc_id,))

def create_elaboration(c, *, output_code: int, department_id: int, output_quantity: float,
                       doc_date: str, notes: str, items: list[dict]) -> int:
    if not exists(c,"Elaboraciones") or not exists(c,"Elaboraciones_Detalle") or not exists(c,"Elaboraciones_Hechas") or not exists(c,"Elaboraciones_Hechas_Detalle"):
        raise ValueError("No están cargadas las tablas originales de elaboraciones.")
    if output_quantity<=0:
        raise ValueError("La cantidad a elaborar debe ser mayor que cero.")
    if not c.execute("SELECT 1 FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(output_code,)).fetchone():
        raise ValueError("El producto que se elaborará no existe.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone():
        raise ValueError("El departamento de destino no existe.")
    if not items:
        raise ValueError("La elaboración debe contener componentes.")
    total_cost=0.0
    prepared=[]
    for item in items:
        code=int(item["code"]); dept=int(item["department_id"]); qty=float(item["quantity"])
        if qty<=0:
            raise ValueError("Las cantidades de los componentes deben ser mayores que cero.")
        product=c.execute("SELECT PCosto FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,)).fetchone()
        if not product:
            raise ValueError(f"El componente {code} no existe.")
        if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(dept,)).fetchone():
            raise ValueError(f"El departamento del componente {code} no existe.")
        cost=float(product["PCosto"] or 0)
        total_cost += cost*qty
        prepared.append((dept,code,qty))
    template=c.execute("SELECT IdElaboracion FROM legacy__Elaboraciones WHERE CAST(Codigo AS INTEGER)=?",(output_code,)).fetchone()
    if template:
        template_id=int(template["IdElaboracion"])
        c.execute("UPDATE legacy__Elaboraciones SET Departamento=? WHERE CAST(IdElaboracion AS INTEGER)=?",(department_id,template_id))
        c.execute("DELETE FROM legacy__Elaboraciones_Detalle WHERE CAST(IdElaboracion AS INTEGER)=?",(template_id,))
    else:
        template_id=next_id(c,"Elaboraciones","IdElaboracion")
        c.execute("INSERT INTO legacy__Elaboraciones(IdElaboracion,Departamento,Codigo) VALUES(?,?,?)",
                  (template_id,department_id,output_code))
    c.executemany("INSERT INTO legacy__Elaboraciones_Detalle(IdElaboracion,Departamento,Codigo,Cantidad) VALUES(?,?,?,?)",
                  [(template_id,dept,code,qty) for dept,code,qty in prepared])
    elaboration_id=next_id(c,"Elaboraciones_Hechas","IdEH")
    c.execute('''INSERT INTO legacy__Elaboraciones_Hechas(IdEH,Fecha,Departamento,Codigo,Cantidad,Observaciones,Inventariada)
      VALUES(?,?,?,?,?,?,?)''',(elaboration_id,doc_date or date.today().isoformat(),department_id,output_code,output_quantity,notes,"False"))
    c.executemany("INSERT INTO legacy__Elaboraciones_Hechas_Detalle(IdEH,Departamento,Codigo,Cantidad) VALUES(?,?,?,?)",
                  [(elaboration_id,dept,code,qty) for dept,code,qty in prepared])
    # A draft elaboration does not change the finished product's active cost.
    # Cost is recalculated from its actual components when the batch is posted.
    return elaboration_id

def post_elaboration(c, elaboration_id: int) -> None:
    header=c.execute("SELECT * FROM legacy__Elaboraciones_Hechas WHERE CAST(IdEH AS INTEGER)=?",(elaboration_id,)).fetchone()
    if not header:
        raise LookupError("Elaboración no encontrada.")
    if as_true(header["Inventariada"]):
        raise ValueError("La elaboración ya fue inventariada y no puede modificarse.")
    details=c.execute("SELECT Departamento,Codigo,Cantidad FROM legacy__Elaboraciones_Hechas_Detalle WHERE CAST(IdEH AS INTEGER)=?",(elaboration_id,)).fetchall()
    if not details:
        raise ValueError("No se puede inventariar una elaboración sin componentes.")
    stock={(x["department_id"],x["code"]):x["stock"] for x in calculate_stock(c)}
    required={}
    for item in details:
        key=(int(float(item["Departamento"] or 0)),int(float(item["Codigo"] or 0)))
        required[key]=required.get(key,0.0)+float(item["Cantidad"] or 0)
    missing=[]
    for (dept,code),qty in required.items():
        available=stock.get((dept,code),0.0)
        if qty>available+1e-8:
            product=c.execute("SELECT Nombre FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,)).fetchone()
            missing.append(f"{product[0] if product else code}: necesita {qty:.4f}, disponible {available:.4f}")
    if missing:
        raise ValueError("Existencia insuficiente: "+ "; ".join(missing))
    output_code=int(float(header["Codigo"] or 0))
    total_cost=0.0
    for item in details:
        product=c.execute("SELECT PCosto FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",
                          (int(float(item["Codigo"] or 0)),)).fetchone()
        total_cost+=float(product["PCosto"] or 0)*float(item["Cantidad"] or 0)
    c.execute("UPDATE legacy__Productos SET PCosto=? WHERE CAST(Codigo AS INTEGER)=?",
              (total_cost,output_code))
    c.execute("UPDATE legacy__Elaboraciones_Hechas SET Inventariada='True' WHERE CAST(IdEH AS INTEGER)=?",(elaboration_id,))

def create_expense(c, *, reason_id: int, amount: float, notes: str, doc_date: str, auto: bool=False) -> int:
    if not exists(c,"OtrosGastos") or not exists(c,"RazonGastos"):
        raise ValueError("No están cargadas las tablas originales de gastos.")
    if amount<0:
        raise ValueError("El importe no puede ser negativo.")
    if not c.execute("SELECT 1 FROM legacy__RazonGastos WHERE CAST(IdRazon AS INTEGER)=?",(reason_id,)).fetchone():
        raise ValueError("La razón del gasto no existe.")
    expense_id=next_id(c,"OtrosGastos","IdGastos")
    c.execute('''INSERT INTO legacy__OtrosGastos(IdGastos,Fecha,Razon,Monto,Observaciones,Auto)
      VALUES(?,?,?,?,?,?)''',(expense_id,doc_date or date.today().isoformat(),reason_id,amount,notes,"True" if auto else "False"))
    return expense_id

def create_expense_reason(c, reason: str) -> int:
    if not exists(c,"RazonGastos"):
        raise ValueError("No está cargado el clasificador de razones de gastos.")
    if not reason.strip():
        raise ValueError("La razón del gasto no puede estar vacía.")
    if c.execute("SELECT 1 FROM legacy__RazonGastos WHERE lower(Razon)=lower(?)",(reason.strip(),)).fetchone():
        raise ValueError("Ya existe esa razón de gasto.")
    reason_id=next_id(c,"RazonGastos","IdRazon")
    c.execute("INSERT INTO legacy__RazonGastos(IdRazon,Razon) VALUES(?,?)",(reason_id,reason.strip()))
    return reason_id

def create_pos_sale(c, *, doc_date: str, total_cash: float, total_transfer: float,
                    account_house: bool, items: list[dict]) -> int:
    if not exists(c,"POS") or not exists(c,"POS_Detalle"):
        raise ValueError("El punto de venta no está inicializado.")
    if not items:
        raise ValueError("El vale debe contener al menos un artículo.")
    prepared=[]
    total=0.0
    for item in items:
        code=str(item["code"]).strip()
        recipe=c.execute("SELECT Codigo,PVenta,Nombre FROM legacy__CartasTecnicas WHERE Codigo=?",(code,)).fetchone()
        if not recipe:
            raise ValueError(f"No existe el artículo POS {code}.")
        qty=float(item["quantity"])
        if qty<=0:
            raise ValueError("Las cantidades deben ser mayores que cero.")
        price=0.0 if account_house else float(item.get("unit_price") if item.get("unit_price") is not None else recipe["PVenta"] or 0)
        if price<0:
            raise ValueError("El precio no puede ser negativo.")
        total+=price*qty
        prepared.append((code,price,qty))
    if total_cash<0 or total_transfer<0:
        raise ValueError("Los pagos no pueden ser negativos.")
    if account_house:
        total_cash=0; total_transfer=0
    if total_cash+total_transfer>total+0.01:
        raise ValueError("Los pagos superan el importe del vale.")
    sale_id=next_id(c,"POS","IdVenta")
    c.execute("INSERT INTO legacy__POS(IdVenta,Fecha,TotalEfectivo,TotalTransferencia) VALUES(?,?,?,?)",
              (sale_id,doc_date or date.today().isoformat(),total_cash,total_transfer))
    c.executemany("INSERT INTO legacy__POS_Detalle(IdVenta,Codigo,PVenta,Cantidad) VALUES(?,?,?,?)",
                  [(sale_id,code,price,qty) for code,price,qty in prepared])
    return sale_id

def return_pos_sale(c, sale_id: int, *, doc_date: str, total_cash: float,
                    total_transfer: float, items: list[dict]) -> None:
    sale=c.execute("SELECT * FROM legacy__POS WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
    if not sale:
        raise LookupError("Vale POS no encontrado.")
    if not items:
        raise ValueError("La devolución debe contener al menos un artículo.")
    requested={}
    for item in items:
        code=str(item["code"]).strip(); qty=float(item["quantity"])
        if qty<=0:
            raise ValueError("La cantidad devuelta debe ser mayor que cero.")
        requested[code]=requested.get(code,0.0)+qty
    detail_rows={}
    for code,qty in requested.items():
        rows=c.execute(
            "SELECT rowid AS detail_rowid,CAST(Cantidad AS REAL) AS Cantidad "
            "FROM legacy__POS_Detalle WHERE CAST(IdVenta AS INTEGER)=? AND Codigo=? ORDER BY rowid",
            (sale_id,code)
        ).fetchall()
        if not rows:
            raise ValueError(f"El artículo {code} no pertenece al vale.")
        available=sum(float(row["Cantidad"] or 0) for row in rows)
        if qty>available+1e-8:
            raise ValueError(f"La devolución de {code} supera la cantidad vendida.")
        detail_rows[code]=rows
    if total_cash<0 or total_transfer<0:
        raise ValueError("Los importes devueltos no pueden ser negativos.")
    prior=c.execute(
        "SELECT COALESCE(SUM(CAST(TotalEfectivo AS REAL)),0),"
        "COALESCE(SUM(CAST(TotalTransferencia AS REAL)),0) "
        "FROM legacy__POS_Devolucion WHERE CAST(IdVenta AS INTEGER)=?",
        (sale_id,)
    ).fetchone()
    cash_available=float(sale["TotalEfectivo"] or 0)-float(prior[0] or 0)
    transfer_available=float(sale["TotalTransferencia"] or 0)-float(prior[1] or 0)
    if total_cash>cash_available+0.01 or total_transfer>transfer_available+0.01:
        raise ValueError("El importe devuelto supera el efectivo o la transferencia neta cobrada.")
    c.execute("INSERT INTO legacy__POS_Devolucion(IdVenta,Fecha,TotalEfectivo,TotalTransferencia) VALUES(?,?,?,?)",
              (sale_id,doc_date or date.today().isoformat(),total_cash,total_transfer))
    for code,qty in requested.items():
        remaining=qty
        for row in detail_rows[code]:
            current=float(row["Cantidad"] or 0)
            reduction=min(current,remaining)
            if reduction>0:
                c.execute("UPDATE legacy__POS_Detalle SET Cantidad=? WHERE rowid=?",
                          (str(max(0.0,current-reduction)),int(row["detail_rowid"])))
                remaining-=reduction
            if remaining<=1e-8:
                break

def list_pos_sales(c, limit: int=200) -> list[dict]:
    rows=c.execute('''SELECT p.*,
      COALESCE((SELECT SUM(CAST(d.PVenta AS REAL)*CAST(d.Cantidad AS REAL)) FROM legacy__POS_Detalle d WHERE CAST(d.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)),0) AS Importe,
      COALESCE((SELECT SUM(CAST(r.TotalEfectivo AS REAL)) FROM legacy__POS_Devolucion r WHERE CAST(r.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)),0) AS EfectivoDevuelto,
      COALESCE((SELECT SUM(CAST(r.TotalTransferencia AS REAL)) FROM legacy__POS_Devolucion r WHERE CAST(r.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)),0) AS TransferenciaDevuelta,
      (SELECT COUNT(*) FROM legacy__POS_Detalle d WHERE CAST(d.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)) AS Lineas
      FROM legacy__POS p ORDER BY CAST(p.IdVenta AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,1000)),)).fetchall()
    return [dict(x) for x in rows]

def pos_sale_detail(c, sale_id: int) -> dict | None:
    header=c.execute("SELECT * FROM legacy__POS WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
    if not header: return None
    items=c.execute('''SELECT d.*,r.Nombre FROM legacy__POS_Detalle d
      LEFT JOIN legacy__CartasTecnicas r ON r.Codigo=d.Codigo
      WHERE CAST(d.IdVenta AS INTEGER)=?''',(sale_id,)).fetchall()
    returns=c.execute("SELECT * FROM legacy__POS_Devolucion WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchall()
    return {"header":dict(header),"items":[dict(x) for x in items],"returns":[dict(x) for x in returns]}

def create_recipe(c, *, code: str, name: str, department_id: int, family_id: int,
                  price: float, printer: int, salary_unit: float, salary_percent: float,
                  active: bool, kitchen: bool, components: list[dict]) -> int:
    if not exists(c,"CartasTecnicas") or not exists(c,"CartasTecnicas_Detalle"):
        raise ValueError("No están cargadas las tablas de cartas técnicas.")
    code=code.strip(); name=name.strip()
    if not code or not name: raise ValueError("Código y nombre son obligatorios.")
    if price<=0: raise ValueError("El precio de venta debe ser mayor que cero.")
    if printer not in (0,1,2): raise ValueError("La impresora debe ser 0, 1 o 2.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone():
        raise ValueError("El departamento no existe.")
    if not c.execute("SELECT 1 FROM legacy__Familias WHERE CAST(IdFamilia AS INTEGER)=?",(family_id,)).fetchone():
        raise ValueError("La familia no existe.")
    if c.execute("SELECT 1 FROM legacy__CartasTecnicas WHERE Codigo=? OR lower(Nombre)=lower(?)",(code,name)).fetchone():
        raise ValueError("El código o nombre ya está utilizado.")
    if not components: raise ValueError("La carta técnica debe contener ingredientes.")
    prepared=[]
    for item in components:
        product_code=int(item["code"]); dept=int(item["department_id"]); qty=float(item["quantity"])
        if qty<=0: raise ValueError("Las cantidades de ingredientes deben ser mayores que cero.")
        if not c.execute("SELECT 1 FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(product_code,)).fetchone():
            raise ValueError(f"El ingrediente {product_code} no existe.")
        if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(dept,)).fetchone():
            raise ValueError(f"El departamento del ingrediente {product_code} no existe.")
        prepared.append((dept,product_code,qty))
    recipe_id=next_id(c,"CartasTecnicas","IdCartaTecnica")
    salary_unit=0.0 if salary_percent>0 else salary_unit
    salary_percent=0.0 if salary_unit>0 else salary_percent
    c.execute('''INSERT INTO legacy__CartasTecnicas(IdCartaTecnica,Codigo,Departamento,Familia,Nombre,PVenta,Printer,SalarioUnidad,SalarioPorciento,Activa,Cocina)
      VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(recipe_id,code,department_id,family_id,name,price,printer,salary_unit,salary_percent,
      "True" if active else "False","True" if kitchen else "False"))
    c.executemany("INSERT INTO legacy__CartasTecnicas_Detalle(IdCartaTecnica,Departamento,Codigo,Cantidad) VALUES(?,?,?,?)",
                  [(recipe_id,dept,product_code,qty) for dept,product_code,qty in prepared])
    return recipe_id

def update_recipe(c, recipe_id: int, **data) -> None:
    row=c.execute("SELECT * FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?",(recipe_id,)).fetchone()
    if not row: raise LookupError("Carta técnica no encontrada.")
    code=str(data["code"]).strip(); name=str(data["name"]).strip()
    if float(data["price"])<=0: raise ValueError("El precio de venta debe ser mayor que cero.")
    if int(data["printer"]) not in (0,1,2): raise ValueError("La impresora debe ser 0, 1 o 2.")
    if c.execute("SELECT 1 FROM legacy__CartasTecnicas WHERE (Codigo=? OR lower(Nombre)=lower(?)) AND CAST(IdCartaTecnica AS INTEGER)<>?",(code,name,recipe_id)).fetchone():
        raise ValueError("El código o nombre ya está utilizado.")
    if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(int(data["department_id"]),)).fetchone():
        raise ValueError("El departamento no existe.")
    if not c.execute("SELECT 1 FROM legacy__Familias WHERE CAST(IdFamilia AS INTEGER)=?",(int(data["family_id"]),)).fetchone():
        raise ValueError("La familia no existe.")
    if not data["components"]: raise ValueError("La carta técnica debe contener ingredientes.")
    prepared=[]
    for item in data["components"]:
        product_code=int(item["code"]); dept=int(item["department_id"]); qty=float(item["quantity"])
        if qty<=0: raise ValueError("Las cantidades de ingredientes deben ser mayores que cero.")
        if not c.execute("SELECT 1 FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(product_code,)).fetchone():
            raise ValueError(f"El ingrediente {product_code} no existe.")
        if not c.execute("SELECT 1 FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(dept,)).fetchone():
            raise ValueError(f"El departamento del ingrediente {product_code} no existe.")
        prepared.append((dept,product_code,qty))
    salary_unit=float(data["salary_unit"]); salary_percent=float(data["salary_percent"])
    if salary_percent>0: salary_unit=0
    else: salary_percent=0
    c.execute('''UPDATE legacy__CartasTecnicas SET Codigo=?,Departamento=?,Familia=?,Nombre=?,PVenta=?,Printer=?,
      SalarioUnidad=?,SalarioPorciento=?,Activa=?,Cocina=? WHERE CAST(IdCartaTecnica AS INTEGER)=?''',
      (code,int(data["department_id"]),int(data["family_id"]),name,float(data["price"]),int(data["printer"]),
       salary_unit,salary_percent,"True" if data["active"] else "False","True" if data["kitchen"] else "False",recipe_id))
    c.execute("DELETE FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?",(recipe_id,))
    c.executemany("INSERT INTO legacy__CartasTecnicas_Detalle(IdCartaTecnica,Departamento,Codigo,Cantidad) VALUES(?,?,?,?)",
                  [(recipe_id,dept,product_code,qty) for dept,product_code,qty in prepared])

def delete_recipe(c, recipe_id: int) -> None:
    row=c.execute("SELECT Codigo FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?",(recipe_id,)).fetchone()
    if not row: raise LookupError("Carta técnica no encontrada.")
    code=str(row["Codigo"])
    refs=[("Ventas_Detalle","IdCartaTecnica"),("CuentasCasa_Detalle","IdCartaTecnica"),
          ("MermasCT_Detalle","IdCartaTecnica"),("POS_Detalle","Codigo")]
    for table,column in refs:
        if exists(c,table):
            if column=="Codigo":
                used=c.execute(f'SELECT 1 FROM legacy__{table} WHERE Codigo=? LIMIT 1',(code,)).fetchone()
            else:
                used=c.execute(f'SELECT 1 FROM legacy__{table} WHERE CAST("{column}" AS INTEGER)=? LIMIT 1',(recipe_id,)).fetchone()
            if used: raise ValueError(f"No se puede eliminar: la carta técnica está utilizada en {table}.")
    c.execute("DELETE FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?",(recipe_id,))
    c.execute("DELETE FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?",(recipe_id,))


def save_cash_count(c, sale_id: int, counts: dict[str, Any]) -> None:
    """Replace the denomination count for the selected original cash-close ID."""
    if not exists(c, "Ventas_BilletesMonedas"):
        raise ValueError("La base original no contiene la tabla Ventas_BilletesMonedas.")
    table = '"legacy__Ventas_BilletesMonedas"'
    columns = {row[1] for row in c.execute(f"PRAGMA table_info({table})")}
    required = {"IdVenta", "B5000CUP", "B2000CUP", "B1000CUP", "B500CUP",
                "B200CUP", "B100CUP", "B50CUP", "B20CUP", "B10CUP",
                "B5CUP", "B3CUP", "B1CUP", "USDCantidad", "TC"}
    missing = required - columns
    if missing:
        raise ValueError("La tabla de arqueo no contiene los campos requeridos: " + ", ".join(sorted(missing)))
    fields = ["IdVenta", "B5000CUP", "B2000CUP", "B1000CUP", "B500CUP",
              "B200CUP", "B100CUP", "B50CUP", "B20CUP", "B10CUP",
              "B5CUP", "B3CUP", "B1CUP", "USDCantidad", "TC"]
    values = [int(sale_id)]
    for denomination in (5000, 2000, 1000, 500, 200, 100, 50, 20, 10, 5, 3, 1):
        count = int(counts.get(f"B{denomination}CUP", 0) or 0)
        if count < 0:
            raise ValueError("Las cantidades de billetes y monedas no pueden ser negativas.")
        values.append(count)
    usd_amount = float(counts.get("USDCantidad", 0) or 0)
    usd_rate = float(counts.get("TC", 0) or 0)
    if usd_amount < 0 or usd_rate < 0:
        raise ValueError("El importe USD y la tasa de cambio no pueden ser negativos.")
    values.extend([usd_amount, usd_rate])
    c.execute(f"DELETE FROM {table} WHERE CAST(IdVenta AS INTEGER)=?", (int(sale_id),))
    quoted = ",".join('"' + field + '"' for field in fields)
    placeholders = ",".join("?" for _ in fields)
    c.execute(f"INSERT INTO {table} ({quoted}) VALUES ({placeholders})", values)


def list_associated_recipe_codes(c, recipe_id: int):
    if not exists(c, "CartasTecnicas_Asociadas"):
        raise ValueError("La tabla original CartasTecnicas_Asociadas no está disponible.")
    if not c.execute("SELECT 1 FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?", (recipe_id,)).fetchone():
        raise LookupError("Carta técnica no encontrada.")
    rows = c.execute(
        "SELECT IdCartaTecnica,Codigo FROM legacy__CartasTecnicas_Asociadas "
        "WHERE CAST(IdCartaTecnica AS INTEGER)=? ORDER BY Codigo",
        (recipe_id,)
    ).fetchall()
    return [dict(row) for row in rows]


def create_associated_recipe_code(c, recipe_id: int, code: str):
    code = str(code or "").strip()
    if not code or len(code) > 30:
        raise ValueError("El código asociado debe tener entre 1 y 30 caracteres.")
    if not exists(c, "CartasTecnicas_Asociadas"):
        raise ValueError("La tabla original CartasTecnicas_Asociadas no está disponible.")
    if not c.execute("SELECT 1 FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?", (recipe_id,)).fetchone():
        raise LookupError("Carta técnica no encontrada.")
    if c.execute("SELECT 1 FROM legacy__CartasTecnicas_Asociadas WHERE Codigo=?", (code,)).fetchone():
        raise ValueError("Este código ya está asociado a otra carta técnica.")
    if c.execute("SELECT 1 FROM legacy__CartasTecnicas WHERE Codigo=?", (code,)).fetchone():
        raise ValueError("Este código ya es el código principal de una carta técnica.")
    c.execute("INSERT INTO legacy__CartasTecnicas_Asociadas(IdCartaTecnica,Codigo) VALUES(?,?)", (recipe_id, code))
    return {"IdCartaTecnica": recipe_id, "Codigo": code}


def update_associated_recipe_code(c, recipe_id: int, old_code: str, new_code: str):
    old_code = str(old_code or "").strip()
    new_code = str(new_code or "").strip()
    if not new_code or len(new_code) > 30:
        raise ValueError("El código asociado debe tener entre 1 y 30 caracteres.")
    current = c.execute(
        "SELECT 1 FROM legacy__CartasTecnicas_Asociadas WHERE CAST(IdCartaTecnica AS INTEGER)=? AND Codigo=?",
        (recipe_id, old_code)
    ).fetchone()
    if not current:
        raise LookupError("Código asociado no encontrado en esta carta técnica.")
    if new_code != old_code:
        if c.execute("SELECT 1 FROM legacy__CartasTecnicas_Asociadas WHERE Codigo=?", (new_code,)).fetchone():
            raise ValueError("Este código ya está asociado a otra carta técnica.")
        if c.execute("SELECT 1 FROM legacy__CartasTecnicas WHERE Codigo=?", (new_code,)).fetchone():
            raise ValueError("Este código ya es el código principal de una carta técnica.")
    c.execute(
        "UPDATE legacy__CartasTecnicas_Asociadas SET Codigo=? WHERE CAST(IdCartaTecnica AS INTEGER)=? AND Codigo=?",
        (new_code, recipe_id, old_code)
    )
    return {"IdCartaTecnica": recipe_id, "Codigo": new_code}


def delete_associated_recipe_code(c, recipe_id: int, code: str):
    cur = c.execute(
        "DELETE FROM legacy__CartasTecnicas_Asociadas WHERE CAST(IdCartaTecnica AS INTEGER)=? AND Codigo=?",
        (recipe_id, str(code))
    )
    if cur.rowcount == 0:
        raise LookupError("Código asociado no encontrado en esta carta técnica.")
    return {"deleted": True, "recipe_id": recipe_id, "code": str(code)}


def get_automatic_expense_config(c):
    if not exists(c, "ConfigGastosAuto"):
        raise ValueError("La configuración original ConfigGastosAuto no está disponible.")
    row = c.execute("SELECT * FROM legacy__ConfigGastosAuto LIMIT 1").fetchone()
    return dict(row) if row else {}


def save_automatic_expense_config(c, *, start_date: str, reason_id: int, amount: float,
                                  weekdays: dict, active: bool, reason2_id: int = 0,
                                  percent2: float = 0.0, active2: bool = False):
    if not exists(c, "ConfigGastosAuto"):
        raise ValueError("La configuración original ConfigGastosAuto no está disponible.")
    if amount <= 0:
        raise ValueError("El monto del gasto automático debe ser mayor que cero.")
    if not c.execute("SELECT 1 FROM legacy__RazonGastos WHERE CAST(IdRazon AS INTEGER)=?", (reason_id,)).fetchone():
        raise ValueError("La razón de gasto principal no existe.")
    if reason2_id and not c.execute("SELECT 1 FROM legacy__RazonGastos WHERE CAST(IdRazon AS INTEGER)=?", (reason2_id,)).fetchone():
        raise ValueError("La segunda razón de gasto no existe.")
    try:
        parsed_start = date.fromisoformat(str(start_date)[:10])
    except ValueError as exc:
        raise ValueError("La fecha inicial no es válida.") from exc
    if percent2 < 0 or percent2 > 100:
        raise ValueError("El porcentaje secundario debe estar entre 0 y 100.")
    fields = {
        "FechaInicial": parsed_start.isoformat(), "IdRazon": int(reason_id), "Monto": float(amount),
        "Lunes": bool(weekdays.get("monday")), "Martes": bool(weekdays.get("tuesday")),
        "Miercoles": bool(weekdays.get("wednesday")), "Jueves": bool(weekdays.get("thursday")),
        "Viernes": bool(weekdays.get("friday")), "Sabado": bool(weekdays.get("saturday")),
        "Domingo": bool(weekdays.get("sunday")), "Activo": bool(active),
        "IdRazon2": int(reason2_id or 0), "Porciento2": float(percent2), "Activo2": bool(active2),
    }
    existing = c.execute("SELECT rowid FROM legacy__ConfigGastosAuto LIMIT 1").fetchone()
    if existing:
        assignments = ",".join('"'+name+'"=?' for name in fields)
        c.execute("UPDATE legacy__ConfigGastosAuto SET "+assignments+" WHERE rowid=?",
                  (*fields.values(), int(existing["rowid"])))
    else:
        columns = ",".join('"'+name+'"' for name in fields)
        placeholders = ",".join("?" for _ in fields)
        c.execute(f"INSERT INTO legacy__ConfigGastosAuto({columns}) VALUES({placeholders})", tuple(fields.values()))
    return fields


def generate_automatic_expenses(c, today=None):
    """Port OtrosGastos.GenerarGastosAutomaticos, including last Auto date resume."""
    if not exists(c, "ConfigGastosAuto") or not exists(c, "OtrosGastos"):
        return 0
    config = c.execute("SELECT * FROM legacy__ConfigGastosAuto WHERE lower(CAST(Activo AS TEXT)) IN ('true','1','-1','yes') LIMIT 1").fetchone()
    if not config:
        return 0
    try:
        start = date.fromisoformat(str(config["FechaInicial"])[:10])
    except ValueError:
        for fmt in ("%m/%d/%Y", "%d/%m/%Y"):
            try:
                start = datetime.strptime(str(config["FechaInicial"]), fmt).date()
                break
            except ValueError:
                start = None
        if start is None:
            raise ValueError("La fecha inicial de gastos automáticos no es válida.")
    last = c.execute(
        "SELECT Fecha FROM legacy__OtrosGastos WHERE lower(CAST(Auto AS TEXT)) IN ('true','1','-1','yes') "
        "ORDER BY date(Fecha) DESC, CAST(IdGastos AS INTEGER) DESC LIMIT 1"
    ).fetchone()
    if last:
        raw = str(last["Fecha"] or "")
        try:
            start = date.fromisoformat(raw[:10]) + timedelta(days=1)
        except ValueError:
            parsed = None
            for fmt in ("%m/%d/%Y", "%d/%m/%Y"):
                try:
                    parsed = datetime.strptime(raw, fmt).date()
                    break
                except ValueError:
                    pass
            if parsed:
                start = parsed + timedelta(days=1)
    today = today or date.today()
    enabled = {
        0: as_true(config["Lunes"]), 1: as_true(config["Martes"]),
        2: as_true(config["Miercoles"]), 3: as_true(config["Jueves"]),
        4: as_true(config["Viernes"]), 5: as_true(config["Sabado"]),
        6: as_true(config["Domingo"]),
    }
    created = 0
    current = start
    while current <= today:
        if enabled[current.weekday()]:
            expense_id = next_id(c, "OtrosGastos", "IdGastos")
            c.execute(
                "INSERT INTO legacy__OtrosGastos(IdGastos,Fecha,Razon,Monto,Observaciones,Auto) VALUES(?,?,?,?,?,?)",
                (expense_id, current.isoformat(), int(config["IdRazon"]),
                 float(config["Monto"]), "Gasto Automático Diario", "True")
            )
            created += 1
        current += timedelta(days=1)
    return created


def update_expense(c, expense_id: int, *, reason_id: int, amount: float, notes: str, doc_date: str):
    if not exists(c, "OtrosGastos"):
        raise ValueError("La tabla original OtrosGastos no está disponible.")
    if not c.execute("SELECT 1 FROM legacy__OtrosGastos WHERE CAST(IdGastos AS INTEGER)=?", (expense_id,)).fetchone():
        raise LookupError("Gasto no encontrado.")
    if amount <= 0:
        raise ValueError("El monto del gasto debe ser mayor que cero.")
    if not c.execute("SELECT 1 FROM legacy__RazonGastos WHERE CAST(IdRazon AS INTEGER)=?", (reason_id,)).fetchone():
        raise ValueError("La razón de gasto no existe.")
    try:
        parsed_date = date.fromisoformat(str(doc_date)[:10])
    except ValueError as exc:
        raise ValueError("La fecha del gasto no es válida.") from exc
    # The original edit form leaves Auto untouched; only business fields change.
    c.execute(
        "UPDATE legacy__OtrosGastos SET Fecha=?,Razon=?,Monto=?,Observaciones=? WHERE CAST(IdGastos AS INTEGER)=?",
        (parsed_date.isoformat(), reason_id, float(amount), str(notes or "").strip(), expense_id)
    )
    return expense_id


def delete_expense(c, expense_id: int):
    cur = c.execute("DELETE FROM legacy__OtrosGastos WHERE CAST(IdGastos AS INTEGER)=?", (expense_id,))
    if cur.rowcount == 0:
        raise LookupError("Gasto no encontrado.")
    return {"deleted": True, "id": expense_id}
