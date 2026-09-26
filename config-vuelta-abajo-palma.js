// ================================================================
// CONFIGURACIÓN ESPECÍFICA - VUELTA ABAJO PALMA
// ================================================================

const CONFIG_ESPECIFICA = {
    // ============================================================
    // MAPA DE REPORTES - Define qué tablas usar y cómo mostrarlas
    // ============================================================
    reportesMapa: {
        // PRODUCTOS (Inventario)
        productos: {
            tabla: "productos",
            columnas: { 
                id: "codigo", 
                nombre: "nombre", 
                unidad: "um", 
                stockMinimo: "stockmin",
                stockActual: "stockactual",
                precio: "precio",
                costo: "costo",
                departamento: "departamento",
                familia: "familia"
            }
        },
        // ITEMS (Platos/Artículos del menú)
        items: {
            tabla: "cartastecnicas",
            columnas: { 
                id: "idcartatecnica", 
                nombre: "nombre",
                precioVenta: "pventa",
                departamento: "departamento",
                familia: "familia"
            }
        },
        // RECETA (Ingredientes de cada item)
        receta: {
            tabla: "cartastecnicas_detalle",
            columnas: { 
                itemId: "idcartatecnica", 
                productoId: "codigo", 
                cantidad: "cantidad",
                unidad: "um"
            }
        },
        // VENTAS
        ventas: {
            tabla: "ventas",
            columnas: { 
                id: "idventa", 
                fecha: "fecha", 
                departamento: "departamento",
                montoEfectivo: "totalefectivo",
                montoTransferencia: "totaltransferencia",
                total: "total",
                cliente: "cliente"
            }
        },
        // VENTAS DETALLE
        ventasDetalle: {
            tabla: "ventas_detalle",
            columnas: { 
                ventaId: "idventa", 
                itemId: "idcartatecnica", 
                cantidad: "cantidad", 
                precioVenta: "pventa",
                descuento: "descuento"
            }
        },
        // COMPRAS (Recepciones)
        compras: {
            tabla: "recepciones",
            columnas: { 
                id: "idrecepcion", 
                fecha: "fecha", 
                departamento: "departamento",
                proveedor: "proveedor",
                total: "total"
            }
        },
        // COMPRAS DETALLE
        comprasDetalle: {
            tabla: "recepciones_detalle",
            columnas: { 
                compraId: "idrecepcion", 
                productoId: "codigo", 
                cantidad: "cantidad", 
                costoAdquisicion: "pcosto",
                precioVenta: "pventa"
            }
        },
        // MERMAS
        mermas: {
            tabla: "mermas",
            columnas: { 
                id: "idmerma", 
                fecha: "fecha", 
                departamento: "departamento", 
                observaciones: "observaciones",
                motivo: "motivo"
            }
        },
        // MERMAS DETALLE
        mermasDetalle: {
            tabla: "mermas_detalle",
            columnas: { 
                mermaId: "idmerma", 
                productoId: "codigo", 
                cantidad: "cantidad",
                motivo: "motivo"
            }
        },
        // TRANSFERENCIAS
        transferencias: {
            tabla: "transferencias",
            columnas: { 
                id: "idtransferencia", 
                origen: "origen", 
                destino: "departamento",
                fecha: "fecha"
            }
        },
        // TRANSFERENCIAS DETALLE
        transferenciasDetalle: {
            tabla: "transferencias_detalle",
            columnas: { 
                transferenciaId: "idtransferencia", 
                productoId: "codigo", 
                cantidad: "cantidad"
            }
        },
        // GASTOS
        gastos: {
            tabla: "otrosgastos",
            columnas: { 
                id: "idgasto",
                fecha: "fecha", 
                monto: "monto",
                descripcion: "descripcion",
                categoria: "categoria"
            }
        },
        // DEPARTAMENTOS
        departamentos: {
            tabla: "departamentos",
            columnas: { 
                id: "iddpto", 
                nombre: "departamento",
                tipo: "tipo"
            }
        },
        // USUARIOS
        usuarios: {
            tabla: "usuarios",
            columnas: { 
                id: "idusuario",
                nombre: "nombre",
                email: "email",
                rol: "rol"
            }
        }
    },
    
    // ============================================================
    // MÓDULOS DE NEGOCIO (Balance de Ventas, Inventario, Mermas)
    // ============================================================
    // Esto es lo que usa mi-negocio.html para calcular en el navegador
    // (cruzando tablas) el balance por carta técnica, el inventario y
    // las mermas, con sus filtros, gráficas y avisos.
    //
    // OJO: la columna "familia" en productos/cartastecnicas es un
    // SUPUESTO de mi parte (no confirmado). Si el nombre real de esa
    // columna en tu base es otro, solo cámbialo aquí abajo (en las 3
    // líneas que dicen familia: "familia") — no hay que tocar el motor.
    // ============================================================
    modulos: {
        balanceVentas: {
            tablas: {
                ventas: "ventas",
                ventasDetalle: "ventas_detalle",
                cartas: "cartastecnicas",
                cartasDetalle: "cartastecnicas_detalle",
                productos: "productos"
            },
            columnas: {
                venta: { id: "idventa", fecha: "fecha", departamento: "departamento" },
                ventaDetalle: { ventaId: "idventa", cartaId: "idcartatecnica", cantidad: "cantidad", precioVenta: "pventa", descuento: "descuento" },
                carta: { id: "idcartatecnica", nombre: "nombre", departamento: "departamento", familia: "familia", precioVenta: "pventa" },
                cartaDetalle: { cartaId: "idcartatecnica", productoId: "codigo", cantidad: "cantidad" },
                producto: { id: "codigo", costo: "costo" }
            }
        },
        inventario: {
            tablas: { productos: "productos" },
            columnas: {
                id: "codigo", nombre: "nombre", unidad: "um",
                stockActual: "stockactual", stockMinimo: "stockmin",
                departamento: "departamento", familia: "familia",
                precio: "precio", costo: "costo"
            }
        },
        mermas: {
            tablas: { mermas: "mermas", mermasDetalle: "mermas_detalle", productos: "productos" },
            columnas: {
                merma: { id: "idmerma", fecha: "fecha", departamento: "departamento", motivo: "motivo" },
                mermaDetalle: { mermaId: "idmerma", productoId: "codigo", cantidad: "cantidad", motivo: "motivo" },
                producto: { id: "codigo", nombre: "nombre", unidad: "um", familia: "familia", departamento: "departamento" }
            }
        }
    },

    // ============================================================
    // CONFIGURACIÓN DE VISUALIZACIÓN DE REPORTES
    // ============================================================
    visualizacion: {
        ventas: {
            titulo: "📊 Reporte de Ventas",
            estadisticas: ["total", "transacciones", "promedio", "ganancia"],
            graficos: ["evolucion", "topProductos", "porDepartamento"],
            columnasMostrar: ["fecha", "departamento", "cliente", "total"]
        },
        stock: {
            titulo: "⚠️ Control de Stock",
            estadisticas: ["totalProductos", "alertas", "valorInventario"],
            graficos: ["distribucion", "departamentos"],
            columnasMostrar: ["codigo", "nombre", "stock", "minimo", "estado"]
        },
        compras: {
            titulo: "📦 Reporte de Compras",
            estadisticas: ["total", "transacciones", "promedio"],
            graficos: ["evolucion", "topProveedores"],
            columnasMostrar: ["fecha", "proveedor", "total"]
        },
        mermas: {
            titulo: "🗑️ Mermas y Pérdidas",
            estadisticas: ["totalUnidades", "totalMermas"],
            graficos: ["evolucion", "porMotivo"],
            columnasMostrar: ["fecha", "producto", "cantidad", "motivo"]
        }
    },
    
    // ============================================================
    // CONFIGURACIÓN DE CAMPOS PERSONALIZADOS
    // ============================================================
    camposPersonalizados: {
        // Definir campos adicionales que no están en el mapa base
        productos: {
            camposExtra: ["categoria", "marca", "proveedor"],
            camposCalculados: {
                "valorInventario": "stockactual * precio",
                "margen": "(precio - costo) / precio * 100"
            }
        },
        ventas: {
            camposExtra: ["metodoPago", "vendedor"],
            camposCalculados: {
                "impuesto": "total * 0.21",
                "utilidad": "total - costo_total"
            }
        }
    },
    
    // ============================================================
    // REGLAS DE NEGOCIO ESPECÍFICAS
    // ============================================================
    reglasNegocio: {
        // Umbrales de stock
        stockMinimoGlobal: 10,
        stockCritico: 3,
        // Departamentos activos
        departamentosActivos: ["Piso", "Almacén", "Cocina", "Barra"],
        // Tipos de merma
        tiposMerma: ["Vencimiento", "Rotura", "Devolución", "Pérdida"],
        // Moneda
        moneda: "€",
        // Formato de números
        decimales: 2
    }
};

// Para compatibilidad con el cargador dinámico
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_ESPECIFICA };
}