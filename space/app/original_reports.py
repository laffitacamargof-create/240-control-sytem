"""Operational reports rebuilt from the original Access tables."""
from __future__ import annotations
from datetime import date, datetime
from .original_logic import calculate_stock

def _has(c, name: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+name,)).fetchone() is not None

def sales_period(c, year=None, month=None):
    if not _has(c,"Ventas") or not _has(c,"Ventas_Detalle"):
        return []
    rows=c.execute('''WITH sale_amounts AS (
        SELECT IdVenta,SUM(CAST(PVenta AS REAL)*CAST(Cantidad AS REAL)) AS Importe
        FROM legacy__Ventas_Detalle GROUP BY IdVenta
      ), sale_extractions AS (
        SELECT IdVenta,SUM(CAST(Cantidad AS REAL)) AS Extracciones
        FROM legacy__Ventas_Extracciones GROUP BY IdVenta
      )
      SELECT substr(v.Fecha,1,7) AS Periodo,d.Departamento AS Departamento,
        COUNT(DISTINCT v.IdVenta) AS Documentos,
        SUM(COALESCE(a.Importe,0)) AS Importe,
        SUM(COALESCE(e.Extracciones,0)) AS Extracciones
      FROM legacy__Ventas v
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
      LEFT JOIN sale_amounts a ON CAST(a.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      LEFT JOIN sale_extractions e ON CAST(e.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      WHERE lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')
      GROUP BY substr(v.Fecha,1,7),d.Departamento
      ORDER BY Periodo DESC,Departamento''').fetchall()
    out=[]
    for r in rows:
        item=dict(r); item["TOTAL"]=float(item.get("Importe") or 0)-float(item.get("Extracciones") or 0)
        if year is not None and str(item["Periodo"])[:4]!=str(year): continue
        if month is not None and int(str(item["Periodo"])[5:7] or 0)!=int(month): continue
        out.append(item)
    return out

def purchases_period(c, year=None, month=None):
    if not _has(c,"Recepciones") or not _has(c,"Recepciones_Detalle"):
        return []
    rows=c.execute('''SELECT substr(h.Fecha,1,7) AS Periodo,d.Departamento AS Departamento,
      COUNT(DISTINCT h.IdRecepcion) AS Documentos,
      SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS Importe,
      SUM(CAST(x.Cantidad AS REAL)) AS Unidades
      FROM legacy__Recepciones h
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
      LEFT JOIN legacy__Recepciones_Detalle x ON CAST(x.IdRecepcion AS INTEGER)=CAST(h.IdRecepcion AS INTEGER)
      WHERE lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')
      GROUP BY substr(h.Fecha,1,7),d.Departamento ORDER BY Periodo DESC,Departamento''').fetchall()
    return [dict(r) for r in rows if (year is None or str(r["Periodo"])[:4]==str(year)) and
            (month is None or int(str(r["Periodo"])[5:7] or 0)==int(month))]

def top_sales(c, limit=20):
    if not _has(c,"Ventas_Detalle") or not _has(c,"CartasTecnicas"):
        return []
    rows=c.execute('''SELECT r.Codigo,r.Nombre,
      SUM(CAST(d.Cantidad AS REAL)) AS Cantidad,
      SUM(CAST(d.PVenta AS REAL)*CAST(d.Cantidad AS REAL)) AS Importe,
      COUNT(DISTINCT d.IdVenta) AS Ventas
      FROM legacy__Ventas_Detalle d
      JOIN legacy__Ventas v ON CAST(v.IdVenta AS INTEGER)=CAST(d.IdVenta AS INTEGER)
      JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(d.IdCartaTecnica AS INTEGER)
      WHERE lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')
      GROUP BY r.Codigo,r.Nombre ORDER BY Importe DESC LIMIT ?''',(max(1,min(limit,100)),)).fetchall()
    return [dict(r) for r in rows]

def inventory_value(c, department_id=None):
    rows=calculate_stock(c)
    if department_id is not None:
        rows=[r for r in rows if r["department_id"]==int(department_id)]
    return rows

def inventory_ledger(c, code: int, department_id: int, date_from=None, date_to=None):
    events=[]
    def append(table, header_id, detail_table, detail_fk, dept_col, sign, label, cost_col="PCosto"):
        if not _has(c,table) or not _has(c,detail_table): return
        sql=f'''SELECT h.Fecha,h.{header_id} AS Documento,d.Codigo,d.Cantidad,d.{cost_col} AS Costo,
          h.{dept_col} AS Departamento FROM legacy__{table} h
          JOIN legacy__{detail_table} d ON CAST(d.{detail_fk} AS INTEGER)=CAST(h.{header_id} AS INTEGER)
          WHERE lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')
            AND CAST(d.Codigo AS INTEGER)=?'''
        for r in c.execute(sql,(code,)):
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"date":r["Fecha"],"document":r["Documento"],"type":label,
                    "quantity":sign*float(r["Cantidad"] or 0),"unit_cost":float(r["Costo"] or 0)})
    append("Recepciones","IdRecepcion","Recepciones_Detalle","IdRecepcion","Departamento",1,"Recepción")
    append("Salidas","IdSalida","Salidas_Detalle","IdSalida","Departamento",-1,"Salida")
    append("Mermas","IdMerma","Mermas_Detalle","IdMerma","Departamento",-1,"Merma")
    if _has(c,"Transferencias") and _has(c,"Transferencias_Detalle"):
        for r in c.execute('''SELECT h.Fecha,h.IdTransferencia,d.Codigo,d.Cantidad,d.PCosto,h.Origen,h.Departamento
          FROM legacy__Transferencias h JOIN legacy__Transferencias_Detalle d
          ON CAST(d.IdTransferencia AS INTEGER)=CAST(h.IdTransferencia AS INTEGER)
          WHERE lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')
            AND CAST(d.Codigo AS INTEGER)=?''',(code,)):
            if int(float(r["Origen"] or 0))==department_id:
                events.append({"date":r["Fecha"],"document":r["IdTransferencia"],"type":"Transferencia enviada","quantity":-float(r["Cantidad"] or 0),"unit_cost":float(r["PCosto"] or 0)})
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"date":r["Fecha"],"document":r["IdTransferencia"],"type":"Transferencia recibida","quantity":float(r["Cantidad"] or 0),"unit_cost":float(r["PCosto"] or 0)})
    def recipe_events(header_table, header_id, detail_table, detail_fk, code_table, dept_field, label):
        if not all(_has(c,t) for t in (header_table,detail_table,code_table)): return
        sql=f'''SELECT h.Fecha,h.{header_id} AS Documento,cc.Codigo,cc.Cantidad*dd.Cantidad AS Cantidad,
          cc.Departamento FROM legacy__{header_table} h
          JOIN legacy__{detail_table} dd ON CAST(dd.{detail_fk} AS INTEGER)=CAST(h.{header_id} AS INTEGER)
          JOIN legacy__{code_table} cc ON CAST(cc.{detail_fk} AS INTEGER)=CAST(dd.{detail_fk} AS INTEGER)
            AND CAST(cc.IdCartaTecnica AS INTEGER)=CAST(dd.IdCartaTecnica AS INTEGER)
          WHERE lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')
            AND CAST(cc.Codigo AS INTEGER)=?'''
        for r in c.execute(sql,(code,)):
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"date":r["Fecha"],"document":r["Documento"],"type":label,
                    "quantity":-float(r["Cantidad"] or 0),"unit_cost":0.0})
    recipe_events("Ventas","IdVenta","Ventas_Detalle","IdVenta","Ventas_Detalle_Codigos","Departamento","Venta")
    recipe_events("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","IdCuentaCasa","CuentasCasa_Detalle_Codigos","Departamento","Cuenta casa")
    recipe_events("MermasCT","IdMermaCT","MermasCT_Detalle","IdMermaCT","MermasCT_Detalle_Codigos","Departamento","Merma carta técnica")
    if _has(c,"Elaboraciones_Hechas") and _has(c,"Elaboraciones_Hechas_Detalle"):
        for r in c.execute('''SELECT h.Fecha,h.IdEH,d.Codigo,d.Cantidad,d.Departamento
          FROM legacy__Elaboraciones_Hechas h JOIN legacy__Elaboraciones_Hechas_Detalle d
          ON CAST(d.IdEH AS INTEGER)=CAST(h.IdEH AS INTEGER)
          WHERE lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes') AND CAST(d.Codigo AS INTEGER)=?''',(code,)):
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"date":r["Fecha"],"document":r["IdEH"],"type":"Consumo elaboración","quantity":-float(r["Cantidad"] or 0),"unit_cost":0.0})
    if _has(c,"Elaboraciones_Hechas"):
        for r in c.execute('''SELECT Fecha,IdEH,Cantidad FROM legacy__Elaboraciones_Hechas
          WHERE lower(COALESCE(Inventariada,'')) IN ('true','1','-1','yes') AND CAST(Codigo AS INTEGER)=? AND CAST(Departamento AS INTEGER)=?''',(code,department_id)):
            events.append({"date":r["Fecha"],"document":r["IdEH"],"type":"Producto elaborado","quantity":float(r["Cantidad"] or 0),"unit_cost":0.0})
    if date_from: events=[e for e in events if str(e["date"] or "")[:10]>=str(date_from)]
    if date_to: events=[e for e in events if str(e["date"] or "")[:10]<=str(date_to)]
    events.sort(key=lambda e:(str(e["date"] or ""),int(e["document"] or 0),e["type"]))
    balance=0.0
    for event in events:
        balance+=event["quantity"];event["balance"]=balance
    return events


def cash_reconciliation(c):
    """Reproduce the original CuadreCaja POS totals and grouped ticket detail."""
    def total(table, expression):
        if not _has(c, table):
            return 0.0
        value = c.execute(f"SELECT COALESCE(SUM({expression}),0) FROM legacy__{table}").fetchone()[0]
        return float(value or 0)
    gross = total("POS_Detalle", "CAST(Cantidad AS REAL)*CAST(PVenta AS REAL)")
    cash = total("POS", "CAST(TotalEfectivo AS REAL)")
    transfer = total("POS", "CAST(TotalTransferencia AS REAL)")
    cash_refunds = total("POS_Devolucion", "CAST(TotalEfectivo AS REAL)")
    transfer_refunds = total("POS_Devolucion", "CAST(TotalTransferencia AS REAL)")
    detail = []
    if all(_has(c, name) for name in ("POS", "POS_Detalle", "CartasTecnicas")):
        rows = c.execute("""
            SELECT x.Codigo,r.Nombre,x.PVenta,
              SUM(CAST(x.Cantidad AS REAL)) AS Cantidad,
              SUM(CAST(x.Cantidad AS REAL))*CAST(x.PVenta AS REAL) AS Importe
            FROM legacy__POS p
            JOIN legacy__POS_Detalle x ON CAST(x.IdVenta AS INTEGER)=CAST(p.IdVenta AS INTEGER)
            LEFT JOIN legacy__CartasTecnicas r ON CAST(r.Codigo AS TEXT)=CAST(x.Codigo AS TEXT)
            WHERE CAST(x.Cantidad AS REAL)>0
            GROUP BY x.Codigo,r.Nombre,x.PVenta
            ORDER BY x.Codigo
        """).fetchall()
        detail = [dict(row) for row in rows]
    net_cash = cash-cash_refunds
    net_transfer = transfer-transfer_refunds
    return {
        "gross_ticket_total": gross,
        "cash_collected": cash,
        "transfer_collected": transfer,
        "cash_refunds": cash_refunds,
        "transfer_refunds": transfer_refunds,
        "net_cash": net_cash,
        "net_transfer": net_transfer,
        "net_total": net_cash+net_transfer,
        "detail": detail,
        "read_only": True
    }


def cash_count_totals(counts: dict, expected_cash: float):
    """Calculate the original CUP note/coin count plus USD converted at its rate."""
    denominations = (5000, 2000, 1000, 500, 200, 100, 50, 20, 10, 5, 3, 1)
    cup = sum(d * max(0, int(counts.get(f"B{d}CUP", 0) or 0)) for d in denominations)
    usd_amount = max(0.0, float(counts.get("USDCantidad", 0) or 0))
    usd_rate = max(0.0, float(counts.get("TC", 0) or 0))
    converted_usd = usd_amount*usd_rate
    counted = float(cup)+converted_usd
    return {"cup_total": float(cup), "usd_amount": usd_amount, "usd_rate": usd_rate,
            "usd_converted": converted_usd, "counted_total": counted,
            "expected_cash": float(expected_cash),
            "difference": float(expected_cash)-counted}


def cash_transfer_details(c, show_all: bool = False):
    """Reproduce CuadreCaja_Transferencias, including its Mostrar Todo toggle."""
    if not _has(c, "POS"):
        return []
    where = "" if show_all else "WHERE CAST(COALESCE(TotalTransferencia,'0') AS REAL)>0"
    rows = c.execute(
        "SELECT IdVenta,Fecha,TotalEfectivo,TotalTransferencia FROM legacy__POS "
        + where + " ORDER BY CAST(IdVenta AS INTEGER)"
    ).fetchall()
    return [dict(row) for row in rows]


def cash_voucher_details(c):
    """Reproduce CuadreCaja_Vales with the original POS/article join."""
    if not all(_has(c, name) for name in ("POS", "POS_Detalle", "CartasTecnicas")):
        return []
    rows = c.execute("""
        SELECT p.IdVenta,r.Codigo,r.Nombre,x.PVenta,x.Cantidad,
               CAST(x.PVenta AS REAL)*CAST(x.Cantidad AS REAL) AS Importe
        FROM legacy__POS p
        JOIN legacy__POS_Detalle x ON CAST(p.IdVenta AS TEXT)=CAST(x.IdVenta AS TEXT)
        JOIN legacy__CartasTecnicas r ON CAST(x.Codigo AS TEXT)=CAST(r.Codigo AS TEXT)
        ORDER BY CAST(p.IdVenta AS INTEGER)
    """).fetchall()
    return [dict(row) for row in rows]


def cash_refund_details(c):
    """Reproduce CuadreCaja_Devoluciones."""
    if not _has(c, "POS_Devolucion"):
        return []
    rows = c.execute("""
        SELECT IdVenta,Fecha,TotalEfectivo,TotalTransferencia
        FROM legacy__POS_Devolucion ORDER BY CAST(IdVenta AS INTEGER)
    """).fetchall()
    return [dict(row) for row in rows]


def cash_inventory_check(c, department_id: int = 2):
    """Reproduce CuadreCaja_Inventario using the posted stock query and POS TEMP rows."""
    stock = [item for item in calculate_stock(c, department=department_id) if item["active"]]
    sold = {}
    # CuadreCaja_Load rebuilds TEMP from every positive POS_Detalle row
    # before opening CuadreCaja_Inventario. Query that source directly so
    # concurrent cloud sessions do not overwrite one shared TEMP table.
    if _has(c, "POS") and _has(c, "POS_Detalle"):
        rows = c.execute("""
            SELECT x.Codigo,SUM(CAST(x.Cantidad AS REAL)) AS Vendido
            FROM legacy__POS p
            JOIN legacy__POS_Detalle x ON CAST(p.IdVenta AS TEXT)=CAST(x.IdVenta AS TEXT)
            WHERE CAST(x.Cantidad AS REAL)>0
            GROUP BY x.Codigo
        """).fetchall()
        sold = {int(float(row["Codigo"] or 0)): float(row["Vendido"] or 0) for row in rows}
    result = []
    for item in stock:
        quantity_sold = sold.get(int(item["code"]), 0.0)
        final = float(item["stock"]) - quantity_sold
        visible = abs(float(item["stock"])) + quantity_sold
        if visible > 0:
            result.append({
                "product_id": item.get("product_id"),
                "code": item["code"],
                "name": item["name"],
                "existencia": float(item["stock"]),
                "vendido": quantity_sold,
                "final": final,
                "mostrar": visible,
            })
    return sorted(result, key=lambda row: str(row["name"] or "").casefold())


def stock_products(c):
    """Reproduce the original StockProductos query grouped across departments."""
    stock_rows = calculate_stock(c)
    catalog = {}
    if _has(c, "Productos"):
        for row in c.execute("SELECT Codigo,Nombre,PCosto,StockMin FROM legacy__Productos"):
            code = int(float(row["Codigo"] or 0))
            catalog[code] = row
    grouped = {}
    for row in stock_rows:
        code = int(row["code"])
        if code not in grouped:
            product = catalog.get(code)
            if product is None:
                continue
            cost = float(str(product["PCosto"] or 0).replace(",", "."))
            grouped[code] = {
                "code": code, "name": product["Nombre"], "unit_cost": cost,
                "stock_min": float(str(product["StockMin"] or 0).replace(",", ".")), "stock": 0.0,
            }
        grouped[code]["stock"] += float(row["stock"])
    for row in grouped.values():
        row["stock_value"] = row["stock"] * row["unit_cost"]
    return [grouped[code] for code in sorted(grouped)]


def existencias_report(c, show_boxes: bool = False):
    """Reproduce Existencias: active non-zero stock grouped by department/family.

    The optional boxes view mirrors the original one-component technical-card
    calculation (whole boxes plus remainder/pico).
    """
    stock = [row for row in calculate_stock(c) if row["active"] and abs(float(row["stock"])) > 1e-9]
    if not show_boxes:
        return [{
            "department": row["department"], "family": row["family"], "code": row["code"],
            "name": row["name"], "unit": row["unit"], "stock": row["stock"],
            "unit_cost": row["unit_cost"], "stock_value": row["stock_value"],
        } for row in stock]
    recipes = []
    if _has(c, "CartasTecnicas") and _has(c, "CartasTecnicas_Detalle"):
        recipes = c.execute("""
            SELECT r.IdCartaTecnica,r.Codigo,r.Nombre,d.Codigo AS ComponentCode,
                   SUM(CAST(d.Cantidad AS REAL)) AS ComponentQuantity,COUNT(*) AS ComponentLines
            FROM legacy__CartasTecnicas r
            JOIN legacy__CartasTecnicas_Detalle d
              ON CAST(d.IdCartaTecnica AS INTEGER)=CAST(r.IdCartaTecnica AS INTEGER)
            WHERE lower(COALESCE(r.Activa,'')) IN ('true','1','-1','yes')
            GROUP BY r.IdCartaTecnica,r.Codigo,r.Nombre,d.Codigo
            HAVING SUM(CAST(d.Cantidad AS REAL))>1 AND COUNT(*)=1
        """).fetchall()
    result = []
    for row in stock:
        matches = [recipe for recipe in recipes if int(float(recipe["ComponentCode"] or 0)) == int(row["code"])]
        if not matches:
            continue
        for recipe in matches:
            quantity = float(recipe["ComponentQuantity"] or 0)
            boxes = int(float(row["stock"]) // quantity) if quantity else 0
            result.append({
                "department": row["department"], "family": row["family"], "code": row["code"],
                "name": row["name"], "unit": row["unit"], "stock": row["stock"],
                "recipe_code": recipe["Codigo"], "recipe": recipe["Nombre"],
                "boxes": boxes, "remainder": float(row["stock"]) - boxes * quantity,
                "unit_cost": row["unit_cost"], "stock_value": row["stock_value"],
            })
    return sorted(result, key=lambda item: (str(item["department"] or ""), str(item["family"] or ""), int(item["code"])))


def sale_inventory_check(c, sale_id: int):
    """Port Ventas_ProductosRebajados: current ConsultaExistencias vs recipe demand."""
    sale = c.execute(
        "SELECT 1 FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",
        (sale_id,)
    ).fetchone() if _has(c, "Ventas") else None
    if not sale:
        raise LookupError("Venta no encontrada.")
    required_tables = ("Ventas_Detalle", "CartasTecnicas_Detalle", "Productos")
    if not all(_has(c, table) for table in required_tables):
        return []
    stock = {(row["department_id"], row["code"]): float(row["stock"])
             for row in calculate_stock(c)}
    rows = c.execute("""
        SELECT d.Departamento,d.Codigo,p.Nombre,p.UM,u.UM AS Unidad,
               SUM(CAST(v.Cantidad AS REAL)*CAST(d.Cantidad AS REAL)) AS Cantidad
        FROM legacy__CartasTecnicas_Detalle d
        JOIN legacy__Ventas_Detalle v
          ON CAST(v.IdCartaTecnica AS INTEGER)=CAST(d.IdCartaTecnica AS INTEGER)
        LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(d.Codigo AS TEXT)
        LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.UM AS TEXT)
        WHERE CAST(v.IdVenta AS INTEGER)=?
        GROUP BY d.Departamento,d.Codigo,p.Nombre,p.UM,u.UM
        ORDER BY p.Nombre
    """, (sale_id,)).fetchall()
    result = []
    for row in rows:
        department = int(float(row["Departamento"] or 0))
        code = int(float(row["Codigo"] or 0))
        current = stock.get((department, code), 0.0)
        needed = float(row["Cantidad"] or 0)
        result.append({
            "department_id": department, "code": code, "name": row["Nombre"],
            "unit": row["Unidad"], "stock": current, "quantity_required": needed,
            "available_after_sale": current - needed,
            "insufficient": current + 1e-8 < needed,
        })
    return result


def _period_date(value):
    raw=str(value or "").strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        for fmt in ("%m/%d/%Y","%d/%m/%Y","%Y/%m/%d"):
            try:
                return datetime.strptime(raw[:10],fmt).date()
            except ValueError:
                pass
    return None


def _in_period(value, date_from=None, date_to=None):
    current=_period_date(value)
    if current is None:
        return False
    start=_period_date(date_from) if date_from else None
    end=_period_date(date_to) if date_to else None
    return (start is None or current>=start) and (end is None or current<=end)


def purchase_period_summary(c, date_from=None, date_to=None, department_id=0, product_code=0):
    if not _has(c,"Recepciones") or not _has(c,"Recepciones_Detalle"):
        return {"ImporteCoste":0.0,"PromedioDePCosto":None,"SumaDeCantidad":None}
    headers={int(float(x["IdRecepcion"])):x for x in c.execute("SELECT * FROM legacy__Recepciones")
             if str(x["Inventariada"] or "").strip().lower() in ("true","1","-1","yes")
             and _in_period(x["Fecha"],date_from,date_to)
             and (not department_id or int(float(x["Departamento"] or 0))==int(department_id))}
    total_cost=0.0;total_quantity=0.0;cost_quantity=0.0;line_costs=[]
    for row in c.execute("SELECT * FROM legacy__Recepciones_Detalle"):
        header=headers.get(int(float(row["IdRecepcion"] or 0)))
        if not header or (product_code and int(float(row["Codigo"] or 0))!=int(product_code)):
            continue
        quantity=float(row["Cantidad"] or 0);cost=float(row["PCosto"] or 0)
        total_cost+=cost*quantity;total_quantity+=quantity;cost_quantity+=cost*quantity
        line_costs.append(cost)
    return {"ImporteCoste":total_cost,
            "PromedioDePCosto":(cost_quantity/total_quantity if total_quantity else None) if product_code else None,
            "SumaDeCantidad":total_quantity if product_code else None}


def outbound_period_summary(c, date_from=None, date_to=None, department_id=0, product_code=0):
    if not _has(c,"Salidas") or not _has(c,"Salidas_Detalle"):
        return {"ImporteCoste":0.0,"PromedioDePCosto":None,"SumaDeCantidad":None}
    headers={int(float(x["IdSalida"])):x for x in c.execute("SELECT * FROM legacy__Salidas")
             if str(x["Inventariada"] or "").strip().lower() in ("true","1","-1","yes")
             and _in_period(x["Fecha"],date_from,date_to)
             and (not department_id or int(float(x["Departamento"] or 0))==int(department_id))}
    total_cost=0.0;total_quantity=0.0;cost_quantity=0.0
    for row in c.execute("SELECT * FROM legacy__Salidas_Detalle"):
        header=headers.get(int(float(row["IdSalida"] or 0)))
        if not header or (product_code and int(float(row["Codigo"] or 0))!=int(product_code)):
            continue
        quantity=float(row["Cantidad"] or 0);cost=float(row["PCosto"] or 0)
        total_cost+=cost*quantity;total_quantity+=quantity;cost_quantity+=cost*quantity
    return {"ImporteCoste":total_cost,
            "PromedioDePCosto":(cost_quantity/total_quantity if total_quantity else None) if product_code else None,
            "SumaDeCantidad":total_quantity if product_code else None}


def sales_period_summary(c, date_from=None, date_to=None, department_id=0, recipe_id=0):
    if not _has(c,"Ventas") or not _has(c,"Ventas_Detalle"):
        return {"ImporteCoste":0.0,"ImporteVenta":0.0,"Gastos":0.0,"Extracciones":0.0,
                "Ganancia":0.0,"MargenComercial":0.0}
    headers={int(float(x["IdVenta"])):x for x in c.execute("SELECT * FROM legacy__Ventas")
             if str(x["Inventariada"] or "").strip().lower() in ("true","1","-1","yes")
             and _in_period(x["Fecha"],date_from,date_to)
             and (not department_id or int(float(x["Departamento"] or 0))==int(department_id))}
    recipe_cost={}
    if _has(c,"CartasTecnicas_Detalle") and _has(c,"Productos"):
        for row in c.execute("""
            SELECT d.IdCartaTecnica,SUM(CAST(d.Cantidad AS REAL)*CAST(p.PCosto AS REAL)) AS PCosto
            FROM legacy__CartasTecnicas_Detalle d
            JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(d.Codigo AS TEXT)
            GROUP BY d.IdCartaTecnica
        """):
            recipe_cost[int(float(row["IdCartaTecnica"]))]=float(row["PCosto"] or 0)
    cost_total=0.0;revenue_total=0.0
    for row in c.execute("SELECT * FROM legacy__Ventas_Detalle"):
        header=headers.get(int(float(row["IdVenta"] or 0)))
        current_recipe=int(float(row["IdCartaTecnica"] or 0))
        if not header or (recipe_id and current_recipe!=int(recipe_id)):
            continue
        quantity=float(row["Cantidad"] or 0)
        cost_total+=recipe_cost.get(current_recipe,0.0)*quantity
        revenue_total+=float(row["PVenta"] or 0)*quantity
    expenses=0.0;extractions=0.0
    if not recipe_id:
        if _has(c,"OtrosGastos"):
            expenses=sum(float(x["Monto"] or 0) for x in c.execute("SELECT Fecha,Monto FROM legacy__OtrosGastos")
                         if _in_period(x["Fecha"],date_from,date_to))
        if _has(c,"Ventas_Extracciones"):
            for row in c.execute("SELECT IdVenta,Fecha,Cantidad FROM legacy__Ventas_Extracciones"):
                sale=headers.get(int(float(row["IdVenta"] or 0)))
                if sale and _in_period(row["Fecha"],date_from,date_to):
                    extractions+=float(row["Cantidad"] or 0)
    profit=revenue_total-cost_total-expenses-extractions
    return {"ImporteCoste":cost_total,"ImporteVenta":revenue_total,"Gastos":expenses,
            "Extracciones":extractions,"Ganancia":profit,
            "MargenComercial":cost_total/revenue_total if revenue_total else 0.0}


def detailed_sales_period(c, date_from=None, date_to=None, department_id=0):
    if not all(_has(c,name) for name in ("Ventas","Ventas_Detalle","CartasTecnicas")):
        return []
    rows=[]
    recipes={int(float(x["IdCartaTecnica"])):x for x in c.execute("SELECT * FROM legacy__CartasTecnicas")}
    departments={str(x["IdDpto"]):x["Departamento"] for x in c.execute("SELECT * FROM legacy__Departamentos")} if _has(c,"Departamentos") else {}
    families={str(x["IdFamilia"]):x["Familia"] for x in c.execute("SELECT * FROM legacy__Familias")} if _has(c,"Familias") else {}
    recipe_cost={}
    if _has(c,"CartasTecnicas_Detalle") and _has(c,"Productos"):
        for row in c.execute("""
            SELECT d.IdCartaTecnica,SUM(CAST(d.Cantidad AS REAL)*CAST(p.PCosto AS REAL)) AS PCosto
            FROM legacy__CartasTecnicas_Detalle d
            JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(d.Codigo AS TEXT)
            GROUP BY d.IdCartaTecnica
        """):
            recipe_cost[int(float(row["IdCartaTecnica"]))]=float(row["PCosto"] or 0)
    grouped={}
    for sale in c.execute("SELECT * FROM legacy__Ventas"):
        if str(sale["Inventariada"] or "").strip().lower() not in ("true","1","-1","yes") or not _in_period(sale["Fecha"],date_from,date_to):
            continue
        sale_department=int(float(sale["Departamento"] or 0))
        for line in c.execute("SELECT * FROM legacy__Ventas_Detalle WHERE CAST(IdVenta AS INTEGER)=?",(int(float(sale["IdVenta"])),)):
            rid=int(float(line["IdCartaTecnica"] or 0));recipe=recipes.get(rid)
            if not recipe:
                continue
            recipe_department=int(float(recipe["Departamento"] or 0))
            if department_id and recipe_department!=int(department_id):
                continue
            key=(sale_department,str(recipe["IdFamilia"]),rid,float(line["PVenta"] or 0),recipe_cost.get(rid,0.0))
            item=grouped.setdefault(key,{"Departamento":departments.get(str(sale_department),str(sale_department)),
                "Familia":families.get(str(recipe["IdFamilia"]),""),"Codigo":recipe["Codigo"],
                "Nombre":recipe["Nombre"],"PCosto":recipe_cost.get(rid,0.0),
                "PVenta":float(line["PVenta"] or 0),"Cantidad":0.0,"Importe":0.0})
            quantity=float(line["Cantidad"] or 0)
            item["Cantidad"]+=quantity;item["Importe"]+=quantity*float(line["PVenta"] or 0)
    return sorted(grouped.values(),key=lambda x:(str(x["Departamento"]),str(x["Familia"]),str(x["Codigo"])))
