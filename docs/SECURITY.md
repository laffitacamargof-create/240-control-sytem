# Seguridad y superficie pública — 240 Control System

## Qué es público y qué no

Este repositorio muestra públicamente:

- el código de las **aplicaciones** (web, Android y sincronizador de escritorio),
- el **código fuente original** del ejecutable de Windows y la lógica empresarial de ingeniería inversa que sirve de base,
- la **documentación** de arquitectura conceptual, ingeniería y uso, como evidencia del trabajo realizado.

No son públicos: la implementación del servidor, su lógica interna, las bases de datos de los establecimientos del negocio ni datos de ejemplo de ningún usuario. Las aplicaciones se conectan al servicio mediante una interfaz de consulta; esa es toda la superficie que un cliente necesita conocer.

## Modelo de seguridad, en principios

- **Solo lectura para los datos del establecimiento del negocio.** Web, app e IA no pueden crear, editar ni borrar registros. La única entrada de datos es la sincronización automática desde la computadora local del establecimiento del negocio.
- **Autorización por negocio y establecimiento.** Nada de un establecimiento del negocio es visible antes de entrar con la contraseña de su negocio y seleccionarlo. Cada establecimiento del negocio ve solo su información; las interfaces personalizadas no se filtran entre establecimientos del negocio.
- **IA con permiso revocable.** Las autorizaciones del conector de IA son de solo lectura, por establecimiento del negocio y con caducidad elegida por el dueño (7/30/60/90 días o permanente). Al revocar, el acceso se corta de inmediato y la conexión desaparece del menú.
- **Licencia general del sincronizador.** El alta de establecimientos del negocio exige la licencia general del producto; la cuenta local del sincronizador queda en la computadora del establecimiento del negocio y no se valida en el servidor.
- **Integridad verificada.** Las actualizaciones del sincronizador se verifican con SHA-256 antes de instalarse; una descarga incompleta nunca reemplaza la última versión buena de la interfaz.
- **Secretos fuera del código.** Contraseñas, licencias, tokens y claves de servicios externos se guardan solo en el almacenamiento seguro de la plataforma. Nunca se escriben en el repositorio, en la documentación ni en mensajes.

## Reporte responsable

Si encuentras un problema de seguridad, no lo publiques con datos de ningún establecimiento del negocio: contacta directamente al autor del proyecto para corregirlo antes de divulgarlo.
