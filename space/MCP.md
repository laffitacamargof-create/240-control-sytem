# 240 Control System — API de lectura y servidor MCP

## Endpoint MCP

La ruta MCP se publica detrás del proxy privado de Supabase:

`POST https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fmcp`

Encabezados requeridos:

- `apikey: <SUPABASE_PUBLISHABLE_KEY>`
- `Authorization: Bearer <TOKEN_240AI>`
- `Content-Type: application/json`
- `Accept: application/json, text/event-stream`

El token de IA se emite para un negocio concreto, tiene fecha de expiración y permisos limitados. El servidor almacena únicamente su hash. El token en texto se muestra una sola vez al emitirlo.

## Emisión y revocación

Con una sesión de propietario o administrador, usar el proxy API con estas rutas:

- `POST /api/admin/ai-tokens` — emitir token.
- `GET /api/admin/ai-tokens` — listar etiquetas, permisos, expiración y estado.
- `DELETE /api/admin/ai-tokens/{token_id}` — revocar.

Ejemplo de cuerpo para emitir:

```json
{
  "label": "Asistente de inventario",
  "scopes": ["read:catalog", "read:inventory"],
  "expires_days": 30
}
```

Permisos admitidos:

- `read:dashboard`
- `read:catalog`
- `read:inventory`
- `read:sales`
- `read:purchases`
- `read:finance`
- `read:operations`

## Herramientas MCP iniciales

- `get_dashboard`
- `list_business_data_tables`
- `query_business_table`
- `get_original_business_report`

La consulta de tablas y los informes usa `offset`, `limit`, `total` y `has_more`; el cliente debe recorrer las páginas hasta terminar. El informe detallado de ventas aplica filtros de fecha antes de paginar para no omitir filas. Las tablas sensibles `Usuarios` y `Config` no se publican.

## API general

El catálogo de lectura está en `GET /api/v1/catalog`, las tablas en `GET /api/v1/tables/{table_name}` y los informes en `GET /api/v1/reports/{report_type}`.

Todas las rutas verifican el token, el negocio asociado y los permisos. La API y MCP no permiten modificar `data.CAB`; esas operaciones pertenecen al programa Windows Desktop.

## Estado y compatibilidad

Este endpoint implementa JSON-RPC MCP con `initialize`, `ping`, `tools/list` y `tools/call` sobre HTTP POST. Antes de anunciar compatibilidad universal con cualquier cliente MCP, se deben ejecutar pruebas de interoperabilidad con los clientes concretos y validar sus requisitos de transporte HTTP/SSE.
