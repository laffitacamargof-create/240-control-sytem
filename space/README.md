---
title: Control System 240
emoji: 🧾
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 5.12.0
python_version: "3.12"
app_file: app.py
pinned: false
---

# Control System 240

Reconstrucción web del sistema comercial original OptimaVentas. El Space usa el SDK Gradio para ser compatible con el hardware ZeroGPU disponible; Gradio funciona como envoltorio de ejecución y la interfaz comercial y la API continúan servidas por FastAPI.

## Datos y autenticación

- Importa `data.CAB` al iniciar y conserva las tablas Access en SQLite.
- La autenticación usa el registro privado de usuarios de Supabase.
- Mantener este Space privado: contiene la base de datos empresarial `data.CAB`.
- Configurar las variables y secretos de Supabase en Settings → Variables and secrets.

## Módulos

La interfaz web reconstruida se sirve en `/` y la API FastAPI se conserva bajo `/api`. Gradio se monta en `/_gradio` como capa compatible con el SDK de Spaces; no reemplaza la interfaz comercial.

La equivalencia completa con todos los formularios, reportes, POS, arqueos y administración del programa original continúa en desarrollo. No debe presentarse como paridad total hasta verificar esos módulos.
