"""Schema discovery for OptimaVentas-compatible business databases.

This module describes business concepts, not business data. It discovers the
physical table/column names in each imported database and never assumes IDs,
departments, products, cash registers, or other records are fixed.
"""
from __future__ import annotations
import re

# Candidate names are structural vocabulary from the original application.
# They are used only to recognize equivalent schema names, never as data values.
TABLE_ALIASES = {
    "departments": ("Departamentos", "Departamento", "Departments"),
    "products": ("Productos", "Producto", "Products", "Product"),
    "units": ("UM", "UnidadesMedida", "Unidades_de_Medida", "Units"),
    "families": ("Familias", "Familia", "Families"),
    "recipes": ("CartasTecnicas", "CartaTecnica", "Recipes"),
    "recipe_components": ("CartasTecnicas_Detalle", "CartaTecnica_Detalle", "RecipeComponents"),
    "receipts": ("Recepciones", "Recepcion", "Receipts"),
    "receipt_lines": ("Recepciones_Detalle", "Recepcion_Detalle", "ReceiptLines"),
    "sales": ("Ventas", "Venta", "Sales"),
    "sale_lines": ("Ventas_Detalle", "Venta_Detalle", "SaleLines"),
    "sale_components": ("Ventas_Detalle_Codigos", "Venta_Detalle_Codigos", "SaleComponents"),
    "pos_sales": ("POS", "PuntoVenta", "PointOfSale"),
    "pos_lines": ("POS_Detalle", "PuntoVenta_Detalle", "PointOfSaleLines"),
    "pos_returns": ("POS_Devolucion", "POS_Devoluciones", "PuntoVenta_Devolucion", "PointOfSaleReturns"),
    "transfers": ("Transferencias", "Transferencia", "Transfers"),
    "transfer_lines": ("Transferencias_Detalle", "Transferencia_Detalle", "TransferLines"),
    "waste": ("Mermas", "Merma", "Waste"),
    "waste_lines": ("Mermas_Detalle", "Merma_Detalle", "WasteLines"),
    "exits": ("Salidas", "Salida", "StockExits"),
    "exit_lines": ("Salidas_Detalle", "Salida_Detalle", "StockExitLines"),
    "house_accounts": ("CuentasCasa", "CuentaCasa", "HouseAccounts"),
    "house_account_lines": ("CuentasCasa_Detalle", "CuentaCasa_Detalle", "HouseAccountLines"),
    "elaborations": ("Elaboraciones", "Elaboracion", "Preparations"),
    "prepared_items": ("Elaboraciones_Hechas", "Elaboracion_Hecha", "PreparedItems"),
    "expenses": ("OtrosGastos", "Gastos", "Expenses"),
    "expense_reasons": ("RazonesGastos", "Razones_de_Gastos", "ExpenseReasons"),
}
FIELD_ALIASES = {
    "date": ("Fecha", "fecha", "Date", "CreatedAt"),
    "sale_id": ("IdVenta", "Id", "VentaId", "SaleId"),
    "cash": ("TotalEfectivo", "Efectivo", "ImporteEfectivo", "CashTotal", "Cash"),
    "transfer": ("TotalTransferencia", "Transferencia", "ImporteTransferencia", "TransferTotal", "Transfer"),
    "amount": ("Importe", "Total", "Cantidad", "Amount"),
    "department_id": ("Departamento", "IdDpto", "DepartamentoId", "DepartmentId"),
    "origin_department_id": ("Origen", "DepartamentoOrigen", "OriginDepartmentId"),
    "product_code": ("Codigo", "Código", "Code", "ProductCode"),
    "quantity": ("Cantidad", "Qty", "Quantity"),
}

def quote_identifier(value: str) -> str:
    return '"' + str(value).replace('"', '""') + '"'

def _normal(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).casefold())

def _tables(connection) -> dict[str, str]:
    return {str(row[0]): str(row[0]) for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}

def _columns(connection, table: str) -> dict[str, str]:
    return {_normal(row[1]): str(row[1]) for row in connection.execute(
        "PRAGMA table_info(" + quote_identifier(table) + ")"
    )}

def inspect_business_schema(connection) -> dict:
    """Resolve semantic entities against this database's actual schema."""
    physical = _tables(connection)
    normalized = {_normal(name.removeprefix("legacy__")): name for name in physical}
    entities = {}
    for semantic, aliases in TABLE_ALIASES.items():
        found = None
        for alias in aliases:
            found = normalized.get(_normal(alias))
            if found:
                break
        if found:
            entities[semantic] = {
                "table": found,
                "columns": _columns(connection, found),
            }
    capabilities = {
        "inventory": all(k in entities for k in ("departments", "products", "receipts", "receipt_lines")),
        "point_of_sale": "pos_sales" in entities,
        "cash_returns": "pos_returns" in entities,
        "recipes": all(k in entities for k in ("recipes", "recipe_components")),
        "sales": all(k in entities for k in ("sales", "sale_lines")),
        "transfers": all(k in entities for k in ("transfers", "transfer_lines")),
        "expenses": "expenses" in entities,
    }
    return {
        "entities": entities,
        "capabilities": capabilities,
        "unresolved": [key for key in TABLE_ALIASES if key not in entities],
        "table_count": len(physical),
    }

def resolve_column(entity: dict | None, semantic_field: str) -> str | None:
    """Resolve a semantic field to a real column name; return None if absent."""
    if not entity:
        return None
    aliases = FIELD_ALIASES.get(semantic_field, (semantic_field,))
    columns = entity.get("columns") or {}
    for alias in aliases:
        actual = columns.get(_normal(alias))
        if actual:
            return actual
    return None
