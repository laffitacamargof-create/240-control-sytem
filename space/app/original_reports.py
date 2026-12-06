"""Operational reports rebuilt from the original Access tables."""
from __future__ import annotations
from .original_logic import calculate_stock

def _has(c, name: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+name,)).fetchone() is not None

def ipv_report(c):
    """Reproduce the original IPV catalog columns and active technical-card selection."""
    if not _has(c, "Familias") or not _has(c, "CartasTecnicas"):
        return []
    rows = c.execute("""
      SELECT printf('%02d', CAST(f.IdFamilia AS INTEGER)) || ' - ' || f.Familia AS Familia,
        r.Codigo AS Codigo, r.Nombre AS Nombre,
        '' AS Inicio, '' AS Entrada, '' AS Salida, '' AS Total, '' AS Final,
        '' AS Venta, r.PVenta AS Precio, '' AS Importe
      FROM legacy__Familias f
      INNER JOIN legacy__CartasTecnicas r
        ON CAST(f.IdFamilia AS TEXT)=CAST(r.Familia AS TEXT)
      WHERE lower(CAST(COALESCE(r.Activa, '') AS TEXT)) IN ('true','1','-1','yes')
      ORDER BY CAST(r.Codigo AS INTEGER), r.Codigo
    """).fetchall()
    return [dict(row) for row in rows]


def sales_period(c, year=None, month=None, department_id=None, product_id=None, date_from=None, date_to=None):
    if not _has(c,"Ventas") or not _has(c,"Ventas_Detalle"):
        return []
    product_join = "LEFT JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)" if _has(c,"CartasTecnicas") else ""
    product_filter = " AND CAST(x.IdCartaTecnica AS INTEGER)=?" if product_id not in (None, 0) else ""
    params = [product_id] if product_filter else []
    cost_available = _has(c, "Ventas_Detalle_Codigos") and _has(c, "Productos")
    if cost_available:
        cost_filter = " AND CAST(vd.IdCartaTecnica AS INTEGER)=?" if product_id not in (None, 0) else ""
        cost_cte = """sale_costs AS (
          SELECT x.IdVenta,
            SUM(CAST(x.Cantidad AS REAL)*CAST(vd.Cantidad AS REAL)*CAST(p.PCosto AS REAL)) AS ImporteCoste
          FROM legacy__Ventas_Detalle_Codigos x
          JOIN legacy__Ventas_Detalle vd
            ON CAST(vd.IdVenta AS INTEGER)=CAST(x.IdVenta AS INTEGER)
           AND CAST(vd.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)
          LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS INTEGER)=CAST(x.Codigo AS INTEGER)
          WHERE 1=1 """ + cost_filter + """
          GROUP BY x.IdVenta
        ), """
        cost_params = [product_id] if cost_filter else []
    else:
        cost_cte = "sale_costs AS (SELECT NULL AS IdVenta, 0.0 AS ImporteCoste WHERE 0), "
        cost_params = []
    if _has(c, "Ventas_Extracciones"):
        extraction_cte = """sale_extractions AS (
          SELECT IdVenta,SUM(CAST(Cantidad AS REAL)) AS Extracciones
          FROM legacy__Ventas_Extracciones GROUP BY IdVenta
        )"""
    else:
        extraction_cte = "sale_extractions AS (SELECT NULL AS IdVenta, 0.0 AS Extracciones WHERE 0)"
    rows=c.execute("""WITH sale_amounts AS (
        SELECT x.IdVenta,SUM(CAST(x.PVenta AS REAL)*CAST(x.Cantidad AS REAL)) AS Importe
        FROM legacy__Ventas_Detalle x """ + product_join + """
        WHERE 1=1 """ + product_filter + """ GROUP BY x.IdVenta
      ), """ + cost_cte + extraction_cte + """
      SELECT substr(v.Fecha,1,7) AS Periodo,d.Departamento AS Departamento,
        COUNT(DISTINCT v.IdVenta) AS Documentos,
        SUM(COALESCE(a.Importe,0)) AS Importe,
        SUM(COALESCE(a.Importe,0)) AS ImporteVenta,
        SUM(COALESCE(sc.ImporteCoste,0)) AS ImporteCoste,
        SUM(COALESCE(e.Extracciones,0)) AS Extracciones
      FROM legacy__Ventas v
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
      LEFT JOIN sale_amounts a ON CAST(a.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      LEFT JOIN sale_costs sc ON CAST(sc.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      LEFT JOIN sale_extractions e ON CAST(e.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      WHERE lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')
        AND (? IS NULL OR CAST(v.Departamento AS INTEGER)=?)
        AND (? IS NULL OR EXISTS (
          SELECT 1 FROM legacy__Ventas_Detalle sx
          WHERE CAST(sx.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
            AND CAST(sx.IdCartaTecnica AS INTEGER)=?
        ))
        AND (? IS NULL OR substr(CAST(v.Fecha AS TEXT),1,10)>=?)
        AND (? IS NULL OR substr(CAST(v.Fecha AS TEXT),1,10)<=?)
      GROUP BY substr(v.Fecha,1,7),d.Departamento
      ORDER BY Periodo DESC,Departamento""",
      params + cost_params + [department_id,department_id,product_id,product_id,date_from,date_from,date_to,date_to]).fetchall()
    out=[]
    for r in rows:
        item=dict(r)
        revenue=float(item.get("ImporteVenta") or 0)
        extractions=float(item.get("Extracciones") or 0)
        cost=float(item.get("ImporteCoste") or 0) if cost_available else None
        item["TOTAL"]=round(revenue-extractions,2)
        item["CostoDisponible"]=cost_available
        item["GananciaAntesDeGastos"]=round(revenue-cost-extractions,2) if cost_available else None
        item["MargenComercial"]=round(cost/revenue,4) if cost_available and revenue else None
        if not cost_available:
            item["ImporteCoste"]=None
        if year is not None and str(item["Periodo"])[:4]!=str(year): continue
        if month is not None and int(str(item["Periodo"])[5:7] or 0)!=int(month): continue
        out.append(item)
    return out


def sales_period_summary(c, rows, date_from=None, date_to=None, year=None, month=None):
    revenue=sum(float(row.get("ImporteVenta", row.get("Importe", 0)) or 0) for row in rows)
    extractions=sum(float(row.get("Extracciones") or 0) for row in rows)
    cost_available=_has(c, "Ventas_Detalle_Codigos") and _has(c, "Productos")
    cost=sum(float(row.get("ImporteCoste") or 0) for row in rows) if cost_available else None
    expenses=None
    expenses_available=False
    if _has(c, "OtrosGastos"):
        columns={str(row[1]).casefold() for row in c.execute("PRAGMA table_info('legacy__OtrosGastos')")}
        if {"fecha","monto"}.issubset(columns):
            where, params = [], []
            if date_from:
                where.append("substr(CAST(Fecha AS TEXT),1,10)>=?")
                params.append(str(date_from))
            if date_to:
                where.append("substr(CAST(Fecha AS TEXT),1,10)<=?")
                params.append(str(date_to))
            if year is not None:
                where.append("substr(CAST(Fecha AS TEXT),1,4)=?")
                params.append(str(year))
            if month is not None:
                where.append("CAST(substr(CAST(Fecha AS TEXT),6,2) AS INTEGER)=?")
                params.append(int(month))
            sql="SELECT COALESCE(SUM(CAST(Monto AS REAL)),0) FROM legacy__OtrosGastos"
            if where: sql += " WHERE " + " AND ".join(where)
            expenses=float(c.execute(sql,params).fetchone()[0] or 0)
            expenses_available=True
    profit=round(revenue-cost-expenses-extractions,2) if cost_available and expenses_available else None
    return {
        "ImporteCoste": round(cost,2) if cost is not None else None,
        "ImporteVenta": round(revenue,2),
        "OtrosGastos": round(expenses,2) if expenses is not None else None,
        "Extracciones": round(extractions,2),
        "Ganancia": profit,
        "MargenComercial": round(cost/revenue,4) if cost is not None and revenue else None,
        "cost_available": cost_available,
        "expenses_available": expenses_available,
    }
def purchases_period(c, year=None, month=None, department_id=None, code=None, date_from=None, date_to=None):
    if not _has(c,"Recepciones") or not _has(c,"Recepciones_Detalle"):
        return []
    where = ["lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')"]
    params = []
    if department_id not in (None, 0):
        where.append("CAST(h.Departamento AS INTEGER)=?")
        params.append(int(department_id))
    if code not in (None, 0):
        where.append("CAST(x.Codigo AS INTEGER)=?")
        params.append(int(code))
    if date_from:
        where.append("substr(CAST(h.Fecha AS TEXT),1,10)>=?")
        params.append(str(date_from))
    if date_to:
        where.append("substr(CAST(h.Fecha AS TEXT),1,10)<=?")
        params.append(str(date_to))
    rows=c.execute("""SELECT substr(h.Fecha,1,7) AS Periodo,d.Departamento AS Departamento,
      COUNT(DISTINCT h.IdRecepcion) AS Documentos,
      SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS Importe,
      SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS ImporteCoste,
      SUM(CAST(x.Cantidad AS REAL)) AS Unidades,
      SUM(CAST(x.Cantidad AS REAL)) AS SumaDeCantidad,
      CASE WHEN SUM(CAST(x.Cantidad AS REAL))=0 THEN 0
           ELSE SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL))/SUM(CAST(x.Cantidad AS REAL)) END AS PromedioDePCosto
      FROM legacy__Recepciones h
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
      LEFT JOIN legacy__Recepciones_Detalle x ON CAST(x.IdRecepcion AS INTEGER)=CAST(h.IdRecepcion AS INTEGER)
      WHERE """+" AND ".join(where)+""" GROUP BY substr(h.Fecha,1,7),d.Departamento
      ORDER BY Periodo DESC,Departamento""",params).fetchall()
    return [dict(r) for r in rows if (year is None or str(r["Periodo"])[:4]==str(year)) and
            (month is None or int(str(r["Periodo"])[5:7] or 0)==int(month))]

def top_sales(c, limit=20, date_from=None, date_to=None, department_id=None, code=None):
    if not _has(c,"Ventas_Detalle") or not _has(c,"CartasTecnicas"):
        return []
    rows=c.execute("""SELECT r.Codigo,r.Nombre,
      SUM(CAST(d.Cantidad AS REAL)) AS Cantidad,
      SUM(CAST(d.PVenta AS REAL)*CAST(d.Cantidad AS REAL)) AS Importe,
      COUNT(DISTINCT d.IdVenta) AS Ventas
      FROM legacy__Ventas_Detalle d
      JOIN legacy__Ventas v ON CAST(v.IdVenta AS INTEGER)=CAST(d.IdVenta AS INTEGER)
      JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(d.IdCartaTecnica AS INTEGER)
      WHERE lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')
        AND (? IS NULL OR substr(v.Fecha,1,10)>=?)
        AND (? IS NULL OR substr(v.Fecha,1,10)<=?)
        AND (? IS NULL OR CAST(v.Departamento AS INTEGER)=?)
        AND (? IS NULL OR CAST(r.Codigo AS INTEGER)=?)
      GROUP BY r.Codigo,r.Nombre ORDER BY Cantidad DESC,Importe DESC,r.Nombre COLLATE NOCASE LIMIT ?""",
      (date_from,date_from,date_to,date_to,department_id,department_id,code,code,max(1,min(limit,100000)))).fetchall()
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
