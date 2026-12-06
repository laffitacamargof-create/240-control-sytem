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
    "recipe_associations": ("CartasTecnicas_Asociadas", "CartaTecnica_Asociada", "RecipeAssociations"),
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
    "recipe_waste": ("MermasCT", "MermaCT", "RecipeWaste"),
    "recipe_waste_lines": ("MermasCT_Detalle", "MermaCT_Detalle", "RecipeWasteLines"),
    "recipe_waste_components": ("MermasCT_Detalle_Codigos", "MermaCT_Detalle_Codigos", "RecipeWasteComponents"),
    "exits": ("Salidas", "Salida", "StockExits"),
    "exit_lines": ("Salidas_Detalle", "Salida_Detalle", "StockExitLines"),
    "house_accounts": ("CuentasCasa", "CuentaCasa", "HouseAccounts"),
    "house_account_lines": ("CuentasCasa_Detalle", "CuentaCasa_Detalle", "HouseAccountLines"),
    "house_account_components": ("CuentasCasa_Detalle_Codigos", "CuentaCasa_Detalle_Codigos", "HouseAccountComponents"),
    "elaborations": ("Elaboraciones", "Elaboracion", "Preparations"),
    "prepared_items": ("Elaboraciones_Hechas", "Elaboracion_Hecha", "PreparedItems"),
    "prepared_item_lines": ("Elaboraciones_Hechas_Detalle", "Elaboracion_Hecha_Detalle", "PreparedItemLines"),
    "expenses": ("OtrosGastos", "Gastos", "Expenses"),
    "expense_reasons": ("RazonesGastos", "Razones_de_Gastos", "ExpenseReasons"),
}
FIELD_ALIASES = {
    "date": ("Fecha", "fecha", "Date", "CreatedAt"),
    "sale_id": ("IdVenta", "Id", "VentaId", "SaleId"),
    "receipt_id": ("IdRecepcion", "RecepcionId", "ReceiptId"),
    "transfer_id": ("IdTransferencia", "TransferenciaId", "TransferId"),
    "waste_id": ("IdMerma", "MermaId", "WasteId"),
    "exit_id": ("IdSalida", "SalidaId", "ExitId"),
    "recipe_id": ("IdCartaTecnica", "CartaTecnicaId", "RecipeId"),
    "house_account_id": ("IdCuentaCasa", "CuentaCasaId", "HouseAccountId"),
    "prepared_id": ("IdEH", "IdElaboracionHecha", "PreparedItemId"),
    "cash": ("TotalEfectivo", "Efectivo", "ImporteEfectivo", "CashTotal", "Cash"),
    "transfer": ("TotalTransferencia", "Transferencia", "ImporteTransferencia", "TransferTotal", "Transfer"),
    "amount": ("Importe", "Total", "Cantidad", "Amount"),
    "department_id": ("Departamento", "IdDpto", "DepartamentoId", "DepartmentId"),
    "origin_department_id": ("Origen", "DepartamentoOrigen", "OriginDepartmentId"),
    "destination_department_id": ("Departamento", "Destino", "DepartamentoDestino", "DestinationDepartmentId"),
    "posted": ("Inventariada", "Inventariado", "Posted", "IsPosted"),
    "unit_cost": ("PCosto", "PrecioCosto", "UnitCost", "CostPrice"),
    "unit_price": ("PVenta", "PrecioVenta", "UnitPrice", "SalePrice"),
    "product_name": ("Nombre", "Descripcion", "Descripción", "Name", "Description"),
    "product_family_id": ("IdFamilia", "Familia", "FamilyId"),
    "unit_id": ("UM", "IdUM", "UnidadMedida", "UnitId"),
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
        "recipe_waste": all(k in entities for k in ("recipe_waste", "recipe_waste_lines", "recipe_waste_components")),
        "house_accounts": all(k in entities for k in ("house_accounts", "house_account_lines", "house_account_components")),
        "elaborations": all(k in entities for k in ("elaborations", "prepared_items", "prepared_item_lines")),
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


# Procedures express the original business workflow as dependencies and ordered
# steps. They contain no sample rows, fixed identifiers, or default business data.
PROCEDURES = {
    "inventory_balance": {
        "label": "Cálculo de existencias",
        "requires": ("departments", "products", "units", "families"),
        "movement_sources": (
            ("receipts", "receipt_lines", "Entradas por recepción"),
            ("transfers", "transfer_lines", "Transferencias entre departamentos"),
            ("waste", "waste_lines", "Mermas"),
            ("recipe_waste", "recipe_waste_lines", "Mermas de cartas técnicas"),
            ("sales", "sale_lines", "Consumo de ventas mediante cartas técnicas"),
            ("house_accounts", "house_account_components", "Cuentas casa"),
            ("exits", "exit_lines", "Salidas"),
            ("recipes", "recipe_components", "Composición de cartas técnicas"),
            ("elaborations", "prepared_item_lines", "Elaboraciones"),
        ),
        "steps": (
            "Descubrir departamentos, productos, unidades y familias existentes.",
            "Identificar los documentos de movimiento y sus detalles mediante sus claves reales.",
            "Incluir únicamente documentos confirmados/inventariados según el estado definido por la base.",
            "Calcular entradas, salidas, transferencias, consumos y elaboraciones por producto y departamento.",
            "Conciliar el saldo calculado con el informe de existencias antes de permitir una operación posterior.",
        ),
    },
    "cash_reconciliation": {
        "label": "Cuadre de caja",
        "requires": ("pos_sales",),
        "optional": ("pos_lines", "pos_returns"),
        "steps": (
            "Identificar las tablas de vales POS, sus detalles y las devoluciones.",
            "Resolver los campos de fecha, efectivo, transferencia y relación con el vale.",
            "Aplicar el período solo cuando la tabla contiene un campo de fecha reconocible.",
            "Calcular ventas brutas, devoluciones y netos por medio de pago.",
            "Exponer las filas fuente y advertir los campos o tablas que no pudieron identificarse.",
        ),
    },
    "purchases": {
        "label": "Compras por período",
        "requires": ("receipts", "receipt_lines"),
        "optional": ("departments", "products"),
        "steps": (
            "Localizar encabezados y detalles de recepción.",
            "Relacionar cada detalle con su encabezado usando las claves descubiertas.",
            "Excluir documentos no confirmados cuando la base tenga estado de inventariado.",
            "Calcular importes y cantidades por período y departamento.",
        ),
    },
    "sales": {
        "label": "Ventas por período",
        "requires": ("sales", "sale_lines"),
        "optional": ("recipes", "sale_components", "departments"),
        "steps": (
            "Localizar ventas, líneas y cartas técnicas relacionadas.",
            "Resolver fecha, departamento, cantidades, precios y extracciones.",
            "Aplicar los filtros solicitados usando los campos descubiertos.",
            "Calcular importe bruto, extracciones y total neto sin duplicar documentos.",
        ),
    },
    "transfers": {
        "label": "Transferencias",
        "requires": ("transfers", "transfer_lines", "departments", "products"),
        "steps": (
            "Resolver departamento de origen y destino desde cada documento.",
            "Relacionar los detalles con el encabezado y con los productos.",
            "Validar existencia disponible en el origen antes de confirmar.",
            "Registrar una salida del origen y una entrada equivalente en el destino.",
            "Conciliar ambos lados para evitar transferencias unilaterales.",
        ),
    },
}

def build_database_playbook(connection) -> dict:
    """Return a per-database procedure guide and readiness report."""
    schema = inspect_business_schema(connection)
    entities = schema["entities"]
    procedures = {}
    for key, definition in PROCEDURES.items():
        missing = [name for name in definition.get("requires", ()) if name not in entities]
        optional_missing = [name for name in definition.get("optional", ()) if name not in entities]
        movement_sources = []
        for header, detail, purpose in definition.get("movement_sources", ()):
            present = header in entities and detail in entities
            movement_sources.append({
                "header": header,
                "detail": detail,
                "purpose": purpose,
                "available": present,
                "missing": [name for name in (header, detail) if name not in entities],
            })
        procedures[key] = {
            "label": definition["label"],
            "ready": not missing,
            "missing_required": missing,
            "missing_optional": optional_missing,
            "movement_sources": movement_sources,
            "steps": list(definition["steps"]),
        }
    return {
        "database": {
            "table_count": schema["table_count"],
            "detected_entities": sorted(entities),
            "unresolved_entities": schema["unresolved"],
        },
        "procedures": procedures,
        "notice": "La guía se genera a partir del esquema detectado. No crea registros ni presupone identificadores o valores de negocio.",
    }
