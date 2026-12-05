// ================================================================
// CONFIGURACIÓN GENERAL - SISTEMA MULTI-CADENA / MULTI-NEGOCIO
// ================================================================

const CONFIG_CADENAS = {
    // ============================================================
    // CADENA: Vuelta Abajo
    // ============================================================
    "vuelta-abajo": {
        nombre: "vuelta abajo",
        password: "123",
        negocios: {
            // ====================================================
            // NEGOCIO: Vuelta Abajo Palma
            // ====================================================
            "vuelta abajo palma": {
                nombre: "Vuelta Abajo Palma",
                tipo: "punto de venta",
                configEspecifica: "config-vuelta-abajo-palma.js",
                supabase: {
                    url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
                    anonKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T"
                }
            }
        }
    }
};

// ================================================================
// FUNCIONES DE ACCESO
// ================================================================

// Verificar cadena + contraseña
function verificarCadena(nombreCadena, password) {
    var key = nombreCadena.toLowerCase().trim();
    if (!CONFIG_CADENAS[key]) return null;
    if (CONFIG_CADENAS[key].password !== password) return null;
    return { key: key, config: CONFIG_CADENAS[key] };
}

// Obtener todos los negocios de una cadena
function obtenerNegociosDeCadena(cadenaKey) {
    var cadena = CONFIG_CADENAS[cadenaKey];
    if (!cadena || !cadena.negocios) return [];
    var resultados = [];
    var keys = Object.keys(cadena.negocios);
    for (var i = 0; i < keys.length; i++) {
        resultados.push({
            key: keys[i],
            config: cadena.negocios[keys[i]]
        });
    }
    return resultados;
}

// Obtener configuración de un negocio dentro de una cadena
function obtenerConfigNegocio(cadenaKey, negocioKey) {
    var cadena = CONFIG_CADENAS[cadenaKey];
    if (!cadena || !cadena.negocios) return null;
    var negocio = cadena.negocios[negocioKey];
    if (!negocio) return null;
    return { key: negocioKey, config: negocio };
}

// Listar todas las cadenas
function obtenerCadenas() {
    return Object.keys(CONFIG_CADENAS);
}
