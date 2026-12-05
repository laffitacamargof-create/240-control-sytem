# Android — 240 Control System

La aplicación Android es un contenedor WebView de la misma interfaz web; no duplica los módulos ni la lógica empresarial. Su punto de entrada es la versión web alternativa publicada en Vercel:

https://240-control-sytem-git-feat-android-rel-c1ca37-control-system240.vercel.app/

La aplicación abre Vercel directamente dentro del WebView. Los enlaces externos no autorizados se abren en el navegador del dispositivo. Los enlaces HTTPS externos no confiables se abren en el navegador del dispositivo.

## Construcción y firma

El workflow `.github/workflows/android-apk-release.yml` compila la variante release. En pull requests solo genera un APK sin firmar para validar la compilación. Para producir un instalador firmado y publicarlo en GitHub Releases, configura estos secretos de Actions:

- `ANDROID_KEYSTORE_BASE64`: keystore JKS codificado en Base64.
- `ANDROID_KEYSTORE_PASSWORD`: contraseña del keystore.
- `ANDROID_KEY_ALIAS`: alias de la clave.
- `ANDROID_KEY_PASSWORD`: contraseña de la clave.

Ejecuta el workflow manualmente para producir un artefacto firmado, o publica un tag `android-v*` para adjuntar el APK firmado a un GitHub Release. Conserva el mismo keystore y alias para que las actualizaciones puedan instalarse sobre la versión anterior.

No se incluye ninguna clave privada en el repositorio. La descarga PDF usa el puente nativo Android para guardar los informes en Descargas / 240 Control System; en navegador web continúa usando descarga directa.

El workflow fija explícitamente platform-tools, Android 35 y Build Tools 35.0.0 para evitar instalar el paquete obsoleto `tools` del SDK.

La versión publicada de la app debe conservar el mismo certificado de firma en todas las actualizaciones.
