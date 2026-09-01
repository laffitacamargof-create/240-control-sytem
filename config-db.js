// ================================================================
// CONFIGURACIÓN GENERAL - TODOS LOS NEGOCIOS
// ================================================================

const CONFIG_NEGOCIOS = {
    // ============================================================
    // NEGOCIO 1: MI PRIMER NEGOCIO
    // ============================================================
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        tipo: "piso", // piso = inventario + ventas
        // ========================================================
        // CONEXIÓN DIRECTA A SUPABASE PARA ESTE NEGOCIO
        // ========================================================
        supabase: {
            url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
            anonKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
            // serviceKey ELIMINADA a propósito: nunca debe vivir en un archivo que llegue al navegador/repo público.
            tablas: [
                "UM", "Config", "Departamentos", "Familias", "Productos",
                "CartasTecnicas", "CartasTecnicas_Detalle", "CartasTecnicas_Visual",
                "Mermas", "Mermas_Detalle", "OtrosGastos", "RazonGastos",
                "Recepciones", "Recepciones_Detalle", "RedCajas",
                "TEMP", "TEMP2", "Transferencias", "Transferencias_Detalle",
                "Ventas", "Ventas_Detalle"
            ]
        }
    },

    // ============================================================
    // NEGOCIO 2: OTRO NEGOCIO (EJEMPLO)
    // ============================================================
    "otro-negocio": {
        nombre: "otro negocio",
        password: "456",
        tipo: "almacen", // solo inventario
        supabase: {
            url: "https://otroproyecto.supabase.co/rest/v1/",
            anonKey: "otra_llave_anon",
            // serviceKey ELIMINADA a propósito: nunca debe vivir en un archivo que llegue al navegador/repo público.
            tablas: {
                inventario: "inventario",
                ventas: "ventas"
            }
        }
    },

    // ============================================================
    // NEGOCIO 3: TIENDA ONLINE (EJEMPLO)
    // ============================================================
    "tienda-online": {
        nombre: "tienda online",
        password: "789",
        tipo: "piso",
        supabase: {
            url: "https://tiendita.supabase.co/rest/v1/",
            anonKey: "llave_anon_tienda",
            // serviceKey ELIMINADA a propósito: nunca debe vivir en un archivo que llegue al navegador/repo público.
            tablas: {
                inventario: "productos",
                ventas: "pedidos"
            }
        }
    }
};

// ================================================================
// FUNCIONES PARA ACCEDER A LA CONFIGURACIÓN
// ================================================================

// Obtener configuración de un negocio por nombre
function obtenerConfigNegocio(nombreNegocio) {
    var keys = Object.keys(CONFIG_NEGOCIOS);
    for (var i = 0; i < keys.length; i++) {
        var key = keys[i];
        if (CONFIG_NEGOCIOS[key].nombre.toLowerCase() === nombreNegocio.toLowerCase()) {
            return {
                key: key,
                config: CONFIG_NEGOCIOS[key]
            };
        }
    }
    return null;
}

// Obtener todos los nombres de negocios
function obtenerNombresNegocios() {
    var nombres = [];
    var keys = Object.keys(CONFIG_NEGOCIOS);
    for (var i = 0; i < keys.length; i++) {
        nombres.push(CONFIG_NEGOCIOS[keys[i]].nombre);
    }
    return nombres;
}

// Verificar si un negocio existe
function existeNegocio(nombreNegocio) {
    return obtenerConfigNegocio(nombreNegocio) !== null;
}

// Verificar contraseña
function verificarPassword(nombreNegocio, password) {
    var resultado = obtenerConfigNegocio(nombreNegocio);
    if (!resultado) return false;
    return resultado.config.password === password;
}