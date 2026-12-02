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

Reconstrucción web inicial del sistema de gestión comercial.

Incluye API FastAPI, SQLite, inventario básico, registro de ventas con validación de
existencias y panel web. Esta versión es una base funcional de servidor, no una
migración completa del sistema WinForms original. No incluye datos reales ni importa
automáticamente archivos Access.

Para persistencia, configurar almacenamiento persistente y la variable
`CS240_DATA_DIR=/data`. Sin volumen persistente, los datos pueden perderse al reiniciar.

Pruebas automatizadas: verificación de salud, panel, alta de producto, venta, descuento de inventario y rechazo de sobreventa.
