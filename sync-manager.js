// ================================================================
// GESTOR DE SINCRONIZACIÓN AUTOMÁTICA
// ================================================================

class SyncManager {
    constructor(config, supabaseClient) {
        this.config = config;
        this.supabaseClient = supabaseClient;
        this.datosActuales = { inventario: [], ventas: [] };
        this.intervalo = null;
        this.intervaloTiempo = 30000; // 30 segundos
        this.cambiosPendientes = false;
        this.sincronizando = false;
        this.listeners = {};
        
        this.cargarDatosLocales();
    }

    // ============================================================
    // CARGAR DATOS LOCALES (localStorage)
    // ============================================================
    cargarDatosLocales() {
        const key = `controlSystem240_datos_${this.config.key}`;
        const stored = localStorage.getItem(key);
        if (stored) {
            try {
                const data = JSON.parse(stored);
                this.datosActuales = {
                    inventario: data.inventario || [],
                    ventas: data.ventas || []
                };
                return true;
            } catch(e) {}
        }
        return false;
    }

    // ============================================================
    // GUARDAR DATOS LOCALES
    // ============================================================
    guardarDatosLocales(inventario, ventas) {
        if (inventario !== undefined) this.datosActuales.inventario = inventario;
        if (ventas !== undefined) this.datosActuales.ventas = ventas;
        
        const key = `controlSystem240_datos_${this.config.key}`;
        localStorage.setItem(key, JSON.stringify({
            inventario: this.datosActuales.inventario,
            ventas: this.datosActuales.ventas,
            ultimaActualizacion: new Date().toISOString()
        }));
        
        this.cambiosPendientes = true;
        this.notificarCambio('datos_actualizados', this.datosActuales);
    }

    // ============================================================
    // DETECTAR CAMBIOS EN LOCALSTORAGE
    // ============================================================
    iniciarDeteccionCambios() {
        window.addEventListener('storage', (event) => {
            if (event.key === `controlSystem240_datos_${this.config.key}`) {
                this.cargarDatosLocales();
                this.cambiosPendientes = true;
                this.notificarCambio('cambio_detectado', this.datosActuales);
                this.sincronizarAutomatico();
            }
        });

        // Sobrescribir setItem para detectar cambios en la misma pestaña
        const originalSetItem = localStorage.setItem;
        localStorage.setItem = (key, value) => {
            originalSetItem.call(localStorage, key, value);
            if (key === `controlSystem240_datos_${this.config.key}`) {
                this.cargarDatosLocales();
                this.cambiosPendientes = true;
                this.notificarCambio('cambio_detectado', this.datosActuales);
                this.sincronizarAutomatico();
            }
        };
    }

    // ============================================================
    // SINCRONIZAR AUTOMÁTICAMENTE CON SUPABASE
    // ============================================================
    async sincronizarAutomatico() {
        if (this.sincronizando) return;
        if (!this.cambiosPendientes) return;
        if (!this.datosActuales.inventario.length && !this.datosActuales.ventas.length) return;

        this.sincronizando = true;
        this.notificarCambio('sincronizando', { estado: 'iniciando' });

        try {
            const resultado = await this.supabaseClient.sincronizar(
                this.datosActuales.inventario,
                this.datosActuales.ventas
            );

            const invOk = resultado.inventario.success;
            const venOk = resultado.ventas.success;

            if (invOk && venOk) {
                this.cambiosPendientes = false;
                this.notificarCambio('sincronizacion_completa', { 
                    estado: 'completo',
                    timestamp: new Date().toISOString()
                });
                
                const syncKey = `controlSystem240_sync_${this.config.key}`;
                localStorage.setItem(syncKey, JSON.stringify({
                    ultimaSincronizacion: new Date().toISOString(),
                    datosEnviados: this.datosActuales
                }));
            } else {
                this.notificarCambio('sincronizacion_error', { 
                    estado: 'error',
                    inventario: resultado.inventario,
                    ventas: resultado.ventas
                });
            }
        } catch (error) {
            this.notificarCambio('sincronizacion_error', { 
                estado: 'error',
                error: error.message
            });
        }

        this.sincronizando = false;
    }

    // ============================================================
    // INICIAR SINCRONIZACIÓN PERIÓDICA
    // ============================================================
    iniciarSincronizacionPeriodica(intervaloMs = 30000) {
        this.intervaloTiempo = intervaloMs;
        if (this.intervalo) clearInterval(this.intervalo);
        this.intervalo = setInterval(() => {
            this.sincronizarAutomatico();
        }, this.intervaloTiempo);
        setTimeout(() => this.sincronizarAutomatico(), 3000);
    }

    // ============================================================
    // DETENER SINCRONIZACIÓN
    // ============================================================
    detenerSincronizacion() {
        if (this.intervalo) {
            clearInterval(this.intervalo);
            this.intervalo = null;
        }
    }

    // ============================================================
    // SINCRONIZAR MANUALMENTE
    // ============================================================
    async sincronizarManual() {
        this.cambiosPendientes = true;
        await this.sincronizarAutomatico();
    }

    // ============================================================
    // DESCARGAR DATOS DESDE SUPABASE (Sobrescribe local)
    // ============================================================
    async descargarDesdeNube() {
        try {
            this.notificarCambio('descargando', { estado: 'iniciando' });
            
            const [inventario, ventas] = await Promise.all([
                this.supabaseClient.obtenerInventario(),
                this.supabaseClient.obtenerVentas()
            ]);

            if (inventario !== null && ventas !== null) {
                this.guardarDatosLocales(inventario, ventas);
                this.cambiosPendientes = false;
                this.notificarCambio('datos_actualizados', this.datosActuales);
                return { success: true, datos: this.datosActuales };
            } else {
                throw new Error('No se pudieron obtener los datos');
            }
        } catch (error) {
            this.notificarCambio('descarga_error', { error: error.message });
            return { success: false, error: error.message };
        }
    }

    // ============================================================
    // SISTEMA DE NOTIFICACIONES
    // ============================================================
    notificarCambio(evento, data) {
        if (this.listeners[evento]) {
            this.listeners[evento].forEach(callback => callback(data));
        }
    }

    suscribir(evento, callback) {
        if (!this.listeners[evento]) {
            this.listeners[evento] = [];
        }
        this.listeners[evento].push(callback);
    }

    desuscribir(evento, callback) {
        if (this.listeners[evento]) {
            this.listeners[evento] = this.listeners[evento].filter(cb => cb !== callback);
        }
    }
}

// Exportar
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { SyncManager };
}