# Control System 240 Desktop

Aplicación local Windows que protege el acceso con una contraseña independiente por computadora y abre la plataforma empresarial web en una ventana de escritorio.

## Qué hace esta primera versión
- Puerta de acceso local con contraseña almacenada mediante PBKDF2-HMAC-SHA256 y salt aleatorio.
- Cuentas locales múltiples, cada una con su propia contraseña PBKDF2. La contraseña se puede cambiar y cada cuenta se puede recuperar con la llave maestra.
- La llave maestra se introduce en el primer inicio y se guarda en Windows Credential Manager mediante `keyring`; nunca se incluye en el código ni en el ejecutable. Debe registrarse en cada perfil Windows donde se instale la aplicación.
- Abre la plataforma web empresarial dentro de la aplicación.
- Añade controles de escritorio para sincronizar el archivo Access del negocio seleccionado, añadir negocios, crear cadenas y cambiar la contraseña local.
- La sincronización envía el archivo por HTTPS al endpoint privado del negocio seleccionado; el servidor valida/importa la base, guarda el snapshot SQLite por negocio y el gateway la archiva en el bucket privado Supabase `cs240-business-data/<business_id>/data.CAB`.

## Requisitos
Windows 10/11 de 64 bits y Python 3.11 para desarrollo.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\control_system_desktop.py
```

## Construir ejecutable
```powershell
pyinstaller --noconfirm --clean --windowed --name "ControlSystem240" --collect-all webview --collect-all keyring src\control_system_desktop.py
```

El ejecutable aparecerá en `dist\ControlSystem240\ControlSystem240.exe` (onedir). El instalador de distribución debe incluir los runtimes de WebView2 requeridos por pywebview.

## Seguridad y despliegue
- No copiar `data.CAB`, tokens, contraseñas ni secretos al repositorio.
- La llave maestra no está embebida; se registra al primer inicio en el almacén de credenciales de Windows.
- Cada sincronización requiere una sesión web autenticada y un negocio seleccionado.
- La API web debe desplegarse antes de usar las acciones de sincronización y creación de cadenas/negocios.

## Secretos necesarios antes de desplegar el backend actualizado

El código ya no contiene la antigua llave de aplicación incrustada. Antes de desplegar `space/app/main.py`, configura `CS240_APP_AUTH_KEY` como secreto del Space y actualiza el hash correspondiente en `cs240_private.app_keys`. El gateway de Supabase necesita `HF_SPACE_TOKEN` para acceder al Space privado y `SUPABASE_SERVICE_ROLE_KEY` para archivar el fichero original en el bucket privado. No publiques esos valores ni los introduzcas en este repositorio.

El esquema SQL de cadenas, negocios y almacenamiento privado está en `supabase/migrations/`. Las migraciones de provisión y bucket ya se ejecutaron en el proyecto Supabase conectado, pero el nuevo gateway de almacenamiento todavía debe desplegarse después de verificar los secretos. Hasta entonces, no uses el botón de sincronización como si la copia original ya estuviera archivada en la nube.

## Estado de la compilación

La compilación Windows se realiza en GitHub Actions sobre Windows 2022/Windows-latest. El ejecutable requiere Microsoft Edge WebView2 Runtime, que suele estar presente en Windows 10/11 actualizado. La compilación no equivale a una prueba interactiva en una computadora real.


## Extensiones por cliente (nueva arquitectura)

- Cada negocio tiene su propio manifiesto de interfaz declarativa; si existe y está validado, la API informa `mode=custom`. Si no existe, informa `mode=default` y la aplicación debe cargar la interfaz estándar de GitHub.
- Se creó el Dataset privado de Hugging Face `francilaffita1027/controlsystem240-business-ui` para guardar el paquete de cada negocio. En `businesses/<business_id>/` se almacenan tanto `data.CAB` como `interface/manifest.json`. En la configuración del Space hay que añadir los secretos `HF_TOKEN` (token de escritura limitado a ese Dataset) y `CS240_CUSTOM_UI_REPO=francilaffita1027/controlsystem240-business-ui`. No se debe usar un token de escritura global en el navegador.
- Rutas de personalización: `GET/PUT/DELETE /api/business/interface`. El backend guarda JSON declarativo, no código JavaScript arbitrario. El editor visual y la renderización completa de módulos personalizados quedan como siguiente etapa.
- API externa de lectura: `GET /external/v1/read/{catalog|sales|inventory|reports}`. El administrador crea/revoca claves desde `/api/integrations/clients`; la clave se envía en `x-cs240-integration-key` junto con `x-cs240-business-id`.
- Servidor MCP: `POST /mcp`, herramientas `list_resources` y `read_resource`. Usa las mismas dos cabeceras de integración y solo ofrece lectura. Las claves quedan vinculadas al negocio y a scopes de lectura.
- No se debe desplegar a producción hasta configurar los secretos, completar la conexión del editor visual y ejecutar la prueba de aislamiento con dos negocios.
