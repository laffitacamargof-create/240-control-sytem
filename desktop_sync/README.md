# 240 Control System — Instalador de escritorio para Windows

**Versión del paquete de escritorio: 0.1.2 (beta).** Instalador, desinstalador y comprobación de actualizador validados automáticamente en Windows CI. La publicación oficial se adjunta como Release de GitHub. Esta compilación incorpora ejecución oculta en segundo plano, reconfiguración guiada y accesos directos para sincronizar y actualizar.

El instalador incluye dos componentes: un sincronizador en segundo plano y **ControlSystem240Manager**, una interfaz Windows para configurar la base, guardar credenciales cifradas, ejecutar sincronizaciones manuales, consultar el registro y abrir OptimaVentas. El sincronizador complementa OptimaVentas. No reemplaza la aplicación original, no abre Access para escritura y nunca descarga ni sustituye el archivo local `data.CAB`.

## Instalación

1. Descarga `ControlSystem240-Setup.exe` desde la sección **Releases** del repositorio.
2. Ejecuta el instalador. No necesita instalar Python y se instala en el perfil del usuario, sin pedir permisos de administrador.
3. En el asistente de configuración, selecciona el `data.CAB` real de OptimaVentas. Introduce también la licencia general; se guarda cifrada con DPAPI en el perfil del usuario y nunca se muestra en los registros.
4. Desde la aplicación web, entra en el negocio correcto, pulsa **Vincular escritorio** y genera un token. Pégalo en el cuadro que abre el instalador. El token se cifra con Windows DPAPI y queda vinculado a esa cuenta de Windows.
5. El instalador registra dos tareas del Programador de tareas y deja accesos directos en el menú Inicio:
   - **240 Control System - Desktop Sync**: vigila el archivo y sincroniza una copia cuando está cerrado y estable.
   - **240 Control System - Actualizaciones**: comprueba diariamente si existe una versión nueva y la instala automáticamente.
- En el menú Inicio y el escritorio queda **Administrador de escritorio**, desde donde puedes guardar la configuración, sincronizar ahora, consultar el registro y abrir la aplicación original. También quedan accesos para **Reconfigurar sincronización**, **Sincronizar ahora** y **Buscar actualizaciones**. El agente programado se ejecuta oculto y escribe su diagnóstico en el archivo de registro.

## Seguridad y comportamiento

- La aplicación original sigue siendo el único proceso que escribe en `data.CAB`.
- El sincronizador exige acceso exclusivo, ausencia de archivos de bloqueo Jet/ACE, 15 segundos de estabilidad y una copia temporal verificada mediante SHA-256.
- Si OptimaVentas está abierto, el archivo cambia, la red falla o el servidor rechaza la carga, no borra datos y vuelve a intentarlo.
- El token se cifra con DPAPI en el perfil Windows; no se comparte entre usuarios ni equipos.
- El actualizador solo descarga el instalador adjunto a una Release oficial de este repositorio. Si GitHub publica el digest SHA-256 del activo, lo comprueba antes de ejecutarlo.
- El registro del actualizador se guarda en `%LOCALAPPDATA%\ControlSystem240\updater.log`.

## Diagnóstico y desinstalación

- Para revisar la sincronización, abre el Programador de tareas y consulta **240 Control System - Desktop Sync**.
- Para revisar actualizaciones, consulta `%LOCALAPPDATA%\ControlSystem240\updater.log`.
- Para una prueba puntual, abre PowerShell y ejecuta `ControlSystem240.exe --once` desde la carpeta de instalación.
- La desinstalación elimina las dos tareas programadas y el programa. El archivo `data.CAB` nunca se modifica ni se elimina.
- Si el token se revoca, se pierde el perfil Windows o se cambia de negocio, vuelve a vincular el escritorio desde la web y configura de nuevo el token.

## Alcance de esta primera versión

El instalador automatiza la instalación, las tareas de Windows y las actualizaciones del sincronizador. El agente programado corre en segundo plano; el usuario puede forzar una sincronización o reconfigurar el token desde los accesos del menú Inicio. No es un reemplazo de OptimaVentas ni una migración de su interfaz WinForms. La sincronización debe validarse con la instalación real de Jet/ACE y el archivo CAB del usuario cuando el PC esté disponible.
## Licencia general

El cliente exige una licencia en su configuración local y la transmite por HTTPS en el encabezado `X-CS240-License`. El servidor puede imponer la validación configurando los secretos `CS240_GENERAL_LICENSE` (valor de licencia) y `CS240_REQUIRE_GENERAL_LICENSE=1` en el entorno privado del Space. No publiques esos valores en GitHub ni en el instalador. Si el requisito está activado sin el secreto del servidor, la sincronización se bloquea de forma segura.

## Administrador de escritorio

El ejecutable `ControlSystem240Manager.exe` ofrece una interfaz gráfica para seleccionar `data.CAB`, guardar endpoint, token y licencia, lanzar una sincronización puntual, revisar `sync.log` y abrir `OptimaVentas.exe` si se configura su ruta. Los secretos se guardan cifrados con DPAPI. La interfaz no modifica la base Access ni sustituye la lógica de OptimaVentas.

## Secretos necesarios para activar funciones protegidas

En **GitHub → Settings → Secrets and variables → Actions** crea estos secretos del repositorio:

- `ELTOQUE_API_TOKEN`: token privado emitido por elTOQUE para habilitar la tasa automática.
- `CS240_GENERAL_LICENSE`: licencia general privada del sincronizador Windows.

El workflow de despliegue copia esos valores directamente a los secretos del Hugging Face Space sin imprimirlos. Cuando detecta la licencia, activa también `CS240_REQUIRE_GENERAL_LICENSE=1`. No introduzcas estos valores en archivos, commits, issues ni mensajes públicos.

## Protección de escritura y uso simultáneo

Antes de crear una copia, el agente comprueba que OptimaVentas/Sistema de Ventas no esté ejecutándose, que no existan bloqueos Jet/ACE y que no haya otro escritor coordinado mediante el mutex de Windows. Si no puede comprobarlo, se detiene de forma conservadora. La sincronización actual es de solo lectura y no escribe de vuelta en data.CAB.
