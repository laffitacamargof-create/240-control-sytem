// ================================================================
// CONFIGURACIÓN GENERAL - SISTEMA MULTI-NEGOCIO
// ================================================================

const CONFIG_NEGOCIOS = {
    // ============================================================
    // NEGOCIO: Vuelta Abajo Palma (único negocio activo)
    // ============================================================
    "vuelta-abajo-palma": {
        nombre: "Vuelta Abajo Palma",
        password: "123",
        cadena: "vuelta-abajo",
        tipo: "restaurante",
        // ========================================================
        // UBICACIÓN DE LA CONFIGURACIÓN ESPECÍFICA
        // ========================================================
        configEspecifica: "config-vuelta-abajo-palma.js",
        // ========================================================
        // CONEXIÓN DIRECTA A SUPABASE
        // ========================================================
        supabase: {
            url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
            anonKey: "sb_publishable_xRP_-tiKCzIMmdGEAjNSwQ_YGsI3Q8T",
            // Se leen TODAS las tablas automáticamente
            // No es necesario listarlas aquí
        },
        // ========================================================
        // CONFIGURACIÓN DE REPORTES (se sobrescribe con la específica)
        // ========================================================
        reportesMapa: {
            // Este mapa se completará con la configuración específica
            // o se detectará automáticamente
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

// Obtener negocios por cadena
function obtenerNegociosPorCadena(cadena) {
    var resultados = [];
    var keys = Object.keys(CONFIG_NEGOCIOS);
    for (var i = 0; i < keys.length; i++) {
        var config = CONFIG_NEGOCIOS[keys[i]];
        if (config.cadena && config.cadena.toLowerCase() === cadena.toLowerCase()) {
            resultados.push({
                key: keys[i],
                config: config
            });
        }
    }
    return resultados;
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

// Cargar configuración específica de un negocio
function cargarConfigEspecifica(nombreNegocio) {
    var resultado = obtenerConfigNegocio(nombreNegocio);
    if (!resultado) return null;
    
    var configEspecifica = resultado.config.configEspecifica;
    if (!configEspecifica) return null;
    
    try {
        // Intentar cargar el archivo de configuración específica
        var script = document.createElement('script');
        script.src = configEspecifica;
        script.async = false;
        document.head.appendChild(script);
        
        // Esperar a que se cargue
        return new Promise(function(resolve, reject) {
            script.onload = function() {
                if (typeof CONFIG_ESPECIFICA !== 'undefined') {
                    resolve(CONFIG_ESPECIFICA);
                } else {
                    reject(new Error('Configuración específica no encontrada'));
                }
            };
            script.onerror = function() {
                reject(new Error('Error al cargar configuración específica'));
            };
        });
    } catch (e) {
        return null;
    }
}