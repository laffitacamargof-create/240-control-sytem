# 240 Control System — Instalador de escritorio para Windows

**Versión del paquete de escritorio: 0.3.4 (beta).** Instalador nativo Windows de 64 bits de principio a fin (`installer.c`, compilado con MSVC en Windows CI y con MinGW para probarlo en Wine 64), desinstalador y comprobación de actualizador validados automáticamente en Windows CI. El instalador Inno Setup anterior se retiró porque su cargador es siempre de 32 bits. También se publica `ControlSystem240-Portable-x64.zip`. La publicación oficial se adjunta como Release de GitHub.

El instalador incluye dos componentes: un sincronizador en segundo plano y **ControlSystem240Manager**, una interfaz Windows para configurar la base, guardar credenciales cifradas, ejecutar sincronizaciones manuales, consultar el registro y abrir OptimaVentas. El sincronizador complementa OptimaVentas. No reemplaza la aplicación original, no abre Access para escritura y nunca descarga ni sustituye el archivo local `data.CAB`.

## Instalación

1. Descarga `ControlSystem240-Setup.exe` desde la sección **Releases** del repositorio.
2. Ejecuta el instalador (64 bits). No necesita instalar Python y se instala en el perfil del usuario, sin pedir permisos de administrador.
3. El alta va por pantallas separadas:
   - **Pantalla 1 · Licencia general:** solo la licencia. No se pide usuario ni contraseña de plataforma. La licencia se verifica en el servidor y no se guarda.
   - **Pantalla 2 · Crear establecimiento del negocio:** nombre del establecimiento del negocio, nombre de la cuenta local, contraseña local y su confirmación, y selección del archivo `data.CAB`. La cuenta local solo abre el sincronizador en este Windows si hay que cambiar algo; se queda local y nunca se valida en el servidor.
   - **Pantalla 3 · Negocio:** si tu negocio ya existe, búscalo entre los que aparecen y escoge el tuyo; si no existe, créalo ahí. El establecimiento del negocio se añade automáticamente a ese negocio y su token de sincronización se emite solo: no hay que buscar ningún token.
4. Al terminar la instalación se registran dos tareas del Programador de tareas y la sincronización de la base seleccionada empieza **automáticamente** (no hay botón de sincronizar):
   - **240 Control System - Desktop Sync**: vigila el archivo y sincroniza una copia cuando está cerrado y estable.
   - **240 Control System - Actualizaciones**: comprueba diariamente si existe una versión nueva y la instala automáticamente.
- En el menú Inicio y el escritorio queda **Administrador de escritorio** (se abre con la cuenta local), desde donde puedes guardar la configuración, consultar el registro y abrir la aplicación original. También quedan accesos para **Reconfigurar sincronización** y **Buscar actualizaciones**. El agente programado se ejecuta oculto y escribe su diagnóstico en el archivo de registro.

## Seguridad y comportamiento

- La aplicación original sigue siendo el único proceso que escribe en `data.CAB`.
- El sincronizador exige acceso exclusivo, ausencia de archivos de bloqueo Jet/ACE, 15 segundos de estabilidad y una copia temporal verificada mediante SHA-256.
- Si OptimaVentas está abierto, el archivo cambia, la red falla o el servidor rechaza la carga, no borra datos y vuelve a intentarlo.
- El token se cifra con DPAPI en el perfil Windows; no se comparte entre usuarios ni equipos.
- La cuenta local y su contraseña solo existen en este equipo (hash local cifrado con DPAPI); nunca se envían ni se validan en el servidor.
- El actualizador solo descarga el instalador adjunto a una Release oficial de este repositorio. Si GitHub publica el digest SHA-256 del activo, lo comprueba antes de ejecutarlo.
- El registro del actualizador se guarda en `%LOCALAPPDATA%\ControlSystem240\updater.log`.

## Diagnóstico y desinstalación

- Para revisar la sincronización, abre el Programador de tareas y consulta **240 Control System - Desktop Sync**.
- Para revisar actualizaciones, consulta `%LOCALAPPDATA%\ControlSystem240\updater.log`.
- Para una prueba puntual, abre PowerShell y ejecuta `ControlSystem240.exe --once` desde la carpeta de instalación.
- La desinstalación elimina las dos tareas programadas y el programa. El archivo `data.CAB` nunca se modifica ni se elimina.
- Si el token se revoca, se pierde el perfil Windows o se cambia de establecimiento del negocio, vuelve a vincular el escritorio desde la web y configura de nuevo el token.

## Alcance de esta primera versión

El instalador automatiza la instalación, las tareas de Windows y las actualizaciones del sincronizador. El agente programado corre en segundo plano; el usuario puede forzar una sincronización o reconfigurar el token desde los accesos del menú Inicio. No es un reemplazo de OptimaVentas ni una migración de su interfaz WinForms. La sincronización debe validarse con la instalación real de Jet/ACE y el archivo CAB del usuario cuando el PC esté disponible.
## Licencia general

El cliente exige una licencia en su configuración local y la transmite por HTTPS en el encabezado `X-CS240-License`. El servidor puede imponer la validación configurando los secretos `CS240_GENERAL_LICENSE` (valor de licencia) y `CS240_REQUIRE_GENERAL_LICENSE=1` en el entorno privado del Space. No publiques esos valores en GitHub ni en el instalador. Si el requisito está activado sin el secreto del servidor, la sincronización se bloquea de forma segura.

## Administrador de escritorio

El ejecutable `ControlSystem240Manager.exe` ofrece una interfaz gráfica para seleccionar `data.CAB`, guardar endpoint y rutas, revisar `sync.log` y abrir `OptimaVentas.exe` si se configura su ruta. Los secretos se guardan cifrados con DPAPI. La interfaz no modifica la base Access ni sustituye la lógica de OptimaVentas.

## Secretos necesarios para activar funciones protegidas

En **GitHub → Settings → Secrets and variables → Actions** crea estos secretos del repositorio:

- `ELTOQUE_API_TOKEN`: token privado emitido por elTOQUE para habilitar la tasa automática.
- `CS240_GENERAL_LICENSE`: licencia general privada del sincronizador Windows.

El workflow de despliegue copia esos valores directamente a los secretos del Hugging Face Space sin imprimirlos. Cuando detecta la licencia, activa también `CS240_REQUIRE_GENERAL_LICENSE=1`. No introduzcas estos valores en archivos, commits, issues ni mensajes públicos.

## Protección de escritura y uso simultáneo

Antes de crear una copia, el agente comprueba que OptimaVentas/Sistema de Ventas no esté ejecutándose, que no existan bloqueos Jet/ACE y que no haya otro escritor coordinado mediante el mutex de Windows. Si no puede comprobarlo, se detiene de forma conservadora. La sincronización actual es de solo lectura y no escribe de vuelta en data.CAB.

## Release desktop-v0.3.4

Publicación oficial del instalador x64 del sincronizador y del portable x64, con `SHA256SUMS.txt`.

Version 0.3.8: candado, contrasena local por negocio cambiable desde panel, persistencia y autoactualizacion.
