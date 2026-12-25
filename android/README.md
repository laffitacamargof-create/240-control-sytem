# 240 Control System — Android

App instalable para el teléfono. Trae **toda la interfaz** (botones y lógica
de presentación, la misma de la web) dentro del APK: al compilar,
`assets/index.html` se sincroniza desde `space/static/index.html`.

Cada acción de la interfaz pide al **servidor** que la ejecute y devuelva los
datos (pasarela `cs240-api` → backend). Las operaciones y los datos viven en
el servidor; la app es solo consulta, igual que la web: módulos, reportes,
gráficas en Ventas, Ajustes, conector de IA y Ayuda.

- **Actualización automática:** la app es la ventana de la plataforma. Al
  abrir, al volver a la app y cada 30 minutos comprueba la interfaz
  publicada en el servidor; si cambió, la descarga, la guarda y la aplica
  sola, sin reinstalar manualmente cada cambio. Si el usuario está
  escribiendo, la actualización queda guardada y se aplica al volver a la
  app, sin interrumpir. Sin conexión reintenta cada 2 minutos y sigue con
  la última interfaz y los últimos datos.
- **Persistencia sin conexión:** sin red se queda con la última interfaz y
  los últimos datos visibles, avisa y reintenta automáticamente, igual que
  la web.
- Compilación: `gradle assembleDebug` (la CI `build-android-apk.yml`
  publica el APK en la release `android-beta-v1.0.3`).


Notificaciones: la app pide permiso y avisa en el teléfono de cada actualización del establecimiento del negocio, productos en stock mínimo y productos agotados, comprobando el servidor periódicamente con la sesión del usuario.


Ciclo de pruebas Android: interfaz dentro del APK y operaciones en servidor;
solo consulta de datos del establecimiento del negocio (cuenta/administrador/conector/sincronizador
son administración); autoactualización de interfaz al abrir, al volver y cada
30 minutos con la app abierta; persistencia de última visualización sin
conexión; notificaciones de actualización con mini informe general (sin
sección de reporte general), stock mínimo y agotados por transición. Sin
opción de descargar PDF.

## Instalación en el teléfono

Si al instalar sale «no se instala» / «App no instalada» y ya tenías una
beta anterior de 240 Control System, es la firma: cada APK de CI sin clave
fija se firma con un certificado debug distinto y Android no deja actualizar
una app con otra firma. Solución inmediata: desinstala primero la beta
anterior (Ajustes → Aplicaciones → 240 Control System → Desinstalar) y
después instala el APK nuevo; tendrás que iniciar sesión otra vez. Permite
también instalar apps desde el navegador/archivos cuando Android lo pida.

La solución definitiva es firmar siempre con la misma clave guardada como
secreto de CI (`CS240_ANDROID_KEYSTORE` y sus contraseñas/alias, ya
preparados en `app/build.gradle`); la clave privada no se sube al repo.

## Instalación en el teléfono (MIUI / Redmi)

APK 1.3.2-beta (versionCode 8), minSdk 23 (Android 6+), targetSdk 34,
no depurable, firma v1+v2+v3 e iconos adaptativos estándar: pensado para
instalar en MIUI/Android 11 sin versión anterior instalada.

1. Descargar el APK completo y comprobar que el tamaño coincide con el
   publicado; una descarga cortada da «error de análisis del paquete».
2. Ajustes → Aplicaciones → Acceso especial → Instalar aplicaciones
   desconocidas: permitir el navegador o el gestor de archivos usado.
3. Si MIUI muestra aviso de seguridad de origen desconocido, continuar
   con «Instalar de todas formas» (es la app propia, no de Play Store).
4. Iniciar sesión con la cuenta de negocio/establecimiento.
