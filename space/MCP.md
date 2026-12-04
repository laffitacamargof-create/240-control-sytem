# 240 Control System — API de lectura y servidor MCP

## MCP remoto (protocolo 2026-07-28)

Endpoint único Streamable HTTP:

`POST https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fmcp`

Encabezados requeridos:

- `apikey: <SUPABASE_PUBLISHABLE_KEY>`
- `Authorization: Bearer <TOKEN_240AI>`
- `Content-Type: application/json`
- `Accept: application/json, text/event-stream`
- `MCP-Protocol-Version: 2026-07-28`
- `Mcp-Method: server/discover`, `tools/list` o `tools/call`
- `Mcp-Name: <nombre_de_herramienta>` para `tools/call`

Cada solicitud moderna incluye en `params._meta`:

```json
{
  "io.modelcontextprotocol/protocolVersion": "2026-07-28",
  "io.modelcontextprotocol/clientInfo": {"name": "NombreCliente", "version": "1.0"},
  "io.modelcontextprotocol/clientCapabilities": {}
}
```

El servidor es stateless: no usa `initialize`, `notifications/initialized`, `ping` ni sesiones MCP de transporte. Implementa `server/discover`, `tools/list` y `tools/call`; los resultados modernos incluyen `resultType`, identidad del servidor en `_meta` y, en respuestas cacheables, `ttlMs` y `cacheScope`. Se conserva compatibilidad básica con el handshake legado `2025-03-26`.

## Emisión y revocación de autorizaciones IA

Con una sesión de propietario o administrador:

- `POST /api/admin/ai-tokens` — emitir un token.
- `GET /api/admin/ai-tokens` — listar etiquetas, permisos, expiración y estado.
- `DELETE /api/admin/ai-tokens/{token_id}` — revocar.

Ejemplo de cuerpo:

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

El token queda ligado a un negocio y a sus permisos. Solo se almacena su hash y el valor original se muestra una vez. Cada herramienta verifica permisos y registra la consulta.

## Herramientas MCP iniciales

- `get_dashboard`
- `list_business_data_tables`
- `query_business_table`
- `get_original_business_report`

Las consultas de tablas e informes usan `offset`, `limit`, `total` y `has_more`; el cliente debe recorrer las páginas hasta terminar. Las tablas sensibles `Usuarios` y `Config` no se publican.

## API general de lectura

- `GET /api/v1/catalog`
- `GET /api/v1/tables/{table_name}`
- `GET /api/v1/reports/{report_type}`

Todas las rutas verifican el token, el negocio asociado y los permisos. La API y MCP no pueden modificar `data.CAB`; esas operaciones pertenecen a 240 Control System Desktop.

## Personalización por negocio

La tabla `cs240_business_ui` conserva el modo de interfaz, la ruta de la interfaz personalizada, la versión y la configuración JSON de cada negocio. Los RPC `cs240_get_business_ui` y `cs240_set_business_ui` aplican el aislamiento de negocio y exigen rol owner/admin para cambiar la configuración. La carga/publicación de archivos de interfaz y el selector/iframe de ejecución todavía deben integrarse.

## Compatibilidad

El transporte moderno implementa la revisión oficial 2026-07-28 de Streamable HTTP. Los clientes antiguos que utilicen el handshake 2025-03-26 pueden usar el camino de compatibilidad. Antes de anunciar compatibilidad universal se deben ejecutar pruebas de interoperabilidad con clientes MCP concretos.
