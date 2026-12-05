# 240 Control System

Plataforma empresarial multinegocio para consultar y sincronizar información del sistema de ventas OptimaVentas, preservando la aplicación heredada.

## Componentes
- Interfaz web estándar y PWA: `space/static/`
- Backend FastAPI: `space/app/`
- Aplicación Android de consulta: `android/`
- Aplicación Windows de consulta web: `desktop_web/`
- Cliente Windows de sincronización local: `desktop_sync/`
- Migraciones y seguridad de datos: `supabase/migrations/`
- Código heredado y recursos disponibles: `legacy/OptimaVentas/`
- Manual y arquitectura: `docs/`

## Documentación
- [Arquitectura técnica](docs/ARCHITECTURE.md)
- [Manual de usuario y operación](docs/USER-MANUAL.md)

## Desarrollo
La rama de integración activa es `rebuild/sistema-ventas-web-api`. Los flujos de GitHub Actions se encuentran en `.github/workflows/`. Consulta cada workflow y sus artefactos antes de distribuir una compilación.

## Seguridad
No añadas contraseñas, tokens, claves API, licencias, bases de datos empresariales ni archivos `.env` al repositorio. Mantén el Hugging Face Space que aloja datos empresariales como privado. La contraseña administrativa y la licencia general se deben provisionar como secretos del servidor y nunca escribirse en código público.

## Estado del proyecto
Este repositorio contiene una reconstrucción y una capa de integración para el sistema original. La documentación diferencia componentes presentes de resultados verificados; no se declara paridad total ni estado de producción sin pruebas de aceptación y despliegues satisfactorios.
