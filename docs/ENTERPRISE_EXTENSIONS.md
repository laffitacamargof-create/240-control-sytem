# Extensiones empresariales por negocio

## Interfaz personalizable

Cada negocio usa su propio directorio lógico: `businesses/<business_id>/`. El manifiesto `interface/manifest.json` contiene solamente configuración declarativa (tema, módulos, distribución y campos). No se admiten JavaScript ni HTML arbitrarios desde el cliente, para evitar que una personalización inyecte código en la sesión de otro negocio.

- `GET /api/business/interface`: devuelve `mode=custom` si existe una personalización local o puede recuperarse del repositorio privado; en caso contrario `mode=default` y `source=github`.
- `PUT /api/business/interface`: guarda una versión declarativa; requiere sesión de administrador.
- `DELETE /api/business/interface`: elimina la copia local y vuelve a modo estándar.

Repositorio privado creado para el paquete completo de cada negocio: `francilaffita1027/controlsystem240-business-ui` (Hugging Face Dataset privado, plan Free). En el mismo repositorio, cada negocio usa `businesses/<business_id>/data.CAB` y `businesses/<business_id>/interface/manifest.json`. El backend archiva el `data.CAB` validado en ese repositorio y lo restaura al seleccionar el negocio si no hay snapshot SQLite disponible. El Space debe tener el secreto `HF_TOKEN` con permiso de lectura/escritura sobre ese Dataset y la variable `CS240_CUSTOM_UI_REPO=francilaffita1027/controlsystem240-business-ui`. Sin esos ajustes, el servidor solo conserva los archivos en almacenamiento local efímero y la API devuelve una advertencia de persistencia.

## API general de lectura

Crear una autorización desde una sesión administradora:

```http
POST /api/integrations/clients
Authorization: Bearer <sesion-web>
Content-Type: application/json

{"client_name":"Asistente IA del cliente","scopes":["read:catalog","read:sales","read:inventory"]}
```

La respuesta contiene una clave de integración que se muestra una sola vez. El cliente debe guardarla en su gestor seguro de secretos. El administrador puede consultar y revocar integraciones mediante `GET /api/integrations/clients` y `DELETE /api/integrations/clients/{id}`.

Lectura independiente de la sesión web:

```http
GET /external/v1/read/catalog?limit=100
x-cs240-integration-key: <clave-de-integracion>
x-cs240-business-id: <id-del-negocio>
```

La API externa de lectura usa `x-cs240-integration-key` y `x-cs240-business-id`; nunca acepta SQL del usuario y solo permite recursos de una lista fija. La clave se almacena como SHA-256, no en texto plano. Los permisos son de lectura únicamente.

## Servidor MCP

Endpoint: `POST /mcp` (JSON-RPC 2.0 / MCP Streamable HTTP básico).

Cabeceras requeridas para llamadas de herramientas:
- `x-cs240-business-id: <id-del-negocio>`
- `x-cs240-integration-key: <clave-autorizada>`

Herramientas publicadas:
- `list_resources`
- `read_resource` con `catalog`, `sales`, `inventory` o `reports`.

No se publican herramientas de escritura. La IA no obtiene permisos implícitos: la clave queda limitada al negocio indicado y a los scopes otorgados.

## Limitaciones pendientes antes de producción

1. Conectar el constructor visual de interfaces al manifiesto (el backend de guardar/cargar ya está separado; falta terminar el editor gráfico y el renderizado completo de módulos personalizados en la página).
2. Añadir endpoint y pantalla de revocación/listado de claves de integración.
3. Añadir paginación/cursor y filtros de lectura por recurso, auditoría por cliente y límites de frecuencia.
4. Desplegar el backend desde la rama de trabajo y configurar los secretos del Space. La creación del Dataset privado no configura automáticamente secretos del Space.
5. Ejecutar pruebas integrales con dos negocios reales para confirmar aislamiento de base de datos, manifiestos y claves.

Esta implementación es una base extensible y de solo lectura, no una afirmación de que el despliegue productivo esté terminado.
