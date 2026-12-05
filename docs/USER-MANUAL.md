# 240 Control System — Manual de usuario y operación

## Propósito
Plataforma de gestión comercial para consultar información empresarial, operar con la base de datos del sistema de ventas original y administrar cadenas y negocios separados.

## Aplicaciones previstas
1. **Web/PWA de consulta:** interfaz web publicada y susceptible de instalarse como aplicación desde el navegador.
2. **Android de consulta:** contenedor Android que abre la aplicación web remota. Requiere conexión a Internet para consultar datos.
3. **Windows Desktop Sync:** cliente local complementario para Windows que vigila el archivo Access `data.CAB` y transmite una copia estable al servicio. No reemplaza OptimaVentas ni escribe sobre el archivo original.

## Inicio de uso
1. Abrir la URL web publicada.
2. Iniciar sesión con una cuenta provisionada por el administrador.
3. Seleccionar la cadena y el negocio autorizado.
4. Consultar los módulos habilitados.
5. Para sincronizar el escritorio, generar un token desde el negocio correcto y completar el asistente del cliente Windows.

## Informes
Los reportes se consultan desde los módulos de informes. La visualización gráfica permite seleccionar tipo, dimensión, métrica y cantidad de registros. La exportación PDF debe probarse en el navegador destino antes de distribuir como versión estable.

## Monedas
La tasa de elTOQUE es una referencia del mercado informal cubano, no una tasa oficial ni un precio garantizado de transacción. El acceso directo a la API de elTOQUE requiere una credencial de aplicación emitida por el proveedor. Esa credencial debe configurarse como secreto del servidor y nunca dentro del JavaScript público. Si no está configurada, la modalidad manual debe permitir introducir tasas separadas de USD/CUP y EUR/CUP, identificando la fecha y el responsable del cambio.

## Seguridad
- No publicar contraseñas, tokens, claves API, licencias ni archivos `.env`.
- Mantener el Space que contiene datos empresariales como privado.
- Utilizar cuentas individuales, autorización por cadena/negocio y tokens revocables.
- No compartir el archivo real `data.CAB` en repositorios públicos.
- La clave de activación del sincronizador se verifica en servidor; no se incrusta como secreto en un ejecutable.

## Instalación Android
El proyecto Android está en `android/`. El flujo `.github/workflows/build-android-apk.yml` compila un APK beta de depuración. La firma de publicación requiere una keystore privada gestionada como secreto del proceso de CI.

## Instalación Windows
El cliente está en `desktop_sync/`. El flujo `.github/workflows/build-windows-installer.yml` genera el instalador Inno Setup. Seleccionar el `data.CAB` real, vincular el equipo desde el negocio correcto y comprobar el registro del sincronizador.

## Limitaciones y estado de validación
Este documento describe la arquitectura y el uso previsto. No declara equivalencia total con cada formulario del programa original ni certifica una versión estable. La publicación debe acompañarse de resultados de pruebas reales para cada módulo, sincronización, permisos, instaladores y recuperación.
