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

## Descargas beta

- **Android — consulta web:** [Descargar APK](https://github.com/laffitacamargof-create/240-control-sytem/releases/download/android-beta-v1.0.0/app-debug.apk). Compilación beta de depuración; requiere conexión a Internet.
- **Windows — consulta web:** [Descargar instalador](https://github.com/laffitacamargof-create/240-control-sytem/releases/download/windows-web-beta-v1.0.0/240.Control.System.Setup.1.0.0.exe). Abre la plataforma web oficial.
- **Windows — Desktop Manager + sincronizador:** [Descargar instalador](https://github.com/laffitacamargof-create/240-control-sytem/releases/download/desktop-v0.1.2/ControlSystem240-Setup.exe). Incluye el administrador gráfico, el sincronizador en segundo plano y accesos para abrir OptimaVentas.

**Plataforma web:** https://laffitacamargof-create.github.io/240-control-sytem/

## Documentación
- [Arquitectura técnica](docs/ARCHITECTURE.md)
- [Manual de usuario y operación](docs/USER-MANUAL.md)

## Desarrollo
La rama de integración activa es `rebuild/sistema-ventas-web-api`. Los flujos de GitHub Actions se encuentran en `.github/workflows/`. Consulta cada workflow y sus artefactos antes de distribuir una compilación.

## Seguridad
No añadas contraseñas, tokens, claves API, licencias, bases de datos empresariales ni archivos `.env` al repositorio. Mantén el Hugging Face Space que aloja datos empresariales como privado. La contraseña administrativa y la licencia general se deben provisionar como secretos del servidor y nunca escribirse en código público.

## Estado del proyecto
Este repositorio contiene una reconstrucción y una capa de integración para el sistema original. La documentación diferencia componentes presentes de resultados verificados; no se declara paridad total ni estado de producción sin pruebas de aceptación y despliegues satisfactorios.

## Secretos necesarios para activar funciones protegidas

En **GitHub → Settings → Secrets and variables → Actions** crea estos secretos del repositorio:

- `ELTOQUE_API_TOKEN`: token privado emitido por elTOQUE para habilitar la tasa automática.
- `CS240_GENERAL_LICENSE`: licencia general privada del sincronizador Windows.

El workflow de despliegue copia esos valores directamente a los secretos del Hugging Face Space sin imprimirlos. Cuando detecta la licencia, activa también `CS240_REQUIRE_GENERAL_LICENSE=1`. No introduzcas estos valores en archivos, commits, issues ni mensajes públicos.

## Alcance real del Windows Desktop Manager

El paquete Windows incluye una interfaz de administración y un agente de sincronización complementario. El agente espera a que OptimaVentas cierre y sube una copia estable de data.CAB; no modifica ni reemplaza el archivo Access y todavía no realiza sincronización bidireccional de escrituras web hacia Jet/ACE. Puede abrir una instalación existente de OptimaVentas. No debe confundirse con una migración completa del ERP.

El código C# recuperado está en legacy/OptimaVentas/source. El paquete original tenía vacíos RedCajas.cs y TasaCambio.cs; además faltan los ensamblados comerciales DevExpress 11.1. Se reconstruyó el punto de entrada mínimo, pero la compilación completa y la equivalencia funcional todavía requieren recuperar esas piezas y probar con una copia de data.CAB.
