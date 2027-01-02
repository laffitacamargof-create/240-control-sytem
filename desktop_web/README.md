# 240 Control System — Aplicación Windows de consulta

Esta es la aplicación de escritorio Windows para consultar directamente la interfaz web oficial. No contiene una copia local de la base de datos ni reemplaza al sincronizador de escritorio.

## Requisitos
- Windows 10/11 x64.
- Conexión a Internet.
- Cuenta autorizada en 240 Control System.

## Desarrollo
```powershell
npm install
npm start
npm run dist:win
```

## Seguridad y arquitectura
- Electron con Node Integration desactivada, context isolation, sandbox y web security.
- Carga únicamente la web oficial por HTTPS.
- Los enlaces externos se abren en el navegador predeterminado.
- El cliente no almacena contraseñas, tokens ni datos empresariales en archivos locales.
- El icono de Windows utiliza el logotipo compartido de candado abierto y llave.
- La aplicación es de consulta: las operaciones de escritura y sincronización de `data.CAB` corresponden al cliente Windows Desktop Sync.

El instalador generado por GitHub Actions se publica como artefacto de la compilación. No se debe distribuir como versión estable hasta completar la prueba en Windows real.

Verificado 2027-01-02: compilacion Windows Actions y pestana corporativa restaurada.
