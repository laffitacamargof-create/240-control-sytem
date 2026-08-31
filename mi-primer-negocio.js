// ================================================================
// CONFIGURACIÓN ESPECÍFICA: MI PRIMER NEGOCIO
// ================================================================

const CONFIG_MI_PRIMER_NEGOCIO = {
    // Datos del negocio
    nombre: "mi primer negocio",
    password: "123",
    tipo: "piso",
    
    // ============================================================
    // CONFIGURACIÓN DE SUPABASE PARA ESTE NEGOCIO
    // ============================================================
    supabase: {
        url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
        anonKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
        serviceKey: "sb_secret_qTQDi0jUmPc75aL5rhg3pA_e5hHM9ut"
    },
    
    // ============================================================
    // LISTA DE TABLAS DE ESTE NEGOCIO (¡CADA NEGOCIO TIENE LAS SUYAS!)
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
    ],
    
    // ============================================================
    // MAPEO DE TABLAS (si los nombres en Supabase son diferentes)
    // ============================================================
    mapeoTablas: {
        "UM": "um",
        "Config": "config",
        "Departamentos": "departamentos",
        "Familias": "familias",
        "Productos": "productos",
        "CartasTecnicas": "cartastecnicas",
        "CartasTecnicas_Detalle": "cartastecnicas_detalle",
        "CartasTecnicas_Visual": "cartastecnicas_visual",
        "Mermas": "mermas",
        "Mermas_Detalle": "mermas_detalle",
        "OtrosGastos": "otrosgastos",
        "RazonGastos": "razongastos",
        "Recepciones": "recepciones",
        "Recepciones_Detalle": "recepciones_detalle",
        "RedCajas": "redcajas",
        "TEMP": "temp",
        "TEMP2": "temp2",
        "Transferencias": "transferencias",
        "Transferencias_Detalle": "transferencias_detalle",
        "Ventas": "ventas",
        "Ventas_Detalle": "ventas_detalle"
    }
};

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_MI_PRIMER_NEGOCIO };
}