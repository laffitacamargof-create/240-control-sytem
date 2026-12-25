# 240 Control System — Manual de usuario y operación

## Propósito
Plataforma de gestión comercial para consultar información empresarial, operar con la base de datos del sistema de ventas original y administrar negocios y establecimientos del negocio separados.

## Aplicaciones previstas
1. **Web/PWA de consulta:** interfaz web publicada y susceptible de instalarse como aplicación desde el navegador.
2. **Android de consulta:** contenedor Android que abre la aplicación web remota. Requiere conexión a Internet para consultar datos.
3. **Windows de consulta web:** aplicación Electron que abre la misma plataforma web por HTTPS, sin guardar la base de datos local.
4. **Windows Desktop Sync:** cliente local complementario para Windows que vigila el archivo Access `data.CAB` y transmite una copia estable al servicio. No reemplaza OptimaVentas ni escribe sobre el archivo original.


## Inicio de uso
1. Abrir la URL web publicada.
2. Iniciar sesión con una cuenta provisionada por el administrador.
3. Seleccionar el negocio y el establecimiento del negocio autorizado.
4. Consultar los módulos habilitados.
5. Para sincronizar el escritorio, generar un token desde el establecimiento del negocio correcto y completar el asistente del cliente Windows.

## Informes
Los reportes se consultan desde los módulos de informes. La visualización gráfica permite seleccionar tipo, dimensión, métrica y cantidad de registros. El botón **Descargar informe PDF** prepara una versión imprimible con los datos y, si la gráfica está visible, la incluye. En el diálogo de impresión se elige **Guardar como PDF**.

## Monedas
El conversor admite CUP, USD y EUR en ambos sentidos. La modalidad automática consulta la API oficial de tasas de elTOQUE desde el servidor, mantiene una caché temporal y muestra la fecha de actualización. La credencial emitida por el proveedor se configura como secreto `ELTOQUE_API_TOKEN` en Hugging Face Spaces; nunca se incluye en JavaScript público. La modalidad manual permite introducir USD/CUP y EUR/CUP por separado y guarda las tasas en el navegador para el establecimiento del negocio activo. La tasa de elTOQUE es referencial, no oficial ni un precio garantizado de transacción.

## Seguridad
- No publicar contraseñas, tokens, claves API, licencias ni archivos `.env`.
- Mantener el Space que contiene datos empresariales como privado.
- Utilizar cuentas individuales, autorización por negocio/establecimiento y tokens revocables.
- No compartir el archivo real `data.CAB` en repositorios públicos.
- La clave de activación del sincronizador se guarda cifrada con DPAPI en Windows y se valida en servidor cuando `CS240_GENERAL_LICENSE` está configurado. Para exigirla, configura también `CS240_REQUIRE_GENERAL_LICENSE=1` en los secretos del Space. No se incrusta como secreto en un ejecutable.

## Instalación Android
El proyecto Android está en `android/`. El proyecto Windows de consulta web está en `desktop_web/` y su workflow genera un instalador NSIS. El flujo `.github/workflows/build-android-apk.yml` compila un APK beta de depuración. La firma de publicación requiere una keystore privada gestionada como secreto del proceso de CI.

## Instalación Windows
El cliente está en `desktop_sync/`. El flujo `.github/workflows/build-windows-installer.yml` genera el instalador Inno Setup. Seleccionar el `data.CAB` real, vincular el equipo desde el establecimiento del negocio correcto y comprobar el registro del sincronizador.

## Limitaciones y estado de validación
Este documento describe la arquitectura y el uso previsto. No declara equivalencia total con cada formulario del programa original ni certifica una versión estable. La publicación debe acompañarse de resultados de pruebas reales para cada módulo, sincronización, permisos, instaladores y recuperación.

## Secretos necesarios para activar funciones protegidas

En **GitHub → Settings → Secrets and variables → Actions** crea estos secretos del repositorio:

- `ELTOQUE_API_TOKEN`: token privado emitido por elTOQUE para habilitar la tasa automática.
- `CS240_GENERAL_LICENSE`: licencia general privada del sincronizador Windows.

El workflow de despliegue copia esos valores directamente a los secretos del Hugging Face Space sin imprimirlos. Cuando detecta la licencia, activa también `CS240_REQUIRE_GENERAL_LICENSE=1`. No introduzcas estos valores en archivos, commits, issues ni mensajes públicos.

## Alcance actual del sincronizador Windows

El agente actual es de solo lectura respecto a data.CAB: comprueba que OptimaVentas esté cerrado, que no existan bloqueos Jet/ACE ni un mutex de otro escritor, crea una copia estable y la transmite al servidor. No descarga ni escribe cambios del servidor de vuelta al archivo Access. El Administrador de escritorio permite configurar DPAPI, sincronizar ahora, revisar registros y abrir la instalación local de OptimaVentas. No es todavía un reemplazo del ERP ni una sincronización bidireccional.

El proyecto C# original está recuperado en legacy/OptimaVentas/source, pero el paquete original tenía vacíos RedCajas.cs y TasaCambio.cs y depende de ensamblados DevExpress 11.1 no incluidos. La reconstrucción total requiere recuperar esas implementaciones y probar sobre una copia de la base Access.
