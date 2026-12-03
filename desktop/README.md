# Control System 240 Desktop

Aplicación local Windows que protege el acceso con una contraseña independiente por computadora y abre la plataforma empresarial web en una ventana de escritorio.

## Qué hace esta primera versión
- Puerta de acceso local con contraseña almacenada mediante PBKDF2-HMAC-SHA256 y salt aleatorio.
- Recuperación local mediante una llave maestra que el administrador introduce durante el primer inicio. Se guarda en Windows Credential Manager mediante `keyring`; nunca se incluye en el código ni en el ejecutable.
- Abre la plataforma web empresarial dentro de la aplicación.
- Añade controles de escritorio para sincronizar el archivo Access del negocio seleccionado, añadir negocios, crear cadenas y cambiar la contraseña local.
- La sincronización envía el archivo por HTTPS al endpoint privado del negocio seleccionado; el servidor valida/importa la base y guarda el snapshot del negocio.

## Requisitos
Windows 10/11 de 64 bits y Python 3.11 para desarrollo.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\control_system_desktop.py
```

## Construir ejecutable
```powershell
pyinstaller --noconfirm --clean --windowed --name "ControlSystem240" --collect-all webview --collect-all keyring src\control_system_desktop.py
```

El ejecutable aparecerá en `dist\ControlSystem240\ControlSystem240.exe` (onedir). El instalador de distribución debe incluir los runtimes de WebView2 requeridos por pywebview.

## Seguridad y despliegue
- No copiar `data.CAB`, tokens, contraseñas ni secretos al repositorio.
- La llave maestra no está embebida; se registra al primer inicio en el almacén de credenciales de Windows.
- Cada sincronización requiere una sesión web autenticada y un negocio seleccionado.
- La API web debe desplegarse antes de usar las acciones de sincronización y creación de cadenas/negocios.
