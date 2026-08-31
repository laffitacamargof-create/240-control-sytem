// ================================================================
// CONFIGURACIÓN GENERAL - TODOS LOS NEGOCIOS
// ================================================================

const CONFIG_NEGOCIOS = {
    // ============================================================
    // NEGOCIO: MI PRIMER NEGOCIO
    // ============================================================
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        tipo: "piso",
        supabase: {
            url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
            anonKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
            serviceKey: "sb_secret_qTQDi0jUmPc75aL5rhg3pA_e5hHM9ut"
        },
        // ============================================================
        // LISTA DE TABLAS DE ESTE NEGOCIO
        // ============================================================
        tablas: [
            "UM",
            "Config",
            "Departamentos",
            "Familias",
            "Productos",
            "CartasTecnicas",
            "CartasTecnicas_Detalle",
            "CartasTecnicas_Visual",
            "Mermas",
            "Mermas_Detalle",
            "OtrosGastos",
            "RazonGastos",
            "Recepciones",
            "Recepciones_Detalle",
            "RedCajas",
            "TEMP",
            "TEMP2",
            "Transferencias",
            "Transferencias_Detalle",
            "Ventas",
            "Ventas_Detalle"
        ]
    }
};

// ================================================================
// FUNCIONES
// ================================================================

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

function obtenerNombresNegocios() {
    var nombres = [];
    var keys = Object.keys(CONFIG_NEGOCIOS);
    for (var i = 0; i < keys.length; i++) {
        nombres.push(CONFIG_NEGOCIOS[keys[i]].nombre);
    }
    return nombres;
}