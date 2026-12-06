"""Read-only cash register reconciliation rebuilt from original POS tables."""
from __future__ import annotations

def _table(c, name: str) -> bool:
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", ("legacy__"+name,)).fetchone() is not None

def _columns(c, name: str) -> set[str]:
    if not _table(c, name):
        return set()
    return {str(row[1]) for row in c.execute('PRAGMA table_info("legacy__'+name.replace('"','""')+'")')}

def _rows(c, table: str, date_from: str | None, date_to: str | None) -> list[dict]:
    if not _table(c, table):
        return []
    cols = _columns(c, table)
    date_col = next((x for x in ("Fecha", "fecha", "Date") if x in cols), None)
    where, params = [], []
    if date_col and date_from:
        where.append('substr(CAST("'+date_col+'" AS TEXT),1,10)>=?'); params.append(str(date_from))
    if date_col and date_to:
        where.append('substr(CAST("'+date_col+'" AS TEXT),1,10)<=?'); params.append(str(date_to))
    sql = 'SELECT * FROM "legacy__'+table.replace('"','""')+'"'
    if where: sql += " WHERE " + " AND ".join(where)
    if date_col: sql += ' ORDER BY CAST("'+date_col+'" AS TEXT)'
    return [dict(row) for row in c.execute(sql, params)]

def _amount(row: dict, key: str) -> float:
    try: return float(str(row.get(key) or 0).replace(",", "."))
    except (TypeError, ValueError): return 0.0

def cash_register_reconciliation(c, date_from: str | None = None, date_to: str | None = None) -> dict:
    """Return POS gross sales, recorded returns and net tender totals, preserving source rows."""
    sales = _rows(c, "POS", date_from, date_to)
    returns = _rows(c, "POS_Devolucion", date_from, date_to)
    sales_cash = sum(_amount(x, "TotalEfectivo") for x in sales)
    sales_transfer = sum(_amount(x, "TotalTransferencia") for x in sales)
    return_cash = sum(_amount(x, "TotalEfectivo") for x in returns)
    return_transfer = sum(_amount(x, "TotalTransferencia") for x in returns)
    sale_ids = {str(x.get("IdVenta")) for x in sales if x.get("IdVenta") is not None}
    details = []
    if _table(c, "POS_Detalle") and sale_ids:
        details = [dict(x) for x in c.execute(
            'SELECT * FROM legacy__POS_Detalle ORDER BY CAST(IdVenta AS INTEGER), Codigo'
        ) if str(x["IdVenta"]) in sale_ids]
    return {
        "period": {"from": date_from, "to": date_to},
        "source": {"sales_table": _table(c, "POS"), "returns_table": _table(c, "POS_Devolucion"),
                   "details_table": _table(c, "POS_Detalle")},
        "counts": {"sales": len(sales), "returns": len(returns), "detail_lines": len(details)},
        "sales": {"cash": round(sales_cash, 2), "transfer": round(sales_transfer, 2),
                  "gross": round(sales_cash + sales_transfer, 2)},
        "returns": {"cash": round(return_cash, 2), "transfer": round(return_transfer, 2),
                    "total": round(return_cash + return_transfer, 2)},
        "net": {"cash": round(sales_cash - return_cash, 2),
                "transfer": round(sales_transfer - return_transfer, 2),
                "total": round(sales_cash + sales_transfer - return_cash - return_transfer, 2)},
        "sales_rows": sales, "return_rows": returns, "detail_rows": details
    }
