# Ingeniería y buenas prácticas — 240 Control System

Cómo se construye y se verifica este proyecto. La implementación del servidor no es pública; este documento describe el método, que sí lo es.

## Principios

1. **La base original es la especificación.** El sistema se construyó por ingeniería inversa del programa de ventas original y su base Microsoft Access. Cada tabla, columna y total de la interfaz debe coincidir con esa base; cualquier diferencia es un defecto de la interfaz, no una interpretación válida.
2. **Lógica general.** Ninguna regla se escribe para los datos de ejemplo: el mismo código sirve para cualquier establecimiento del negocio y cualquier base que se conecte. Si una corrección solo funciona con la demo, no es una corrección.
3. **Solo consulta por construcción.** Los clientes no tienen rutas de escritura sobre los registros del establecimiento del negocio; no es un permiso que se pueda olvidar activar, es una capacidad que no existe.
4. **Nada silencioso.** Un botón que no hace nada visible es un defecto grave: toda acción confirma su resultado o muestra el error en español, con reintento cuando aplica.
5. **La interfaz aprobada no se toca sin permiso.** Los botones y la distribución cerrados por el dueño del producto son la referencia; desde ahí solo se corrigen lógica, totales y errores, y existe una rama reserva de esa versión de referencia.

## Verificación de extremo a extremo

El ciclo de revisión es el corazón del proyecto:

1. **Primero como IA.** Se entra por el conector de servicios externos con autorizaciones temporales de todos los periodos (7/30/60/90 días y permanente), se comprueba que la IA ve lo mismo que el usuario y que la base, que no puede escribir y que al revocar pierde el acceso y desaparece del menú.
2. **Después como usuario.** Web en PC, web móvil y app Android: todos los botones y módulos, filtros combinados (departamento, código, fechas), búsqueda por productos, gráficas por producto/familia/departamento, paginación y totales.
3. **Contraste celda a celda.** Tablas, filas, columnas y totales contra la base Access original, sin saltarse ninguna tabla. Los totales se recalculan sumando todas las filas del conjunto filtrado y se comparan con lo mostrado.
4. **Varios establecimientos del negocio a la vez.** Negocios y establecimientos del negocio de prueba con la misma data y con cambios locales simultáneos, para comprobar aislamiento, interfaces personalizadas sin filtraciones y sincronización automática.
5. **Corregir y reiniciar.** Cada error se aísla, se corrige en su causa raíz con su prueba de regresión, se publica directamente y la revisión total vuelve a empezar desde el principio hasta salir limpia o quedar un bloqueo exacto documentado.

La revisión general se ejecuta semanalmente y a demanda; la comprobación automática de tasas de cambio corre a diario en el servidor.

## Prácticas de código

- **Pruebas de regresión por defecto corregido:** cada error que llegó a verse en vivo deja una prueba que impide su regreso (totales de todas las páginas, botones de establecimiento del negocio, orden de acceso, revocación que desaparece, distribución móvil, persistencia sin conexión, entre otras).
- **Interfaz única:** web y Android comparten la misma interfaz; la app la empaqueta y la actualiza desde el servidor, de modo que no existen dos implementaciones que puedan divergir.
- **Ayuda viva:** la pestaña Ayuda explica todo lo que el sistema permite hacer y se actualiza en el mismo cambio que modifica cualquier función.
- **Errores en el idioma del usuario:** mensajes claros en español, sin códigos internos ni pantallas en blanco; ante caída de red, última actualización visible y reintento automático.
- **Integridad en las actualizaciones:** el sincronizador verifica la firma de integridad (SHA-256) antes de instalar cualquier actualización; una interfaz descargada incompleta nunca sustituye a la última buena.
- **Secretos fuera del repositorio:** contraseñas, licencias, tokens y claves viven solo en el almacenamiento seguro de la plataforma; nunca en código, documentos ni mensajes.

## Qué se considera «terminado»

Un cambio no está terminado cuando compila: está terminado cuando se verificó en vivo, como usuario y como IA, en web y en móvil, con las cifras coincidiendo con la base original. Lo probado en código, lo publicado y lo confirmado en vivo se reportan siempre por separado, y lo no probado se dice.
