// ================================================================
// CONFIGURACIÓN GENERAL - LISTA DE TODOS LOS NEGOCIOS
// ================================================================

// Importar configuraciones específicas de cada negocio
// En entorno navegador, se cargan con <script>

const CONFIG_NEGOCIOS = {
    // Cada negocio tiene su propia configuración
    // La clave es el nombre del negocio (en minúsculas y sin espacios para URL)
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        // Archivo de configuración específico
        configFile: "negocios/mi-primer-negocio.js",
        // Instrucciones de sincronización
        sincronizacion: {
            local: {
                ruta: "C:/mi negocio/data.mdb",
                tipo: "mdb"  // Microsoft Access
            },
            nube: {
                proveedor: "supabase",
                url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
                publishableKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
                secretKey: "sb_secret_qTQDi0jUmPc75aL5rhg3pA_e5hHM9ut",
                tablas: {
                    inventario: "inventario",
                    ventas: "ventas"
                }
            }
        },
        // Estado de sincronización
        estado: {
            ultimaSincronizacion: null,
            cambiosLocales: false,
            cambiosNube: false
        }
    },
    
    // Ejemplo de otro negocio (para futura expansión)
    "otro-negocio": {
        nombre: "otro negocio",
        password: "456",
        configFile: "negocios/otro-negocio.js",
        sincronizacion: {
            local: {
                ruta: "C:/otro negocio/data.mdb",
                tipo: "mdb"
            },
            nube: {
                proveedor: "supabase",
                url: "https://otro.supabase.co/rest/v1/",
                publishableKey: "otra_llave_publishable",
                secretKey: "otra_llave_secret",
                tablas: {
                    inventario: "inventario",
                    ventas: "ventas"
                }
            }
        },
        estado: {
            ultimaSincronizacion: null,
            cambiosLocales: false,
            cambiosNube: false
        }
    }
};

// Función para obtener configuración de un negocio
function obtenerConfigNegocio(nombreNegocio) {
    // Buscar por nombre exacto (case insensitive)
    const key = Object.keys(CONFIG_NEGOCIOS).find(k => 
        CONFIG_NEGOCIOS[k].nombre.toLowerCase() === nombreNegocio.toLowerCase()
    );
    return key ? CONFIG_NEGOCIOS[key] : null;
}

// Función para obtener todas las configuraciones
function obtenerTodosNegocios() {
    return Object.values(CONFIG_NEGOCIOS).map(n => n.nombre);
}

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG_NEGOCIOS, obtenerConfigNegocio, obtenerTodosNegocios };
}