// ================================================================
// CONFIGURACIÓN ESPECÍFICA - VUELTA ABAJO PALMA
// Solo 3 módulos: Balance de Ventas, Inventario, Mermas.
// ================================================================

const CONFIG_ESPECIFICA = {

    modulos: {
        // ------------------------------------------------------
        // MÓDULO 1: BALANCE DE VENTAS (por carta técnica)
        // ------------------------------------------------------
        balanceVentas: {
            tablas: {
                ventas: "ventas",
                ventasDetalle: "ventas_detalle",
                cartas: "cartastecnicas",
                cartasDetalle: "cartastecnicas_detalle",
                productos: "productos"
            },
            columnas: {
                venta:        { id: "idventa", fecha: "fecha", departamento: "departamento" },
                ventaDetalle: { ventaId: "idventa", cartaId: "idcartatecnica", cantidad: "cantidad", precioVenta: "pventa", descuento: "descuento" },
                carta:        { id: "idcartatecnica", nombre: "nombre", departamento: "departamento", familia: "familia", precioVenta: "pventa" },
                cartaDetalle: { cartaId: "idcartatecnica", productoId: "codigo", cantidad: "cantidad" },
                producto:     { id: "codigo", nombre: "nombre", costo: "costo" }
            }
        },

        // ------------------------------------------------------
        // MÓDULO 2: INVENTARIO (por producto)
        // ------------------------------------------------------
        inventario: {
            tablas: { productos: "productos" },
            columnas: {
                id: "codigo", nombre: "nombre", unidad: "um",
                stockActual: "stockactual", stockMinimo: "stockmin",
                departamento: "departamento", familia: "familia"
            }
        },

        // ------------------------------------------------------
        // MÓDULO 3: MERMAS
        // ------------------------------------------------------
        mermas: {
            tablas: {
                mermas: "mermas",
                mermasDetalle: "mermas_detalle",
                productos: "productos"
            },
            columnas: {
                merma:        { id: "idmerma", fecha: "fecha", departamento: "departamento", motivo: "motivo" },
                mermaDetalle: { mermaId: "idmerma", productoId: "codigo", cantidad: "cantidad", motivo: "motivo" },
                producto:     { id: "codigo", nombre: "nombre", familia: "familia" }
            }
        }
    },

    reglasNegocio: {
        moneda: "€",
        decimales: 2
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_ESPECIFICA };
}