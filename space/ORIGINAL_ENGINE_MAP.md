# 240 Control System — mapa del motor original Sistema Ventas

## Resultado de recuperación del código fuente

La recuperación se ejecutó en la rama `rebuild/sistema-ventas-web-api` usando 7-Zip contra el archivo RAR5 original.

- Prueba de integridad 7-Zip: `Everything is Ok`.
- Archivos recuperados: 136.
- Archivos C#: 74.
- Clases C#: 74.
- Código C# recuperado: aproximadamente 1.28 MB.
- Se recuperaron también los tres archivos que fallaron con `unar`: `Program.cs`, `RedCajas.cs` y `TasaCambio.cs`.
- Artefacto de recuperación: workflow `Recover original Sistema Ventas source archive`, artifact `cs240-original-source-recovery`.

La extracción anterior con `unar` había fallado en nueve archivos por lectura incompleta. La prueba con 7-Zip resolvió esos fallos. No se incluyó `data.CAB` en el artefacto de fuentes.

## Contrato técnico del ejecutable original

- Ensamblado: `OptimaVentas`.
- Aplicación: Windows Forms.
- Target: .NET Framework 4.5.
- Plataforma: x86.
- Motor de datos: Microsoft Jet OLE DB 4.0 / Access.
- Archivo local: `data.cab`, junto al ejecutable.
- Bibliotecas: DevExpress 11.1.4, Interop.Word y ICSharpCode.SharpZipLib.
- El proyecto fuente no contiene los binarios redistribuibles de DevExpress; se requieren las bibliotecas compatibles y sus derechos de uso para compilar el ejecutable original.

## Comportamiento de acceso a datos que debe preservarse

La clase `AdoFacil` es la capa de datos compartida. Recibe la ruta de `data.cab` y una sentencia SQL, usa `OleDbDataAdapter.Fill(DataTable)` para cargar el conjunto de resultados completo y `OleDbCommandBuilder` para actualizar la tabla. Los métodos `Salvar`, `ActualizarCambios`, `Eliminar`, `Nuevo` y `Mover` forman parte del comportamiento de edición local.

La pantalla `Acceso` autentica contra la tabla `Usuarios` del archivo local y establece el indicador de administrador. `Form1` valida la configuración local, comprueba el usuario de Windows, restringe los menús según el rol y ejecuta comprobaciones de protección y existencias.

Durante el arranque, `Form1_Load` también intenta aplicar cambios de compatibilidad al esquema local: agrega una columna a `Config`, crea/actualiza vistas de consulta, inicializa la tabla de billetes/monedas y prepara vistas usadas por ventas e inventario. La reconstrucción de escritorio debe conservar y versionar estas migraciones locales. La web y Android no deben ejecutarlas ni escribir en `data.CAB`.

## Módulos identificados en el código original

| Área | Formularios / clases representativas |
|---|---|
| Acceso y configuración | Acceso, Form1, Cajeros, Usuarios, TasaCambio |
| Catálogos | Productos, Productos_Nuevo, Familias, Familias_Nuevo, Departamentos, UM, RedCajas |
| Recetas | CartasTecnicas, CartasTecnicas_Nueva, CartasTecnicas_Asociadas, Agregar_CartaTecnica |
| Ventas y POS | Ventas, Ventas_Nueva, Ventas_Pagado, Ventas_PDF, POS, POS_Cantidad, FinalizarVale |
| Recepciones y compras | Recepciones, Recepciones_Nueva, Recepciones_Detalle, ComprasXPeriodos |
| Salidas | Salidas, Salidas_Nueva, SalidasXPeriodos |
| Transferencias | Transferencias, Transferencias_Nueva |
| Inventario | Existencias, StockProductos, Submayor, IPV, Ajustes, Ajustes_Nueva |
| Mermas y consumo | Mermas, Mermas_Nueva, MermasCT, MermasCT_Nueva, CuentasCasa, Elaboraciones |
| Caja y conciliación | CuadreCaja, CuadreCaja_Inventario, CuadreCaja_Vales, CuadreCaja_Devoluciones, CuadreCaja_Transferencias, ArqueoCUP |
| Gastos | OtrosGastos, OtrosGastos_Nuevo, OtrosGastos_Config, RazonGastos |
| Informes | VentasXPeriodos, VentasXPeriodos_Detallado, SalidasXPeriodos, TopTen, IPV, ComprasXPeriodos, Submayor |

## Tablas y vistas Access detectadas en referencias SQL

El análisis estático identificó, entre otras, estas tablas y vistas:

`Usuarios`, `Config`, `Departamentos`, `Productos`, `Familias`, `UM`, `CartasTecnicas`, `CartasTecnicas_Detalle`, `CartasTecnicas_Asociadas`, `Ventas`, `Ventas_Detalle`, `Ventas_Extracciones`, `Ventas_BilletesMonedas`, `POS`, `POS_Detalle`, `POS_Devolucion`, `Recepciones`, `Recepciones_Detalle`, `Salidas`, `Salidas_Detalle`, `Transferencias`, `Transferencias_Detalle`, `Mermas`, `Mermas_Detalle`, `MermasCT`, `MermasCT_Detalle`, `CuentasCasa`, `CuentasCasa_Detalle`, `Elaboraciones`, `Elaboraciones_Detalle`, `Elaboraciones_Hechas`, `OtrosGastos`, `RazonGastos`, `RedCajas`, `Movimientos`, `Submayor`, y múltiples consultas/vistas `Consulta*`.

Esta lista procede de referencias SQL estáticas; no sustituye al inventario real de tablas y relaciones obtenido desde el archivo Access de cada establecimiento del negocio.

## Implicaciones para la reconstrucción

1. No basta con replicar CRUD genérico. Las operaciones dependen de relaciones entre documentos, recetas, departamentos, inventario, caja y tablas de detalle.
2. Las operaciones de inventariado deben reproducir las validaciones y los efectos de stock del original.
3. Las ventas deben preservar cálculos de líneas, extracciones, pagos, devoluciones, arqueo y contabilización de inventario.
4. Recepciones, salidas, transferencias, mermas, ajustes, elaboraciones y cuentas de casa requieren equivalencia individual.
5. Los informes deben conservar filtros, agrupaciones, fórmulas y navegación completa por páginas.
6. La web/MCP es de solo lectura; el ejecutable Windows sigue siendo el único escritor de la base empresarial local.
7. La paridad funcional se certifica comparando resultados y saldos con el ejecutable original, no solo por coincidencia visual.

## Limitaciones pendientes

La recuperación del fuente ya es completa a nivel de extracción, pero todavía no se ha compilado ni ejecutado en un entorno Windows x86 con las bibliotecas propietarias disponibles. Tampoco se ha demostrado equivalencia funcional de todos los módulos. El backend web actual sigue siendo una reconstrucción parcial; este mapa es la base para terminar la portabilidad con pruebas por operación.
