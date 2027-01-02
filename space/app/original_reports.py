"""Operational reports rebuilt from the original Access tables."""
from __future__ import annotations
from datetime import date, datetime
from .original_logic import calculate_stock, glob_contains_pattern, sql_search_text_expr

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

def _cols(c, table: str) -> set[str]:
    if not _has(c, table):
        return set()
    return {str(row[1]) for row in c.execute('PRAGMA table_info("legacy__' + table.replace('"','""') + '")')}

def _col(columns: set[str], *names: str) -> str | None:
    by_lower = {name.lower(): name for name in columns}
    return next((by_lower[name.lower()] for name in names if name.lower() in by_lower), None)

def _q(name: str) -> str:
    return '"' + str(name).replace('"', '""') + '"'

def _inventariada(alias: str, columns: set[str]) -> str:
    col = _col(columns, "Inventariada")
    if not col:
        return "1=1"
    return f"lower(trim(COALESCE({alias}.{_q(col)},''))) IN ('true','1','-1','yes','si','sí')"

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
    # Lógica general: una base válida pero incompleta devuelve el reporte
    # parcial posible (extracciones/departamento en blanco), no Error 500.
    if not _has(c,"Ventas") or not _has(c,"Ventas_Detalle"):
        return []
    vcols, xcols = _cols(c,"Ventas"), _cols(c,"Ventas_Detalle")
    v_id, v_date = _col(vcols,"IdVenta"), _col(vcols,"Fecha")
    x_id, x_qty, x_price = _col(xcols,"IdVenta"), _col(xcols,"Cantidad"), _col(xcols,"PVenta","PrecioVenta","Precio")
    x_recipe = _col(xcols,"IdCartaTecnica")
    if not all((v_id, v_date, x_id, x_qty, x_price)):
        return []
    if (product_id not in (None,0) or code not in (None,0)) and not x_recipe:
        return []
    recipe_cols = _cols(c,"CartasTecnicas")
    recipe_id, recipe_code, recipe_name = (_col(recipe_cols,"IdCartaTecnica"),
        _col(recipe_cols,"Codigo"), _col(recipe_cols,"Nombre"))
    has_recipe = bool(x_recipe and recipe_id and recipe_code)
    product_join = (f"LEFT JOIN legacy__CartasTecnicas r ON CAST(r.{_q(recipe_id)} AS INTEGER)=CAST(x.{_q(x_recipe)} AS INTEGER)"
                    if has_recipe else "")
    code_match, code_match_params = (_exact_code_match(c, f"r.{_q(recipe_code)}", f"x.{_q(x_recipe)}")
                                     if has_recipe else ("1=0", 0))
    product_filter = f" AND CAST(x.{_q(x_recipe)} AS INTEGER)=?" if product_id not in (None,0) else (" AND "+code_match if code not in (None,0) and has_recipe else "")
    params = [product_id] if product_id not in (None,0) else (([code]*code_match_params) if code not in (None,0) and has_recipe else [])
    query = str(q or "").strip()
    if query.isdigit() and code in (None,0) and product_id in (None,0):
        if not has_recipe:
            return []
        product_filter += " AND " + code_match
        params += [int(query)]*code_match_params
        code = int(query)
    elif query:
        if not has_recipe or not recipe_name:
            return []
        detail_cols, product_cols = _cols(c,"CartasTecnicas_Detalle"), _cols(c,"Productos")
        can_detail = bool(_col(detail_cols,"IdCartaTecnica") and _col(detail_cols,"Codigo"))
        can_product = bool(can_detail and _col(product_cols,"Codigo") and _col(product_cols,"Nombre"))
        for token in query.split():
            pattern = glob_contains_pattern(token)
            if can_product:
                product_filter += (f" AND ({sql_search_text_expr(f'r.{_q(recipe_name)}')} GLOB ? OR EXISTS ("
                    "SELECT 1 FROM legacy__CartasTecnicas_Detalle cd "
                    "LEFT JOIN legacy__Productos pp ON CAST(pp.Codigo AS INTEGER)=CAST(cd.Codigo AS INTEGER) "
                    f"WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.{_q(x_recipe)} AS INTEGER) "
                    f"AND ({sql_search_text_expr('pp.Nombre')} GLOB ? OR CAST(cd.Codigo AS TEXT)=?)))")
                params += [pattern, pattern, token]
            elif can_detail:
                product_filter += (f" AND ({sql_search_text_expr(f'r.{_q(recipe_name)}')} GLOB ? OR EXISTS ("
                    "SELECT 1 FROM legacy__CartasTecnicas_Detalle cd "
                    f"WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.{_q(x_recipe)} AS INTEGER) "
                    "AND CAST(cd.Codigo AS TEXT)=?))")
                params += [pattern, token]
            else:
                product_filter += f" AND {sql_search_text_expr(f'r.{_q(recipe_name)}')} GLOB ?"
                params += [pattern]
    dept_col = _col(vcols,"Departamento","IdDpto","IdDepartamento")
    dept_cols = _cols(c,"Departamentos")
    dept_id, dept_name = _col(dept_cols,"IdDpto","IdDepartamento"), _col(dept_cols,"Departamento","Nombre")
    dept_join = (f"LEFT JOIN legacy__Departamentos d ON CAST(d.{_q(dept_id)} AS TEXT)=CAST(v.{_q(dept_col)} AS TEXT)"
                 if dept_col and dept_id and dept_name else "")
    dept_expr = f"d.{_q(dept_name)}" if dept_join else (f"CAST(v.{_q(dept_col)} AS TEXT)" if dept_col else "NULL")
    ext_cols = _cols(c,"Ventas_Extracciones")
    ext_id, ext_qty = _col(ext_cols,"IdVenta"), _col(ext_cols,"Cantidad")
    if ext_id and ext_qty:
        ext_cte = (f", sale_extractions AS (SELECT {_q(ext_id)} AS IdVenta,"
                   f"SUM(CAST({_q(ext_qty)} AS REAL)) AS Extracciones "
                   f"FROM legacy__Ventas_Extracciones GROUP BY {_q(ext_id)})")
        ext_join = f"LEFT JOIN sale_extractions e ON CAST(e.IdVenta AS INTEGER)=CAST(v.{_q(v_id)} AS INTEGER)"
        ext_expr = "SUM(COALESCE(e.Extracciones,0))"
    else:
        ext_cte = ext_join = ""
        ext_expr = "0.0"
    where = [_inventariada("v", vcols)]
    where_params = []
    if query and not query.isdigit():
        # Con texto buscado, Documentos cuenta solo las ventas con
        # alguna línea coincidente (sale_amounts ya viene filtrado);
        # sin filtro se mantiene el conteo total del período.
        where.append("a.IdVenta IS NOT NULL")
    if department_id is not None:
        if not dept_col:
            return []
        where.append(f"CAST(v.{_q(dept_col)} AS INTEGER)=?"); where_params.append(int(department_id))
    if product_id not in (None,0):
        where.append(f"EXISTS (SELECT 1 FROM legacy__Ventas_Detalle sx WHERE CAST(sx.{_q(x_id)} AS INTEGER)=CAST(v.{_q(v_id)} AS INTEGER) AND CAST(sx.{_q(x_recipe)} AS INTEGER)=?)")
        where_params.append(product_id)
    if code not in (None,0):
        if not has_recipe:
            return []
        code_exists, code_exists_count = _exact_code_match(c, f"sr.{_q(recipe_code)}", f"sx.{_q(x_recipe)}")
        where.append(f"EXISTS (SELECT 1 FROM legacy__Ventas_Detalle sx JOIN legacy__CartasTecnicas sr ON CAST(sr.{_q(recipe_id)} AS INTEGER)=CAST(sx.{_q(x_recipe)} AS INTEGER) WHERE CAST(sx.{_q(x_id)} AS INTEGER)=CAST(v.{_q(v_id)} AS INTEGER) AND {code_exists})")
        where_params += [code]*code_exists_count
    rows=c.execute(f"""WITH sale_amounts AS (
        SELECT x.{_q(x_id)} AS IdVenta,SUM(CAST(x.{_q(x_price)} AS REAL)*CAST(x.{_q(x_qty)} AS REAL)) AS Importe
        FROM legacy__Ventas_Detalle x {product_join}
        WHERE 1=1 {product_filter} GROUP BY x.{_q(x_id)}
      ){ext_cte}
      SELECT v.{_q(v_date)} AS FechaRaw,{dept_expr} AS Departamento,
        COUNT(DISTINCT v.{_q(v_id)}) AS Documentos,
        SUM(COALESCE(a.Importe,0)) AS Importe,
        {ext_expr} AS Extracciones
      FROM legacy__Ventas v
      {dept_join}
      LEFT JOIN sale_amounts a ON CAST(a.IdVenta AS INTEGER)=CAST(v.{_q(v_id)} AS INTEGER)
      {ext_join}
      WHERE {' AND '.join(where)}
      GROUP BY v.{_q(v_date)},{dept_expr}
      ORDER BY v.{_q(v_date)} DESC,Departamento""", params + where_params).fetchall()
    grouped={}
    for r in rows:
        iso=_normalize_legacy_date(r["FechaRaw"])
        if not iso or not _date_in_range(iso,date_from,date_to): continue
        if year is not None and iso[:4]!=str(year): continue
        if month is not None and int(iso[5:7])!=int(month): continue
        key=(iso[:7],r["Departamento"])
        item=grouped.setdefault(key,{"Periodo":iso[:7],"Departamento":r["Departamento"],"Documentos":0,"Importe":0.0,"Extracciones":0.0})
        item["Documentos"]+=int(r["Documentos"] or 0); item["Importe"]+=float(r["Importe"] or 0)
        if code in (None, 0) and product_id in (None, 0) and not query:
            item["Extracciones"]+=float(r["Extracciones"] or 0)
    out=list(grouped.values())
    for item in out: item["TOTAL"]=item["Importe"]-item["Extracciones"]
    return sorted(out,key=lambda x:(x["Periodo"],str(x["Departamento"] or "")),reverse=True)

def purchases_period(c, year=None, month=None, department_id=None, code=None, date_from=None, date_to=None, q=""):
    if not _has(c,"Recepciones") or not _has(c,"Recepciones_Detalle"):
        return []
    hcols, xcols = _cols(c,"Recepciones"), _cols(c,"Recepciones_Detalle")
    h_id, h_date = _col(hcols,"IdRecepcion"), _col(hcols,"Fecha")
    x_id, x_code, x_qty, x_cost = (_col(xcols,"IdRecepcion"), _col(xcols,"Codigo","IdProducto"),
        _col(xcols,"Cantidad"), _col(xcols,"PCosto","Costo"))
    if not all((h_id, h_date, x_id, x_qty, x_cost)):
        return []
    if code not in (None,0) and not x_code:
        return []
    where = [_inventariada("h", hcols)]
    params = []
    dept_col = _col(hcols,"Departamento","IdDpto","IdDepartamento")
    if department_id not in (None, 0):
        if not dept_col:
            return []
        where.append(f"CAST(h.{_q(dept_col)} AS INTEGER)=?"); params.append(int(department_id))
    if code not in (None, 0):
        where.append(f"CAST(x.{_q(x_code)} AS INTEGER)=?"); params.append(int(code))
    query = str(q or "").strip()
    product_cols = _cols(c,"Productos")
    product_code = _col(product_cols,"IdProducto") if x_code == "IdProducto" else _col(product_cols,"Codigo")
    product_name = _col(product_cols,"Nombre")
    product_join = (f"LEFT JOIN legacy__Productos p ON CAST(p.{_q(product_code)} AS TEXT)=CAST(x.{_q(x_code)} AS TEXT)"
                    if x_code and product_code and product_name else "")
    if query.isdigit() and code in (None,0):
        if not x_code:
            return []
        where.append(f"CAST(x.{_q(x_code)} AS INTEGER)=?"); params.append(int(query))
    elif query:
        if not x_code and not product_join:
            return []
        for token in query.split():
            if product_join:
                where.append(f"({sql_search_text_expr(f'p.{_q(product_name)}')} GLOB ? OR CAST(x.{_q(x_code)} AS TEXT)=?)")
                params += [glob_contains_pattern(token), token]
            else:
                where.append(f"CAST(x.{_q(x_code)} AS TEXT)=?"); params.append(token)
    dept_cols = _cols(c,"Departamentos")
    dept_id, dept_name = _col(dept_cols,"IdDpto","IdDepartamento"), _col(dept_cols,"Departamento","Nombre")
    dept_join = (f"LEFT JOIN legacy__Departamentos d ON CAST(d.{_q(dept_id)} AS TEXT)=CAST(h.{_q(dept_col)} AS TEXT)"
                 if dept_col and dept_id and dept_name else "")
    dept_expr = f"d.{_q(dept_name)}" if dept_join else (f"CAST(h.{_q(dept_col)} AS TEXT)" if dept_col else "NULL")
    rows=c.execute(f"""SELECT h.{_q(h_date)} AS FechaRaw,{dept_expr} AS Departamento,
      COUNT(DISTINCT h.{_q(h_id)}) AS Documentos,
      SUM(CAST(x.{_q(x_cost)} AS REAL)*CAST(x.{_q(x_qty)} AS REAL)) AS Importe,
      SUM(CAST(x.{_q(x_qty)} AS REAL)) AS Unidades
      FROM legacy__Recepciones h
      {dept_join}
      LEFT JOIN legacy__Recepciones_Detalle x ON CAST(x.{_q(x_id)} AS INTEGER)=CAST(h.{_q(h_id)} AS INTEGER)
      {product_join} WHERE {' AND '.join(where)} GROUP BY h.{_q(h_date)},{dept_expr}
      ORDER BY h.{_q(h_date)} DESC,Departamento""",params).fetchall()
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

def outputs_period(c, year=None, month=None, department_id=None, code=None, date_from=None, date_to=None, q=""):
    """Salidas por período con la misma tolerancia a bases incompletas."""
    if not _has(c,"Salidas") or not _has(c,"Salidas_Detalle"):
        return []
    hcols, xcols = _cols(c,"Salidas"), _cols(c,"Salidas_Detalle")
    h_id, h_date = _col(hcols,"IdSalida"), _col(hcols,"Fecha")
    x_id, x_code, x_qty, x_cost = (_col(xcols,"IdSalida"), _col(xcols,"Codigo","IdProducto"),
        _col(xcols,"Cantidad"), _col(xcols,"PCosto","Costo","PVenta","Precio"))
    if not all((h_id, h_date, x_id, x_qty, x_cost)):
        return []
    if code not in (None,0) and not x_code:
        return []
    where=[_inventariada("h",hcols)]; params=[]
    dept_col=_col(hcols,"Departamento","IdDpto","IdDepartamento")
    if department_id is not None:
        if not dept_col: return []
        where.append(f"CAST(h.{_q(dept_col)} AS INTEGER)=?"); params.append(int(department_id))
    if code is not None:
        where.append(f"CAST(x.{_q(x_code)} AS INTEGER)=?"); params.append(int(code))
    query=str(q or "").strip()
    product_cols=_cols(c,"Productos")
    product_code=_col(product_cols,"IdProducto") if x_code=="IdProducto" else _col(product_cols,"Codigo")
    product_name=_col(product_cols,"Nombre")
    product_join=(f"LEFT JOIN legacy__Productos p ON CAST(p.{_q(product_code)} AS TEXT)=CAST(x.{_q(x_code)} AS TEXT)"
                  if x_code and product_code and product_name else "")
    if query.isdigit() and code is None:
        if not x_code: return []
        where.append(f"CAST(x.{_q(x_code)} AS INTEGER)=?"); params.append(int(query))
    elif query:
        if not x_code and not product_join: return []
        for token in query.split():
            if product_join:
                where.append(f"({sql_search_text_expr(f'p.{_q(product_name)}')} GLOB ? OR CAST(x.{_q(x_code)} AS TEXT)=?)")
                params += [glob_contains_pattern(token),token]
            else:
                where.append(f"CAST(x.{_q(x_code)} AS TEXT)=?"); params.append(token)
    dept_cols=_cols(c,"Departamentos"); dept_id,dept_name=_col(dept_cols,"IdDpto","IdDepartamento"),_col(dept_cols,"Departamento","Nombre")
    dept_join=(f"LEFT JOIN legacy__Departamentos d ON CAST(d.{_q(dept_id)} AS TEXT)=CAST(h.{_q(dept_col)} AS TEXT)"
               if dept_col and dept_id and dept_name else "")
    dept_expr=f"d.{_q(dept_name)}" if dept_join else (f"CAST(h.{_q(dept_col)} AS TEXT)" if dept_col else "NULL")
    rows=c.execute(f"""SELECT h.{_q(h_date)} AS FechaRaw,{dept_expr} AS Departamento,
      COUNT(DISTINCT h.{_q(h_id)}) AS Documentos,
      SUM(CAST(x.{_q(x_cost)} AS REAL)*CAST(x.{_q(x_qty)} AS REAL)) AS Valor,
      SUM(CAST(x.{_q(x_qty)} AS REAL)) AS Unidades
      FROM legacy__Salidas h {dept_join}
      LEFT JOIN legacy__Salidas_Detalle x ON CAST(x.{_q(x_id)} AS INTEGER)=CAST(h.{_q(h_id)} AS INTEGER)
      {product_join} WHERE {' AND '.join(where)}
      GROUP BY h.{_q(h_date)},{dept_expr} ORDER BY h.{_q(h_date)} DESC""",params).fetchall()
    grouped={}
    for row in rows:
        iso=_normalize_legacy_date(row["FechaRaw"])
        if not iso or not _date_in_range(iso,date_from,date_to): continue
        if year is not None and iso[:4]!=str(year): continue
        if month is not None and int(iso[5:7])!=int(month): continue
        key=(iso[:7],row["Departamento"])
        item=grouped.setdefault(key,{"Periodo":iso[:7],"Departamento":row["Departamento"],"Documentos":0,"Valor":0.0,"Unidades":0.0})
        item["Documentos"]+=int(row["Documentos"] or 0); item["Valor"]+=float(row["Valor"] or 0); item["Unidades"]+=float(row["Unidades"] or 0)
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


def _product_sales_rows(c, date_from=None, date_to=None, department_id=None, code=None):
    """Ventas por producto cuando la base no tiene cartas tecnicas.

    Variante gastronomica: Ventas_Detalle referencia IdProducto y el
    producto es lo vendido. Devuelve filas agregadas por fecha,
    departamento, familia y producto, o None si no aplica."""
    if _has(c, "CartasTecnicas"):
        return None
    if not all(_has(c, t) for t in ("Ventas", "Ventas_Detalle", "Productos")):
        return None
    xcols, vcols, pcols = _cols(c,"Ventas_Detalle"), _cols(c,"Ventas"), _cols(c,"Productos")
    x_ref = _col(xcols, "IdProducto", "Codigo")
    p_ref = _col(pcols, "IdProducto") if x_ref == "IdProducto" else _col(pcols, "Codigo")
    x_qty, x_price = _col(xcols,"Cantidad"), _col(xcols,"PVenta","PrecioVenta","Precio")
    if not all((x_ref, p_ref, x_qty, x_price)):
        return None
    fam_col = _col(pcols, "IdFamilia", "Familia")
    fam_join = (f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{_q(fam_col)} AS TEXT)"
                if fam_col and _has(c,"Familias") else "")
    fam_expr = "f.Familia" if fam_join else "NULL"
    dept_join = ("LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)"
                 if _has(c,"Departamentos") and _col(vcols,"Departamento") else "")
    dept_expr = "d.Departamento" if dept_join else "CAST(v.Departamento AS TEXT)"
    where = [_inventariada("v", vcols)]
    params = []
    if department_id is not None:
        where.append("CAST(v.Departamento AS INTEGER)=?"); params.append(int(department_id))
    if code is not None:
        where.append(f"CAST(x.{_q(x_ref)} AS INTEGER)=?"); params.append(int(code))
    rows = c.execute(f"""SELECT v.Fecha AS FechaRaw, {dept_expr} AS Departamento,
      CAST(v.Departamento AS INTEGER) AS DepartamentoId,
      {fam_expr} AS Familia, CAST(p.{_q(fam_col)} AS TEXT) AS FamiliaId,
      CAST(x.{_q(x_ref)} AS INTEGER) AS ProductoId,
      p.Codigo AS Codigo, p.Nombre AS Nombre,
      SUM(CAST(x.{_q(x_qty)} AS REAL)) AS Cantidad,
      SUM(CAST(x.{_q(x_qty)} AS REAL)*CAST(x.{_q(x_price)} AS REAL)) AS Importe,
      COUNT(DISTINCT x.IdVenta) AS Ventas,
      MAX(CAST(x.{_q(x_price)} AS REAL)) AS PrecioMaximo
      FROM legacy__Ventas_Detalle x
      JOIN legacy__Ventas v ON CAST(v.IdVenta AS INTEGER)=CAST(x.IdVenta AS INTEGER)
      LEFT JOIN legacy__Productos p ON CAST(p.{_q(p_ref)} AS TEXT)=CAST(x.{_q(x_ref)} AS TEXT)
      {fam_join} {dept_join}
      WHERE {' AND '.join(where)}
      GROUP BY v.Fecha, {dept_expr}, v.Departamento, {fam_expr},
        p.{_q(fam_col) if fam_col else 'Codigo'}, x.{_q(x_ref)}, p.Codigo, p.Nombre""", params).fetchall()
    out = []
    for row in rows:
        iso = _normalize_legacy_date(row["FechaRaw"])
        if not iso or not _date_in_range(iso, date_from, date_to):
            continue
        item = dict(row)
        item["Periodo"] = iso
        out.append(item)
    return out

def top_sales(c, limit=20, date_from=None, date_to=None, department_id=None, code=None):
    """Top-selling technical cards, preserving department and family dimensions."""
    product_rows = _product_sales_rows(c, date_from, date_to, department_id, code)
    if product_rows is not None:
        grouped = {}
        for row in product_rows:
            key = (row["Departamento"], row["Familia"], row["Codigo"], row["Nombre"])
            item = grouped.setdefault(key, {"Nombre": row["Nombre"], "Familia": row["Familia"],
                "Codigo": row["Codigo"], "CodigosProducto": row["ProductoId"],
                "Departamento": row["Departamento"], "Cantidad": 0.0, "Importe": 0.0,
                "Ventas": 0, "PrecioMaximo": 0.0})
            item["Cantidad"] += float(row["Cantidad"] or 0)
            item["Importe"] += float(row["Importe"] or 0)
            item["Ventas"] += int(row["Ventas"] or 0)
            item["PrecioMaximo"] = max(item["PrecioMaximo"], float(row["PrecioMaximo"] or 0))
        out = list(grouped.values())
        for item in out:
            item["PrecioPromedio"] = item["Importe"] / item["Cantidad"] if item["Cantidad"] else 0.0
        out.sort(key=lambda x: (-x["Importe"], -x["Cantidad"], str(x["Departamento"] or ""),
                                str(x["Familia"] or ""), str(x["Nombre"] or "").casefold()))
        return out[:max(1, min(int(limit), 100000))]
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
    where = [_inventariada("v", header_cols)]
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
    fecha_col = _column(header_cols, "Fecha")
    fecha_expr = f"v.{_quoted(fecha_col)}" if fecha_col else "NULL"
    sql = f"""SELECT {fecha_expr} AS FechaRaw,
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
      GROUP BY {fecha_expr},{department_expr},{family_expr},r.{_quoted(recipe_code)},r.{_quoted(recipe_name)}"""
    rows = c.execute(sql, params).fetchall()
    grouped={}
    for row in rows:
        # Fecha vacía o inválida nunca entra, haya o no filtro de fechas.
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
    if not _has(c, "CartasTecnicas"):
        # Venta directa de productos: la serie se agrupa por producto,
        # familia del producto o departamento de la venta.
        first = _normalize_legacy_date(date_from) if date_from else None
        last = _normalize_legacy_date(date_to) if date_to else None
        if date_from and not first:
            raise ValueError("La fecha inicial no tiene un formato válido.")
        if date_to and not last:
            raise ValueError("La fecha final no tiene un formato válido.")
        if first and last and first > last:
            raise ValueError("El inicio del período no puede ser posterior al final.")
        rows = _product_sales_rows(c, first, last) or []
        wanted_products = {int(x) for x in (recipe_ids or codes or [])}
        wanted_families = {str(x) for x in (family_ids or [])}
        wanted_departments = {int(x) for x in (department_ids or [])}
        grouped = {}
        for row in rows:
            if group_by == "product":
                if wanted_products and row["ProductoId"] not in wanted_products:
                    continue
                key_id, label = row["ProductoId"], f"{row['Codigo']} · {row['Nombre']}"
            elif group_by == "family":
                if wanted_families and str(row["FamiliaId"]) not in wanted_families:
                    continue
                key_id, label = row["FamiliaId"], row["Familia"] or "Sin familia"
            else:
                if wanted_departments and row["DepartamentoId"] not in wanted_departments:
                    continue
                key_id, label = row["DepartamentoId"], row["Departamento"]
            key = (row["Periodo"], str(key_id))
            item = grouped.setdefault(key, {"Periodo": row["Periodo"], "SerieId": key_id,
                                            "Serie": label, "Cantidad": 0.0})
            item["Cantidad"] += float(row["Cantidad"] or 0)
        out = sorted(grouped.values(), key=lambda x: (x["Periodo"], str(x["Serie"] or "")))
        return out[:max(1, min(int(limit), 100000))]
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

    where = [_inventariada("v", header_cols)]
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

    fecha_col = _column(header_cols, "Fecha")
    if fecha_col:
        sql = f"""SELECT v.{_quoted(fecha_col)} AS FechaRaw,
            CAST({series_key} AS TEXT) AS SerieId,
            CAST({series_label} AS TEXT) AS Serie,
            SUM(CAST(x.{_quoted(quantity_col)} AS REAL)) AS Cantidad
          {' '.join(joins)}
          WHERE {' AND '.join(where)}
          GROUP BY v.{_quoted(fecha_col)},{series_key},{series_label}"""
        rows = c.execute(sql, params).fetchall()
    else:
        rows = []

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
        names = {str(row[0]): f"{row[1]} · {row[2]}" for row in c.execute(
            f'SELECT CAST({recipe_id} AS TEXT), CAST({recipe_code} AS TEXT), CAST({recipe_name} AS TEXT) FROM legacy__CartasTecnicas')}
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
    """Detailed posted sales; optional Access dimensions degrade to blank."""
    if not _has(c,"Ventas") or not _has(c,"Ventas_Detalle"):
        return []
    vcols, xcols = _cols(c,"Ventas"), _cols(c,"Ventas_Detalle")
    v_id, v_date = _col(vcols,"IdVenta"), _col(vcols,"Fecha")
    x_id, x_qty, x_price = _col(xcols,"IdVenta"), _col(xcols,"Cantidad"), _col(xcols,"PVenta","PrecioVenta","Precio")
    x_recipe = _col(xcols,"IdCartaTecnica")
    if not all((v_id, v_date, x_id, x_qty, x_price)):
        return []
    if (product_id is not None or code is not None) and not x_recipe:
        return []
    recipe_cols = _cols(c,"CartasTecnicas")
    recipe_id, recipe_code, recipe_name = (_col(recipe_cols,"IdCartaTecnica"),
        _col(recipe_cols,"Codigo"), _col(recipe_cols,"Nombre"))
    recipe_dept = _col(recipe_cols,"Departamento","IdDpto","IdDepartamento")
    has_recipe = bool(x_recipe and recipe_id)
    header_dept = _col(vcols,"Departamento","IdDpto","IdDepartamento")
    if header_dept and has_recipe and recipe_dept:
        dept_key = f"COALESCE(NULLIF(CAST(v.{_q(header_dept)} AS TEXT),''),CAST(r.{_q(recipe_dept)} AS TEXT))"
    elif header_dept:
        dept_key = f"CAST(v.{_q(header_dept)} AS TEXT)"
    elif has_recipe and recipe_dept:
        dept_key = f"CAST(r.{_q(recipe_dept)} AS TEXT)"
    else:
        dept_key = "NULL"
    dept_cols=_cols(c,"Departamentos"); dept_id,dept_name=_col(dept_cols,"IdDpto","IdDepartamento"),_col(dept_cols,"Departamento","Nombre")
    dept_join=(f"LEFT JOIN legacy__Departamentos d ON CAST(d.{_q(dept_id)} AS TEXT)=CAST({dept_key} AS TEXT)"
               if dept_id and dept_name and dept_key != "NULL" else "")
    dept_expr=f"d.{_q(dept_name)}" if dept_join else dept_key
    family_id=_col(recipe_cols,"IdFamilia","FamiliaId","Familia")
    family_cols=_cols(c,"Familias"); family_name=_col(family_cols,"Familia","Nombre")
    family_join=""; family_expr="NULL"
    if has_recipe and family_id and _has(c,"Familias") and _col(family_cols,"IdFamilia"):
        family_join=f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.{_q(family_id)} AS TEXT)"
        family_expr=f"f.{_q(family_name)}" if family_name else f"r.{_q(family_id)}"
    elif has_recipe and _col(recipe_cols,"Familia"):
        family_expr=f"r.{_q(_col(recipe_cols,'Familia'))}"
    recipe_join=(f"LEFT JOIN legacy__CartasTecnicas r ON CAST(r.{_q(recipe_id)} AS INTEGER)=CAST(x.{_q(x_recipe)} AS INTEGER)"
                 if has_recipe else "")
    detail_cols=_cols(c,"CartasTecnicas_Detalle")
    product_codes_expr=("NULL")
    if has_recipe and _col(detail_cols,"IdCartaTecnica") and _col(detail_cols,"Codigo"):
        product_codes_expr=(f"(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) "
            f"FROM legacy__CartasTecnicas_Detalle cd WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(r.{_q(recipe_id)} AS INTEGER))")
    where=[_inventariada("v",vcols)]; params=[]
    if department_id is not None:
        if dept_key == "NULL": return []
        where.append(f"CAST({dept_key} AS INTEGER)=?"); params.append(int(department_id))
    if product_id is not None:
        where.append(f"CAST(x.{_q(x_recipe)} AS INTEGER)=?"); params.append(int(product_id))
    if code is not None:
        if not has_recipe or not recipe_code: return []
        match_sql, match_count=_exact_code_match(c,f"r.{_q(recipe_code)}",f"r.{_q(recipe_id)}")
        where.append(match_sql); params.extend([int(code)]*match_count)
    recipe_id_expr=f"r.{_q(recipe_id)}" if has_recipe else (f"x.{_q(x_recipe)}" if x_recipe else "NULL")
    recipe_code_expr=f"r.{_q(recipe_code)}" if has_recipe and recipe_code else "NULL"
    recipe_name_expr=f"r.{_q(recipe_name)}" if has_recipe and recipe_name else "''"
    sql=f"""SELECT v.{_q(v_id)} AS IdVenta,v.{_q(v_date)} AS Fecha,
      {dept_expr} AS Departamento,{family_expr} AS Familia,
      {recipe_id_expr} AS IdCartaTecnica,{recipe_code_expr} AS Codigo,
      {product_codes_expr} AS CodigosProducto,{recipe_name_expr} AS Nombre,
      x.{_q(x_qty)} AS Cantidad,x.{_q(x_price)} AS Precio,
      CAST(x.{_q(x_qty)} AS REAL)*CAST(x.{_q(x_price)} AS REAL) AS Importe
      FROM legacy__Ventas v
      JOIN legacy__Ventas_Detalle x ON CAST(x.{_q(x_id)} AS INTEGER)=CAST(v.{_q(v_id)} AS INTEGER)
      {recipe_join} {dept_join} {family_join}
      WHERE {' AND '.join(where)}
      ORDER BY v.{_q(v_date)} DESC,CAST(v.{_q(v_id)} AS INTEGER) DESC"""
    rows=[dict(row) for row in c.execute(sql,params).fetchall()]
    out=[]
    for row in rows:
        iso=_normalize_legacy_date(row.get("Fecha"))
        if not iso or not _date_in_range(iso,date_from,date_to): continue
        if year is not None and iso[:4]!=str(year): continue
        if month is not None and int(iso[5:7])!=int(month): continue
        row["Fecha"]=iso; out.append(row)
    def _code_key(value):
        try: return -int(float(value or 0))
        except (TypeError,ValueError): return 0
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

def _safe_float(value):
    """float tolerante: texto no numérico o vacío aporta 0, no explota."""
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0

def _safe_int(value):
    """int tolerante: None si el valor no es numérico."""
    try:
        return int(float(str(value).replace(",", ".")))
    except (TypeError, ValueError):
        return None

def inventory_ledger(c, code: int, department_id: int, date_from=None, date_to=None):
    code, department_id = _safe_int(code), _safe_int(department_id)
    if code is None or department_id is None:
        return []
    events=[]
    product_cost = 0.0
    try:
        _pcols=_cols(c,"Productos");_pwhere="CAST(Codigo AS INTEGER)=?" + (" OR CAST(IdProducto AS INTEGER)=?" if "IdProducto" in _pcols else "");row = c.execute(f"SELECT PCosto FROM legacy__Productos WHERE {_pwhere}", (code,code) if "IdProducto" in _pcols else (code,)).fetchone()
        if row: product_cost = _safe_float(row[0])
    except Exception:
        product_cost = 0.0
    def append(table, header_id, detail_table, detail_fk, dept_col, sign, label, cost_col="PCosto"):
        if not _has(c,table) or not _has(c,detail_table): return
        det_cols=_cols(c,detail_table)
        ref="Codigo" if "Codigo" in det_cols else ("IdProducto" if "IdProducto" in det_cols else None)
        if not ref: return
        cost_expr=f"d.{cost_col}" if cost_col in det_cols else "0"
        sql=f'''SELECT h.Fecha,h.{header_id} AS Documento,d.{ref} AS Codigo,d.Cantidad,{cost_expr} AS Costo,
          h.{dept_col} AS Departamento FROM legacy__{table} h
          JOIN legacy__{detail_table} d ON CAST(d.{detail_fk} AS INTEGER)=CAST(h.{header_id} AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
            AND CAST(d.{ref} AS INTEGER)=?'''
        try:
            found=list(c.execute(sql,(code,)))
        except Exception:
            return
        for r in found:
            if _safe_int(r["Departamento"])==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["Documento"],"Tipo":label,
                    "Cantidad":sign*_safe_float(r["Cantidad"] or 0),"Costo unitario":_safe_float(r["Costo"] or 0)})
    append("Recepciones","IdRecepcion","Recepciones_Detalle","IdRecepcion","Departamento",1,"Recepción")
    append("Salidas","IdSalida","Salidas_Detalle","IdSalida","Departamento",-1,"Salida")
    append("Mermas","IdMerma","Mermas_Detalle","IdMerma","Departamento",-1,"Merma")
    if _has(c,"Transferencias") and _has(c,"Transferencias_Detalle"):
      try:
        _tcols=_cols(c,"Transferencias_Detalle");_tref="Codigo" if "Codigo" in _tcols else "IdProducto";_tcost="d.PCosto" if "PCosto" in _tcols else "0"
        for r in c.execute(f'''SELECT h.Fecha,h.IdTransferencia,d.{_tref} AS Codigo,d.Cantidad,{_tcost} AS PCosto,h.Origen,h.Departamento
          FROM legacy__Transferencias h JOIN legacy__Transferencias_Detalle d
          ON CAST(d.IdTransferencia AS INTEGER)=CAST(h.IdTransferencia AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
            AND CAST(d.{_tref} AS INTEGER)=?''',(code,)):
            if _safe_int(r["Origen"])==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["IdTransferencia"],"Tipo":"Transferencia enviada","Cantidad":-_safe_float(r["Cantidad"] or 0),"Costo unitario":_safe_float(r["PCosto"] or 0)})
            if _safe_int(r["Departamento"])==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["IdTransferencia"],"Tipo":"Transferencia recibida","Cantidad":_safe_float(r["Cantidad"] or 0),"Costo unitario":_safe_float(r["PCosto"] or 0)})
      except Exception:
        pass
    def recipe_events(header_table, header_id, detail_table, detail_fk, code_table, dept_field, label):
        if not all(_has(c,t) for t in (header_table,detail_table,code_table)): return
        sql=f'''SELECT h.Fecha,h.{header_id} AS Documento,cc.Codigo,cc.Cantidad*dd.Cantidad AS Cantidad,
          COALESCE(NULLIF(CAST(cc.Departamento AS TEXT),''),CAST(h.Departamento AS TEXT)) AS Departamento FROM legacy__{header_table} h
          JOIN legacy__{detail_table} dd ON CAST(dd.{detail_fk} AS INTEGER)=CAST(h.{header_id} AS INTEGER)
          JOIN legacy__{code_table} cc ON CAST(cc.{detail_fk} AS INTEGER)=CAST(dd.{detail_fk} AS INTEGER)
            AND CAST(cc.IdCartaTecnica AS INTEGER)=CAST(dd.IdCartaTecnica AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí')
            AND CAST(cc.Codigo AS INTEGER)=?'''
        try:
            found=list(c.execute(sql,(code,)))
        except Exception:
            return
        for r in found:
            if _safe_int(r["Departamento"])==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["Documento"],"Tipo":label,
                    "Cantidad":-_safe_float(r["Cantidad"] or 0),"Costo unitario":product_cost})
    recipe_events("Ventas","IdVenta","Ventas_Detalle","IdVenta","Ventas_Detalle_Codigos","Departamento","Venta")
    recipe_events("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","IdCuentaCasa","CuentasCasa_Detalle_Codigos","Departamento","Cuenta casa")
    recipe_events("MermasCT","IdMermaCT","MermasCT_Detalle","IdMermaCT","MermasCT_Detalle_Codigos","Departamento","Merma carta técnica")
    # Venta directa / documentos por producto: sin tablas _Codigos ni cartas.
    append("Ventas","IdVenta","Ventas_Detalle","IdVenta","Departamento",-1,"Venta",cost_col="PVenta")
    append("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","IdCuentaCasa","Departamento",-1,"Cuenta casa",cost_col="PVenta")
    append("MermasCT","IdMermaCT","MermasCT_Detalle","IdMermaCT","Departamento",-1,"Merma carta técnica",cost_col="PVenta")
    if _has(c,"Elaboraciones_Hechas") and _has(c,"Elaboraciones_Hechas_Detalle"):
      try:
        _ecols=_cols(c,"Elaboraciones_Hechas_Detalle");_eref="Codigo" if "Codigo" in _ecols else "IdProducto"
        for r in c.execute(f'''SELECT h.Fecha,h.IdEH,d.{_eref} AS Codigo,d.Cantidad,d.Departamento
          FROM legacy__Elaboraciones_Hechas h JOIN legacy__Elaboraciones_Hechas_Detalle d
          ON CAST(d.IdEH AS INTEGER)=CAST(h.IdEH AS INTEGER)
          WHERE lower(trim(COALESCE(h.Inventariada,''))) IN ('true','1','-1','yes','si','sí') AND CAST(d.{_eref} AS INTEGER)=?''',(code,)):
            if _safe_int(r["Departamento"])==department_id:
                events.append({"Fecha":r["Fecha"],"Documento":r["IdEH"],"Tipo":"Consumo elaboración","Cantidad":-_safe_float(r["Cantidad"] or 0),"Costo unitario":product_cost})
      except Exception:
        pass
    if _has(c,"Elaboraciones_Hechas"):
      try:
        for r in c.execute('''SELECT Fecha,IdEH,Cantidad FROM legacy__Elaboraciones_Hechas
          WHERE lower(trim(COALESCE(Inventariada,''))) IN ('true','1','-1','yes','si','sí') AND CAST(Codigo AS INTEGER)=? AND CAST(Departamento AS INTEGER)=?''',(code,department_id)):
            events.append({"Fecha":r["Fecha"],"Documento":r["IdEH"],"Tipo":"Producto elaborado","Cantidad":_safe_float(r["Cantidad"] or 0),"Costo unitario":product_cost})
      except Exception:
        pass
    for e in events: e["Fecha"]=_normalize_legacy_date(e["Fecha"]) or e["Fecha"]
    events.sort(key=lambda e:(str(e["Fecha"] or ""),_safe_int(e["Documento"]) or 0,e["Tipo"]))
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
            f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{'IdFamilia' if 'IdFamilia' in _cols(c,'Productos') else 'Familia'} AS TEXT) "
            f"WHERE CAST(p.Codigo AS INTEGER)=?{' OR CAST(p.IdProducto AS INTEGER)=?' if 'IdProducto' in _cols(c,'Productos') else '' }", (code,code) if "IdProducto" in _cols(c,"Productos") else (code,)).fetchone()
        if row:
            product_name, family_name = row[0] or "", row[1] or ""
    except Exception:
        pass
    try:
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
    try:
        stock_rows = [r for r in calculate_stock(c) if r.get("active")]
    except Exception:
        stock_rows = []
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
        quoted_table = '"legacy__' + table.replace('"', '""') + '"'
        try:
            if date_col:
                rows = c.execute(f'SELECT {_q(date_col)} AS FechaMovimiento FROM {quoted_table}').fetchall()
                today_count = sum(1 for r in rows if _normalize_legacy_date(r["FechaMovimiento"]) == day)
                total_count = len(rows)
            else:
                today_count = 0
                total_count = int(c.execute(f'SELECT COUNT(*) FROM {quoted_table}').fetchone()[0])
        except Exception:
            today_count = total_count = 0
        movements[label] = {"today": today_count, "total": total_count}

    # Salidas de hoy con la misma lógica del reporte salidas-periodo.
    outputs = []
    try:
        outputs = [
            {"FechaRaw": day, "Documentos": r["Documentos"], "Valor": r["Valor"], "Unidades": r["Unidades"]}
            for r in outputs_period(c, date_from=day, date_to=day)
        ]
    except Exception:
        outputs = []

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
    fingerprint_source = {k: v for k, v in result.items() if k not in {"generated_at", "date"}}
    result["fingerprint"] = hashlib.sha256(
        json.dumps(fingerprint_source, sort_keys=True, default=str).encode()
    ).hexdigest()
    return result
