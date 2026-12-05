# 240 Control System Desktop Sync (Windows)

Este es un **sincronizador complementario**, no reemplaza OptimaVentas ni escribe en `data.CAB`. La aplicación original sigue siendo el único escritor local. El cliente solo intenta subir una copia cuando puede abrir el archivo en modo exclusivo y no encuentra los archivos de bloqueo Jet/ACE.

## Preparación

1. Instala Python 3.11 o posterior en Windows.
2. Ejecuta `python -m pip install requests pywin32`.
3. Inicia sesión en la web, selecciona el negocio correcto y pulsa **Vincular escritorio** para emitir un token limitado a ese negocio. Copia el token en el momento de crearlo.
4. Ejecuta:

```powershell
python sync_client.py --setup --cab "C:\ruta\real\data.CAB"
```

Pega el token cuando lo solicite. Se cifra con Windows DPAPI y queda ligado al usuario de Windows que lo creó. No compartas el archivo cifrado entre cuentas Windows ni equipos.

## Ejecución

```powershell
python sync_client.py
```

Para una comprobación única:

```powershell
python sync_client.py --once
```

El cliente envía el archivo por el gateway privado de Supabase hacia el Space privado de Hugging Face; no necesita exponer ni almacenar el token de acceso al Space. Vigila cambios, espera a que el archivo esté estable y cerrado, crea un snapshot temporal, compara SHA-256 y lo envía por HTTPS. Si el archivo está abierto, bloqueado o cambia durante la copia, no lo sube y reintenta. No descarga versiones del servidor ni reemplaza el archivo local.

## Límites actuales

- El instalador EXE/MSI y el registro automático como tarea de Windows todavía no están incluidos.
- El bloqueo exclusivo y los lockfiles son controles conservadores, pero deben probarse con la versión real de Jet/ACE y con el OptimaVentas instalado.
- El primer uso requiere que el propietario o administrador emita el token desde la sesión del negocio correcto.
- El token se cifra con DPAPI; una pérdida del perfil Windows requiere emitir uno nuevo.
