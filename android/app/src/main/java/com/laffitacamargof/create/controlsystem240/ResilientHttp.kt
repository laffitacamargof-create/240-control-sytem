package com.laffitacamargof.create.controlsystem240

import java.io.EOFException
import java.io.IOException
import java.net.ConnectException
import java.net.HttpURLConnection
import java.net.ProtocolException
import java.net.SocketException
import java.net.URL
import java.net.UnknownHostException
import javax.net.ssl.SSLException

/**
 * Transporte HTTP resistente a cortes de conexión (Cuba).
 *
 * En Android, HttpURLConnection va sobre OkHttp: si el servidor o un
 * intermediario cierra una conexión reutilizada (keep-alive) o corta el
 * cuerpo a mitad, la lectura lanza ProtocolException
 * «unexpected end of stream». Antes eso se rechazaba tal cual hacia la
 * interfaz, en inglés y sin reintento: el usuario veía el error técnico
 * aunque hubiera última actualización guardada.
 *
 * Aquí ese corte transitorio se reintenta en el acto con una conexión
 * nueva (Connection: close, sin reutilizar la conexión muerta del pool),
 * solo en peticiones seguras de repetir: lecturas y escrituras
 * idempotentes de cuenta/conector. Crear tokens, negocios, establecimientos del negocio o
 * cambiar la contraseña NUNCA se reintenta a ciegas, porque el servidor
 * pudo haberlo hecho ya y repetirlo duplicaría o daría un error falso.
 * Si tras los reintentos sigue sin red, se lanza la IOException y quien
 * llama conserva la última actualización y programa el reintento de
 * fondo: nunca se muestra «unexpected end of stream» al usuario.
 */
object ResilientHttp {
    class Result(
        val status: Int,
        val headers: Map<String, String>,
        val bytes: ByteArray
    )

    private const val MAX_ATTEMPTS = 3
    private val BACKOFF_MS = longArrayOf(400L, 1_200L)

    /** ¿Es seguro repetir esta petición si la respuesta llegó cortada? */
    fun isRetryableRequest(method: String, apiPath: String): Boolean {
        val verb = method.uppercase()
        if (verb == "GET" || verb == "HEAD") return true
        val idempotentWrites = setOf(
            "/api/auth/login",
            "/api/auth/select-business",
            "/api/auth/logout",
            "/api/platform/login",
            "/api/platform/logout",
            "/api/account/rename-chain",
            "/api/account/rename-business"
        )
        if (verb == "POST" && apiPath in idempotentWrites) return true
        if (verb == "POST" &&
            ((apiPath.startsWith("/api/admin/ai-tokens/") && apiPath.endsWith("/revoke")) ||
                (apiPath.startsWith("/api/desktop/sync-token/") && apiPath.endsWith("/revoke")) ||
                apiPath.startsWith("/api/business/interface/rollback/"))
        ) return true
        if (verb == "PUT" &&
            apiPath in setOf("/api/settings/business", "/api/business/interface")
        ) return true
        if (verb == "DELETE" && apiPath == "/api/business/interface") return true
        return false
    }

    private fun isTransient(e: IOException): Boolean {
        if (e is ProtocolException || e is EOFException ||
            e is SocketException || e is ConnectException ||
            e is UnknownHostException || e is SSLException
        ) return true
        val message = (e.message ?: "").lowercase()
        return "unexpected end of stream" in message ||
            "stream was reset" in message ||
            "connection reset" in message ||
            "connection closed" in message ||
            "broken pipe" in message
    }

    fun execute(
        method: String,
        url: String,
        headers: Map<String, String>,
        body: ByteArray,
        retryable: Boolean,
        connectTimeoutMs: Int = 20_000,
        readTimeoutMs: Int = 40_000,
        followRedirects: Boolean = false
    ): Result {
        val verb = method.uppercase()
        val attempts = if (retryable) MAX_ATTEMPTS else 1
        var lastError: IOException? = null
        for (attempt in 0 until attempts) {
            var conn: HttpURLConnection? = null
            try {
                conn = URL(url).openConnection() as HttpURLConnection
                conn.requestMethod = verb
                conn.connectTimeout = connectTimeoutMs
                conn.readTimeout = readTimeoutMs
                conn.instanceFollowRedirects = followRedirects
                conn.useCaches = false
                if (attempt > 0) {
                    // La conexión reutilizada murió («unexpected end of
                    // stream»): el reintento sale por una conexión nueva.
                    conn.setRequestProperty("Connection", "close")
                    conn.setRequestProperty("Cache-Control", "no-cache")
                }
                for ((name, value) in headers) {
                    val lower = name.lowercase()
                    if (lower == "connection" || lower == "content-length" ||
                        lower == "host"
                    ) continue
                    conn.setRequestProperty(name, value)
                }
                if (body.isNotEmpty() && verb != "GET" && verb != "HEAD") {
                    conn.doOutput = true
                    // Longitud fija: nada de cuerpo troceado que un
                    // intermediario pueda cortar sin que se note.
                    conn.setFixedLengthStreamingMode(body.size)
                    conn.outputStream.use { it.write(body) }
                }
                val status = conn.responseCode
                val stream = if (status >= 400) conn.errorStream else conn.inputStream
                val bytes = stream?.use { it.readBytes() } ?: ByteArray(0)
                // Respuesta cortada sin excepción: si el servidor anunció
                // una longitud y llegó menos, es un corte, no un dato.
                // Con gzip la longitud anunciada es la comprimida y la
                // propia lectura ya lanza si el flujo viene truncado.
                val encoding = (conn.contentEncoding ?: "").lowercase()
                val announced = conn.contentLengthLong
                if (verb != "HEAD" && status != 204 && status != 304 &&
                    announced >= 0 && (encoding.isEmpty() || encoding == "identity") &&
                    bytes.size.toLong() != announced
                ) {
                    throw ProtocolException(
                        "unexpected end of stream: llegaron ${bytes.size} " +
                            "de $announced bytes"
                    )
                }
                val responseHeaders = linkedMapOf<String, String>()
                conn.headerFields.forEach { (name, values) ->
                    if (name != null && values.isNotEmpty()) {
                        responseHeaders[name] = values.joinToString(",")
                    }
                }
                return Result(status, responseHeaders, bytes)
            } catch (e: IOException) {
                // La conexión cortada no vuelve al pool: se descarta.
                try {
                    conn?.disconnect()
                } catch (_: Exception) {
                }
                lastError = e
                if (!retryable || !isTransient(e) || attempt == attempts - 1) throw e
                try {
                    Thread.sleep(BACKOFF_MS[attempt])
                } catch (interrupted: InterruptedException) {
                    Thread.currentThread().interrupt()
                    throw e
                }
            }
        }
        throw lastError ?: IOException("Sin conexión con el servidor.")
    }
}
