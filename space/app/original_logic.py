"""Business calculations ported from the original Access saved queries.

The stock formula follows ConsultaExistencias_Calculo and its component queries
extracted from data.CAB. All quantities are calculated from inventory-posted
transactions only (Inventariada=True), matching the original system.
"""
from __future__ import annotations
import unicodedata
from typing import Any

# --- Búsqueda de texto sin acentos (general) -------------------------------
# SQLite lower()/LIKE solo pliegan ASCII: 'cafe' y 'café' no encontraban
# 'CAFÉ', y %/_ del token actuaban como comodines. La búsqueda usa GLOB
# con clases de caracteres: cada letra del token se expande a su grupo
# sin acento (a = aAáÁàÀäÄ...), así cafe/café/CAFÉ coinciden entre sí,
# mientras que %, _ y el resto de signos son literales. GLOB evita
# anidar decenas de replace(), que desbordan el parser de SQLite.
_SEARCH_ACCENT_GROUPS = {
    "a": "áàäâãåāăą", "e": "éèëêēĕėęě", "i": "íìïîīĭįı",
    "o": "óòöôõøōŏő", "u": "úùüûūŭůűų", "y": "ýÿŷ",
    "n": "ñńņň", "c": "çćĉċč", "s": "śŝşš", "z": "źżž",
    "r": "ŕř", "l": "ĺļľł", "d": "ďđ", "g": "ĝğġģ",
    "h": "ĥħ", "j": "ĵ", "t": "ţťŧ",
}
_SEARCH_ACCENTS = {
    char: base
    for base, chars in _SEARCH_ACCENT_GROUPS.items()
    for char in chars
}
# Ligaduras sin base de una letra: se buscan como sí mismas (ambas cajas).
_SEARCH_LIGATURES = {"æ": "Æ", "œ": "Œ", "ß": "ẞ", "þ": "Þ"}

def search_norm_text(value: Any) -> str:
    """Minúsculas sin acentos, para comparar texto buscado en Python."""
    decomposed = unicodedata.normalize("NFKD", str(value or ""))
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return "".join(_SEARCH_ACCENTS.get(ch, ch) for ch in plain.casefold())

def _search_char_class(char: str) -> str:
    base = _SEARCH_ACCENTS.get(char, char if char in _SEARCH_ACCENT_GROUPS else None)
    if base is not None:
        variants = {base, base.upper()}
        for accented in _SEARCH_ACCENT_GROUPS[base]:
            variants.add(accented)
            upper = accented.upper()
            if len(upper) == 1:
                variants.add(upper)
        if base == "i":
            variants.add("İ")
        return "[" + "".join(sorted(variants)) + "]"
    if char in _SEARCH_LIGATURES:
        return "[" + char + _SEARCH_LIGATURES[char] + "]"
    if char.isalpha():
        return "[" + char.lower() + char.upper() + "]"
    if char in "*?[":
        return "[" + char + "]"
    return char

def glob_contains_pattern(token: Any) -> str:
    """Patrón GLOB '*token*' sin acentos ni comodines del usuario."""
    decomposed = unicodedata.normalize("NFKD", str(token or ""))
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return "*" + "".join(_search_char_class(ch) for ch in plain.casefold()) + "*"

def sql_search_text_expr(expr: str) -> str:
    """Texto de una columna listo para comparar con GLOB."""
    return f"COALESCE(CAST(({expr}) AS TEXT),'')"

def _table(c, name: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", ("legacy__"+name,)).fetchone() is not None

def _cols(c, name: str) -> set[str]:
    if not _table(c, name):
        return set()
    return {row[1] for row in c.execute(f'PRAGMA table_info("legacy__{name}")')}

def _num(value: Any) -> float:
    try:
        return float(str(value).replace("$","").replace(",","").strip())
    except (TypeError, ValueError):
        return 0.0

def _true(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "-1", "yes", "si", "sí"}

def _sum(c, sql: str) -> dict[tuple[int,int], float]:
    result = {}
    for row in c.execute(sql):
        key = (int(_num(row[0])), int(_num(row[1])))
        result[key] = _num(row[2])
    return result

def _sum_or_empty(c, sql: str) -> dict[tuple[int,int], float]:
    try:
        return _sum(c, sql)
    except Exception:
        return {}

def _pick(c, table: str, *candidates: str) -> str | None:
    cols=_cols(c,table)
    return next((x for x in candidates if x in cols), None)

def _posted(table_alias: str) -> str:
    return f"lower(CAST({table_alias}.Inventariada AS TEXT)) IN ('true','1','-1','yes','si','sí')"

def _product_aliases(c) -> dict[int, str]:
    # Search aliases per product code: names of the technical cards
    # (presentations) that contain the product, e.g. product
    # 'AGUA 500 ML SUELTA' is also found as '... BLISTER'.
    if not (_table(c, "CartasTecnicas") and _table(c, "CartasTecnicas_Detalle")):
        return {}
    aliases: dict[int, list[str]] = {}
    try:
        rows = c.execute(
            "SELECT d.Codigo, r.Nombre FROM legacy__CartasTecnicas_Detalle d "
            "JOIN legacy__CartasTecnicas r "
            "ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(d.IdCartaTecnica AS INTEGER)")
        for code, name in rows:
            if name:
                key = int(_num(code))
                aliases.setdefault(key, [])
                if str(name) not in aliases[key]:
                    aliases[key].append(str(name))
    except Exception:
        return {}
    return {code: " ".join(names) for code, names in aliases.items()}

def calculate_stock(c, department: int | None = None, code: int | None = None) -> list[dict[str, Any]]:
    required = ["Departamentos","Productos","UM","Familias"]
    if not all(_table(c, t) for t in required):
        return []
    # Variante gastronomica: detalles referencian IdProducto en vez de Codigo.
    def pc(table):
        return _pick(c, table, "Codigo", "IdProducto") or "Codigo"
    receipts = _sum_or_empty(c, f'''SELECT r.Departamento,d.{pc("Recepciones_Detalle")},SUM(CAST(d.Cantidad AS REAL))
      FROM legacy__Recepciones r JOIN legacy__Recepciones_Detalle d ON d.IdRecepcion=r.IdRecepcion
      WHERE {_posted("r")} GROUP BY r.Departamento,d.{pc("Recepciones_Detalle")}''') if _table(c,"Recepciones") else {}
    transfer_out = _sum_or_empty(c, f'''SELECT t.Origen,d.{pc("Transferencias_Detalle")},SUM(CAST(d.Cantidad AS REAL))
      FROM legacy__Transferencias t JOIN legacy__Transferencias_Detalle d ON d.IdTransferencia=t.IdTransferencia
      WHERE {_posted("t")} GROUP BY t.Origen,d.{pc("Transferencias_Detalle")}''') if _table(c,"Transferencias") else {}
    transfer_in = _sum_or_empty(c, f'''SELECT t.Departamento,d.{pc("Transferencias_Detalle")},SUM(CAST(d.Cantidad AS REAL))
      FROM legacy__Transferencias t JOIN legacy__Transferencias_Detalle d ON d.IdTransferencia=t.IdTransferencia
      WHERE {_posted("t")} GROUP BY t.Departamento,d.{pc("Transferencias_Detalle")}''') if _table(c,"Transferencias") else {}
    waste = _sum_or_empty(c, f'''SELECT m.Departamento,d.{pc("Mermas_Detalle")},SUM(CAST(d.Cantidad AS REAL))
      FROM legacy__Mermas m JOIN legacy__Mermas_Detalle d ON d.IdMerma=m.IdMerma
      WHERE {_posted("m")} GROUP BY m.Departamento,d.{pc("Mermas_Detalle")}''') if _table(c,"Mermas") else {}
    if _table(c,"Ventas_Detalle_Codigos"):
        sales = _sum_or_empty(c, f'''SELECT x.Departamento,x.Codigo,
          SUM(CAST(vd.Cantidad AS REAL)*CAST(x.Cantidad AS REAL))
          FROM legacy__Ventas v
          JOIN legacy__Ventas_Detalle vd ON vd.IdVenta=v.IdVenta
          JOIN legacy__Ventas_Detalle_Codigos x ON x.IdVenta=vd.IdVenta AND x.IdCartaTecnica=vd.IdCartaTecnica
          WHERE {_posted("v")} GROUP BY x.Departamento,x.Codigo''') if _table(c,"Ventas") else {}
    else:
        # Venta directa de productos (sin cartas tecnicas)
        sales = _sum_or_empty(c, f'''SELECT v.Departamento,vd.{pc("Ventas_Detalle")},
          SUM(CAST(vd.Cantidad AS REAL))
          FROM legacy__Ventas v JOIN legacy__Ventas_Detalle vd ON vd.IdVenta=v.IdVenta
          WHERE {_posted("v")} GROUP BY v.Departamento,vd.{pc("Ventas_Detalle")}''') if _table(c,"Ventas") else {}
    waste_recipe = _sum_or_empty(c, f'''SELECT x.Departamento,x.Codigo,
      SUM(CAST(md.Cantidad AS REAL)*CAST(x.Cantidad AS REAL))
      FROM legacy__MermasCT m
      JOIN legacy__MermasCT_Detalle md ON md.IdMermaCT=m.IdMermaCT
      JOIN legacy__MermasCT_Detalle_Codigos x ON x.IdMermaCT=md.IdMermaCT AND x.IdCartaTecnica=md.IdCartaTecnica
      WHERE {_posted("m")} GROUP BY x.Departamento,x.Codigo''') if _table(c,"MermasCT") else {}
    house = _sum_or_empty(c, f'''SELECT x.Departamento,x.Codigo,
      SUM(CAST(d.Cantidad AS REAL)*CAST(x.Cantidad AS REAL))
      FROM legacy__CuentasCasa h
      JOIN legacy__CuentasCasa_Detalle d ON d.IdCuentaCasa=h.IdCuentaCasa
      JOIN legacy__CuentasCasa_Detalle_Codigos x ON x.IdCuentaCasa=d.IdCuentaCasa AND x.IdCartaTecnica=d.IdCartaTecnica
      WHERE {_posted("h")} GROUP BY x.Departamento,x.Codigo''') if _table(c,"CuentasCasa") else {}
    made = _sum_or_empty(c, f'''SELECT h.Departamento,h.{pc("Elaboraciones_Hechas")},SUM(CAST(h.Cantidad AS REAL))
      FROM legacy__Elaboraciones_Hechas h WHERE {_posted("h")} GROUP BY h.Departamento,h.{pc("Elaboraciones_Hechas")}''') if _table(c,"Elaboraciones_Hechas") else {}
    used = _sum_or_empty(c, f'''SELECT d.Departamento,d.{pc("Elaboraciones_Hechas_Detalle")},
      SUM(CAST(h.Cantidad AS REAL)*CAST(d.Cantidad AS REAL))
      FROM legacy__Elaboraciones_Hechas h
      JOIN legacy__Elaboraciones_Hechas_Detalle d ON d.IdEH=h.IdEH
      WHERE {_posted("h")} GROUP BY d.Departamento,d.{pc("Elaboraciones_Hechas_Detalle")}''') if _table(c,"Elaboraciones_Hechas") else {}
    exits = _sum_or_empty(c, f'''SELECT h.Departamento,d.{pc("Salidas_Detalle")},SUM(CAST(d.Cantidad AS REAL))
      FROM legacy__Salidas h JOIN legacy__Salidas_Detalle d ON d.IdSalida=h.IdSalida
      WHERE {_posted("h")} GROUP BY h.Departamento,d.{pc("Salidas_Detalle")}''') if _table(c,"Salidas") else {}
    # Weighted acquisition cost from PreciosPonderados.
    weighted = {}
    if _table(c,"Recepciones"):
        try:
            for row in c.execute(f'''SELECT d.{pc("Recepciones_Detalle")},
              SUM(CAST(d.PCosto AS REAL)*CAST(d.Cantidad AS REAL))/NULLIF(SUM(CAST(d.Cantidad AS REAL)),0)
              FROM legacy__Recepciones h JOIN legacy__Recepciones_Detalle d ON d.IdRecepcion=h.IdRecepcion
              WHERE {_posted("h")} GROUP BY d.{pc("Recepciones_Detalle")}'''):
                weighted[int(_num(row[0]))] = _num(row[1])
        except Exception:
            weighted = {}

    aliases = _product_aliases(c)
    result = []
    # Bases Access de otra variante pueden no traer IdFamilia en Productos
    # (p. ej. salva gastronomica): familia queda vacia, no error 500.
    _fam_col = _pick(c, "Productos", "IdFamilia", "Familia")
    fam_expr = f"p.{_fam_col}" if _fam_col else "NULL"
    fam_join = (f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{_fam_col} AS TEXT)"
                if _fam_col and _table(c, "Familias") else
                "LEFT JOIN (SELECT NULL AS IdFamilia, NULL AS Familia) f ON 1=0")
    _um_col = _pick(c, "Productos", "UM", "IdUM") or "UM"
    sql = f'''SELECT p.Codigo,p.Nombre,p.{_um_col} AS UM,p.PCosto,p.StockMin,p.Activo,{fam_expr} AS IdFamilia,
                    d.IdDpto,d.Departamento,u.UM AS Unidad,f.Familia
             FROM legacy__Productos p
             CROSS JOIN legacy__Departamentos d
             LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.{_um_col} AS TEXT)
             {fam_join}
             ORDER BY CAST(d.IdDpto AS INTEGER),CAST(p.Codigo AS INTEGER)'''
    for row in c.execute(sql):
        product_code = int(_num(row["Codigo"]))
        dept_id = int(_num(row["IdDpto"]))
        if department is not None and dept_id != int(department):
            continue
        if code is not None and product_code != int(code):
            continue
        key = (dept_id, product_code)
        saldo = (receipts.get(key,0.0) - transfer_out.get(key,0.0) - waste.get(key,0.0)
                 - sales.get(key,0.0) + transfer_in.get(key,0.0) - waste_recipe.get(key,0.0)
                 - house.get(key,0.0) + made.get(key,0.0) - used.get(key,0.0) - exits.get(key,0.0))
        active = _true(row["Activo"])
        cost = weighted.get(product_code, _num(row["PCosto"]))
        result.append({
            "department_id":dept_id, "department":row["Departamento"],
            "code":product_code, "name":row["Nombre"], "unit_id":row["UM"],
            "unit":row["Unidad"], "family_id":row["IdFamilia"], "family":row["Familia"],
            "stock":round(saldo,4), "stock_min":_num(row["StockMin"]), "active":active,
            "unit_cost":round(cost,4), "stock_value":round(saldo*cost,2),
            "aliases":aliases.get(product_code, ""),
        })
    return result

def list_original_products(c) -> list[dict[str, Any]]:
    if not _table(c,"Productos"):
        return []
    aliases = _product_aliases(c)
    stock = calculate_stock(c)
    stock_by_code = {}
    value_by_code = {}
    departments_by_code = {}
    for item in stock:
        stock_by_code[item["code"]] = stock_by_code.get(item["code"],0.0)+item["stock"]
        value_by_code[item["code"]] = value_by_code.get(item["code"],0.0)+item.get("stock_value",0.0)
        departments_by_code.setdefault(item["code"], []).append(
            {"department": item["department"], "stock": round(item["stock"],4)})
    rows = []
    _fam_col = _pick(c, "Productos", "IdFamilia", "Familia")
    _um_col = _pick(c, "Productos", "UM", "IdUM") or "UM"
    fam_join = (f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{_fam_col} AS TEXT)"
                if _fam_col and _table(c, "Familias") else
                "LEFT JOIN (SELECT NULL AS Familia) f ON 1=0")
    for r in c.execute(f'''SELECT p.*,f.Familia AS FamiliaNombre,u.UM AS Unidad
      FROM legacy__Productos p
      {fam_join}
      LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.{_um_col} AS TEXT)
      ORDER BY CAST(p.Codigo AS INTEGER)'''):
        code=int(_num(r["Codigo"]))
        item=dict(r)  # retain every field present in the original Access Productos table
        item.update({"code":code,"name":r["Nombre"],"unit_id":r[_um_col],"unit":r["Unidad"],
                     "family_id":(r[_fam_col] if _fam_col else None),"family":r["FamiliaNombre"],"unit_cost":_num(r["PCosto"]),
                     "stock_min":_num(r["StockMin"]),"active":_true(r["Activo"]),
                     "stock_total":round(stock_by_code.get(code,0.0),6),"stock_value":round(value_by_code.get(code,0.0),2),"sale_price": next((_num(r[k]) for k in ("PVenta","PrecioVenta","Precio") if k in r.keys() and r[k] not in (None,"")), None),
                     "department_stock":departments_by_code.get(code, []),
                     "departments":" · ".join(
                         f"{d['department']}: {d['stock']:g}"
                         for d in departments_by_code.get(code, [])),
                     "aliases":aliases.get(code, "")})
        rows.append(item)
    return rows

# redeploy 20261226 productos sin IdFamilia v2 test corporativa 0.3.3
