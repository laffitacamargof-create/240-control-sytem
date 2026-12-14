package com.laffitacamargof.create.controlsystem240

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.SystemClock
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import kotlin.concurrent.thread

/**
 * Notificaciones locales del negocio.
 *
 * Sin servidor push ni claves de terceros: la app consulta periódicamente
 * el mismo servidor oficial con la sesión del usuario, compara con la
 * última foto guardada y avisa en el teléfono de cada actualización del
 * negocio, de productos en stock mínimo y de productos agotados.
 * Solo lectura: nunca escribe datos del negocio.
 */
object BusinessNotifications {
    private const val PREFS = "cs240_notifications"
    private const val KEY_AUTH = "auth_header"
    private const val KEY_FINGERPRINT = "business_fingerprint"
    private const val KEY_ALERT_STATE = "stock_alert_state"
    private const val KEY_REPORT_FINGERPRINT = "general_report_fingerprint"
    private const val GATEWAY =
        "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api"
    private const val CHANNEL_UPDATES = "business_updates"
    private const val CHANNEL_STOCK = "stock_alerts"
    private const val ID_UPDATE = 2401
    private const val ID_STOCK = 2402
    private const val CHECK_INTERVAL_MS = 30L * 60L * 1000L

    fun rememberAuth(context: Context, authHeader: String?) {
        if (authHeader.isNullOrBlank() || !authHeader.startsWith("Bearer ")) return
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().putString(KEY_AUTH, authHeader).apply()
        schedule(context)
    }

    fun schedule(context: Context) {
        createChannels(context)
        val alarm = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        val intent = Intent(context, NotificationReceiver::class.java)
            .setAction("com.laffitacamargof.create.controlsystem240.CHECK_BUSINESS")
        val pending = PendingIntent.getBroadcast(
            context, 240, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        alarm.setInexactRepeating(
            AlarmManager.ELAPSED_REALTIME_WAKEUP,
            SystemClock.elapsedRealtime() + CHECK_INTERVAL_MS,
            CHECK_INTERVAL_MS,
            pending
        )
    }

    /** Procesa una respuesta ya recibida por la interfaz (dashboard/stock). */
    fun processResponse(context: Context, url: String, status: Int, body: ByteArray) {
        if (status != 200 || body.isEmpty()) return
        val path = java.net.URLDecoder.decode(url, "UTF-8")
        try {
            when {
                path.contains("/api/dashboard") ->
                    processDashboard(context, JSONObject(String(body, Charsets.UTF_8)))
                path.contains("/api/original/stock") ->
                    processStock(context, JSONArray(String(body, Charsets.UTF_8)))
                path.contains("/api/general-report") ->
                    processGeneralReport(context, JSONObject(String(body, Charsets.UTF_8)))
            }
        } catch (_: Exception) {
            // Una respuesta inesperada nunca rompe la consulta del usuario.
        }
    }

    /** Comprobación en segundo plano con la sesión guardada. */
    fun checkNow(context: Context) {
        val auth = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_AUTH, null) ?: return
        // Mini informe general calculado en servidor: si cambió algo del
        // negocio, la notificación resume lo sucedido hoy; el detalle se
        // consulta en la app cosa por cosa.
        fetch(context, "/api/general-report", auth)?.let {
            processGeneralReport(context, JSONObject(it))
        }
    }

    private fun fetch(context: Context, path: String, auth: String): String? {
        return try {
            val encoded = java.net.URLEncoder.encode(path, "UTF-8")
            val conn = URL("$GATEWAY?path=$encoded").openConnection() as HttpURLConnection
            conn.connectTimeout = 20_000
            conn.readTimeout = 40_000
            conn.instanceFollowRedirects = false
            conn.setRequestProperty("Authorization", auth)
            conn.setRequestProperty("Origin", "https://laffitacamargof-create.github.io")
            if (conn.responseCode != 200) return null
            conn.inputStream.use { String(it.readBytes(), Charsets.UTF_8) }
        } catch (_: Exception) {
            null // Sin conexión: se reintenta en la próxima comprobación.
        }
    }

    private fun processDashboard(context: Context, dash: JSONObject) {
        val summary = "Productos ${dash.opt("products")} · Ventas ${dash.opt("sales_count")} · " +
            "Importe ${dash.opt("sales_total")} · Existencias ${dash.opt("stock_units")}"
        val fingerprint = sha256(summary)
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val previous = prefs.getString(KEY_FINGERPRINT, null)
        prefs.edit().putString(KEY_FINGERPRINT, fingerprint).apply()
        if (previous != null && previous != fingerprint) {
            notify(
                context, CHANNEL_UPDATES, ID_UPDATE,
                "Negocio actualizado", summary
            )
        }
    }

    private fun processGeneralReport(context: Context, report: JSONObject) {
        val fingerprint = report.optString("fingerprint")
        if (fingerprint.isBlank()) return
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val previous = prefs.getString(KEY_REPORT_FINGERPRINT, null)
        prefs.edit().putString(KEY_REPORT_FINGERPRINT, fingerprint).apply()
        val today = report.optJSONObject("today") ?: JSONObject()
        val sales = today.optJSONObject("sales") ?: JSONObject()
        val detailed = today.optJSONObject("sales_detailed") ?: JSONObject()
        val purchases = today.optJSONObject("purchases") ?: JSONObject()
        val outputs = today.optJSONObject("outputs") ?: JSONObject()
        val inventory = report.optJSONObject("inventory") ?: JSONObject()
        val mini = listOf(
            "Hoy: ventas ${sales.opt("Documentos")} por ${sales.opt("Importe")} " +
                "(${detailed.opt("lines")} líneas, ${detailed.opt("units")} uds.)",
            "Compras ${purchases.opt("Documentos")} por ${purchases.opt("Importe")} · " +
                "Salidas ${outputs.opt("Documentos")} por ${outputs.opt("Valor")}",
            "Movimientos nuevos ${today.opt("new_movements")} · " +
                "Existencias ${inventory.opt("units")} uds.",
            "Stock mínimo ${inventory.opt("low_stock_count")} · " +
                "Agotados ${inventory.opt("out_of_stock_count")}",
            "Abre la app para ver el detalle cosa por cosa."
        ).joinToString("\n")
        if (previous != null && previous != fingerprint) {
            notify(context, CHANNEL_UPDATES, ID_UPDATE, "Negocio actualizado · mini informe", mini)
        }
        // Alertas de existencias también desde el informe del servidor.
        val low = inventory.optJSONArray("low_stock") ?: JSONArray()
        val out = inventory.optJSONArray("out_of_stock") ?: JSONArray()
        if (previous == null && (low.length() > 0 || out.length() > 0)) {
            notify(
                context, CHANNEL_STOCK, ID_STOCK, "Alerta de existencias",
                "Stock mínimo ${inventory.opt("low_stock_count")} · " +
                    "Agotados ${inventory.opt("out_of_stock_count")}\n" +
                    "Abre la app para ver el detalle cosa por cosa."
            )
        }
    }

    private fun processStock(context: Context, rows: JSONArray) {
        data class Product(val name: String, var stock: Double, val minimum: Double)
        val grouped = linkedMapOf<String, Product>()
        for (i in 0 until rows.length()) {
            val row = rows.optJSONObject(i) ?: continue
            val code = row.optString("code")
            if (code.isBlank()) continue
            val product = grouped.getOrPut(code) {
                Product(row.optString("name", code), 0.0, row.optDouble("stock_min", 0.0))
            }
            product.stock += row.optDouble("stock", 0.0)
        }
        val current = linkedMapOf<String, String>()
        val out = mutableListOf<String>()
        val low = mutableListOf<String>()
        for ((code, product) in grouped) {
            val state = when {
                product.stock <= 0.0 -> "out"
                product.minimum > 0.0 && product.stock <= product.minimum -> "low"
                else -> "ok"
            }
            current[code] = state
            if (state == "out") out += "${product.name} ($code)"
            if (state == "low") low += "${product.name} ($code): ${trim(product.stock)} / mínimo ${trim(product.minimum)}"
        }
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val previousRaw = prefs.getString(KEY_ALERT_STATE, null)
        val previous = mutableMapOf<String, String>()
        if (previousRaw != null) {
            val obj = JSONObject(previousRaw)
            obj.keys().forEach { previous[it] = obj.optString(it) }
        }
        prefs.edit().putString(KEY_ALERT_STATE, JSONObject(current as Map<*, *>).toString()).apply()

        // Primera foto: resumen inicial. Después, solo cambios de estado
        // para no repetir el mismo aviso en cada comprobación.
        val newOut = out.filter { previousRaw == null || previous[it.substringAfterLast('(').trimEnd(')')] != "out" }
        val newLow = low.filter {
            val code = it.substringAfterLast('(').substringBefore(')')
            previousRaw == null || (previous[code] != "low" && previous[code] != "out")
        }
        if (newOut.isEmpty() && newLow.isEmpty()) return
        val parts = mutableListOf<String>()
        if (newOut.isNotEmpty()) parts += "Agotados (${newOut.size}): ${newOut.take(5).joinToString(", ")}"
        if (newLow.isNotEmpty()) parts += "Stock mínimo (${newLow.size}): ${newLow.take(5).joinToString(", ")}"
        notify(
            context, CHANNEL_STOCK, ID_STOCK,
            "Alerta de existencias", parts.joinToString("\n")
        )
    }

    private fun trim(value: Double): String =
        if (value % 1.0 == 0.0) value.toLong().toString() else value.toString()

    private fun sha256(text: String): String =
        MessageDigest.getInstance("SHA-256").digest(text.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }

    private fun createChannels(context: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val manager = context.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(
            NotificationChannel(
                CHANNEL_UPDATES, "Actualizaciones del negocio",
                NotificationManager.IMPORTANCE_DEFAULT
            ).apply { description = "Avisa cuando cambian los datos del negocio" }
        )
        manager.createNotificationChannel(
            NotificationChannel(
                CHANNEL_STOCK, "Alertas de existencias",
                NotificationManager.IMPORTANCE_HIGH
            ).apply { description = "Stock mínimo y productos agotados" }
        )
    }

    private fun notify(context: Context, channel: String, id: Int, title: String, text: String) {
        createChannels(context)
        val open = PendingIntent.getActivity(
            context, id,
            Intent(context, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(context, channel)
        } else {
            @Suppress("DEPRECATION") Notification.Builder(context)
        }
        val notification = builder
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(title)
            .setContentText(text.lineSequence().firstOrNull() ?: text)
            .setStyle(Notification.BigTextStyle().bigText(text))
            .setContentIntent(open)
            .setAutoCancel(true)
            .build()
        context.getSystemService(NotificationManager::class.java).notify(id, notification)
    }
}

class NotificationReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val pending = goAsync()
        thread {
            try {
                BusinessNotifications.schedule(context)
                BusinessNotifications.checkNow(context)
            } finally {
                pending.finish()
            }
        }
    }
}
