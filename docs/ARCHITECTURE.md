# Arquitectura — 240 Control System

Documento conceptual. Describe cómo está pensado el sistema y por qué; no describe la implementación interna del servidor, que no es pública.

## 1. El problema

Un negocio que vende con un programa local de escritorio tiene su información atrapada en una computadora: para saber cuánto se vendió, qué queda en almacén o cómo va la caja hay que estar delante de esa máquina. 240 Control System saca esa información a la web y al teléfono **sin cambiar el programa que vende y sin permitir que nadie edite los datos desde fuera**.

## 2. La idea central: un árbol

La arquitectura se modela como un árbol, y ese modelo ordena todas las decisiones:

- **Tronco — lógica e interfaz estándar.** La lógica empresarial común (cómo se calculan existencias, reportes, totales, tasas) y la interfaz de consulta estándar viven una sola vez, en el servidor. Ningún cliente reimplementa reglas de negocio.
- **Ramas — cadenas.** Una cadena agrupa negocios bajo un mismo dueño: tiene nombre, contraseña de acceso e identificador generado automáticamente. La cadena puede definir su propia interfaz.
- **Ramificaciones — negocios.** Cada negocio tiene su identificador automático, su propia base de datos y, opcionalmente, una interfaz personalizada. Si un negocio no tiene interfaz propia, hereda la de su cadena —no directamente la del tronco—, de modo que una cadena puede vestir a todos sus negocios igual y un negocio concreto puede apartarse.

Consecuencias del modelo: aislamiento natural entre cadenas y negocios (la data de un negocio nunca se mezcla con la de otro), personalización sin bifurcar el código y alta automática de cadenas y negocios nuevos sin tocar la infraestructura.

## 3. Flujo de datos

```text
Programa local de ventas (edita la base en la computadora del negocio)
        │  el sincronizador detecta el cambio
        ▼
Sincronizador de escritorio ── sube la base y reemplaza la copia en la nube
        │
        ▼
Servidor (lógica empresarial, autorización por cadena/negocio)
        │
        ├── Web de consulta (PC y móvil)
        ├── App Android (interfaz en el teléfono, datos del servidor)
        └── Conector de IA (solo lectura, revocable)
```

Reglas del flujo:

- **Una sola dirección de escritura.** Los datos nacen en el programa local; el sincronizador los publica; todo lo demás lee. No existe ruta de escritura desde la web, la app o la IA hacia los registros del negocio.
- **Reemplazo completo y automático.** Al detectar un cambio local, el sincronizador sube la base y la copia en la nube se reemplaza. Nadie actualiza la nube a mano.
- **El teléfono es una ventana.** La app contiene la interfaz; cada acción pregunta al servidor, que ejecuta la lógica y devuelve el resultado. Así web y móvil muestran exactamente lo mismo.

## 4. Acceso y autorización

- Orden estricto: **«Acceder al sistema»** con la contraseña de la cadena → **«Seleccione el negocio»** → solo entonces se abre el negocio elegido. No se restaura el negocio anterior automáticamente y nada del negocio es visible antes de identificarse.
- **«Volver a tu cadena»** permite cambiar de negocio sin reescribir la contraseña.
- La administración de cuentas (cambiar nombre y contraseña de cadena y de negocio) vive en Ajustes, separada de los datos de venta, que son intocables desde las aplicaciones.
- El **panel de control** de la plataforma se abre entrando como si fuera una cadena en la pantalla de acceso; desde ahí se ven todas las cadenas y negocios, se editan nombres, se restablecen contraseñas y se puede eliminar. No aparece dentro de Ajustes de ningún negocio.
- El **conector de IA** emite autorizaciones de solo lectura por negocio, con caducidad de 7/30/60/90 días o permanente revocable manualmente. Revocar corta el acceso de inmediato y la conexión desaparece del menú.

## 5. La interfaz de consulta

- **Módulos:** Nomencladores, Movimientos, Reportes y Caja, con Ayuda junto a Cerrar sesión. La Ayuda explica todo lo que se puede hacer y se actualiza con cada cambio del sistema.
- **Tablas fieles a la base:** aparecen todas las tablas (Departamentos, Familia, IPV incluidos), con familia, departamento, código y toda la información disponible. Al final de cada tabla, la sumatoria de costos, cantidades y precios sobre **todo el conjunto filtrado**, incluidas las páginas aún no mostradas.
- **Búsqueda por productos**, no por tablas ni familias, en todos los módulos.
- **Gráficas dentro de Ventas** (no una pestaña aparte), por cantidad vendida y filtrables por producto, familia y departamento; nada se dibuja hasta que el usuario marca qué comparar.
- **Tasas de cambio** por negocio: automática diaria o manual, USD/EUR/MLC frente a CUP; el CUC siempre manual. La IA ve las mismas tasas que el usuario.
- **Móvil de tipo empresarial:** tabla protagonista a pantalla completa en vertical y horizontal, navegación inferior y autoactualización cada 30 segundos sin botón manual.

## 6. Persistencia y autoactualización

Diseñado para conexiones que se caen sin avisar:

- Si la red falla, la **última actualización queda visible**, la sesión se conserva y el sistema sigue reintentando solo, aunque el usuario pida otra cosa; al volver la red se recupera sin intervención.
- La app Android **descarga la última interfaz del servidor** al abrir y periódicamente, sin reinstalar ni gastar datos en instaladores; sin conexión conserva la última interfaz y los últimos datos.
- El sincronizador de escritorio también se **autoactualiza** al conectarse, con verificación de integridad obligatoria antes de instalar.
- Cada actualización de información del negocio genera una **notificación al teléfono con un mini reporte** (ventas, movimientos, stock mínimo, agotados); el detalle se consulta en la app.

## 7. El sincronizador de escritorio

Alta guiada por pantallas separadas, pensada para que el dueño del negocio lo haga solo:

1. **Licencia general** — solo la licencia; sin usuario ni contraseña de plataforma.
2. **Crear el negocio** — nombre del negocio, cuenta local del sincronizador (queda en la computadora, no se valida en el servidor), contraseña local y selección de la base de datos, que se sincroniza automáticamente al escogerla.
3. **La cadena** — crearla o escogerla entre las existentes y añadir el negocio.

El registro es automático: el sincronizador crea la cadena y el negocio si no existen, con sus identificadores, sin pedir tokens de cuentas que aún no existen y sin migraciones por cada alta nueva. Instalador de 64 bits con autoactualización verificada.

## 8. Decisiones y compensaciones

- **Solo consulta como garantía, no como limitación:** al no existir rutas de escritura en los clientes, una cuenta comprometida no puede alterar la contabilidad del negocio.
- **Lógica en el servidor, interfaz en el cliente:** una sola implementación de las reglas garantiza que web, móvil e IA coincidan siempre con la base.
- **Herencia de interfaz cadena → negocio:** personalización por negocio sin duplicar código; la interfaz personalizada es configuración (colores, avisos, listados propios), nunca código inyectado.
- **Totales calculados sobre el conjunto completo:** la paginación es presentación; las sumatorias nunca dependen de lo que esté en pantalla.
- **Referencia única de verdad:** la base Microsoft Access del programa original. Toda cifra mostrada debe poder rastrearse hasta ella.
