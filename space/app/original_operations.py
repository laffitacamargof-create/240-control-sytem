"""Transactional operations mapped from the original OptimaVentas tables."""
from __future__ import annotations
from datetime import date
from typing import Any
from .original_logic import calculate_stock

def exists(c, table: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", ("legacy__"+table,)).fetchone() is not None

def replace_classifier_catalogs(target, source) -> dict:
    """Atomically replace the three catalogs imported by the original classifier tool."""
    catalog = {
        "UM": ("IdUM", "UM"),
        "Familias": ("IdFamilia", "Familia"),
        "Productos": ("Codigo", "Nombre", "UM", "PCosto", "StockMin", "Activo", "IdFamilia"),
    }
    prepared = {}
    for name, required in catalog.items():
        source_table = "legacy__" + name
        target_table = "legacy__" + name
        source_exists = source.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (source_table,)
        ).fetchone()
        target_exists = target.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (target_table,)
        ).fetchone()
        if not source_exists or not target_exists:
            raise ValueError(f"El clasificador debe contener la tabla {name} y la base activa debe tener su tabla original.")
        source_cols = {str(row[1]).casefold(): str(row[1]) for row in source.execute(
            'PRAGMA table_info("' + source_table + '")'
        )}
        target_cols = {str(row[1]).casefold(): str(row[1]) for row in target.execute(
            'PRAGMA table_info("' + target_table + '")'
        )}
        missing = [column for column in required
                   if column.casefold() not in source_cols or column.casefold() not in target_cols]
        if missing:
            raise ValueError(f"La tabla {name} no contiene los campos requeridos: {', '.join(missing)}.")
        columns = [target_cols[column.casefold()] for column in required]
        source_columns = [source_cols[column.casefold()] for column in required]
        rows = source.execute(
            'SELECT ' + ','.join('"' + column.replace('"','""') + '"' for column in source_columns) +
            ' FROM "' + source_table + '"'
        ).fetchall()
        if not rows:
            raise ValueError(f"La tabla {name} del clasificador está vacía; no se reemplazó ningún catálogo.")
        prepared[name] = (columns, [tuple(row) for row in rows])

    units = {str(row[0]) for row in prepared["UM"][1]}
    families = {str(row[0]) for row in prepared["Familias"][1]}
    for product in prepared["Productos"][1]:
        if str(product[2]) not in units:
            raise ValueError(f"El producto {product[1]} referencia una unidad inexistente ({product[2]}).")
        if str(product[6]) not in families:
            raise ValueError(f"El producto {product[1]} referencia una familia inexistente ({product[6]}).")
    for name, index in (("UM", 0), ("Familias", 0), ("Productos", 0)):
        values = [str(row[index]) for row in prepared[name][1]]
        if len(values) != len(set(values)):
            raise ValueError(f"El clasificador contiene identificadores duplicados en {name}.")

    target.execute("SAVEPOINT classifier_replace")
    try:
        for name in ("Productos", "Familias", "UM"):
            target.execute('DELETE FROM "' + ("legacy__" + name) + '"')
        counts = {}
        for name in ("UM", "Familias", "Productos"):
            columns, rows = prepared[name]
            quoted = ','.join('"' + column.replace('"','""') + '"' for column in columns)
            placeholders = ','.join('?' for _ in columns)
            target.executemany(
                'INSERT INTO "' + ("legacy__" + name) + '" (' + quoted + ') VALUES (' + placeholders + ')',
                rows
            )
            counts[name] = len(rows)
        target.execute("RELEASE SAVEPOINT classifier_replace")
    except Exception:
        target.execute("ROLLBACK TO SAVEPOINT classifier_replace")
        target.execute("RELEASE SAVEPOINT classifier_replace")
        raise
    return {"imported": counts, "success": True}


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
    for item in items:
        c.execute("UPDATE legacy__Productos SET PCosto=? WHERE CAST(Codigo AS INTEGER)=?",
                  (float(item["unit_cost"]),int(item["code"])))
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
    if extractions and not exists(c,"Ventas_Extracciones"):
        raise ValueError("La base no contiene la tabla original de extracciones.")
    for extraction in (extractions or []):
        if float(extraction.get("amount",0)) < 0:
            raise ValueError("Las extracciones no pueden ser negativas.")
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
        c.execute('''INSERT INTO legacy__Ventas_Extracciones(IdVenta,Fecha,Tipo,Cantidad,Observaciones)
          VALUES(?,?,?,?,?)''',(sale_id,doc_date or date.today().isoformat(),item.get("type",""),amount,item.get("notes","")))
    return sale_id


def update_sale(c, sale_id: int, *, department_id: int, doc_date: str, notes: str,
                total_cash: float, total_transfer: float, consignment: bool,
                client: str, delivered_to: str, cashier: str, items: list[dict],
                extractions: list[dict] | None = None) -> int:
    current=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
    if not current:
        raise LookupError("Venta no encontrada.")
    if as_true(current["Inventariada"]):
        raise ValueError("La venta ya fue inventariada y no puede modificarse.")
    temporary_id=create_sale(c,department_id=department_id,doc_date=doc_date,notes=notes,
        total_cash=total_cash,total_transfer=total_transfer,consignment=consignment,
        client=client,delivered_to=delivered_to,cashier=cashier,items=items,extractions=extractions)
    for table in ("Ventas_Detalle_Codigos","Ventas_Detalle","Ventas_Extracciones"):
        if exists(c,table):
            c.execute(f"DELETE FROM legacy__{table} WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,))
    c.execute("DELETE FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,))
    c.execute("UPDATE legacy__Ventas SET IdVenta=? WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,temporary_id))
    for table in ("Ventas_Detalle","Ventas_Extracciones"):
        if exists(c,table):
            c.execute(f"UPDATE legacy__{table} SET IdVenta=? WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,temporary_id))
    return sale_id


def delete_sale(c, sale_id: int) -> None:
    current=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
    if not current:
        raise LookupError("Venta no encontrada.")
    if as_true(current["Inventariada"]):
        raise ValueError("No se puede eliminar una venta inventariada.")
    for table in ("Ventas_Detalle_Codigos","Ventas_Detalle","Ventas_Extracciones"):
        if exists(c,table):
            c.execute(f"DELETE FROM legacy__{table} WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,))
    c.execute("DELETE FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,))



def sale_stock_check(c, sale_id: int) -> dict:
    header=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
    if not header:
        raise LookupError("Venta no encontrada.")
    details=c.execute("SELECT IdCartaTecnica,Cantidad FROM legacy__Ventas_Detalle WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchall()
    if not details:
        raise ValueError("La venta no contiene artículos.")
    stock={(x["department_id"],x["code"]):x["stock"] for x in calculate_stock(c)}
    required={}
    for line in details:
        components=c.execute("""SELECT Departamento,Codigo,Cantidad FROM legacy__CartasTecnicas_Detalle
            WHERE CAST(IdCartaTecnica AS INTEGER)=?""",(int(line["IdCartaTecnica"]),)).fetchall()
        if not components:
            raise ValueError(f"La carta técnica {line['IdCartaTecnica']} no tiene composición.")
        for component in components:
            key=(int(float(component["Departamento"] or 0)),int(float(component["Codigo"] or 0)))
            required[key]=required.get(key,0.0)+float(line["Cantidad"] or 0)*float(component["Cantidad"] or 0)
    rows=[]
    for (department_id,code),quantity in required.items():
        available=float(stock.get((department_id,code),0.0))
        product=c.execute("SELECT Nombre FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?",(code,)).fetchone()
        department=c.execute("SELECT Departamento FROM legacy__Departamentos WHERE CAST(IdDpto AS INTEGER)=?",(department_id,)).fetchone()
        rows.append({"department_id":department_id,"department":department[0] if department else str(department_id),
            "code":code,"product":product[0] if product else str(code),"required":quantity,
            "available":available,"shortage":max(0.0,quantity-available)})
    shortages=[row for row in rows if row["shortage"]>1e-8]
    return {"sale_id":sale_id,"can_post":not shortages,"items":rows,"shortages":shortages}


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
    for line in details:
        c.execute('''INSERT INTO legacy__Ventas_Detalle_Codigos
          (IdVenta,IdCartaTecnica,Departamento,Codigo,Cantidad)
          SELECT ?,IdCartaTecnica,Departamento,Codigo,Cantidad
          FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?''',
          (sale_id,int(line["IdCartaTecnica"])))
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
    c.execute("UPDATE legacy__Productos SET PCosto=? WHERE CAST(Codigo AS INTEGER)=?",(total_cost,output_code))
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
    elif abs((total_cash+total_transfer)-total)>0.01:
        raise ValueError("El efectivo y la transferencia deben cubrir exactamente el importe del vale.")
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
    prepared=[]
    refund_total=0.0
    for code,qty in requested.items():
        detail=c.execute("SELECT Cantidad,PVenta FROM legacy__POS_Detalle WHERE CAST(IdVenta AS INTEGER)=? AND Codigo=?",(sale_id,code)).fetchone()
        if not detail:
            raise ValueError(f"El artículo {code} no pertenece al vale.")
        remaining=float(detail["Cantidad"] or 0)
        if qty>remaining+1e-8:
            raise ValueError(f"La devolución de {code} supera la cantidad aún disponible.")
        refund_total+=qty*float(detail["PVenta"] or 0)
        prepared.append((code,qty))
    if total_cash<0 or total_transfer<0:
        raise ValueError("Los importes devueltos no pueden ser negativos.")
    if abs((total_cash+total_transfer)-refund_total)>0.01:
        raise ValueError("Efectivo y transferencia deben coincidir exactamente con el importe de los artículos devueltos.")
    c.execute("INSERT INTO legacy__POS_Devolucion(IdVenta,Fecha,TotalEfectivo,TotalTransferencia) VALUES(?,?,?,?)",
              (sale_id,doc_date or date.today().isoformat(),total_cash,total_transfer))
    for code,qty in prepared:
        c.execute("UPDATE legacy__POS_Detalle SET Cantidad=CAST(Cantidad AS REAL)-? WHERE CAST(IdVenta AS INTEGER)=? AND Codigo=?",
                  (qty,sale_id,code))

def list_pos_sales(c, limit: int=200) -> list[dict]:
    rows=c.execute('''SELECT p.*,
      COALESCE((SELECT SUM(CAST(d.PVenta AS REAL)*CAST(d.Cantidad AS REAL)) FROM legacy__POS_Detalle d WHERE CAST(d.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)),0) AS Importe,
      COALESCE((SELECT SUM(CAST(r.TotalEfectivo AS REAL)) FROM legacy__POS_Devolucion r WHERE CAST(r.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)),0) AS EfectivoDevuelto,
      COALESCE((SELECT SUM(CAST(r.TotalTransferencia AS REAL)) FROM legacy__POS_Devolucion r WHERE CAST(r.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)),0) AS TransferenciaDevuelta,
      (SELECT COUNT(*) FROM legacy__POS_Detalle d WHERE CAST(d.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)) AS Lineas
      FROM legacy__POS p ORDER BY CAST(p.IdVenta AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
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
