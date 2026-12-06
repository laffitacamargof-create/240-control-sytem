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
    "departments": ("Departamentos", "Departamento", "Departments", "Department"),
    "products": ("Productos", "Producto", "Products", "Product"),
    "units": ("UM", "UnidadesMedida", "Unidades_de_Medida", "Units"),
    "families": ("Familias", "Familia", "Families", "Family"),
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
    "cash_count": ("Ventas_BilletesMonedas", "ArqueoCaja", "CashCount"),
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
    "expense_reasons": ("RazonGastos", "RazonesGastos", "Razones_de_Gastos", "ExpenseReasons"),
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
    "product_name": ("Nombre", "Descripcion", "Descripción", "ProductName", "Name", "Description"),
    "product_family_id": ("IdFamilia", "Familia", "FamilyId"),
    "unit_id": ("UM", "IdUM", "UnidadMedida", "UnitId"),
    "product_code": ("Codigo", "Código", "Code", "ProductCode"),
    "reason_id": ("Razon", "IdRazon", "ReasonId", "ExpenseReasonId"),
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

def resolve_master_entity(connection, master_type: str) -> tuple[str, str, str] | None:
    """Resolve a master catalog table and its identifier/name columns from the real CAB schema."""
    mapping = {
        "departamentos": ("departments", ("IdDpto","IdDepartamento","DepartmentId","IdDepartment","Id"), ("Departamento","DepartmentName","NombreDepartamento","Nombre","Name","Description")),
        "familias": ("families", ("IdFamilia","FamilyId","IdFamily","Id"), ("Familia","FamilyName","NombreFamilia","Nombre","Name","Description")),
        "unidades": ("units", ("IdUM","IdUnidad","UnitId","IdUnit","Id"), ("UM","Unidad","UnitName","NombreUnidad","Nombre","Name")),
        "razones-gastos": ("expense_reasons", ("IdRazon","ReasonId","ExpenseReasonId","Id"), ("Razon","Razón","ReasonName","Nombre","Name","Description")),
    }
    if master_type not in mapping:
        return None
    semantic, id_candidates, label_candidates = mapping[master_type]
    entity = inspect_business_schema(connection)["entities"].get(semantic)
    if not entity:
        return None
    columns = entity["columns"]
    def find(candidates):
        for candidate in candidates:
            actual = columns.get(_normal(candidate))
            if actual:
                return actual
        return None
    id_col, label_col = find(id_candidates), find(label_candidates)
    token = {"departamentos":"department","familias":"family","unidades":"unit","razones-gastos":"reason"}[master_type]
    normalized_columns = {_normal(key): value for key, value in columns.items()}
    if not id_col:
        matches = [value for key, value in normalized_columns.items() if "id" in key and token in key]
        if len(matches) == 1:
            id_col = matches[0]
    if not label_col:
        matches = [value for key, value in normalized_columns.items()
                   if (token in key and "id" not in key)
                   or key in {"nombre","name","descripcion","description"}]
        if len(matches) == 1:
            label_col = matches[0]
    if not id_col or not label_col or id_col == label_col:
        return None
    return entity["table"], id_col, label_col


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
    "recipes": {
        "label": "Cartas técnicas",
        "requires": ("recipes", "recipe_components", "departments", "families", "products"),
        "optional": ("recipe_associations",),
        "steps": (
            "Descubrir el catálogo de cartas, sus detalles, familias, departamentos y productos.",
            "Relacionar cada carta con sus ingredientes mediante el identificador real de carta técnica.",
            "Validar que los productos y departamentos de cada ingrediente existan en esta base.",
            "Conservar precio de venta, impresora, cocina, salario por unidad o porcentaje y estado activo.",
            "Al modificar una carta, sustituir sus componentes dentro de una transacción y conservar las referencias históricas.",
        ),
    },
    "point_of_sale": {
        "label": "Punto de venta",
        "requires": ("pos_sales", "pos_lines", "recipes"),
        "optional": ("pos_returns",),
        "steps": (
            "Localizar los vales POS, sus líneas y el catálogo de artículos que vende la caja.",
            "Resolver códigos, cantidades, precios y medios de pago desde los campos existentes.",
            "Validar artículos y cantidades antes de registrar el vale.",
            "Calcular el importe a partir de las líneas y contrastarlo con efectivo y transferencias.",
            "Vincular devoluciones al vale original y no permitir devolver cantidades superiores a las vendidas.",
        ),
    },
    "cash_count": {
        "label": "Arqueo de caja",
        "requires": ("cash_count",),
        "steps": (
            "Identificar el registro de arqueo y los campos de denominación, moneda y cantidad que realmente contiene la base.",
            "Separar el conteo CUP y USD sin asumir que todas las instalaciones tienen las mismas denominaciones configuradas.",
            "Aplicar la tasa de cambio capturada para calcular el equivalente y compararlo con el efectivo esperado.",
            "Mostrar diferencia y desglose antes de guardar el arqueo.",
            "Guardar el resultado en la estructura detectada y conservar el registro para auditoría.",
        ),
    },
    "returns": {
        "label": "Devoluciones de caja",
        "requires": ("pos_sales", "pos_lines", "pos_returns"),
        "steps": (
            "Localizar el vale original y sus artículos.",
            "Consultar devoluciones previas para calcular las cantidades aún disponibles.",
            "Validar que cada artículo pertenezca al vale y que la devolución no exceda el saldo.",
            "Separar los importes devueltos en efectivo y transferencia.",
            "Registrar la devolución ligada al vale original y actualizar el saldo de artículos según la regla original.",
        ),
    },
    "waste": {
        "label": "Mermas",
        "requires": ("waste", "waste_lines", "departments", "products"),
        "steps": (
            "Localizar encabezados y detalles de mermas.",
            "Relacionar cada línea con el departamento y producto reales.",
            "Permitir edición antes de inventariar y bloquear cambios después de confirmar.",
            "Al inventariar, contabilizar las cantidades como salidas del departamento.",
            "Refrescar existencias y conservar el documento fuente para auditoría.",
        ),
    },
    "recipe_waste": {
        "label": "Mermas de cartas técnicas",
        "requires": ("recipe_waste", "recipe_waste_lines", "recipe_waste_components"),
        "optional": ("recipes", "products", "departments"),
        "steps": (
            "Localizar la merma de carta técnica y sus líneas.",
            "Expandir cada carta a los componentes reales y cantidades por departamento.",
            "Aplicar el factor de cantidad de la carta a la cantidad mermada.",
            "Contabilizar el consumo únicamente cuando el documento esté inventariado.",
            "Conciliar el consumo calculado con el submayor de cada producto.",
        ),
    },
    "house_accounts": {
        "label": "Cuentas casa",
        "requires": ("house_accounts", "house_account_lines", "house_account_components"),
        "optional": ("recipes", "products", "departments"),
        "steps": (
            "Localizar documentos de cuentas casa y sus líneas.",
            "Expandir las cartas técnicas en sus componentes y departamentos.",
            "Calcular el consumo físico separado del importe cobrado.",
            "Contabilizar las salidas cuando el documento se encuentre inventariado.",
            "Mantener la consulta por año y mes, modificación, eliminación e impresión del listado conforme al formulario original.",
        ),
    },
    "elaborations": {
        "label": "Elaboraciones",
        "requires": ("elaborations", "prepared_items", "prepared_item_lines"),
        "optional": ("products", "departments"),
        "steps": (
            "Localizar la orden de elaboración, productos obtenidos e ingredientes consumidos.",
            "Relacionar los productos elaborados y sus componentes con las claves existentes.",
            "Validar cantidades y existencia de ingredientes en el departamento.",
            "Al confirmar, registrar entradas de productos elaborados y salidas de ingredientes.",
            "Conciliar el balance antes y después de la elaboración.",
        ),
    },
    "expenses": {
        "label": "Otros gastos",
        "requires": ("expenses", "expense_reasons"),
        "optional": ("departments",),
        "steps": (
            "Descubrir el catálogo de razones de gasto y los documentos de gastos.",
            "Validar la razón y el departamento seleccionados contra los registros de esta base.",
            "Conservar fecha, importe, observaciones y estado del documento.",
            "Incluir el gasto en los reportes que correspondan sin modificar existencias si la regla original no lo indica.",
        ),
    },
    "exits": {
        "label": "Salidas",
        "requires": ("exits", "exit_lines", "departments", "products"),
        "steps": (
            "Localizar encabezados y líneas de salidas.",
            "Relacionar las líneas con los productos y departamento de origen.",
            "Validar existencia disponible y cantidades positivas antes de inventariar.",
            "Contabilizar las salidas solo después de la confirmación original.",
            "Actualizar existencias, IPV y submayor desde el movimiento registrado.",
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
