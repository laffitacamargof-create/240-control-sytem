"""Navigation model derived from the original OptimaVentas Form1 menu and forms."""
MODULE_GROUPS = [
 {"name":"Archivo","items":[
  {"id":"usuarios","name":"Usuarios","form":"Cajeros","tables":["Usuarios"]},
  {"id":"backup","name":"Salvar base de datos","form":"Form1","tables":[]},
  {"id":"restore","name":"Restaurar base de datos","form":"Form1","tables":[]},
  {"id":"exit","name":"Salir","form":"Form1","tables":[]}
 ]},
 {"name":"Nomencladores","items":[
  {"id":"departamentos","name":"Departamentos","form":"Departamentos","tables":["Departamentos"]},
  {"id":"red-cajas","name":"Red de cajas","form":"RedCajas","tables":["RedCajas"]},
  {"id":"familias","name":"Familias","form":"Familias","tables":["Familias"]},
  {"id":"productos","name":"Productos","form":"Productos","tables":["Productos"]},
  {"id":"unidades","name":"Unidades de medida","form":"UM","tables":["UM"]},
  {"id":"cartas-tecnicas","name":"Cartas técnicas","form":"CartasTecnicas","tables":["CartasTecnicas","CartasTecnicas_Detalle","CartasTecnicas_Asociadas"]},
  {"id":"razones-gastos","name":"Razones de gastos","form":"RazonGastos","tables":["RazonGastos"]},
  {"id":"clasificador","name":"Importar clasificador","form":"Form1","tables":[]}
 ]},
 {"name":"Movimientos","items":[
  {"id":"recepciones","name":"Recepciones","form":"Recepciones","tables":["Recepciones","Recepciones_Detalle"]},
  {"id":"elaboraciones","name":"Elaboraciones","form":"Elaboraciones","tables":["Elaboraciones","Elaboraciones_Detalle","Elaboraciones_Hechas"]},
  {"id":"transferencias","name":"Transferencias","form":"Transferencias","tables":["Transferencias","Transferencias_Detalle"]},
  {"id":"ventas","name":"Ventas","form":"Ventas","tables":["Ventas","Ventas_Detalle"]},
  {"id":"cuentas-casa","name":"Cuentas casa","form":"Ajustes","tables":["CuentasCasa","CuentasCasa_Detalle"]},
  {"id":"salidas","name":"Salidas","form":"Salidas","tables":["Salidas","Salidas_Detalle"]},
  {"id":"mermas","name":"Mermas","form":"Mermas","tables":["Mermas","Mermas_Detalle"]},
  {"id":"ajustes","name":"Ajustes","form":"Ajustes","tables":["CuentasCasa","CuentasCasa_Detalle"]},
  {"id":"otros-gastos","name":"Otros gastos","form":"OtrosGastos","tables":["OtrosGastos","RazonGastos"]},
  {"id":"mermas-ct","name":"Mermas de cartas técnicas","form":"MermasCT","tables":["MermasCT","MermasCT_Detalle"]},
  {"id":"punto-venta","name":"Punto de venta","form":"POS","tables":["POS","POS_Detalle","POS_Devolucion"]}
 ]},
 {"name":"Reportes","items":[
  {"id":"existencias","name":"Existencias","form":"Existencias","tables":["ConsultaExistencias"]},
  {"id":"ipv","name":"IPV","form":"IPV","tables":["Productos","Departamentos"]},
  {"id":"compras-periodo","name":"Compras por período","form":"ComprasXPeriodos","tables":["ComprasXPeriodos"]},
  {"id":"ventas-periodo","name":"Ventas por período","form":"VentasXPeriodos","tables":["VentasXPeriodos"]},
  {"id":"ventas-periodo-detallado","name":"Ventas por período detallado","form":"VentasXPeriodos_Detallado","tables":["VentasXPeriodoDetallado"]},
  {"id":"salidas-periodo","name":"Salidas por período","form":"SalidasXPeriodos","tables":["SalidasXPeriodo"]},
  {"id":"stock-productos","name":"Stock de productos","form":"StockProductos","tables":["StockProductos"]},
  {"id":"top-ventas","name":"Top ventas","form":"TopTen","tables":["Ventas","Ventas_Detalle"]},
  {"id":"submayor","name":"Submayor","form":"Submayor","tables":["Submayor"]}
 ]},
 {"name":"Caja","items":[
  {"id":"cuadre-caja","name":"Cuadre de caja","form":"CuadreCaja","tables":["POS","POS_Detalle","POS_Devolucion"]},
  {"id":"cuadre-caja-transferencias","name":"Detalle de transferencias","form":"CuadreCaja_Transferencias","tables":["POS"]},
  {"id":"cuadre-caja-vales","name":"Detalle de vales","form":"CuadreCaja_Vales","tables":["POS","POS_Detalle","CartasTecnicas"]},
  {"id":"cuadre-caja-devoluciones","name":"Detalle de devoluciones","form":"CuadreCaja_Devoluciones","tables":["POS_Devolucion"]},
  {"id":"cuadre-caja-inventario","name":"Inventario de cierre","form":"CuadreCaja_Inventario","tables":["ConsultaExistencias","POS_Detalle"]},
  {"id":"borrar-caja","name":"Borrar caja","form":"Form1","tables":[]},
  {"id":"arqueo-cup","name":"Arqueo CUP","form":"ArqueoCUP","tables":["Ventas_BilletesMonedas"]}
 ]},
 {"name":"Ayuda","items":[{"id":"sobre","name":"Sobre Control System 240","form":"Form1","tables":[]}]}
]
def get_modules():
    return MODULE_GROUPS
def get_module(module_id: str):
    for group in MODULE_GROUPS:
        for item in group["items"]:
            if item["id"] == module_id:
                return {**item, "group": group["name"]}
    return None
