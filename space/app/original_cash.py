"""Read-only, schema-discovered cash reconciliation for each imported business DB."""
from __future__ import annotations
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

def cash_register_reconciliation(c, date_from: str | None = None, date_to: str | None = None) -> dict:
    """Reconcile actual discovered POS and returns tables without assuming record IDs."""
    schema = inspect_business_schema(c)
    entities = schema["entities"]
    sales_entity = entities.get("pos_sales")
    returns_entity = entities.get("pos_returns")
    details_entity = entities.get("pos_lines")
    sales, sales_period_applied = _rows(c, sales_entity, date_from, date_to)
    returns, returns_period_applied = _rows(c, returns_entity, date_from, date_to)

    cash_col = resolve_column(sales_entity, "cash")
    transfer_col = resolve_column(sales_entity, "transfer")
    return_cash_col = resolve_column(returns_entity, "cash")
    return_transfer_col = resolve_column(returns_entity, "transfer")

    sales_cash = sum(_amount(row, cash_col) for row in sales)
    sales_transfer = sum(_amount(row, transfer_col) for row in sales)
    return_cash = sum(_amount(row, return_cash_col) for row in returns)
    return_transfer = sum(_amount(row, return_transfer_col) for row in returns)

    detail_rows = []
    detail_relation_available = False
    sale_id_col = resolve_column(sales_entity, "sale_id")
    detail_sale_id_col = resolve_column(details_entity, "sale_id")
    if details_entity and sale_id_col and detail_sale_id_col:
        sale_ids = {str(row.get(sale_id_col)) for row in sales if row.get(sale_id_col) is not None}
        if sale_ids:
            table = quote_identifier(details_entity["table"])
            fk = quote_identifier(detail_sale_id_col)
            # Use a parameterized IN list; the number of placeholders follows the data.
            placeholders = ",".join("?" for _ in sale_ids)
            detail_rows = [dict(row) for row in c.execute(
                "SELECT * FROM " + table + " WHERE CAST(" + fk + " AS TEXT) IN (" + placeholders + ")",
                tuple(sale_ids)
            )]
        detail_relation_available = True

    missing = []
    for label, entity, fields in (
        ("ventas POS", sales_entity, ("cash", "transfer")),
        ("devoluciones POS", returns_entity, ("cash", "transfer")),
        ("detalle POS", details_entity, ("sale_id",)),
    ):
        if entity is None:
            missing.append(label + ": tabla no identificada")
            continue
        for field in fields:
            if resolve_column(entity, field) is None:
                missing.append(label + ": campo " + field + " no identificado")

    return {
        "period": {"from": date_from, "to": date_to},
        "period_filter_applied": {
            "sales": sales_period_applied, "returns": returns_period_applied
        },
        "source": {
            "sales_table": sales_entity["table"] if sales_entity else None,
            "returns_table": returns_entity["table"] if returns_entity else None,
            "details_table": details_entity["table"] if details_entity else None,
            "schema_capabilities": schema["capabilities"],
        },
        "counts": {"sales": len(sales), "returns": len(returns), "detail_lines": len(detail_rows)},
        "sales": {
            "cash": round(sales_cash, 2), "transfer": round(sales_transfer, 2),
            "gross": round(sales_cash + sales_transfer, 2)
        },
        "returns": {
            "cash": round(return_cash, 2), "transfer": round(return_transfer, 2),
            "total": round(return_cash + return_transfer, 2)
        },
        "net": {
            "cash": round(sales_cash - return_cash, 2),
            "transfer": round(sales_transfer - return_transfer, 2),
            "total": round(sales_cash + sales_transfer - return_cash - return_transfer, 2)
        },
        "sales_rows": sales, "return_rows": returns, "detail_rows": detail_rows,
        "schema_warnings": missing,
    }
