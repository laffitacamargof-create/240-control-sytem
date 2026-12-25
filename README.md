# 240 Control System

**Plataforma de gestión comercial multinegocio, de solo consulta, construida sobre la lógica empresarial original de OptimaVentas.**

240 Control System permite a los negocios consultar desde la web y el teléfono la información que su programa local de ventas ya produce, sin tocarla: las aplicaciones leen, nunca editan los datos del establecimiento del negocio. Un sincronizador de escritorio detecta los cambios en la base de datos local y los publica automáticamente; la web, la app Android y el conector de IA muestran siempre la última actualización.

- **Aplicación web:** https://laffitacamargof-create.github.io/240-control-sytem/
- **Página corporativa:** https://laffitacamargof-create.github.io/240-control-sytem/corporativa.html

## Qué hace

- **Consulta completa del establecimiento del negocio:** nomencladores, movimientos, reportes y caja, con las mismas tablas, columnas y totales que la base de datos original. Los totales suman siempre todo el conjunto filtrado, también las filas de páginas aún no mostradas.
- **Gráficas dentro de Ventas**, filtrables por producto, familia y departamento; el usuario elige qué comparar antes de dibujar.
- **Búsqueda por productos** en todos los módulos, con familia, departamento y código visibles en las listas.
- **Tasas de cambio** USD/EUR/MLC frente a CUP con actualización automática diaria o modo manual por establecimiento del negocio; el CUC se mantiene manual.
- **Conector de IA de solo consulta** (servicios externos MCP): una IA autorizada ve exactamente lo mismo que el usuario, con periodos de 7/30/60/90 días o permanente revocable. Al revocar, la conexión desaparece del menú y la clave deja de funcionar.
- **Persistencia ante caídas de conexión:** si la red se cae, la última actualización queda visible, la sesión no se pierde y el sistema reintenta solo hasta recuperarse.
- **Autoactualización:** la interfaz comprueba novedades cada 30 segundos; la app Android descarga la última interfaz del servidor sin reinstalar.
- **Notificaciones al teléfono** con un mini reporte de lo sucedido en el establecimiento del negocio: ventas, movimientos, stock mínimo y productos agotados.

## Arquitectura en una idea: un árbol

El sistema se organiza como un árbol:

- **Tronco:** la lógica empresarial común y la interfaz estándar.
- **Ramas:** los negocios, cada uno con su nombre, su contraseña y un identificador generado automáticamente.
- **Ramificaciones:** los establecimientos de cada negocio, cada uno con su identificador, su propia base de datos y, si la tiene, su interfaz personalizada; si no la tiene, usa la de su negocio.

El orden de acceso es estricto: primero «Acceder al sistema» con la contraseña del negocio, después «Seleccione el establecimiento del negocio» y solo al escogerlo se abre ese establecimiento del negocio. Nada del establecimiento del negocio se muestra antes.

El detalle conceptual está en [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) y las prácticas de ingeniería en [docs/ENGINEERING.md](docs/ENGINEERING.md).

## Componentes públicos de este repositorio

| Componente | Qué es |
|---|---|
| Interfaz web y corporativa | La ventana de consulta en el navegador; la misma interfaz se empaqueta en Android. |
| `android/` | App móvil de solo consulta: interfaz dentro de la app, lógica y datos en el servidor, autoactualización sin reinstalar y persistencia sin conexión. |
| `desktop_sync/` | Sincronizador de Windows (64 bits): alta por pantallas separadas —licencia general, crear el establecimiento del negocio, escoger o crear el negocio— y sincronización automática de la base local. |
| `legacy/OptimaVentas/` | Código fuente original del ejecutable de Windows y la lógica empresarial de ingeniería inversa que sirve de base y referencia. |
| `docs/` | Arquitectura, ingeniería, seguridad y manual de uso. |

La implementación del servidor, su lógica interna y los datos de los establecimientos del negocio **no forman parte de la superficie pública** de este proyecto: aquí se documentan las aplicaciones, la arquitectura conceptual y la evidencia del trabajo. Ver [docs/SECURITY.md](docs/SECURITY.md).

## Principios de diseño

1. **Solo consulta.** Ninguna aplicación crea, edita ni borra registros del establecimiento del negocio. La única escritura es la sincronización automática desde la computadora local del establecimiento del negocio y la administración de cuentas (nombre y contraseña de negocio y establecimiento).
2. **La base original manda.** Todo lo que se muestra se contrasta contra la base de datos Microsoft Access del programa original: tablas, filas, columnas y celdas. Si la interfaz y la base difieren, el error es de la interfaz.
3. **Lógica general, no apaño de demo.** El sistema funciona para cualquier base de datos y cualquier establecimiento del negocio que se conecte, no solo para los datos de ejemplo.
4. **Automático de principio a fin.** Alta de negocios y establecimientos del negocio, sincronización, actualizaciones y tasas funcionan sin pasos manuales ni migraciones por cada establecimiento del negocio nuevo.
5. **Pensado para conexiones inestables.** Última actualización visible sin conexión, reintentos automáticos y actualizaciones que no gastan megas en reinstalar.

## Calidad y verificación

Cada ciclo de revisión prueba el sistema de extremo a extremo: primero como IA por el conector de servicios externos y después como usuario en web PC, web móvil y app Android, en todos los establecimientos del negocio de prueba, contrastando tablas y totales contra la base original. Cada error encontrado se aísla, se corrige, se publica y la revisión total vuelve a empezar desde el principio. El método está descrito en [docs/ENGINEERING.md](docs/ENGINEERING.md).

## Autor

Proyecto diseñado y construido por **Franci Lafita Camargo** (Universidad de La Habana), a partir de la ingeniería inversa del sistema de ventas original y de su lógica empresarial.
