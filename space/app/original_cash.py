"""Read-only, schema-discovered cash reconciliation for OptimaVentas databases."""
from __future__ import annotations

from collections import defaultdict
import math
import re
from .schema_adapter import inspect_business_schema, resolve_column, quote_identifier


def _rows(c, entity: dict | None, date_from: str | None, date_to: str | None) -> tuple[list[dict], bool]:
    if not entity:
        return [], False
    table = quote_identifier(entity["table"])
    date_col = resolve_column(entity, "date")
    where, params = [], []
    if date_col and date_from:
        where.append("substr(CAST(" + quote_identifier(date_col) + " AS TEXT),1,10)>=?")
        params.append(str(date_from))
    if date_col and date_to:
        where.append("substr(CAST(" + quote_identifier(date_col) + " AS TEXT),1,10)<=?")
        params.append(str(date_to))
    sql = "SELECT * FROM " + table
    if where:
        sql += " WHERE " + " AND ".join(where)
    if date_col:
        sql += " ORDER BY CAST(" + quote_identifier(date_col) + " AS TEXT)"
    return [dict(row) for row in c.execute(sql, params)], bool(date_col or not (date_from or date_to))


def _amount(row: dict, column: str | None) -> float:
    if not column:
        return 0.0
    try:
        return float(str(row.get(column) or 0).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def _related_details(c, sales: list[dict], sales_entity: dict | None, details_entity: dict | None):
    sale_id_col = resolve_column(sales_entity, "sale_id")
    detail_sale_id_col = resolve_column(details_entity, "sale_id")
    if not (sales_entity and details_entity and sale_id_col and detail_sale_id_col):
        return [], False
    sale_ids = list(dict.fromkeys(str(row[sale_id_col]) for row in sales if row.get(sale_id_col) is not None))
    if not sale_ids:
        return [], True
    placeholders = ",".join("?" for _ in sale_ids)
    sql = ("SELECT * FROM " + quote_identifier(details_entity["table"]) + " WHERE CAST(" +
           quote_identifier(detail_sale_id_col) + " AS TEXT) IN (" + placeholders + ")")
    return [dict(row) for row in c.execute(sql, tuple(sale_ids))], True


def _cash_product_breakdown(c, sales, sales_entity, details_entity, recipes_entity):
    """Build voucher/product detail from discovered POS and recipe relations."""
    details, relation = _related_details(c, sales, sales_entity, details_entity)
    if not relation:
        return [], [], details, False
    sale_key = resolve_column(sales_entity, "sale_id")
    detail_sale_key = resolve_column(details_entity, "sale_id")
    code_key = resolve_column(details_entity, "product_code")
    qty_key = resolve_column(details_entity, "quantity")
    price_key = resolve_column(details_entity, "unit_price")
    recipe_code = resolve_column(recipes_entity, "product_code")
    recipe_name = resolve_column(recipes_entity, "product_name")
    recipe_names = {}
    if recipes_entity and recipe_code and recipe_name:
        for row in c.execute("SELECT " + quote_identifier(recipe_code) + ", " +
                              quote_identifier(recipe_name) + " FROM " + quote_identifier(recipes_entity["table"])):
            recipe_names[str(row[0])] = row[1]
    sales_by_id = {str(row.get(sale_key)): row for row in sales if sale_key and row.get(sale_key) is not None}
    vouchers = []
    totals = defaultdict(lambda: {"code": None, "name": None, "quantity": 0.0, "amount": 0.0})
    for line in details:
        sid = str(line.get(detail_sale_key)) if detail_sale_key else ""
        header = sales_by_id.get(sid, {})
        code = line.get(code_key) if code_key else None
        qty = _amount(line, qty_key)
        price = _amount(line, price_key)
        amount = round(qty * price, 2)
        name = recipe_names.get(str(code), "")
        vouchers.append({
            "sale_id": header.get(sale_key) if sale_key else sid,
            "date": header.get(resolve_column(sales_entity, "date")) if sales_entity else None,
            "code": code, "name": name, "quantity": qty, "unit_price": price, "amount": amount,
        })
        key = str(code) if code is not None else "(sin código)"
        item = totals[key]
        item["code"], item["name"] = code, name
        item["quantity"] += qty
        item["amount"] += amount
    product_totals = sorted(
        [{**v, "quantity": round(v["quantity"], 4), "amount": round(v["amount"], 2)}
         for v in totals.values()],
        key=lambda x: str(x["name"] or x["code"] or "")
    )
    return vouchers, product_totals, details, True


def cash_register_reconciliation(c, date_from: str | None = None, date_to: str | None = None) -> dict:
    """Reconcile POS totals, transfer-only vouchers, voucher lines and returns.

    All table/column names and record identifiers are discovered from the active
    database. This function is read-only; cash count persistence is handled separately.
    """
    schema = inspect_business_schema(c)
    entities = schema["entities"]
    sales_entity = entities.get("pos_sales")
    returns_entity = entities.get("pos_returns")
    details_entity = entities.get("pos_lines")
    recipes_entity = entities.get("recipes")
    sales, sales_period_applied = _rows(c, sales_entity, date_from, date_to)
    returns, returns_period_applied = _rows(c, returns_entity, date_from, date_to)
    cash_count_entity = entities.get("cash_count")
    cash_count_rows, cash_count_period_applied = _rows(c, cash_count_entity, date_from, date_to)

    cash_col = resolve_column(sales_entity, "cash")
    transfer_col = resolve_column(sales_entity, "transfer")
    return_cash_col = resolve_column(returns_entity, "cash")
    return_transfer_col = resolve_column(returns_entity, "transfer")
    sales_cash = sum(_amount(row, cash_col) for row in sales)
    sales_transfer = sum(_amount(row, transfer_col) for row in sales)
    return_cash = sum(_amount(row, return_cash_col) for row in returns)
    return_transfer = sum(_amount(row, return_transfer_col) for row in returns)

    voucher_rows, product_totals, detail_rows, detail_relation_available = _cash_product_breakdown(
        c, sales, sales_entity, details_entity, recipes_entity
    )
    original_detail_gross = round(sum(float(row.get("amount") or 0) for row in voucher_rows), 2)
    payment_gross = round(sales_cash + sales_transfer, 2)
    cash_count_columns = list((cash_count_entity or {}).get("columns", {}).values())
    denomination_columns = []
    for column in cash_count_columns:
        match = re.fullmatch(r"B(\d+)CUP", column, flags=re.IGNORECASE)
        if match:
            denomination_columns.append((column, int(match.group(1))))
    usd_quantity_col = next((x for x in cash_count_columns if x.casefold() in {"usdcantidad", "usdquantity"}), None)
    exchange_rate_col = next((x for x in cash_count_columns if x.casefold() in {"tc", "tipocambio", "exchangerate"}), None)
    cash_count_summary = []
    for row in cash_count_rows:
        cup_total = sum(_amount(row, column) * denomination for column, denomination in denomination_columns)
        usd_quantity = _amount(row, usd_quantity_col)
        exchange_rate = _amount(row, exchange_rate_col)
        cash_count_summary.append({
            "record": row.get(resolve_column(cash_count_entity, "sale_id")),
            "cup_total": round(cup_total, 2),
            "usd_quantity": round(usd_quantity, 2),
            "exchange_rate": round(exchange_rate, 4),
            "usd_equivalent": round(usd_quantity * exchange_rate, 2),
            "counted_total": round(cup_total + usd_quantity * exchange_rate, 2),
            "denominations": {column: row.get(column) for column, _ in denomination_columns},
            "source": row,
        })
    transfer_rows = [
        {"sale_id": row.get(resolve_column(sales_entity, "sale_id")),
         "date": row.get(resolve_column(sales_entity, "date")),
         "cash": round(_amount(row, cash_col), 2),
         "transfer": round(_amount(row, transfer_col), 2),
         "total": round(_amount(row, cash_col) + _amount(row, transfer_col), 2)}
        for row in sales if _amount(row, transfer_col) > 0
    ]

    missing = []
    for label, entity, fields in (
        ("ventas POS", sales_entity, ("cash", "transfer", "sale_id")),
        ("devoluciones POS", returns_entity, ("cash", "transfer")),
        ("detalle POS", details_entity, ("sale_id", "product_code", "quantity", "unit_price")),
        ("cartas técnicas", recipes_entity, ("product_code", "product_name")),
    ):
        if entity is None:
            missing.append(label + ": tabla no identificada")
            continue
        for field in fields:
            if resolve_column(entity, field) is None:
                missing.append(label + ": campo " + field + " no identificado")

    return {
        "period": {"from": date_from, "to": date_to},
        "period_filter_applied": {"sales": sales_period_applied, "returns": returns_period_applied},
        "source": {
            "sales_table": sales_entity["table"] if sales_entity else None,
            "returns_table": returns_entity["table"] if returns_entity else None,
            "details_table": details_entity["table"] if details_entity else None,
            "recipes_table": recipes_entity["table"] if recipes_entity else None,
            "schema_capabilities": schema["capabilities"],
        },
        "counts": {
            "sales": len(sales), "returns": len(returns), "detail_lines": len(detail_rows),
            "transfer_vouchers": len(transfer_rows), "voucher_lines": len(voucher_rows),
            "cash_count_records": len(cash_count_rows),
        },
        "sales": {"cash": round(sales_cash, 2), "transfer": round(sales_transfer, 2),
                  "gross": payment_gross, "original_detail_gross": original_detail_gross,
                  "payment_gross": payment_gross,
                  "detail_payment_difference": round(original_detail_gross - payment_gross, 2)},
        "returns": {"cash": round(return_cash, 2), "transfer": round(return_transfer, 2),
                    "total": round(return_cash + return_transfer, 2)},
        "net": {"cash": round(sales_cash - return_cash, 2),
                "transfer": round(sales_transfer - return_transfer, 2),
                "total": round(sales_cash + sales_transfer - return_cash - return_transfer, 2)},
        "sales_rows": sales, "return_rows": returns, "detail_rows": detail_rows,
        "transfer_rows": transfer_rows, "voucher_rows": voucher_rows,
        "product_totals": product_totals,
        "cash_count": {"available": bool(cash_count_entity), "period_filter_applied": cash_count_period_applied,
                       "denominations_detected": [x[0] for x in denomination_columns],
                       "records": cash_count_summary,
                       "warning": None if cash_count_entity else "La base no contiene una tabla de arqueo identificable."},
        "inventory_reconciliation": _cash_inventory_reconciliation(c, schema, detail_rows),
        "schema_warnings": missing,
    }

def save_cash_count(c, denominations: dict, usd_quantity: float, exchange_rate: float) -> dict:
    """Persist the original ArqueoCUP denomination count using the detected CAB schema.

    The legacy application stores its single current reconciliation under IdVenta=0.
    Never create a substitute table or guess a different key when the CAB schema differs.
    """
    schema = inspect_business_schema(c)
    entity = schema["entities"].get("cash_count")
    if not entity:
        raise ValueError("Esta base no contiene una tabla de arqueo identificable.")
    columns = entity.get("columns") or {}
    normalized = {re.sub(r"[^a-z0-9]", "", str(k).casefold()): v for k, v in columns.items()}
    id_col = normalized.get("idventa") or normalized.get("id")
    if not id_col:
        raise ValueError("La tabla de arqueo no contiene una clave IdVenta/Id reconocible; no se guardó ningún dato.")

    try:
        usd, rate = float(usd_quantity or 0), float(exchange_rate or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError("La cantidad USD y la tasa deben ser numéricas.") from exc
    if not math.isfinite(usd) or not math.isfinite(rate):
        raise ValueError("La cantidad USD y la tasa deben ser valores numéricos finitos.")
    if usd < 0 or rate < 0:
        raise ValueError("La cantidad USD y la tasa no pueden ser negativas.")

    denomination_columns = {
        key: actual for key, actual in normalized.items()
        if re.fullmatch(r"b\d+cup", key)
    }
    if not denomination_columns:
        raise ValueError("La tabla no contiene columnas CUP de arqueo reconocibles.")
    values = {actual: 0 for actual in denomination_columns.values()}
    for denomination, raw in (denominations or {}).items():
        key = re.sub(r"[^a-z0-9]", "", str(denomination).casefold())
        actual = denomination_columns.get(key)
        if not actual:
            raise ValueError("La denominación " + str(denomination) + " no existe en la tabla de arqueo.")
        try:
            numeric = float(raw or 0)
        except (TypeError, ValueError) as exc:
            raise ValueError("Las cantidades de billetes y monedas deben ser enteros no negativos.") from exc
        if not numeric.is_integer() or numeric < 0:
            raise ValueError("Las cantidades de billetes y monedas deben ser enteros no negativos.")
        values[actual] = int(numeric)

    usd_col = normalized.get("usdcantidad") or normalized.get("usdquantity")
    rate_col = normalized.get("tc") or normalized.get("tipocambio") or normalized.get("exchangerate")
    if usd_col:
        values[usd_col] = usd
    if rate_col:
        values[rate_col] = rate

    table = quote_identifier(entity["table"])
    key_col = quote_identifier(id_col)
    exists = c.execute("SELECT 1 FROM " + table + " WHERE CAST(" + key_col + " AS TEXT)=?", ("0",)).fetchone()
    if exists:
        assignments = ", ".join(quote_identifier(k) + "=?" for k in values)
        c.execute("UPDATE " + table + " SET " + assignments + " WHERE CAST(" + key_col + " AS TEXT)=?",
                  tuple(values.values()) + ("0",))
    else:
        insert_values = {id_col: 0, **values}
        names = ", ".join(quote_identifier(k) for k in insert_values)
        placeholders = ", ".join("?" for _ in insert_values)
        c.execute("INSERT INTO " + table + " (" + names + ") VALUES (" + placeholders + ")",
                  tuple(insert_values.values()))
    cup_total = sum(int(re.search(r"(\d+)", key).group(1)) * value
                    for key, value in ((k, values[v]) for k, v in denomination_columns.items()))
    return {"saved": True, "record": 0, "cup_total": round(cup_total, 2),
            "usd_quantity": round(usd, 2), "exchange_rate": round(rate, 4),
            "usd_equivalent": round(usd * rate, 2)}

def _cash_inventory_reconciliation(c, schema, pos_details):
    """Reproduce CuadreCaja_Inventario: department 2 stock less all positive POS quantities."""
    from .original_logic import calculate_stock
    entities = schema["entities"]
    detail_entity = entities.get("pos_lines")
    sales_entity = entities.get("pos_sales")
    recipe_entity = entities.get("recipes")
    if not (detail_entity and sales_entity):
        return {"available": False, "reason": "El inventario original exige POS y POS_Detalle relacionados por IdVenta."}
    code_col = resolve_column(detail_entity, "product_code")
    qty_col = resolve_column(detail_entity, "quantity")
    detail_sale_id = resolve_column(detail_entity, "sale_id")
    sales_sale_id = resolve_column(sales_entity, "sale_id")
    if not (code_col and qty_col and detail_sale_id and sales_sale_id):
        return {"available": False, "reason": "Faltan Código, Cantidad o la relación IdVenta entre POS y POS_Detalle."}
    try:
        stock_rows = calculate_stock(c, department=2)
    except Exception as exc:
        return {"available": False, "reason": "No se pudo calcular la existencia original del departamento 2: " + str(exc)}
    if not stock_rows:
        return {"available": False, "reason": "La consulta original de existencias no devolvió filas para el departamento 2."}
    recipe_code = resolve_column(recipe_entity, "product_code")
    recipe_name = resolve_column(recipe_entity, "product_name")
    names = {}
    if recipe_entity and recipe_code and recipe_name:
        for row in c.execute("SELECT " + quote_identifier(recipe_code) + ", " +
                             quote_identifier(recipe_name) + " FROM " + quote_identifier(recipe_entity["table"])):
            names[str(row[0])] = row[1]
    sold = defaultdict(float)
    detail_table, sales_table = quote_identifier(detail_entity["table"]), quote_identifier(sales_entity["table"])
    sql = ("SELECT d." + quote_identifier(code_col) + ", d." + quote_identifier(qty_col) +
           " FROM " + detail_table + " d INNER JOIN " + sales_table + " h ON CAST(d." +
           quote_identifier(detail_sale_id) + " AS TEXT)=CAST(h." + quote_identifier(sales_sale_id) + " AS TEXT)")
    def product_key(value):
        raw = str(value).strip()
        try:
            number = float(raw.replace(",", "."))
            return str(int(number)) if number.is_integer() else raw
        except (TypeError, ValueError):
            return raw
    for row in c.execute(sql):
        try:
            qty = float(str(row[1] or 0).replace(",", "."))
        except (TypeError, ValueError):
            qty = 0.0
        if qty > 0 and row[0] is not None:
            sold[product_key(row[0])] += qty
    result = []
    for item in stock_rows:
        if not item.get("active"):
            continue
        code = product_key(item["code"])
        quantity_sold = sold.get(code, 0.0)
        opening = float(item["stock"] or 0)
        final = opening - quantity_sold
        if abs(opening) + quantity_sold <= 0:
            continue
        result.append({
            "department_id": item["department_id"], "department": item["department"],
            "code": item["code"], "name": item["name"] or names.get(code),
            "opening": round(opening, 4), "sold": round(quantity_sold, 4),
            "final": round(final, 4), "visible": abs(opening) + quantity_sold > 0,
        })
    return {"available": True, "department_id": 2, "department": stock_rows[0]["department"],
            "rows": result, "count": len(result),
            "source_rule": "Existencia original del departamento 2 menos cantidades positivas de POS_Detalle, sin filtro de fecha."}
