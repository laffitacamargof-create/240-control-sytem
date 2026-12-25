package com.laffitacamargof.create.controlsystem240

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.SystemClock
import org.json.JSONArray
import org.json.JSONObject
import java.security.MessageDigest
import kotlin.concurrent.thread

/**
 * Notificaciones locales del establecimiento del negocio.
 *
 * Sin servidor push ni claves de terceros: la app consulta periódicamente
 * el mismo servidor oficial con la sesión del usuario, compara con la
 * última foto guardada y avisa en el teléfono de cada actualización del
 * establecimiento del negocio, de productos en stock mínimo y de productos agotados.
 * Solo lectura: nunca escribe datos del establecimiento del negocio.
 */
object BusinessNotifications {
    private const val PREFS = "cs240_notifications"
    private const val KEY_AUTH = "auth_header"
    private const val KEY_FINGERPRINT = "business_fingerprint"
    private const val KEY_ALERT_STATE = "stock_alert_state"
    private const val KEY_REPORT_FINGERPRINT = "general_report_fingerprint"
    private const val KEY_REPORT_STOCK_STATE = "general_report_stock_state"
    private const val KEY_NEXT_CHECK = "next_check_ms"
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

    fun clearAuth(context: Context) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().clear().apply()
    }

    /** Al cambiar de establecimiento del negocio, la foto anterior no debe disparar avisos. */
    fun resetBusinessState(context: Context) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .remove(KEY_FINGERPRINT)
            .remove(KEY_ALERT_STATE)
            .remove(KEY_REPORT_FINGERPRINT)
            .remove(KEY_REPORT_STOCK_STATE)
            .apply()
    }

    fun schedule(context: Context, force: Boolean = false) {
        createChannels(context)
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val now = System.currentTimeMillis()
        val next = prefs.getLong(KEY_NEXT_CHECK, 0L)
        if (!force && next > now) return
        prefs.edit().putLong(KEY_NEXT_CHECK, now + CHECK_INTERVAL_MS).apply()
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
        // establecimiento del negocio, la notificación resume lo sucedido hoy; el detalle se
        // consulta en la app cosa por cosa.
        val result = fetch(context, "/api/general-report", auth)
        if (result?.first == 401) {
            clearAuth(context)
            return
        }
        // Una respuesta cortada no avanza la foto guardada ni rompe el
        // receptor: se conserva el estado y se reintenta en el ciclo.
        result?.second?.let {
            try {
                processGeneralReport(context, JSONObject(it))
            } catch (_: Exception) {
            }
        }
    }

    private fun fetch(context: Context, path: String, auth: String): Pair<Int, String?>? {
        return try {
            val encoded = java.net.URLEncoder.encode(path, "UTF-8")
            // Lectura segura de repetir: un corte «unexpected end of
            // stream» se reintenta por conexión nueva antes de rendirse
            // hasta la próxima comprobación.
            val result = ResilientHttp.execute(
                method = "GET",
                url = "$GATEWAY?path=$encoded",
                headers = mapOf(
                    "Authorization" to auth,
                    "Origin" to "https://laffitacamargof-create.github.io"
                ),
                body = ByteArray(0),
                retryable = true
            )
            if (result.status != 200) return result.status to null
            result.status to String(result.bytes, Charsets.UTF_8)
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
        // El aviso con mini informe sale de general-report; dashboard solo
        // deja la foto base para no duplicar notificaciones.
        @Suppress("UNUSED_VARIABLE") val changed = previous != null && previous != fingerprint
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
        val movements = today.optJSONObject("movements") ?: JSONObject()
        val movementText = movements.keys().asSequence().mapNotNull { label ->
            val count = movements.optJSONObject(label)?.optInt("today", 0) ?: 0
            if (count > 0) "$label $count" else null
        }.joinToString(", ")
        val top = detailed.optJSONArray("top")?.optJSONObject(0)
        val miniLines = mutableListOf(
            "Hoy: ventas ${sales.opt("Documentos")} por ${sales.opt("Importe")} " +
                "(${detailed.opt("lines")} líneas, ${detailed.opt("units")} uds.)",
            "Compras ${purchases.opt("Documentos")} por ${purchases.opt("Importe")} · " +
                "Salidas ${outputs.opt("Documentos")} por ${outputs.opt("Valor")}",
            "Movimientos nuevos ${today.opt("new_movements")}" +
                if (movementText.isBlank()) "" else ": $movementText",
            "Existencias ${inventory.opt("units")} uds. · " +
                "Stock mínimo ${inventory.opt("low_stock_count")} · " +
                "Agotados ${inventory.opt("out_of_stock_count")}"
        )
        if (top != null) {
            miniLines += "Más vendido hoy: ${top.opt("Nombre")} " +
                "(${top.opt("Cantidad")} uds., ${top.opt("Importe")})"
        }
        miniLines += "Abre la app para ver el detalle cosa por cosa."
        val mini = miniLines.joinToString("\n")
        if (previous != null && previous != fingerprint) {
            notify(context, CHANNEL_UPDATES, ID_UPDATE, "Establecimiento del negocio actualizado · mini informe", mini)
        }
        // Alertas por transición: avisa la primera foto y cada producto
        // que entra nuevo en stock mínimo o agotado, sin repetir estados.
        fun codes(array: JSONArray): Set<String> =
            (0 until array.length()).mapNotNull {
                array.optJSONObject(it)?.opt("code")?.toString()
            }.toSet()
        val lowCodes = codes(inventory.optJSONArray("low_stock") ?: JSONArray())
        val outCodes = codes(inventory.optJSONArray("out_of_stock") ?: JSONArray())
        val previousStockRaw = prefs.getString(KEY_REPORT_STOCK_STATE, null)
        val previousStock = if (previousStockRaw == null) null else JSONObject(previousStockRaw)
        fun previousCodes(key: String): Set<String> {
            val array = previousStock?.optJSONArray(key) ?: return emptySet()
            return (0 until array.length()).map { array.optString(it) }.toSet()
        }
        val newLow = if (previousStock == null) lowCodes else lowCodes - previousCodes("low") - previousCodes("out")
        val newOut = if (previousStock == null) outCodes else outCodes - previousCodes("out")
        prefs.edit().putString(
            KEY_REPORT_STOCK_STATE,
            JSONObject()
                .put("low", JSONArray(lowCodes.toList()))
                .put("out", JSONArray(outCodes.toList()))
                .toString()
        ).apply()
        if (newLow.isNotEmpty() || newOut.isNotEmpty()) {
            notify(
                context, CHANNEL_STOCK, ID_STOCK, "Alerta de existencias",
                "Nuevos en stock mínimo ${newLow.size} · Nuevos agotados ${newOut.size}\n" +
                    "Total stock mínimo ${inventory.opt("low_stock_count")} · " +
                    "Total agotados ${inventory.opt("out_of_stock_count")}\n" +
                    "Abre la app para ver el detalle cosa por cosa."
            )
        }
    }

    private fun processStock(context: Context, rows: JSONArray) {
        // Estado por producto y departamento: un departamento agotado no
        // queda enmascarado por existencias en otro departamento.
        val current = linkedMapOf<String, String>()
        val labels = linkedMapOf<String, String>()
        fun rank(state: String) = when (state) { "out" -> 2; "low" -> 1; else -> 0 }
        for (i in 0 until rows.length()) {
            val row = rows.optJSONObject(i) ?: continue
            val code = row.optString("code")
            if (code.isBlank()) continue
            val stock = row.optDouble("stock", 0.0)
            val minimum = row.optDouble("stock_min", 0.0)
            val state = when {
                stock <= 0.0 -> "out"
                minimum > 0.0 && stock <= minimum -> "low"
                else -> "ok"
            }
            if (rank(state) >= rank(current[code] ?: "ok")) {
                current[code] = state
                val department = row.optString("department_name")
                    .ifBlank { row.optString("department") }
                labels[code] = row.optString("name", code) + " ($code)" +
                    if (department.isBlank()) "" else " · $department"
            }
        }
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val previousRaw = prefs.getString(KEY_ALERT_STATE, null)
        val previous = mutableMapOf<String, String>()
        if (previousRaw != null) {
            val obj = JSONObject(previousRaw)
            obj.keys().forEach { previous[it] = obj.optString(it) }
        }
        prefs.edit().putString(KEY_ALERT_STATE, JSONObject(current as Map<*, *>).toString()).apply()
        val newOut = current.filter { (code, state) ->
            state == "out" && (previousRaw == null || previous[code] != "out")
        }.keys.map { labels[it] ?: it }
        val newLow = current.filter { (code, state) ->
            state == "low" && (previousRaw == null ||
                (previous[code] != "low" && previous[code] != "out"))
        }.keys.map { labels[it] ?: it }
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
                CHANNEL_UPDATES, "Actualizaciones del establecimiento del negocio",
                NotificationManager.IMPORTANCE_DEFAULT
            ).apply { description = "Avisa cuando cambian los datos del establecimiento del negocio" }
        )
        manager.createNotificationChannel(
            NotificationChannel(
                CHANNEL_STOCK, "Alertas de existencias",
                NotificationManager.IMPORTANCE_HIGH
            ).apply { description = "Stock mínimo y productos agotados" }
        )
    }

    private fun notify(context: Context, channel: String, id: Int, title: String, text: String) {
        if (Build.VERSION.SDK_INT >= 33 &&
            context.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED
        ) return
        createChannels(context)
        val uniqueId = id * 100000 + (System.currentTimeMillis() % 100000L).toInt()
        val open = PendingIntent.getActivity(
            context, uniqueId,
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
        context.getSystemService(NotificationManager::class.java).notify(uniqueId, notification)
    }
}

class NotificationReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val pending = goAsync()
        thread {
            try {
                BusinessNotifications.schedule(context, force = true)
                BusinessNotifications.checkNow(context)
            } finally {
                pending.finish()
            }
        }
    }
}
