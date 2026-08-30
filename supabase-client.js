// ================================================================
// CLIENTE PARA CONECTAR CON SUPABASE
// ================================================================

class SupabaseClient {
    constructor(config) {
        this.config = config;
        this.url = config.url;
        this.publishableKey = config.publishableKey;
        this.secretKey = config.secretKey;
        this.tablas = config.tablas || { inventario: "inventario", ventas: "ventas" };
    }

    // ============================================================
    // HEADERS DE AUTENTICACIÓN
    // ============================================================
    getHeaders() {
        return {
            'apikey': this.publishableKey,
            'Authorization': `Bearer ${this.secretKey}`,
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        };
    }

    // ============================================================
    // OBTENER DATOS DESDE SUPABASE
    // ============================================================
    async obtenerInventario() {
        try {
            const response = await fetch(`${this.url}${this.tablas.inventario}?select=*`, {
                headers: this.getHeaders()
            });
            if (!response.ok) throw new Error(`Error ${response.status}: ${response.statusText}`);
            return await response.json();
        } catch (error) {
            console.error('Error obteniendo inventario:', error);
            return null;
        }
    }

    async obtenerVentas() {
        try {
            const response = await fetch(`${this.url}${this.tablas.ventas}?select=*&order=fecha.desc`, {
                headers: this.getHeaders()
            });
            if (!response.ok) throw new Error(`Error ${response.status}: ${response.statusText}`);
            return await response.json();
        } catch (error) {
            console.error('Error obteniendo ventas:', error);
            return null;
        }
    }

    // ============================================================
    // GUARDAR DATOS EN SUPABASE (UPSERT)
    // ============================================================
    async guardarInventario(inventario) {
        try {
            // Obtener IDs existentes para mantener consistencia
            const existentes = await this.obtenerInventario();
            const idsExistentes = new Set((existentes || []).map(item => item.id));

            // Separar items: nuevos vs existentes
            const nuevos = inventario.filter(item => !idsExistentes.has(item.id));
            const actualizar = inventario.filter(item => idsExistentes.has(item.id));

            // Insertar nuevos
            if (nuevos.length > 0) {
                const response = await fetch(`${this.url}${this.tablas.inventario}`, {
                    method: 'POST',
                    headers: this.getHeaders(),
                    body: JSON.stringify(nuevos)
                });
                if (!response.ok) throw new Error(`Error al insertar: ${response.status}`);
            }

            // Actualizar existentes
            for (const item of actualizar) {
                const response = await fetch(`${this.url}${this.tablas.inventario}?id=eq.${item.id}`, {
                    method: 'PATCH',
                    headers: this.getHeaders(),
                    body: JSON.stringify(item)
                });
                if (!response.ok) throw new Error(`Error al actualizar: ${response.status}`);
            }

            // Eliminar items que ya no existen
            const idsNuevos = new Set(inventario.map(item => item.id));
            for (const id of idsExistentes) {
                if (!idsNuevos.has(id)) {
                    await fetch(`${this.url}${this.tablas.inventario}?id=eq.${id}`, {
                        method: 'DELETE',
                        headers: this.getHeaders()
                    });
                }
            }

            return { success: true };
        } catch (error) {
            console.error('Error guardando inventario:', error);
            return { success: false, error: error.message };
        }
    }

    async guardarVentas(ventas) {
        try {
            const existentes = await this.obtenerVentas();
            const idsExistentes = new Set((existentes || []).map(item => item.id));

            const nuevos = ventas.filter(item => !idsExistentes.has(item.id));
            const actualizar = ventas.filter(item => idsExistentes.has(item.id));

            if (nuevos.length > 0) {
                const response = await fetch(`${this.url}${this.tablas.ventas}`, {
                    method: 'POST',
                    headers: this.getHeaders(),
                    body: JSON.stringify(nuevos)
                });
                if (!response.ok) throw new Error(`Error al insertar: ${response.status}`);
            }

            for (const item of actualizar) {
                const response = await fetch(`${this.url}${this.tablas.ventas}?id=eq.${item.id}`, {
                    method: 'PATCH',
                    headers: this.getHeaders(),
                    body: JSON.stringify(item)
                });
                if (!response.ok) throw new Error(`Error al actualizar: ${response.status}`);
            }

            const idsNuevos = new Set(ventas.map(item => item.id));
            for (const id of idsExistentes) {
                if (!idsNuevos.has(id)) {
                    await fetch(`${this.url}${this.tablas.ventas}?id=eq.${id}`, {
                        method: 'DELETE',
                        headers: this.getHeaders()
                    });
                }
            }

            return { success: true };
        } catch (error) {
            console.error('Error guardando ventas:', error);
            return { success: false, error: error.message };
        }
    }

    // ============================================================
    // SINCRONIZAR DATOS COMPLETOS
    // ============================================================
    async sincronizar(inventarioLocal, ventasLocal) {
        const resultados = {
            inventario: { success: false },
            ventas: { success: false }
        };

        if (inventarioLocal !== undefined) {
            resultados.inventario = await this.guardarInventario(inventarioLocal);
        }

        if (ventasLocal !== undefined) {
            resultados.ventas = await this.guardarVentas(ventasLocal);
        }

        return resultados;
    }

    // ============================================================
    // VERIFICAR CONEXIÓN
    // ============================================================
    async verificarConexion() {
        try {
            const response = await fetch(`${this.url}${this.tablas.inventario}?limit=1`, {
                headers: this.getHeaders()
            });
            return response.ok;
        } catch (error) {
            return false;
        }
    }
}

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { SupabaseClient };
}