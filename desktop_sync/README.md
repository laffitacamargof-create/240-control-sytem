# 240 Control System — Instalador de escritorio para Windows

**Sincronizador complementario: 0.1.x.** Instalador, desinstalador y comprobación de actualizador validados automáticamente en Windows CI. La publicación oficial se adjunta como Release de GitHub. Esta compilación incorpora ejecución oculta en segundo plano, reconfiguración guiada y accesos directos para sincronizar y actualizar.

El instalador actual configura un sincronizador complementario para OptimaVentas. **Todavía no instala el nuevo ERP de escritorio ni reproduce toda la lógica empresarial original.** No abre Access para escritura y nunca descarga ni sustituye el archivo local `data.CAB`.

## Instalación

1. Descarga `ControlSystem240-Setup.exe` desde la sección **Releases** del repositorio.
2. Ejecuta el instalador. No necesita instalar Python y se instala en el perfil del usuario, sin pedir permisos de administrador.
3. En el asistente de configuración, selecciona el `data.CAB` real de OptimaVentas.
4. Desde la aplicación web, entra en el negocio correcto, pulsa **Vincular escritorio** y genera un token. Pégalo en el cuadro que abre el instalador. El token se cifra con Windows DPAPI y queda vinculado a esa cuenta de Windows.
5. El instalador registra dos tareas del Programador de tareas y deja accesos directos en el menú Inicio:
   - **240 Control System - Desktop Sync**: vigila el archivo y sincroniza una copia cuando está cerrado y estable.
   - **240 Control System - Actualizaciones**: comprueba diariamente si existe una versión nueva y la instala automáticamente.
- En el menú Inicio quedan accesos para **Reconfigurar sincronización**, **Sincronizar ahora** y **Buscar actualizaciones**. El agente programado se ejecuta oculto y escribe su diagnóstico en el archivo de registro.

## Seguridad y comportamiento

- La aplicación original sigue siendo el único proceso que escribe en `data.CAB`.
- El agente queda instalado como tarea automática al iniciar sesión y reintenta cada 30 segundos. Si Sistema Ventas está abierto o Jet/ACE mantiene bloqueada la base, deja la sincronización pendiente; cuando el programa cierra la base y el archivo permanece estable durante 15 segundos, genera una copia temporal, verifica SHA-256 y la envía. Así el usuario puede seguir usando el ejecutable antiguo sin un selector ni cambiar su flujo de trabajo; la sincronización se completa automáticamente en la primera ventana segura. No copia una base abierta ni fuerza el cierre del programa.
- Si OptimaVentas está abierto, el archivo cambia, la red falla o el servidor rechaza la carga, conserva la base local y reintenta. La carga se difiere hasta que Jet/ACE libere el archivo.\n- El sincronizador también pausa la carga si detecta el proceso del ejecutable antiguo o el mutex de escritor del futuro cliente nuevo.\n- El módulo `writer_guard.py` proporciona el lease/mutex que el nuevo cliente deberá mantener durante toda sesión de escritura. Esta protección todavía no sustituye la integración en el ejecutable empresarial nuevo.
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