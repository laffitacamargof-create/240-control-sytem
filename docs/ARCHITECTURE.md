# Arquitectura técnica — 240 Control System

## Visión general
240 Control System separa la interfaz de consulta, el servicio API, el almacenamiento multiempresa y el agente Windows que sincroniza una copia de la base de datos heredada.

```text
Usuarios web / Android / Windows Web
              |
      GitHub Pages / Vercel
              |
       API FastAPI (Space)
              |
   Auth + registro de tenants
       /             \
   Cadena A          Cadena B
   Negocio 1         Negocio 2
       |                 |
  SQLite tenant     SQLite tenant
       |                 |
  Importación de Access / informes / auditoría
              ^
              |
 Windows Desktop Sync -> API de sincronización
              |
      OptimaVentas data.CAB (origen local)
```

## Tecnologías observadas en el repositorio
- **Frontend:** HTML, CSS y JavaScript nativo; aplicación instalable PWA mediante Web App Manifest y Service Worker.
- **Backend:** Python, FastAPI, Pydantic y HTTPX.
- **Servidor de publicación:** Hugging Face Spaces con Gradio Server como punto de entrada ASGI.
- **Datos de identidad y aprovisionamiento:** Supabase Auth/Postgres con migraciones SQL y políticas de seguridad.
- **Compatibilidad heredada:** Microsoft Access/Jet y lectura/importación a SQLite.
- **Cliente Windows:** Python empaquetado con PyInstaller, PowerShell e Inno Setup; protección local de tokens mediante Windows DPAPI.
- **Android:** Kotlin, Android WebView y Gradle.
- **Windows web de consulta:** Electron con Chromium, instalador NSIS y acceso directo a la interfaz web por HTTPS.
- **Windows Desktop Manager:** Python, Tkinter y PyInstaller; administra la configuración DPAPI y ejecuta sincronizaciones puntuales. El agente de sincronización conserva la ejecución programada mediante el Programador de tareas.
- **CI/CD:** GitHub Actions para validación, APK, instalador Windows y publicación web/Space.

## Aislamiento multiempresa
La jerarquía lógica es plataforma → cadena → negocio. La identidad activa debe resolverse en el servidor; no se confía en identificadores enviados por el navegador para conceder acceso. La configuración predeterminada de cada cadena se almacena en `cs240_private.chain_settings`; las excepciones de cada negocio se almacenan en `cs240_private.business_settings`. El negocio hereda los valores de la cadena cuando no tiene una excepción propia. Las funciones RPC validan el token de sesión, el rol y que solo el usuario principal de la cadena pueda modificar los valores compartidos. Las tablas privadas tienen RLS habilitado y no conceden acceso directo a `anon` ni `authenticated`.

## Seguridad
- Los secretos de servidor (Supabase service role, token de elTOQUE, claves de proveedores IA y secreto de licencias) solo se configuran como variables secretas del entorno.
- Nunca se incluyen credenciales privadas en el repositorio ni en artefactos públicos.
- RLS y políticas de autorización protegen las tablas expuestas.
- Las autorizaciones MCP son revocables y limitadas por negocio.
- El sincronizador de escritorio cifra el token local mediante DPAPI y no sustituye el archivo Access original.

## Estructura
- `space/app/`: API, autenticación, lógica heredada, operaciones, informes, extensiones empresariales y auditoría.
- `space/static/`: interfaz web estándar, PWA, iconos y Service Worker.
- `android/`: contenedor Android de consulta.
- `desktop_web/`: aplicación Electron Windows para consulta directa de la web.
- `desktop_sync/`: agente y empaquetado Windows para sincronización local.
- `supabase/migrations/`: evolución del esquema y controles de seguridad.
- `.github/workflows/`: automatización de compilación y despliegue.
- `docs/`: manual y documentación de arquitectura.
- `legacy/OptimaVentas/`: paquete heredado organizado (recursos, proyecto y archivo fuente disponible).

## Objetivos de ingeniería
1. Mantener la lógica empresarial original y no reemplazarla por una implementación parcial.
2. Separar los datos de cada cadena y negocio.
3. Permitir consulta web/móvil y sincronización local Windows.
4. Asegurar que las credenciales y licencias no sean públicas.
5. Automatizar pruebas y entregas reproducibles.
6. Documentar diferencias entre funciones implementadas, verificadas y pendientes.

## Resultados y límites
El repositorio contiene una interfaz web/PWA, backend, migraciones, cliente Android, sincronizador Windows, pruebas automatizadas y workflows de CI/CD. La presencia de un módulo o workflow no equivale a que una versión esté publicada ni probada en un equipo real. El estado de cada entrega debe registrarse con el resultado de GitHub Actions y pruebas de aceptación.
