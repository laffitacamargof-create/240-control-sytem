# 240 Control System — Aplicación de escritorio Windows

La aplicación de escritorio actual es una puerta de acceso local y un contenedor WebView para el espacio empresarial web. **Todavía no sustituye por completo al programa OptimaVentas ni contiene toda su lógica local autónoma.** Esa paridad funcional se implementará y validará por módulos antes de considerarla lista para producción.

## Instalación para usuarios

La distribución prevista es un instalador Windows:

- Archivo: `240-Control-System-Setup.exe`
- Instala la aplicación y crea accesos directos.
- Instala el runtime Evergreen de Microsoft Edge WebView2 mediante el bootstrapper oficial si es necesario; la instalación de ese runtime requiere conexión a Internet.
- Los datos y credenciales del usuario permanecen fuera de la carpeta del programa, en el perfil de Windows.
- La desinstalación no debe borrar datos empresariales ni copias locales del usuario.

El instalador se genera con GitHub Actions usando Inno Setup. El artefacto se publica en la ejecución del workflow `Build and package 240 Control System Windows installer`; no se debe confundir el ZIP de desarrollo de PyInstaller con el instalador final.

## Desarrollo

Requisitos: Windows 10/11 de 64 bits y Python 3.11.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r desktop/requirements.txt
python desktop/src/control_system_desktop.py
```

## Construcción local

```powershell
pip install -r desktop/requirements.txt
pyinstaller --noconfirm --clean --windowed --name ControlSystem240 --collect-all webview --collect-all keyring desktop/src/control_system_desktop.py
```

Para construir el instalador se necesita Inno Setup 6 y el bootstrapper oficial de WebView2 en `desktop/installer/MicrosoftEdgeWebview2Setup.exe`. La automatización de GitHub Actions descarga el bootstrapper y compila el instalador.

## Seguridad y sincronización

- No añadir `data.CAB`, `data.mdb`, tokens, contraseñas ni secretos a commits, artefactos públicos o instaladores.
- La llave de recuperación se registra en el almacén de credenciales de Windows; nunca debe incrustarse en el código ni en el ejecutable.
- Cada sincronización requiere una sesión web autenticada y un negocio seleccionado.
- `240Sync.exe` se instala con acceso directo en Inicio de Windows y vigila el archivo seleccionado aunque la ventana principal esté cerrada. Usa hash SHA-256, ventana de estabilidad, límites de tamaño y reintentos offline; la sesión se guarda en Windows Credential Manager.\n- La vigilancia requiere que Windows esté encendido y que la sesión web no haya expirado. Si expira, vuelve a activar la vigilancia desde la aplicación.\n- La sincronización no se considera validada hasta comprobar el almacenamiento privado y el aislamiento entre dos negocios.
- El backend debe estar desplegado y configurado antes de habilitar sincronización en producción.

## Arquitectura y estado

El proyecto separa identidad/permisos (Supabase), backend de lectura y procesamiento (Hugging Face), almacenamiento privado por negocio, interfaz web/PWA y cliente Windows. Las rutas REST y MCP deben compartir autorización y motor de negocio.

La reconstrucción de reglas de OptimaVentas, la aplicación local completa, el servicio de vigilancia de `data.CAB`, la interfaz visual personalizable, la administración global, el cliente MCP de producción y las pruebas de equivalencia siguen sujetos a implementación y validación. No presentar esta versión como reemplazo completo del programa original.
