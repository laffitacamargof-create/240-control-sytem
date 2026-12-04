# 240 Control System — aislamiento de datos y persistencia

## Regla de aislamiento

- `space/app/main.py` usa `/tmp/cs240-data/auth/sessions.sqlite3` exclusivamente para sesiones locales de autenticación.
- Cada negocio tiene su propia base operativa en `/tmp/cs240-data/businesses/<business_id>/controlsystem240.sqlite3`.
- El esquema de autenticación no crea tablas de ventas, productos ni tablas importadas de Access.
- Las tablas operativas genéricas y las tablas importadas `legacy__*` se crean dentro del archivo SQLite del negocio seleccionado.
- El middleware selecciona el archivo mediante un `ContextVar` por solicitud; no se usa una base de datos operativa global.
- El RPC de Supabase `cs240_db_save/load` se mantiene únicamente como compatibilidad para respaldos antiguos y está limitado por tamaño.

## Base de demostración

El negocio existente `mi primera cadena / mi primer negocio` (ID `35f740e3-5d3e-49db-b26e-0fa7ca84b8c0`) es el único destino automático del `data.CAB` público de demostración. El archivo se importa en su SQLite dedicado. No se importa en el almacén de autenticación ni en bases de clientes.

## Persistencia por negocio

- El archivo Access original se conserva por negocio en `businesses/<business_id>/data.CAB` dentro del Dataset privado de Hugging Face.
- La base SQLite operativa se guarda como snapshot gzip con hash SHA-256 en `businesses/<business_id>/database/<timestamp>-<hash>.sqlite3.gz`.
- El manifiesto `database/manifest.json` se publica después del snapshot; si se interrumpe una carga, el manifiesto anterior sigue apuntando a una versión válida.
- En la restauración se verifica negocio, ruta, SHA-256 e integridad SQLite antes del reemplazo atómico.
- Los snapshots omiten sesiones locales y las tablas originales sensibles `legacy__Usuarios` y `legacy__Config`.
- La interfaz personalizada se conserva en una ruta independiente: `businesses/<business_id>/interface/manifest.json`.

## Límites de operación

La sincronización local requiere Windows encendido y sesión vigente. La instancia Free de Hugging Face puede dormir; la persistencia vive en el Dataset privado y no depende de que el Space permanezca despierto.

## Verificación necesaria antes de producción

Las pruebas automatizadas cubren el aislamiento físico entre dos archivos SQLite, el almacén de autenticación, el snapshot por negocio y la eliminación de tablas sensibles del snapshot. Aún se requieren pruebas de aceptación con usuarios/negocios distintos, restauración después de reiniciar el Space, comparación completa de operaciones e informes contra el programa original y verificación del instalador en Windows real.


The source archive inventory is generated in CI without exporting account credentials.
