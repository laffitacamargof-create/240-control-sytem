# Control System 240 — Instalador de escritorio para Windows

**Versión inicial del sincronizador: 0.1.0.** Instalador, desinstalador y comprobación de actualizador validados automáticamente en Windows CI. La publicación oficial se adjunta como Release de GitHub. Esta compilación incorpora ejecución oculta en segundo plano, reconfiguración guiada y accesos directos para sincronizar y actualizar.

El instalador configura un sincronizador complementario para OptimaVentas. No reemplaza la aplicación original, no abre Access para escritura y nunca descarga ni sustituye el archivo local `data.CAB`.

## Instalación

1. Descarga `ControlSystem240-Setup.exe` desde la sección **Releases** del repositorio.
2. Ejecuta el instalador. No necesita instalar Python y se instala en el perfil del usuario, sin pedir permisos de administrador.
3. En el asistente de configuración, selecciona el `data.CAB` real de OptimaVentas.
4. Introduce la licencia de instalación cuando se solicite. Se verifica por HTTPS contra Supabase; no se guarda en el equipo ni se incluye en el ejecutable. La nube devuelve un token de activación aleatorio, limitado a 365 días.
5. Desde la aplicación web, entra en el negocio correcto, pulsa **Vincular escritorio** y genera un token de sincronización. Introdúcelo cuando lo solicite el asistente. La activación y el token del negocio se cifran juntos con Windows DPAPI. En la primera sincronización, la activación queda vinculada a ese negocio y no puede utilizarse con otro.
6. El instalador registra dos tareas del Programador de tareas y deja accesos directos en el menú Inicio:
   - **240 Control System - Desktop Sync**: vigila el archivo y sincroniza una copia cuando está cerrado y estable.
   - **240 Control System - Actualizaciones**: comprueba diariamente si existe una versión nueva y la instala automáticamente.
- En el menú Inicio quedan accesos para **Reconfigurar sincronización**, **Sincronizar ahora** y **Buscar actualizaciones**. El agente programado se ejecuta oculto y escribe su diagnóstico en el archivo de registro.

## Seguridad y comportamiento

- La aplicación original sigue siendo el único proceso que escribe en `data.CAB`.
- El sincronizador exige acceso exclusivo, ausencia de archivos de bloqueo Jet/ACE, 15 segundos de estabilidad y una copia temporal verificada mediante SHA-256.
- Si OptimaVentas está abierto, el archivo cambia, la red falla o el servidor rechaza la carga, no borra datos y vuelve a intentarlo.
- El token del negocio y el token de activación se cifran con DPAPI en el perfil Windows; no se comparten entre usuarios de Windows.
- La contraseña de licencia solo se introduce durante el asistente, se verifica en la nube y nunca se persiste. Supabase Vault la almacena cifrada; la base de datos solo guarda hashes de los tokens de activación.
- Cada activación se vincula al primer negocio sincronizado, vence a los 365 días y puede revocarse desde la administración de Supabase.
- El actualizador solo descarga el instalador adjunto a una Release oficial de este repositorio. Si GitHub publica el digest SHA-256 del activo, lo comprueba antes de ejecutarlo.
- El registro del actualizador se guarda en `%LOCALAPPDATA%\ControlSystem240\updater.log`.

## Diagnóstico y desinstalación

- Para revisar la sincronización, abre el Programador de tareas y consulta **240 Control System - Desktop Sync**.
- Para revisar actualizaciones, consulta `%LOCALAPPDATA%\ControlSystem240\updater.log`.
- Para una prueba puntual, abre PowerShell y ejecuta `ControlSystem240.exe --once` desde la carpeta de instalación.
- La desinstalación elimina las dos tareas programadas y el programa. El archivo `data.CAB` nunca se modifica ni se elimina.
- Si se revoca el token, vence la activación, se pierde el perfil Windows o se cambia de negocio, vuelve a ejecutar **Reconfigurar sincronización** y completa otra vez la activación en la nube y el token del negocio.
- Las instalaciones anteriores a la licencia en la nube deben reconfigurarse antes de volver a sincronizar.

## Alcance de esta primera versión

El instalador automatiza la instalación, las tareas de Windows y las actualizaciones del sincronizador. El agente programado corre en segundo plano; el usuario puede forzar una sincronización o reconfigurar el token desde los accesos del menú Inicio. No es un reemplazo de OptimaVentas ni una migración de su interfaz WinForms. La sincronización debe validarse con la instalación real de Jet/ACE y el archivo CAB del usuario cuando el PC esté disponible.