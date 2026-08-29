// ================================================================
// CONFIGURACIÓN GENERAL - CONEXIÓN AL SERVIDOR
// ================================================================

// URL del servidor (se ajusta automáticamente en Render)
const SERVER_URL = window.location.origin || 'https://control-system-240.onrender.com';

// Configuración de negocios (sincronizada con el servidor)
const CONFIG_NEGOCIOS = {
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        tipo: "piso", // piso = inventario + ventas
        supabase: {
            url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
            publishableKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
            secretKey: "sb_secret_qTQDi0jUmPc75aL5rhg3pA_e5hHM9ut",
            tablas: {
                inventario: "inventario",
                ventas: "ventas"
            }
        }
    },
    "otro-negocio": {
        nombre: "otro negocio",
        password: "456",
        tipo: "almacen", // solo inventario
        supabase: {
            url: "https://otro.supabase.co/rest/v1/",
            publishableKey: "otra_llave_publishable",
            secretKey: "otra_llave_secret",
            tablas: {
                inventario: "inventario",
                ventas: "ventas"
            }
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

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_NEGOCIOS, obtenerConfigNegocio, SERVER_URL };
}