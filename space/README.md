---
title: 240 Control System
emoji: 🧾
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.19.0
python_version: "3.12.12"
app_file: app.py
pinned: false
---

# 240 Control System

Reconstrucción web del sistema comercial original OptimaVentas. El Space utiliza Gradio Server como servidor ASGI FastAPI, conservando una interfaz HTML propia, rutas REST, middleware y ciclo de vida en una única aplicación. Está configurado para el hardware ZeroGPU existente.

## Conector de IA

Los propietarios y administradores pueden crear conexiones MCP desde el botón **Conectar IA** de la interfaz. Cada autorización queda limitada al establecimiento del negocio activo, tiene permisos de solo lectura y fecha de expiración, y puede revocarse desde el mismo panel. El token se muestra una sola vez. Consulta \`MCP.md\` para el protocolo y los encabezados de conexión.

## Datos y autenticación

- Importa de forma de solo lectura el archivo data.CAB al iniciar y conserva las tablas Access en SQLite.
- La autenticación usa el registro privado de usuarios de Supabase.
- Mantener este Space privado: contiene la base de datos empresarial data.CAB.
- Configurar las variables y secretos de Supabase en Settings → Variables and secrets.

## Módulos

La interfaz web reconstruida se sirve en / y la API se conserva bajo /api. El acceso está protegido por autenticación; las rutas privadas requieren una sesión válida.

La equivalencia completa con todos los formularios, reportes, POS, arqueos y administración del programa original continúa en desarrollo. No debe presentarse como paridad total hasta verificar esos módulos.


## Aplicación móvil / PWA

La aplicación móvil es de consulta y no escribe en \`data.CAB\`. Se puede instalar desde el navegador compatible mediante **Instalar app** o **Añadir a pantalla de inicio**. La entrada principal prevista es Vercel; si el host principal no responde o devuelve un error HTTP, el service worker redirige la navegación a la copia publicada en GitHub Pages. Si GitHub Pages tampoco está disponible, su service worker utiliza la última interfaz estática almacenada en caché. Las solicitudes de API nunca se guardan en caché.

La publicación de GitHub Pages se automatiza desde \`rebuild/sistema-ventas-web-api\` y copia exclusivamente \`space/static\`. La publicación de Vercel depende de la configuración del proyecto Vercel y de su rama de producción; debe verificarse por separado en el panel de Vercel.

## Configuración privada de activación

Para exigir la licencia general del sincronizador Windows, define en los secretos del Hugging Face Space `CS240_GENERAL_LICENSE` y `CS240_REQUIRE_GENERAL_LICENSE=1`. El cliente la solicita durante la configuración, la protege con Windows DPAPI y la envía solo por HTTPS. Ninguna clave de licencia se guarda en el repositorio.
