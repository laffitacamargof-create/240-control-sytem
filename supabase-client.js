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

    getHeaders() {
        return {
            'apikey': this.publishableKey,
            'Authorization': `Bearer ${this.secretKey}`,
            'Content-Type': 'application/json'
        };
    }

    async obtenerInventario() {
        try {
            const response = await fetch(`${this.url}${this.tablas.inventario}?select=*`, {
                headers: this.getHeaders()
            });
            if (!response.ok) throw new Error(`Error ${response.status}`);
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
            if (!response.ok) throw new Error(`Error ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error('Error obteniendo ventas:', error);
            return null;
        }
    }

    async guardarInventario(inventario) {
        try {
            await fetch(`${this.url}${this.tablas.inventario}?id=eq.*`, {
                method: 'DELETE',
                headers: this.getHeaders()
            });

            if (inventario && inventario.length > 0) {
                const response = await fetch(`${this.url}${this.tablas.inventario}`, {
                    method: 'POST',
                    headers: {
                        ...this.getHeaders(),
                        'Prefer': 'return=minimal'
                    },
                    body: JSON.stringify(inventario)
                });
                if (!response.ok) throw new Error(`Error ${response.status}`);
            }
            return { success: true };
        } catch (error) {
            console.error('Error guardando inventario:', error);
            return { success: false, error: error.message };
        }
    }

    async guardarVentas(ventas) {
        try {
            await fetch(`${this.url}${this.tablas.ventas}?id=eq.*`, {
                method: 'DELETE',
                headers: this.getHeaders()
            });

            if (ventas && ventas.length > 0) {
                const response = await fetch(`${this.url}${this.tablas.ventas}`, {
                    method: 'POST',
                    headers: {
                        ...this.getHeaders(),
                        'Prefer': 'return=minimal'
                    },
                    body: JSON.stringify(ventas)
                });
                if (!response.ok) throw new Error(`Error ${response.status}`);
            }
            return { success: true };
        } catch (error) {
            console.error('Error guardando ventas:', error);
            return { success: false, error: error.message };
        }
    }

    async sincronizar(inventarioLocal, ventasLocal) {
        const resultados = {
            inventario: { success: false },
            ventas: { success: false }
        };

        if (inventarioLocal) {
            resultados.inventario = await this.guardarInventario(inventarioLocal);
        }
        if (ventasLocal) {
            resultados.ventas = await this.guardarVentas(ventasLocal);
        }
        return resultados;
    }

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

if (typeof module !== 'undefined' && module.exports) {
    module.exports = { SupabaseClient };
}