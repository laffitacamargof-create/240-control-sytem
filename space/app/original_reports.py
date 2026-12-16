"""Operational reports rebuilt from the original Access tables."""
from __future__ import annotations
from datetime import date, datetime
from .original_logic import calculate_stock

def _normalize_legacy_date(value):
    if value is None: return None
    if isinstance(value, datetime): return value.date().isoformat()
    if isinstance(value, date): return value.isoformat()
    raw=str(value).strip()
    if not raw: return None
    try: return datetime.fromisoformat(raw.replace("Z","+00:00")).date().isoformat()
    except ValueError: pass
    part=raw.split()[0]
    for fmt in ("%Y-%m-%d","%Y/%m/%d","%m/%d/%Y","%m/%d/%y","%d/%m/%Y","%d/%m/%y"):
        try: return datetime.strptime(part,fmt).date().isoformat()
        except ValueError: continue
    return None

def _date_in_range(value, date_from=None, date_to=None):
    iso=_normalize_legacy_date(value)
    if iso is None: return False
    return (not date_from or iso>=str(date_from)[:10]) and (not date_to or iso<=str(date_to)[:10])

def _has(c, name: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+name,)).fetchone() is not None

def _exact_code_match(c, recipe_code_expr, recipe_id_expr):
    """Filtro de código exacto sin mezclar producto y carta técnica.

    Un mismo número puede ser código de producto (componente de una carta,
    p. ej. 10 = AGUA) y código de otra carta (10 = DESODORANTE). Si el
    número existe como código de producto, manda el producto; el código de
    carta solo se usa cuando ningún producto lo tiene (p. ej. 438703).
    Devuelve (sql, nº de parámetros)."""
    if not _has(c, "CartasTecnicas_Detalle"):
        return f"CAST({recipe_code_expr} AS INTEGER)=?", 1
    sql = ("(EXISTS (SELECT 1 FROM legacy__CartasTecnicas_Detalle cd "
           f"WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST({recipe_id_expr} AS INTEGER) "
           "AND CAST(cd.Codigo AS INTEGER)=?) "
           f"OR (CAST({recipe_code_expr} AS INTEGER)=? AND NOT EXISTS "
           "(SELECT 1 FROM legacy__CartasTecnicas_Detalle any_cd "
           "WHERE CAST(any_cd.Codigo AS INTEGER)=?)))")
    return sql, 3


def sales_period(c, year=None, month=None, department_id=None, product_id=None, date_from=None, date_to=None, code=None, q=""):
    if not _has(c,"Ventas") or not _has(c,"Ventas_Detalle"):
        return []
    product_join = "LEFT JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)" if _has(c,"CartasTecnicas") else ""
    # El codigo del filtro puede ser de producto (2) o de carta tecnica
    # (438703): ambos identifican la misma venta en la interfaz.
    code_match, code_match_params = _exact_code_match(c, "r.Codigo", "x.IdCartaTecnica")
    product_filter = " AND CAST(x.IdCartaTecnica AS INTEGER)=?" if product_id not in (None, 0) else (" AND "+code_match if code not in (None,0) and product_join else "")
    params = [product_id] if product_id not in (None,0) else (([code]*code_match_params) if code not in (None,0) and product_join else [])
    query = str(q or "").strip()
    if query.isdigit() and code in (None,0) and product_id in (None,0) and product_join:
        product_filter += " AND " + code_match
        params += [int(query)]*code_match_params
        code = int(query)
    elif query and product_join:
        for token in query.lower().split():
            product_filter += (" AND (lower(COALESCE(r.Nombre,'')) LIKE ? OR EXISTS ("
                "SELECT 1 FROM legacy__CartasTecnicas_Detalle cd "
                "LEFT JOIN legacy__Productos pp ON CAST(pp.Codigo AS INTEGER)=CAST(cd.Codigo AS INTEGER) "
                "WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER) "
                "AND (lower(COALESCE(pp.Nombre,'')) LIKE ? OR CAST(cd.Codigo AS TEXT)=?)))")
            params += [f"%{token}%", f"%{token}%", token]
    code_exists, code_exists_count = _exact_code_match(c, "sr.Codigo", "sx.IdCartaTecnica")
    code_exists_params = [code]*(1+code_exists_count)
    rows=c.execute("""WITH sale_amounts AS (
        SELECT x.IdVenta,SUM(CAST(x.PVenta AS REAL)*CAST(x.Cantidad AS REAL)) AS Importe
        FROM legacy__Ventas_Detalle x """ + product_join + """
        WHERE 1=1 """ + product_filter + """ GROUP BY x.IdVenta
      ), sale_extractions AS (
        SELECT IdVenta,SUM(CAST(Cantidad AS REAL)) AS Extracciones
        FROM legacy__Ventas_Extracciones GROUP BY IdVenta
      )
      SELECT v.Fecha AS FechaRaw,d.Departamento AS Departamento,
        COUNT(DISTINCT v.IdVenta) AS Documentos,
        SUM(COALESCE(a.Importe,0)) AS Importe,
        SUM(COALESCE(e.Extracciones,0)) AS Extracciones
      FROM legacy__Ventas v
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
      LEFT JOIN sale_amounts a ON CAST(a.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      LEFT JOIN sale_extractions e ON CAST(e.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      WHERE lower(trim(COALESCE(v.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
        AND (? IS NULL OR CAST(v.Departamento AS INTEGER)=?)
        AND (? IS NULL OR EXISTS (
          SELECT 1 FROM legacy__Ventas_Detalle sx
          WHERE CAST(sx.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
            AND CAST(sx.IdCartaTecnica AS INTEGER)=?
        ))
        AND (? IS NULL OR EXISTS (
          SELECT 1 FROM legacy__Ventas_Detalle sx
          JOIN legacy__CartasTecnicas sr ON CAST(sr.IdCartaTecnica AS INTEGER)=CAST(sx.IdCartaTecnica AS INTEGER)
          WHERE CAST(sx.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
            AND """ + code_exists + """
        ))
      GROUP BY v.Fecha,d.Departamento
      ORDER BY v.Fecha DESC,Departamento""", params + [department_id,department_id,product_id,product_id] + code_exists_params).fetchall()
    grouped={}
    for r in rows:
        iso=_normalize_legacy_date(r["FechaRaw"])
        if not iso or not _date_in_range(iso,date_from,date_to): continue
        if year is not None and iso[:4]!=str(year): continue
        if month is not None and int(iso[5:7])!=int(month): continue
        key=(iso[:7],r["Departamento"])
        item=grouped.setdefault(key,{"Periodo":iso[:7],"Departamento":r["Departamento"],"Documentos":0,"Importe":0.0,"Extracciones":0.0})
        item["Documentos"]+=int(r["Documentos"] or 0); item["Importe"]+=float(r["Importe"] or 0)
        # Las extracciones son del documento de venta completo y no se
        # pueden atribuir a un producto/carta: con filtro de código no se
        # restan (quedan en 0) para no mezclar el total de caja con el
        # importe filtrado. Sin código sí se filtran por departamento/fecha.
        if code in (None, 0) and product_id in (None, 0) and not query:
            item["Extracciones"]+=float(r["Extracciones"] or 0)
    out=list(grouped.values())
    for item in out: item["TOTAL"]=item["Importe"]-item["Extracciones"]
    return sorted(out,key=lambda x:(x["Periodo"],str(x["Departamento"] or "")),reverse=True)

def purchases_period(c, year=None, month=None, department_id=None, code=None, date_from=None, date_to=None, q=""):
    if not _has(c,"Recepciones") or not _has(c,"Recepciones_Detalle"):
        return []
    where = ["lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')"]
    params = []
    if department_id not in (None, 0):
        where.append("CAST(h.Departamento AS INTEGER)=?")
        params.append(int(department_id))
    if code not in (None, 0):
        where.append("CAST(x.Codigo AS INTEGER)=?")
        params.append(int(code))
    query = str(q or "").strip()
    if query.isdigit() and code in (None,0):
        where.append("CAST(x.Codigo AS INTEGER)=?"); params.append(int(query))
    elif query:
        for token in query.lower().split():
            if _has(c, "Productos"):
                where.append("(lower(COALESCE(p.Nombre,'')) LIKE ? OR CAST(x.Codigo AS TEXT)=?)")
                params += [f"%{token}%", token]
            else:
                where.append("CAST(x.Codigo AS TEXT)=?"); params.append(token)
    rows=c.execute("""SELECT h.Fecha AS FechaRaw,d.Departamento AS Departamento,
      COUNT(DISTINCT h.IdRecepcion) AS Documentos,
      SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS Importe,
      SUM(CAST(x.Cantidad AS REAL)) AS Unidades
      FROM legacy__Recepciones h
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
      LEFT JOIN legacy__Recepciones_Detalle x ON CAST(x.IdRecepcion AS INTEGER)=CAST(h.IdRecepcion AS INTEGER)
      """+("LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(x.Codigo AS TEXT) " if _has(c,"Productos") else "")+"""WHERE """+" AND ".join(where)+""" GROUP BY h.Fecha,d.Departamento
      ORDER BY h.Fecha DESC,Departamento""",params).fetchall()
    grouped={}
    for r in rows:
        iso=_normalize_legacy_date(r["FechaRaw"])
        if not iso or not _date_in_range(iso,date_from,date_to): continue
        if year is not None and iso[:4]!=str(year): continue
        if month is not None and int(iso[5:7])!=int(month): continue
        key=(iso[:7],r["Departamento"])
        item=grouped.setdefault(key,{"Periodo":iso[:7],"Departamento":r["Departamento"],"Documentos":0,"Importe":0.0,"Unidades":0.0})
        item["Documentos"]+=int(r["Documentos"] or 0); item["Importe"]+=float(r["Importe"] or 0); item["Unidades"]+=float(r["Unidades"] or 0)
    return sorted(grouped.values(),key=lambda x:(x["Periodo"],str(x["Departamento"] or "")),reverse=True)

def _columns(c, table: str) -> set[str]:
    if not _has(c, table):
        return set()
    return {str(row[1]) for row in c.execute('PRAGMA table_info("legacy__' + table.replace('"','""') + '")')}

def _column(columns: set[str], *names: str) -> str | None:
    by_lower = {name.lower(): name for name in columns}
    return next((by_lower[name.lower()] for name in names if name.lower() in by_lower), None)

def _quoted(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'

def top_sales(c, limit=20, date_from=None, date_to=None, department_id=None, code=None):
    """Top-selling technical cards, preserving department and family dimensions."""
    if not all(_has(c, table) for table in ("Ventas", "Ventas_Detalle", "CartasTecnicas")):
        return []
    recipe_cols = _columns(c, "CartasTecnicas")
    detail_cols = _columns(c, "Ventas_Detalle")
    header_cols = _columns(c, "Ventas")
    family_cols = _columns(c, "Familias")
    dept_cols = _columns(c, "Departamentos")
    recipe_id = _column(recipe_cols, "IdCartaTecnica")
    detail_recipe_id = _column(detail_cols, "IdCartaTecnica")
    detail_sale_id = _column(detail_cols, "IdVenta")
    header_sale_id = _column(header_cols, "IdVenta")
    recipe_code = _column(recipe_cols, "Codigo")
    recipe_name = _column(recipe_cols, "Nombre")
    quantity_col = _column(detail_cols, "Cantidad")
    price_col = _column(detail_cols, "PVenta")
    if not all((recipe_id, detail_recipe_id, detail_sale_id, header_sale_id,
                recipe_code, recipe_name, quantity_col, price_col)):
        return []

    recipe_dept = _column(recipe_cols, "Departamento", "IdDpto", "IdDepartamento")
    header_dept = _column(header_cols, "Departamento", "IdDpto", "IdDepartamento")
    family_id = _column(recipe_cols, "IdFamilia", "FamiliaId", "Familia")
    family_name = _column(family_cols, "Familia", "Nombre")
    dept_id = _column(dept_cols, "IdDpto", "IdDepartamento")
    dept_name = _column(dept_cols, "Departamento", "Nombre")
    joins = [
        f'FROM legacy__Ventas_Detalle x JOIN legacy__Ventas v ON CAST(v.{_quoted(header_sale_id)} AS INTEGER)=CAST(x.{_quoted(detail_sale_id)} AS INTEGER)',
        f'JOIN legacy__CartasTecnicas r ON CAST(r.{_quoted(recipe_id)} AS INTEGER)=CAST(x.{_quoted(detail_recipe_id)} AS INTEGER)'
    ]
    dept_expr = "NULL"
    if recipe_dept and header_dept:
        dept_expr = f"COALESCE(NULLIF(CAST(v.{_quoted(header_dept)} AS TEXT),''),CAST(r.{_quoted(recipe_dept)} AS TEXT))"
    elif recipe_dept:
        dept_expr = f"r.{_quoted(recipe_dept)}"
    elif header_dept:
        dept_expr = f"v.{_quoted(header_dept)}"
    if dept_id and dept_name:
        joins.append(f'LEFT JOIN legacy__Departamentos d ON CAST(d.{_quoted(dept_id)} AS TEXT)=CAST({dept_expr} AS TEXT)')
        department_expr = f"d.{_quoted(dept_name)}"
    else:
        department_expr = dept_expr
    family_expr = "NULL"
    if family_id and _has(c, "Familias"):
        joins.append(f'LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.{_quoted(family_id)} AS TEXT)')
        family_expr = f'f.{_quoted(family_name)}' if family_name else f'r.{_quoted(family_id)}'
    elif _column(recipe_cols, "Familia"):
        family_expr = f'r.{_quoted(_column(recipe_cols, "Familia"))}'
    where = ["lower(trim(COALESCE(v.Inventariada,''))) IN ('true','1','-1','yes','si','sí')"]
    params = []
    if department_id is not None:
        where.append(f"CAST({dept_expr} AS INTEGER)=?")
        params.append(int(department_id))
    if code is not None:
        match_sql, match_count = _exact_code_match(c, f"r.{_quoted(recipe_code)}", f"r.{_quoted(recipe_id)}")
        where.append(match_sql)
        params.extend([int(code)]*match_count)
    product_codes_expr = ("(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) FROM legacy__CartasTecnicas_Detalle cd "
        f"WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(r.{_quoted(recipe_id)} AS INTEGER))") if _has(c, "CartasTecnicas_Detalle") else "NULL"
    sql = f"""SELECT v.Fecha AS FechaRaw,
      {department_expr} AS Departamento,
      {family_expr} AS Familia,
      r.{_quoted(recipe_code)} AS Codigo,
      {product_codes_expr} AS CodigosProducto,
      r.{_quoted(recipe_name)} AS Nombre,
      SUM(CAST(x.{_quoted(quantity_col)} AS REAL)) AS Cantidad,
      SUM(CAST(x.{_quoted(quantity_col)} AS REAL)*CAST(x.{_quoted(price_col)} AS REAL)) AS Importe,
      COUNT(DISTINCT x.{_quoted(detail_sale_id)}) AS Ventas,
      SUM(CAST(x.{_quoted(quantity_col)} AS REAL)*CAST(x.{_quoted(price_col)} AS REAL)) /
        NULLIF(SUM(CAST(x.{_quoted(quantity_col)} AS REAL)),0) AS PrecioPromedio,
      MAX(CAST(x.{_quoted(price_col)} AS REAL)) AS PrecioMaximo
      {' '.join(joins)}
      WHERE {' AND '.join(where)}
      GROUP BY v.Fecha,{department_expr},{family_expr},r.{_quoted(recipe_code)},r.{_quoted(recipe_name)}"""
    rows = c.execute(sql, params).fetchall()
    grouped={}
    for row in rows:
        if not _date_in_range(row["FechaRaw"],date_from,date_to): continue
        key=(row["Departamento"],row["Familia"],row["Codigo"],row["Nombre"])
        item=grouped.setdefault(key,{"Nombre":row["Nombre"],"Familia":row["Familia"],"Codigo":row["Codigo"],"CodigosProducto":row["CodigosProducto"],"Departamento":row["Departamento"],"Cantidad":0.0,"Importe":0.0,"Ventas":0,"PrecioMaximo":0.0})
        item["Cantidad"]+=float(row["Cantidad"] or 0); item["Importe"]+=float(row["Importe"] or 0); item["Ventas"]+=int(row["Ventas"] or 0)
        item["PrecioMaximo"]=max(item["PrecioMaximo"],float(row["PrecioMaximo"] or 0))
    out=list(grouped.values())
    for item in out: item["PrecioPromedio"]=item["Importe"]/item["Cantidad"] if item["Cantidad"] else 0.0
    out.sort(key=lambda x:(-x["Importe"],-x["Cantidad"],str(x["Departamento"] or ""),str(x["Familia"] or ""),str(x["Nombre"] or "").casefold()))
    return out[:max(1,min(int(limit),100000))]

def _normalize_legacy_date(value):
    """Return ISO for ISO and Access mm/dd/yy values (dd/mm fallback)."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raw = str(value).strip()
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    date_part = raw.split()[0]
    for fmt in ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%Y/%m/%d",
                "%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(date_part, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def sales_quantity_timeseries(c, group_by="product", date_from=None, date_to=None,
                              department_id=None, code=None, limit=100000, family_id=None,
                              department_ids=None, family_ids=None, codes=None, recipe_ids=None):
    """Daily quantities sold over time, normalized from original Access dates."""
    if group_by not in {"product", "family", "department"}:
        raise ValueError("Agrupación no válida.")
    if not all(_has(c, table) for table in ("Ventas", "Ventas_Detalle", "CartasTecnicas")):
        return []

    first_filter = _normalize_legacy_date(date_from) if date_from else None
    last_filter = _normalize_legacy_date(date_to) if date_to else None
    if date_from and not first_filter:
        raise ValueError("La fecha inicial no tiene un formato válido.")
    if date_to and not last_filter:
        raise ValueError("La fecha final no tiene un formato válido.")
    if first_filter and last_filter and first_filter > last_filter:
        raise ValueError("El inicio del período no puede ser posterior al final.")

    recipe_cols = _columns(c, "CartasTecnicas")
    detail_cols = _columns(c, "Ventas_Detalle")
    header_cols = _columns(c, "Ventas")
    family_cols = _columns(c, "Familias")
    dept_cols = _columns(c, "Departamentos")
    recipe_id = _column(recipe_cols, "IdCartaTecnica")
    detail_recipe_id = _column(detail_cols, "IdCartaTecnica")
    detail_sale_id = _column(detail_cols, "IdVenta")
    header_sale_id = _column(header_cols, "IdVenta")
    quantity_col = _column(detail_cols, "Cantidad")
    recipe_code = _column(recipe_cols, "Codigo")
    recipe_name = _column(recipe_cols, "Nombre")
    if not all((recipe_id, detail_recipe_id, detail_sale_id, header_sale_id,
                quantity_col, recipe_code, recipe_name)):
        return []

    recipe_dept = _column(recipe_cols, "Departamento", "IdDpto", "IdDepartamento")
    header_dept = _column(header_cols, "Departamento", "IdDpto", "IdDepartamento")
    if recipe_dept and header_dept:
        dept_key = f"COALESCE(NULLIF(CAST(v.{_quoted(header_dept)} AS TEXT),''),CAST(r.{_quoted(recipe_dept)} AS TEXT))"
    elif recipe_dept:
        dept_key = f"r.{_quoted(recipe_dept)}"
    elif header_dept:
        dept_key = f"v.{_quoted(header_dept)}"
    else:
        dept_key = "NULL"

    joins = [
        f'FROM legacy__Ventas v JOIN legacy__Ventas_Detalle x ON CAST(v.{_quoted(header_sale_id)} AS INTEGER)=CAST(x.{_quoted(detail_sale_id)} AS INTEGER)',
        f'JOIN legacy__CartasTecnicas r ON CAST(r.{_quoted(recipe_id)} AS INTEGER)=CAST(x.{_quoted(detail_recipe_id)} AS INTEGER)'
    ]
    dept_id = _column(dept_cols, "IdDpto", "IdDepartamento")
    dept_name = _column(dept_cols, "Departamento", "Nombre")
    if dept_id and dept_name:
        joins.append(f'LEFT JOIN legacy__Departamentos d ON CAST(d.{_quoted(dept_id)} AS TEXT)=CAST({dept_key} AS TEXT)')
        dept_label = f"d.{_quoted(dept_name)}"
    else:
        dept_label = f"CAST({dept_key} AS TEXT)"

    family_id_col = _column(recipe_cols, "IdFamilia", "FamiliaId", "Familia")
    family_name_col = _column(family_cols, "Familia", "Nombre")
    if family_id_col and _has(c, "Familias"):
        joins.append(f'LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.{_quoted(family_id_col)} AS TEXT)')
        family_key = f"COALESCE(CAST(r.{_quoted(family_id_col)} AS TEXT),'')"
        family_label = f"COALESCE(CAST(f.{_quoted(family_name_col)} AS TEXT),'Sin familia')" if family_name_col else family_key
    else:
        direct_family = _column(recipe_cols, "Familia")
        family_key = f"COALESCE(CAST(r.{_quoted(direct_family)} AS TEXT),'')" if direct_family else "''"
        family_label = f"COALESCE(CAST(r.{_quoted(direct_family)} AS TEXT),'Sin familia')" if direct_family else "'Sin familia'"

    if group_by == "product":
        series_key = f"CAST(r.{_quoted(recipe_id)} AS TEXT)"
        series_label = f"CAST(r.{_quoted(recipe_code)} AS TEXT) || ' · ' || CAST(r.{_quoted(recipe_name)} AS TEXT)"
    elif group_by == "family":
        series_key, series_label = family_key, family_label
    else:
        series_key = f"COALESCE(CAST({dept_key} AS TEXT),'')"
        series_label = f"COALESCE(CAST({dept_label} AS TEXT),'Sin departamento')"

    where = ["lower(trim(COALESCE(v.Inventariada,''))) IN ('true','1','-1','yes','si','sí')"]
    params = []
    selected_departments = sorted({int(value) for value in (department_ids or [])})
    selected_families = sorted({str(value) for value in (family_ids or [])})
    selected_codes = sorted({int(value) for value in (codes or [])})
    selected_recipe_ids = sorted({int(value) for value in (recipe_ids or [])})
    if selected_departments:
        placeholders = ",".join("?" for _ in selected_departments)
        where.append(f"CAST({dept_key} AS INTEGER) IN ({placeholders})")
        params.extend(selected_departments)
    elif department_id is not None:
        where.append(f"CAST({dept_key} AS INTEGER)=?")
        params.append(int(department_id))
    if selected_recipe_ids:
        placeholders = ",".join("?" for _ in selected_recipe_ids)
        where.append(f"CAST(r.{_quoted(recipe_id)} AS INTEGER) IN ({placeholders})")
        params.extend(selected_recipe_ids)
    elif selected_codes:
        placeholders = ",".join("?" for _ in selected_codes)
        if _has(c, "CartasTecnicas_Detalle"):
            where.append(f"(EXISTS (SELECT 1 FROM legacy__CartasTecnicas_Detalle cd WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(r.{_quoted(recipe_id)} AS INTEGER) AND CAST(cd.Codigo AS INTEGER) IN ({placeholders})) OR (CAST(r.{_quoted(recipe_code)} AS INTEGER) IN ({placeholders}) AND NOT EXISTS (SELECT 1 FROM legacy__CartasTecnicas_Detalle any_cd WHERE CAST(any_cd.Codigo AS INTEGER)=CAST(r.{_quoted(recipe_code)} AS INTEGER))))")
            params.extend(selected_codes); params.extend(selected_codes)
        else:
            where.append(f"CAST(r.{_quoted(recipe_code)} AS INTEGER) IN ({placeholders})")
            params.extend(selected_codes)
    elif code is not None:
        match_sql, match_count = _exact_code_match(c, f"r.{_quoted(recipe_code)}", f"r.{_quoted(recipe_id)}")
        where.append(match_sql)
        params.extend([int(code)]*match_count)
    if selected_families:
        if family_id_col:
            family_filter_expr = f"CAST(r.{_quoted(family_id_col)} AS TEXT)"
        else:
            direct_family = _column(recipe_cols, "Familia")
            if not direct_family:
                return []
            family_filter_expr = f"CAST(r.{_quoted(direct_family)} AS TEXT)"
        placeholders = ",".join("?" for _ in selected_families)
        where.append(f"{family_filter_expr} IN ({placeholders})")
        params.extend(selected_families)
    elif family_id is not None:
        if family_id_col:
            where.append(f"CAST(r.{_quoted(family_id_col)} AS TEXT)=?")
        else:
            direct_family = _column(recipe_cols, "Familia")
            if not direct_family:
                return []
            where.append(f"CAST(r.{_quoted(direct_family)} AS TEXT)=?")
        params.append(str(family_id))

    sql = f"""SELECT v.Fecha AS FechaRaw,
        CAST({series_key} AS TEXT) AS SerieId,
        CAST({series_label} AS TEXT) AS Serie,
        SUM(CAST(x.{_quoted(quantity_col)} AS REAL)) AS Cantidad
      {' '.join(joins)}
      WHERE {' AND '.join(where)}
      GROUP BY v.Fecha,{series_key},{series_label}"""
    rows = c.execute(sql, params).fetchall()

    totals = {}
    daily = {}
    for row in rows:
        period = _normalize_legacy_date(row["FechaRaw"])
        if not period or (first_filter and period < first_filter) or (last_filter and period > last_filter):
            continue
        series_id = str(row["SerieId"] or "")
        series_name = str(row["Serie"] or "Sin clasificación")
        amount = float(row["Cantidad"] or 0)
        key = (period, series_id, series_name)
        daily[key] = daily.get(key, 0.0) + amount
        totals[(series_id, series_name)] = totals.get((series_id, series_name), 0.0) + amount

    # Una selección explícita sin ventas sigue siendo una serie: se
    # devuelve en cero (p. ej. un departamento sin actividad) en vez de
    # desaparecer de la gráfica y del ranking.
    selected_series = []
    if group_by == "department" and selected_departments:
        names = {}
        if dept_id and dept_name and _has(c, "Departamentos"):
            names = {str(row[0]): str(row[1]) for row in c.execute(
                f'SELECT CAST({dept_id} AS TEXT), CAST({dept_name} AS TEXT) FROM legacy__Departamentos')}
        selected_series = [(str(v), names.get(str(v), str(v))) for v in selected_departments]
    elif group_by == "family" and selected_families:
        names = {}
        if family_name_col and _has(c, "Familias"):
            names = {str(row[0]): str(row[1]) for row in c.execute(
                f'SELECT CAST(IdFamilia AS TEXT), CAST({family_name_col} AS TEXT) FROM legacy__Familias')}
        selected_series = [(str(v), names.get(str(v), str(v))) for v in selected_families]
    elif group_by == "product" and selected_recipe_ids:
        names = {str(row[0]): str(row[1]) for row in c.execute(
            f'SELECT CAST({recipe_id} AS TEXT), CAST({recipe_name} AS TEXT) FROM legacy__CartasTecnicas')}
        selected_series = [(str(v), names.get(str(v), str(v))) for v in selected_recipe_ids]
    anchor = min((key[0] for key in daily), default=first_filter or last_filter or date.today().isoformat())
    for series_id, series_name in selected_series:
        if not any(key[0] == series_id for key in totals):
            totals[(series_id, series_name)] = 0.0
            daily[(anchor, series_id, series_name)] = 0.0

    safe_limit = max(1, min(int(limit), 100000))
    chosen = {
        key for key, _total in sorted(
            totals.items(), key=lambda item: (-item[1], item[0][0], item[0][1])
        )[:safe_limit]
    } | set(selected_series)
    result = [
        {"Periodo": period,
         "SerieId": int(series_id) if str(series_id).lstrip("-").isdigit() else series_id,
         "Serie": series_name, "Cantidad": amount}
        for (period, series_id, series_name), amount in daily.items()
        if (series_id, series_name) in chosen
    ]
    return sorted(result, key=lambda item: (item["Periodo"], item["Serie"].casefold(), item["SerieId"]))

def sales_detail(c, year=None, month=None, department_id=None, product_id=None,
                 code=None, date_from=None, date_to=None, limit=100000, offset=0):
    """Detailed posted sales with original department/family/product dimensions."""
    if not all(_has(c, table) for table in ("Ventas", "Ventas_Detalle", "CartasTecnicas")):
        return []
    recipe_cols = _columns(c, "CartasTecnicas")
    family_cols = _columns(c, "Familias")
    recipe_id = _column(recipe_cols, "IdCartaTecnica")
    recipe_dept = _column(recipe_cols, "Departamento", "IdDpto", "IdDepartamento")
    family_id = _column(recipe_cols, "IdFamilia", "FamiliaId", "Familia")
    family_name = _column(family_cols, "Familia", "Nombre")
    dept_expr = f"COALESCE(NULLIF(CAST(v.Departamento AS TEXT),''),CAST(r.{_quoted(recipe_dept)} AS TEXT))" if recipe_dept else "v.Departamento"
    joins = """FROM legacy__Ventas v
      JOIN legacy__Ventas_Detalle x ON CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
      LEFT JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)
      LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(""" + dept_expr + """ AS TEXT)"""
    family_expr = "NULL"
    if family_id and _has(c, "Familias"):
        joins += f' LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.{_quoted(family_id)} AS TEXT)'
        family_expr = f'f.{_quoted(family_name)}' if family_name else f'r.{_quoted(family_id)}'
    elif _column(recipe_cols, "Familia"):
        family_expr = f'r.{_quoted(_column(recipe_cols, "Familia"))}'
    where = ["lower(trim(COALESCE(v.Inventariada,''))) IN ('true','1','-1','yes','si','sí')"]
    params = []
    if department_id is not None:
        where.append(f"CAST({dept_expr} AS INTEGER)=?")
        params.append(int(department_id))
    if product_id is not None:
        where.append("CAST(x.IdCartaTecnica AS INTEGER)=?")
        params.append(int(product_id))
    if code is not None:
        match_sql, match_count = _exact_code_match(c, "r.Codigo", "r.IdCartaTecnica")
        where.append(match_sql)
        params.extend([int(code)]*match_count)
    product_codes_expr = ("(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) FROM legacy__CartasTecnicas_Detalle cd "
        "WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(r.IdCartaTecnica AS INTEGER))") if _has(c, "CartasTecnicas_Detalle") else "NULL"
    sql = f"""SELECT v.IdVenta AS IdVenta,v.Fecha AS Fecha,
      d.Departamento AS Departamento,{family_expr} AS Familia,
      r.IdCartaTecnica AS IdCartaTecnica,r.Codigo AS Codigo,
      {product_codes_expr} AS CodigosProducto,r.Nombre AS Nombre,
      x.Cantidad AS Cantidad,x.PVenta AS Precio,
      CAST(x.Cantidad AS REAL)*CAST(x.PVenta AS REAL) AS Importe
      {joins} WHERE {' AND '.join(where)}
      ORDER BY v.Fecha DESC,CAST(v.IdVenta AS INTEGER) DESC,
      CAST(r.Codigo AS INTEGER),r.Nombre COLLATE NOCASE"""
    rows=[dict(row) for row in c.execute(sql, params).fetchall()]
    out=[]
    for row in rows:
        iso=_normalize_legacy_date(row.get("Fecha"))
        if not iso or not _date_in_range(iso,date_from,date_to): continue
        if year is not None and iso[:4]!=str(year): continue
        if month is not None and int(iso[5:7])!=int(month): continue
        row["Fecha"]=iso; out.append(row)
    def _code_key(value):
        try:
            return -int(float(value or 0))
        except (TypeError, ValueError):
            return 0
    out.sort(key=lambda x:(x["Fecha"],int(float(x.get("IdVenta") or 0)),_code_key(x.get("Codigo"))),reverse=True)
    return out[max(0,int(offset)):max(0,int(offset))+max(1,min(int(limit),100000))]
def inventory_value(c, department_id=None, code=None):
    rows = calculate_stock(c, department=department_id, code=code)
    seen = {}
    for row in rows:
        key = (row.get("department_id"), row.get("code"))
        if key in seen:
            continue
        clean = dict(row)
        for field in ("stock", "stock_value", "unit_cost", "stock_min"):
            value = float(clean.get(field) or 0)
            clean[field] = value + 0.0 if value == 0 else value
        seen[key] = clean
    return sorted(seen.values(), key=lambda r: (int(r.get("department_id") or 0), int(r.get("code") or 0)))

def inventory_ledger(c, code: int, department_id: int, date_from=None, date_to=None):
    events=[]
    product_cost = 0.0
    try:
        row = c.execute("SELECT PCosto FROM legacy__Productos WHERE CAST(Codigo AS INTEGER)=?", (code,)).fetchone()
        if row: product_cost = float(row[0] or 0)
    except Exception:
        product_cost = 0.0
    def append(table, header_id, detail_table, detail_fk, dept_col, sign, label, cost_col="PCosto"):
        if not _has(c,table) or not _has(c,detail_table): return
        sql=f'''SELECT h.Fecha,h.{header_id} AS Documento,d.Codigo,d.Cantidad,d.{cost_col} AS Costo,
          h.{dept_col} AS Departamento FROM legacy__{table} h
          JOIN legacy__{detail_table} d ON CAST(d.{detail_fk} AS INTEGER)=CAST(h.{header_id} AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
            AND CAST(d.Codigo AS INTEGER)=?'''
        for r in c.execute(sql,(code,)):
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["Documento"],"Tipo":label,
                    "Cantidad":sign*float(r["Cantidad"] or 0),"Costo unitario":float(r["Costo"] or 0)})
    append("Recepciones","IdRecepcion","Recepciones_Detalle","IdRecepcion","Departamento",1,"Recepción")
    append("Salidas","IdSalida","Salidas_Detalle","IdSalida","Departamento",-1,"Salida")
    append("Mermas","IdMerma","Mermas_Detalle","IdMerma","Departamento",-1,"Merma")
    if _has(c,"Transferencias") and _has(c,"Transferencias_Detalle"):
        for r in c.execute('''SELECT h.Fecha,h.IdTransferencia,d.Codigo,d.Cantidad,d.PCosto,h.Origen,h.Departamento
          FROM legacy__Transferencias h JOIN legacy__Transferencias_Detalle d
          ON CAST(d.IdTransferencia AS INTEGER)=CAST(h.IdTransferencia AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
            AND CAST(d.Codigo AS INTEGER)=?''',(code,)):
            if int(float(r["Origen"] or 0))==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["IdTransferencia"],"Tipo":"Transferencia enviada","Cantidad":-float(r["Cantidad"] or 0),"Costo unitario":float(r["PCosto"] or 0)})
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["IdTransferencia"],"Tipo":"Transferencia recibida","Cantidad":float(r["Cantidad"] or 0),"Costo unitario":float(r["PCosto"] or 0)})
    def recipe_events(header_table, header_id, detail_table, detail_fk, code_table, dept_field, label):
        if not all(_has(c,t) for t in (header_table,detail_table,code_table)): return
        sql=f'''SELECT h.Fecha,h.{header_id} AS Documento,cc.Codigo,cc.Cantidad*dd.Cantidad AS Cantidad,
          COALESCE(NULLIF(CAST(cc.Departamento AS TEXT),''),CAST(h.Departamento AS TEXT)) AS Departamento FROM legacy__{header_table} h
          JOIN legacy__{detail_table} dd ON CAST(dd.{detail_fk} AS INTEGER)=CAST(h.{header_id} AS INTEGER)
          JOIN legacy__{code_table} cc ON CAST(cc.{detail_fk} AS INTEGER)=CAST(dd.{detail_fk} AS INTEGER)
            AND CAST(cc.IdCartaTecnica AS INTEGER)=CAST(dd.IdCartaTecnica AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
            AND CAST(cc.Codigo AS INTEGER)=?'''
        for r in c.execute(sql,(code,)):
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["Documento"],"Tipo":label,
                    "Cantidad":-float(r["Cantidad"] or 0),"Costo unitario":product_cost})
    recipe_events("Ventas","IdVenta","Ventas_Detalle","IdVenta","Ventas_Detalle_Codigos","Departamento","Venta")
    recipe_events("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","IdCuentaCasa","CuentasCasa_Detalle_Codigos","Departamento","Cuenta casa")
    recipe_events("MermasCT","IdMermaCT","MermasCT_Detalle","IdMermaCT","MermasCT_Detalle_Codigos","Departamento","Merma carta técnica")
    if _has(c,"Elaboraciones_Hechas") and _has(c,"Elaboraciones_Hechas_Detalle"):
        for r in c.execute('''SELECT h.Fecha,h.IdEH,d.Codigo,d.Cantidad,d.Departamento
          FROM legacy__Elaboraciones_Hechas h JOIN legacy__Elaboraciones_Hechas_Detalle d
          ON CAST(d.IdEH AS INTEGER)=CAST(h.IdEH AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí') AND CAST(d.Codigo AS INTEGER)=?''',(code,)):
            if int(float(r["Departamento"] or 0))==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["IdEH"],"Tipo":"Consumo elaboración","Cantidad":-float(r["Cantidad"] or 0),"Costo unitario":product_cost})
    if _has(c,"Elaboraciones_Hechas"):
        for r in c.execute('''SELECT Fecha,IdEH,Cantidad FROM legacy__Elaboraciones_Hechas
          WHERE lower(trim(COALESCE(Inventariada,''))) IN ('true','1','-1','yes','si','sí') AND CAST(Codigo AS INTEGER)=? AND CAST(Departamento AS INTEGER)=?''',(code,department_id)):
            events.append({"Fecha":r["Fecha"],"Documento":r["IdEH"],"Tipo":"Producto elaborado","Cantidad":float(r["Cantidad"] or 0),"Costo unitario":product_cost})
    for e in events: e["Fecha"]=_normalize_legacy_date(e["Fecha"]) or e["Fecha"]
    events.sort(key=lambda e:(str(e["Fecha"] or ""),int(e["Documento"] or 0),e["Tipo"]))
    opening = 0.0
    if date_from:
        opening = sum(e["Cantidad"] for e in events if str(e["Fecha"] or "") < str(date_from)[:10])
    events=[e for e in events if _date_in_range(e["Fecha"],date_from,date_to)]
    if date_from:
        events.insert(0, {"Fecha": str(date_from)[:10], "Documento": "", "Tipo": "Saldo inicial",
                          "Cantidad": opening, "Costo unitario": product_cost})
    balance=0.0
    for event in events:
        event["Cantidad"]=event["Cantidad"]+0.0 if event["Cantidad"]==0 else event["Cantidad"]
        balance+=event["Cantidad"];event["Saldo"]=balance+0.0 if balance==0 else balance
    # Toda la información disponible: cada movimiento identifica el
    # producto (código, nombre y familia) y su departamento.
    product_name = family_name = department_name = ""
    try:
        row = c.execute(
            "SELECT p.Nombre, f.Familia FROM legacy__Productos p "
            "LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.IdFamilia AS TEXT) "
            "WHERE CAST(p.Codigo AS INTEGER)=?", (code,)).fetchone()
        if row:
            product_name, family_name = row[0] or "", row[1] or ""
        row = c.execute(
            "SELECT Departamento FROM legacy__Departamentos "
            "WHERE CAST(IdDpto AS INTEGER)=?", (department_id,)).fetchone()
        if row:
            department_name = row[0] or ""
    except Exception:
        pass
    return [{"Código": code, "Producto": product_name, "Familia": family_name,
             "Departamento": department_name, **event} for event in events]

def general_report(c, report_date=None):
    """Reporte general calculado en servidor para web/app/notificaciones.

    Resume hoy y el estado actual: ventas y detalle, compras, salidas,
    movimientos, existencias, stock mínimo/agotados y las nueve opciones
    de Reportes. La app solo muestra y notifica este resultado.
    """
    import hashlib, json
    from datetime import datetime, timezone
    try:
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("America/Havana")).date().isoformat()
    except Exception:
        today = datetime.now(timezone.utc).date().isoformat()
    day = str(report_date or today)[:10]

    def total(rows, *fields):
        out = {}
        for field in fields:
            out[field] = round(sum(float(r.get(field) or 0) for r in rows), 2)
        return out

    sales = sales_period(c, date_from=day, date_to=day)
    purchases = purchases_period(c, date_from=day, date_to=day)
    detailed = sales_detail(c, date_from=day, date_to=day, limit=100000)
    top_today = top_sales(c, limit=5, date_from=day, date_to=day)
    top_all = top_sales(c, limit=5)
    stock_rows = [r for r in calculate_stock(c) if r.get("active")]
    grouped = {}
    for row in stock_rows:
        item = grouped.setdefault(str(row.get("code")), {
            "code": row.get("code"), "name": row.get("name"),
            "stock": 0.0, "stock_min": float(row.get("stock_min") or 0),
            "value": 0.0,
        })
        item["stock"] += float(row.get("stock") or 0)
        item["value"] += float(row.get("stock_value") or 0)
    products = list(grouped.values())
    out = [p for p in products if p["stock"] <= 0]
    low = [p for p in products if p["stock"] > 0 and p["stock_min"] > 0 and p["stock"] <= p["stock_min"]]

    movement_tables = {
        "Recepciones": "Recepciones", "Ventas": "Ventas",
        "Salidas": "Salidas", "Transferencias": "Transferencias",
        "Elaboraciones": "Elaboraciones_Hechas", "POS": "POS",
        "Otros gastos": "OtrosGastos",
    }
    movements = {}
    for label, table in movement_tables.items():
        if not _has(c, table):
            movements[label] = {"today": 0, "total": 0}
            continue
        columns = _columns(c, table)
        date_col = _column(columns, "Fecha", "FechaDocumento", "CreatedAt", "created_at")
        rows = c.execute(f'SELECT * FROM legacy__{table}').fetchall()
        movements[label] = {
            "today": sum(1 for r in rows if date_col and _normalize_legacy_date(r[date_col]) == day),
            "total": len(rows),
        }

    # Salidas de hoy con la misma lógica del reporte salidas-periodo.
    outputs = []
    if _has(c, "Salidas") and _has(c, "Salidas_Detalle"):
        rows = c.execute('''SELECT h.Fecha AS FechaRaw, COUNT(DISTINCT h.IdSalida) AS Documentos,
          SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS Valor,
          SUM(CAST(x.Cantidad AS REAL)) AS Unidades
          FROM legacy__Salidas h LEFT JOIN legacy__Salidas_Detalle x
          ON CAST(x.IdSalida AS INTEGER)=CAST(h.IdSalida AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
          GROUP BY h.Fecha''').fetchall()
        outputs = [dict(r) for r in rows if _normalize_legacy_date(r["FechaRaw"]) == day]

    inventory = {
        "rows": len(stock_rows), "products": len(products),
        "units": round(sum(p["stock"] for p in products), 3),
        "value": round(sum(p["value"] for p in products), 2),
        "low_stock": sorted(low, key=lambda p: (p["stock"], str(p["name"])))[:20],
        "low_stock_count": len(low),
        "out_of_stock": sorted(out, key=lambda p: str(p["name"]))[:20],
        "out_of_stock_count": len(out),
    }
    result = {
        "date": day,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "today": {
            "sales": {**total(sales, "Documentos", "Importe", "Extracciones"), "rows": sales},
            "sales_detailed": {
                "lines": len(detailed),
                "units": round(sum(float(r.get("Cantidad") or 0) for r in detailed), 3),
                "amount": round(sum(float(r.get("Importe") or 0) for r in detailed), 2),
                "top": top_today,
            },
            "purchases": {**total(purchases, "Documentos", "Importe", "Unidades"), "rows": purchases},
            "outputs": {**total(outputs, "Documentos", "Valor", "Unidades"), "rows": outputs},
            "movements": movements,
            "new_movements": sum(v["today"] for v in movements.values()),
        },
        "inventory": inventory,
        "reports": {
            "existencias": {"rows": inventory["rows"], "units": inventory["units"], "value": inventory["value"]},
            "ipv": {"rows": inventory["rows"], "value": inventory["value"]},
            "compras-periodo": total(purchases, "Documentos", "Importe", "Unidades"),
            "ventas-periodo": total(sales, "Documentos", "Importe", "Extracciones"),
            "ventas-periodo-detallado": {"lines": len(detailed)},
            "salidas-periodo": total(outputs, "Documentos", "Valor", "Unidades"),
            "stock-productos": {"products": inventory["products"], "units": inventory["units"]},
            "top-ventas": {"today": top_today, "overall": top_all},
            "submayor": {"requires": "código de producto y departamento",
                         "alert_products": len(low) + len(out)},
        },
    }
    fingerprint_source = {k: v for k, v in result.items() if k != "generated_at"}
    result["fingerprint"] = hashlib.sha256(
        json.dumps(fingerprint_source, sort_keys=True, default=str).encode()
    ).hexdigest()
    return result
