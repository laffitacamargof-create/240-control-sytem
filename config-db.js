// ================================================================
// CONFIGURACIÓN GENERAL - CADA NEGOCIO CON SU PROPIA SUPABASE
// ================================================================

const CONFIG_NEGOCIOS = {
    // ============================================================
    // NEGOCIO 1: MI PRIMER NEGOCIO
    // ============================================================
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        tipo: "piso", // piso = inventario + ventas | almacen = solo inventario
        
        // Configuración de archivos locales
        archivos: {
            inventario: "inventario.mdb",
            ventas: "ventas.mdb"
        },
        
        // ============================================================
        // CONFIGURACIÓN DE SUPABASE - NUBE INDEPENDIENTE
        // ============================================================
        supabase: {
            url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
            publishableKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
            secretKey: "sb_secret_qTQDi0jUmPc75aL5rhg3pA_e5hHM9ut",
            tablas: {
                inventario: "inventario",
                ventas: "ventas"
            }
        },
        
        // Estado de sincronización
        sincronizacion: {
            ultimaSincronizacion: null,
            cambiosPendientes: false,
            direccion: "bidireccional" // local ↔ nube
        }
    },

    // ============================================================
    // NEGOCIO 2: OTRO NEGOCIO (EJEMPLO)
    // ============================================================
    "otro-negocio": {
        nombre: "otro negocio",
        password: "456",
        tipo: "almacen", // solo inventario
        archivos: {
            inventario: "inventario.mdb"
        },
        supabase: {
            url: "https://otro.supabase.co/rest/v1/",
            publishableKey: "otra_llave_publishable",
            secretKey: "otra_llave_secret",
            tablas: {
                inventario: "inventario",
                ventas: "ventas"
            }
        },
        sincronizacion: {
            ultimaSincronizacion: null,
            cambiosPendientes: false,
            direccion: "bidireccional"
        }
    }
};

// Función para obtener configuración de un negocio
function obtenerConfigNegocio(nombreNegocio) {
    const key = Object.keys(CONFIG_NEGOCIOS).find(k => 
        CONFIG_NEGOCIOS[k].nombre.toLowerCase() === nombreNegocio.toLowerCase()
    );
    return key ? { ...CONFIG_NEGOCIOS[key], key } : null;
}

// Función para agregar un nuevo negocio dinámicamente
function agregarNegocio(nuevoNegocio) {
    const key = nuevoNegocio.key || nuevoNegocio.nombre.toLowerCase().replace(/\s+/g, '-');
    
    if (CONFIG_NEGOCIOS[key]) {
        return { success: false, error: 'El negocio ya existe' };
    }
    
    CONFIG_NEGOCIOS[key] = {
        nombre: nuevoNegocio.nombre,
        password: nuevoNegocio.password,
        tipo: nuevoNegocio.tipo || 'almacen',
        archivos: nuevoNegocio.archivos || { inventario: 'inventario.mdb' },
        supabase: nuevoNegocio.supabase,
        sincronizacion: {
            ultimaSincronizacion: null,
            cambiosPendientes: false,
            direccion: 'bidireccional'
        }
    };
    
    localStorage.setItem('controlSystem240_config_negocios', JSON.stringify(CONFIG_NEGOCIOS));
    return { success: true };
}

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_NEGOCIOS, obtenerConfigNegocio, agregarNegocio };
}