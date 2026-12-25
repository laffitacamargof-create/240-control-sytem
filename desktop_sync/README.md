# Control System 240 — Instalador de escritorio para Windows

**Versión del sincronizador: 0.3.2.** Instalador, desinstalador y comprobación de actualizador validados automáticamente en Windows CI. La publicación oficial se adjunta como Release de GitHub. Esta compilación incorpora ejecución oculta en segundo plano, reconfiguración guiada y accesos directos para sincronizar y actualizar.

El instalador configura un sincronizador complementario para OptimaVentas. No reemplaza la aplicación original, no abre Access para escritura y nunca descarga ni sustituye el archivo local `data.CAB`.

## Instalación

1. Descarga `ControlSystem240-Setup.exe` desde la sección **Releases** del repositorio.
2. Ejecuta el instalador. No necesita instalar Python y se instala en el perfil del usuario, sin pedir permisos de administrador.
3. Se abre una ventana guiada visible (sin consola negra). Introduce la licencia general; Supabase la verifica por HTTPS. La licencia no se guarda en el equipo ni se incluye en el ejecutable.
4. Introduce el nombre del establecimiento del negocio y su contraseña local.
5. Selecciona el `data.CAB` existente o crea una copia local desde una plantilla Access válida de OptimaVentas. No se crea un archivo Access vacío sin las tablas originales.
6. Elige un negocio existente e introduce su contraseña, que se verifica en Supabase, o crea un negocio nuevo con nombre y contraseña.
7. Solo después de validar los datos y el archivo local, el servidor registra el establecimiento del negocio, lo vincula al negocio, crea su almacenamiento privado `businesses/<business_id>/data.CAB` y emite el token de sincronización. El agente guarda la configuración cifrada con Windows DPAPI. No hay que copiar ni pegar tokens.
8. El instalador registra dos tareas del Programador de tareas y deja accesos directos en el menú Inicio:
   - **240 Control System - Desktop Sync**: vigila el archivo y sincroniza una copia cuando está cerrado y estable.
   - **240 Control System - Actualizaciones**: comprueba diariamente si existe una versión nueva y la instala automáticamente.
9. En el menú Inicio quedan accesos para **Cambiar base local**, **Sincronizar ahora** y **Buscar actualizaciones**. El agente programado se ejecuta oculto y escribe su diagnóstico en el archivo de registro.

## Seguridad y comportamiento

- La aplicación original sigue siendo el único proceso que escribe en `data.CAB`.
- El sincronizador exige acceso exclusivo, ausencia de archivos de bloqueo Jet/ACE, 15 segundos de estabilidad y una copia temporal verificada mediante SHA-256.
- Si OptimaVentas está abierto, el archivo cambia, la red falla o el servidor rechaza la carga, no borra datos y vuelve a intentarlo.
- El token del establecimiento del negocio y el token de activación se cifran con DPAPI en el perfil Windows; no se comparten entre usuarios de Windows.
- La licencia general solo se introduce durante el asistente y se verifica en la nube. No se persiste. La contraseña de negocio se guarda como hash en Supabase y la contraseña local del establecimiento del negocio se guarda como hash en `cs240_private.user_credentials`.
- Cada activación se vincula al primer establecimiento del negocio sincronizado, vence a los 365 días y puede revocarse directamente en Supabase.
- El actualizador solo descarga el instalador adjunto a una Release oficial de este repositorio. Si GitHub publica el digest SHA-256 del activo, lo comprueba antes de ejecutarlo.
- El registro del actualizador se guarda en `%LOCALAPPDATA%\ControlSystem240\updater.log`.

## Diagnóstico y desinstalación

- Para revisar la sincronización, abre el Programador de tareas y consulta **240 Control System - Desktop Sync**.
- Para revisar actualizaciones, consulta `%LOCALAPPDATA%\ControlSystem240\updater.log`.
- Para una prueba puntual, abre PowerShell y ejecuta `ControlSystem240.exe --once` desde la carpeta de instalación.
- La desinstalación elimina las dos tareas programadas y el programa. El archivo `data.CAB` nunca se modifica ni se elimina.
- Si se revoca el token, vence la activación, se pierde el perfil Windows o se cambia de establecimiento del negocio, vuelve a ejecutar **Reconfigurar sincronización** y completa otra vez la activación en la nube y el token del establecimiento del negocio.
- Las instalaciones anteriores a la licencia en la nube deben reconfigurarse antes de volver a sincronizar.

## Alcance de esta versión

El instalador guía el alta de establecimiento del negocio, verifica la contraseña del negocio, prepara la base local desde una plantilla válida, crea el vínculo de tenant en Supabase, emite el token, instala las tareas de Windows y configura las actualizaciones del sincronizador. El agente programado corre en segundo plano y sincroniza el establecimiento del negocio creado. No es un reemplazo de OptimaVentas ni una migración de su interfaz WinForms. La sincronización debe validarse con la instalación real de Jet/ACE y el archivo CAB del usuario cuando el PC esté disponible.