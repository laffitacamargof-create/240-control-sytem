// ================================================================
// CONFIGURACIÓN ESPECÍFICA: MI PRIMER NEGOCIO
// ================================================================

const CONFIG_MI_PRIMER_NEGOCIO = {
    // Identificador único
    id: "mi-primer-negocio",
    
    // Datos del negocio
    nombre: "mi primer negocio",
    password: "123",
    
    // ============================================================
    // ALMACENAMIENTO LOCAL
    // ============================================================
    local: {
        ruta: "C:/mi negocio/data.mdb",
        tipo: "mdb",  // Microsoft Access
        // Estructura esperada del archivo
        estructura: {
            inventario: {
                tabla: "inventario",
                columnas: ["id", "producto", "cantidad", "precio"]
            },
            ventas: {
                tabla: "ventas", 
                columnas: ["id", "fecha", "total"]
            }
        }
    },
    
    // ============================================================
    // ALMACENAMIENTO EN NUBE (Supabase)
    // ============================================================
    nube: {
        proveedor: "supabase",
        url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
        publishableKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
        // secretKey ELIMINADA a propósito: nunca debe vivir en un archivo que llegue al navegador/repo público.
        tablas: [
            "UM", "Config", "Departamentos", "Familias", "Productos",
            "CartasTecnicas", "CartasTecnicas_Detalle", "CartasTecnicas_Visual",
            "Mermas", "Mermas_Detalle", "OtrosGastos", "RazonGastos",
            "Recepciones", "Recepciones_Detalle", "RedCajas",
            "TEMP", "TEMP2", "Transferencias", "Transferencias_Detalle",
            "Ventas", "Ventas_Detalle"
        ]
    },
    
    // ============================================================
    // REGLAS DE SINCRONIZACIÓN
    // ============================================================
    sincronizacion: {
        // Dirección de sincronización: 'bidireccional', 'local-to-nube', 'nube-to-local'
        direccion: "bidireccional",
        // Frecuencia de sincronización automática (en segundos)
        frecuenciaAutomatica: 300, // 5 minutos
        // Conflictos: 'local-prevalece', 'nube-prevalece', 'preguntar'
        conflicto: "preguntar"
    },
    
    // ============================================================
    // ESTADO ACTUAL (se actualiza dinámicamente)
    // ============================================================
    estado: {
        ultimaSincronizacion: null,
        cambiosLocales: false,
        cambiosNube: false,
        ultimoHashLocal: null,
        ultimoHashNube: null
    }
};

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_MI_PRIMER_NEGOCIO };
}