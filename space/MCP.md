# 240 Control System — conector de IA y API de lectura

## Conectar el asistente de IA del establecimiento del negocio

El propietario o administrador autorizado puede emitir, administrar y revocar conexiones desde la aplicación web:

1. Iniciar sesión en **240 Control System**.
2. Abrir el establecimiento del negocio que se desea conectar.
3. Pulsar **Conectar IA**.
4. Asignar un nombre, elegir vencimiento y marcar únicamente los permisos necesarios.
5. Crear la autorización y copiar el token. El token completo se muestra una sola vez.
6. En el cliente MCP del asistente, registrar la dirección y los encabezados que muestra la interfaz.

La autorización se vincula al establecimiento del negocio activo. Cada token tiene su propia lista de permisos y fecha de vencimiento. El propietario puede consultar las conexiones activas y revocarlas desde el mismo panel.

### Endpoint público del gateway

El Space de Hugging Face permanece privado. Los clientes externos deben usar el gateway público de Supabase, que autentica el acceso al Space privado y reenvía el token de IA del propietario en un encabezado separado:

\`POST https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fmcp\`

Encabezados:

- \`apikey: <SUPABASE_PUBLISHABLE_KEY>\` — clave pública publishable del proyecto; nunca usar una clave \`service_role\` o \`secret\`.
- \`Authorization: Bearer <TOKEN_240AI>\` — token privado generado en el panel **Conectar IA**.
- \`Content-Type: application/json\`
- \`Accept: application/json, text/event-stream\`
- \`MCP-Protocol-Version: 2026-07-28\`
- \`Mcp-Method: server/discover\`, \`tools/list\` o \`tools/call\`
- \`Mcp-Name: <nombre_de_herramienta>\` para \`tools/call\`

La interfaz muestra una configuración de referencia con el endpoint, el token y la clave publishable del proyecto. El formato exacto de importación puede variar entre clientes MCP.

### Descubrimiento MCP

El servidor es stateless y usa Streamable HTTP. No necesita handshake \`initialize\`, \`notifications/initialized\`, \`ping\` ni sesiones de transporte. Cada solicitud moderna incluye en \`params._meta\`:

\`\`\`json
{
  "io.modelcontextprotocol/protocolVersion": "2026-07-28",
  "io.modelcontextprotocol/clientInfo": {
    "name": "NombreCliente",
    "version": "1.0"
  },
  "io.modelcontextprotocol/clientCapabilities": {}
}
\`\`\`

Para \`tools/call\`, el campo \`params.name\` debe coincidir con el encabezado \`Mcp-Name\`. Se conserva compatibilidad básica con clientes del protocolo \`2025-03-26\`.

## Permisos disponibles

- \`read:dashboard\` — indicadores y resumen.
- \`read:catalog\` — catálogo de tablas y estructura consultable.
- \`read:inventory\` — productos, existencias e inventario.
- \`read:sales\` — ventas y punto de venta.
- \`read:purchases\` — compras y proveedores.
- \`read:finance\` — información financiera y caja.
- \`read:operations\` — operaciones e informes restantes.

Los permisos se comprueban en cada consulta. La autorización no permite escritura ni ejecución de acciones empresariales. Los tokens se almacenan como hashes y nunca se vuelven a mostrar después de su emisión.

## Herramientas MCP

- \`get_dashboard\`
- \`list_business_data_tables\`
- \`query_business_table\`
- \`get_original_business_report\`

Las consultas usan paginación con \`offset\`, \`limit\`, \`total\` y \`has_more\`. El cliente debe solicitar las páginas sucesivas hasta que \`has_more=false\`. Se excluyen las tablas sensibles de autenticación.

## API general de lectura

- \`GET /api/v1/catalog\`
- \`GET /api/v1/tables/{table_name}\`
- \`GET /api/v1/reports/{report_type}\`

Todas las rutas verifican el token, el establecimiento del negocio asociado y los permisos. La aplicación web, la móvil y el conector IA no modifican \`data.CAB\`. Las escrituras empresariales y la sincronización del archivo original corresponden al cliente Windows autorizado.

## Auditoría y revocación

Cada consulta MCP registra el token, recurso y cantidad de filas cuando el registro de auditoría está disponible. Revocar una autorización impide las nuevas consultas con ese token. La revocación no elimina el historial de auditoría.

## Compatibilidad

El transporte moderno implementa la revisión MCP \`2026-07-28\` de Streamable HTTP. Se mantiene compatibilidad básica con \`2025-03-26\`. Antes de anunciar compatibilidad universal deben ejecutarse pruebas de interoperabilidad con cada cliente MCP concreto.
