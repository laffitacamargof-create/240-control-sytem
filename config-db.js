// ================================================================
// CONFIGURACIÓN GENERAL - TODOS LOS NEGOCIOS
// ================================================================

const CONFIG_NEGOCIOS = {
    "mi-primer-negocio": {
        nombre: "mi primer negocio",
        password: "123",
        tipo: "piso",
        supabase: {
            url: "https://fxtioitrdtahmljclyqv.supabase.co/rest/v1/",
            // ⚠️ REEMPLAZAR CON TU ANON KEY REAL (la que empieza con eyJ...)
            anonKey: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZ4dGlvaXRyZHRhaG1samNseXF2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3MjUxNTA5NjEsImV4cCI6MjA0MDcyNjk2MX0.7xqXxQxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXg",
            serviceKey: "sb_secret_qTQDi0jUmPc75aL5rhg3pA_e5hHM9ut"
        },
        tablas: [
            "um",
            "config",
            "departamentos",
            "familias",
            "productos",
            "cartastecnicas",
            "cartastecnicas_detalle",
            "cartastecnicas_visual",
            "mermas",
            "mermas_detalle",
            "otrosgastos",
            "razongastos",
            "recepciones",
            "recepciones_detalle",
            "redcajas",
            "temp",
            "temp2",
            "transferencias",
            "transferencias_detalle",
            "ventas",
            "ventas_detalle"
        ]
    }
};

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