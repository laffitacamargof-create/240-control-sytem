---
title: Control System 240
emoji: 🧾
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Control System 240

Reconstrucción web del sistema comercial original OptimaVentas. Este Space usa Docker para ejecutar FastAPI directamente; no depende del lanzador de Gradio. La interfaz web, la API, la autenticación y la importación de Access comparten el mismo proceso ASGI.

## Datos y autenticación

- Importa de forma de solo lectura `data.CAB` al iniciar y conserva las tablas Access en SQLite.
- La autenticación usa el registro privado de usuarios de Supabase.
- Mantener este Space privado: contiene la base de datos empresarial `data.CAB`.
- Configurar las variables y secretos de Supabase en Settings → Variables and secrets.

## Módulos

La interfaz web reconstruida se sirve en `/` y la API FastAPI se conserva bajo `/api`. El acceso está protegido por autenticación; las rutas privadas requieren una sesión válida.

La equivalencia completa con todos los formularios, reportes, POS, arqueos y administración del programa original continúa en desarrollo. No debe presentarse como paridad total hasta verificar esos módulos.
