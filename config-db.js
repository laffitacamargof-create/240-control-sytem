// ================================================================
// CONFIGURACIÓN GENERAL - SOLO NOMBRES Y CONTRASEÑAS
// ================================================================

const CONFIG_NEGOCIOS = {
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        configFile: "mi-primer-negocio.js"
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