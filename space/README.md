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

Reconstrucción web del sistema comercial original OptimaVentas, preparada para ejecutarse como servidor privado en Hugging Face Spaces.

## Datos y autenticación

- Importa data.CAB al iniciar y conserva las tablas Access en SQLite.
- La autenticación utiliza las cuentas originales del sistema. Los verificadores bcrypt se mantienen en el backend privado; las contraseñas no se envían a Supabase.
- El respaldo SQLite se comprime y sincroniza con el proyecto privado de Supabase Control System 240.
- Los respaldos remotos excluyen la tabla original de usuarios, la configuración privada y las sesiones activas.
- Al iniciar sesión, el servidor restaura el último respaldo disponible. Después de cada operación de escritura, guarda una nueva versión.
- Si el servicio remoto no está disponible, la API informa que el cambio no quedó sincronizado; no debe considerarse persistente hasta confirmarlo.

## Módulos operativos implementados

- Catálogo de productos: alta, modificación y eliminación protegida por referencias.
- Recepciones: borrador e inventariado, actualización del costo y aumento de existencias.
- Ventas: cartas técnicas, cálculo de salario, consignaciones y validación de ingredientes antes de inventariar.
- Salidas, mermas y transferencias entre departamentos con validación de stock.
- Cuentas casa y mermas de cartas técnicas.
- Elaboraciones: consumo de materias primas y entrada de producto terminado.
- Existencias por departamento y producto.

La interfaz conserva la organización de menús del programa original. La equivalencia completa de todos los formularios, reportes, POS, arqueos y administración de usuarios continúa en desarrollo; esta reconstrucción no debe presentarse como paridad total hasta terminar y verificar esos módulos.

## Ejecución

El contenedor usa FastAPI en el puerto 7860. data.CAB debe permanecer en un Space privado. No publicar este Space ni el archivo de datos hasta separar los datos empresariales y verificar los permisos de acceso.
