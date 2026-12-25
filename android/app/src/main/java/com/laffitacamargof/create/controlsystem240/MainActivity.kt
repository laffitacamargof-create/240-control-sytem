package com.laffitacamargof.create.controlsystem240

import android.annotation.SuppressLint
import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Base64
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.RenderProcessGoneDetail
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.URI
import java.net.URLDecoder
import java.security.MessageDigest
import java.util.concurrent.Executors

/**
 * 240 Control System para Android.
 *
 * Arquitectura pedida por Franci: la app trae TODA la interfaz (botones y
 * lógica de presentación, la misma de la web) dentro del APK, y cada acción
 * pide al servidor que la ejecute y devuelva los datos. Las operaciones y
 * los datos viven en el backend; la app es solo consulta.
 *
 * - Interfaz empaquetada en assets/index.html (sincronizada en compilación
 *   desde space/static/index.html, la misma fuente que la web).
 * - Cada llamada de la interfaz a la pasarela del servidor pasa por el
 *   puente nativo AndroidApi: la petición sale de la app hacia el servidor
 *   y la respuesta vuelve a la interfaz.
 * - Actualización automática: la app comprueba la interfaz publicada en el
 *   servidor; si cambió, la descarga, la guarda y la usa sin reinstalar.
 *   Sin conexión sigue con la última interfaz y los últimos datos
 *   (persistencia de la propia interfaz en localStorage, con reintento
 *   automático, igual que la web).
 */
class MainActivity : Activity() {
    private lateinit var webView: WebView
    private var fileChooserCallback: ValueCallback<Array<Uri>>? = null
    private val io = Executors.newCachedThreadPool()
    private var currentInterfaceHash: String = ""
    private var currentInterfaceBuild: Int = 0
    private var lastUpdateCheckMs: Long = 0L
    private var pendingInterfaceUpdate: Boolean = false
    private var updateRetryScheduled: Boolean = false
    private val updateHandler = Handler(Looper.getMainLooper())
    private val updateRetry = Runnable {
        updateRetryScheduled = false
        checkInterfaceUpdate(force = true)
    }
    private val periodicUpdateCheck = object : Runnable {
        override fun run() {
            checkInterfaceUpdate(force = true)
            updateHandler.postDelayed(this, UPDATE_CHECK_PERIOD_MS)
        }
    }

    companion object {
        private const val APP_ORIGIN = "https://appassets.androidplatform.net/"
        private const val INTERFACE_URL =
            "https://laffitacamargof-create.github.io/240-control-sytem/"
        private const val GATEWAY_PREFIX =
            "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api"
        private const val MAX_INTERFACE_BYTES = 4_000_000
        private const val UPDATE_CHECK_MIN_INTERVAL_MS = 5L * 60L * 1000L
        private const val UPDATE_CHECK_PERIOD_MS = 30L * 60L * 1000L
        private const val UPDATE_RETRY_MS = 2L * 60L * 1000L
        private const val FILE_CHOOSER_REQUEST = 241
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        createWebView()
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 240)
        }
        BusinessNotifications.schedule(this)
        loadInterface()
        checkInterfaceUpdate(force = true)
        updateHandler.postDelayed(periodicUpdateCheck, UPDATE_CHECK_PERIOD_MS)
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun createWebView() {
        webView = WebView(this)
        setContentView(webView)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.databaseEnabled = true
        webView.settings.loadsImagesAutomatically = true
        webView.settings.javaScriptCanOpenWindowsAutomatically = false
        webView.settings.setSupportMultipleWindows(false)
        // Exactamente la web: mismo viewport, zoom y escala de texto.
        webView.settings.useWideViewPort = false
        webView.settings.loadWithOverviewMode = false
        webView.settings.setSupportZoom(true)
        webView.settings.builtInZoomControls = true
        webView.settings.displayZoomControls = false
        webView.settings.textZoom = (resources.configuration.fontScale * 100).toInt().coerceIn(85, 130)
        webView.settings.allowFileAccess = false
        webView.settings.allowContentAccess = false
        webView.settings.allowUniversalAccessFromFileURLs = false
        webView.settings.allowFileAccessFromFileURLs = false
        webView.settings.mediaPlaybackRequiresUserGesture = true
        webView.settings.setGeolocationEnabled(false)
        webView.settings.cacheMode = android.webkit.WebSettings.LOAD_DEFAULT
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            webView.settings.mixedContentMode =
                android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
        }
        webView.overScrollMode = android.view.View.OVER_SCROLL_IF_CONTENT_SCROLLS
        webView.isVerticalScrollBarEnabled = true
        webView.isHorizontalScrollBarEnabled = true
        webView.scrollBarStyle = android.view.View.SCROLLBARS_INSIDE_OVERLAY
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            webView.settings.safeBrowsingEnabled = true
        }
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, true)

        webView.addJavascriptInterface(ApiBridge(), "AndroidApi")
        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                view: WebView?, callback: ValueCallback<Array<Uri>>?,
                params: FileChooserParams?
            ): Boolean {
                fileChooserCallback?.onReceiveValue(null)
                fileChooserCallback = callback
                return try {
                    val intent = params?.createIntent() ?: Intent(Intent.ACTION_GET_CONTENT).apply {
                        type = "*/*"; addCategory(Intent.CATEGORY_OPENABLE)
                    }
                    startActivityForResult(intent, FILE_CHOOSER_REQUEST)
                    true
                } catch (e: Exception) {
                    fileChooserCallback = null
                    false
                }
            }
        }
        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(
                view: WebView,
                request: WebResourceRequest
            ): Boolean {
                val uri = request.url
                if (uri.host == "appassets.androidplatform.net") return false
                if (uri.scheme == "https" || uri.scheme == "http") {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                    return true
                }
                return true
            }

            @Deprecated("Deprecated in Java")
            override fun shouldOverrideUrlLoading(view: WebView, url: String): Boolean {
                val uri = Uri.parse(url)
                if (uri.host == "appassets.androidplatform.net") return false
                if (uri.scheme == "https" || uri.scheme == "http") {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                }
                return true
            }

            override fun shouldInterceptRequest(
                view: WebView,
                request: WebResourceRequest
            ): WebResourceResponse? {
                val uri = request.url
                if (uri.host == "appassets.androidplatform.net" &&
                    uri.path?.endsWith("icon.svg") == true
                ) {
                    return try {
                        WebResourceResponse(
                            "image/svg+xml", "UTF-8",
                            assets.open("icon.svg")
                        )
                    } catch (e: Exception) {
                        null
                    }
                }
                return null
            }

            override fun onRenderProcessGone(
                view: WebView,
                detail: RenderProcessGoneDetail
            ): Boolean {
                // Un fallo del motor WebView no deja la app en blanco:
                // se recrea la vista y se vuelve a la última interfaz.
                view.destroy()
                createWebView()
                loadInterface()
                Toast.makeText(
                    this@MainActivity,
                    "La vista se recuperó. Se mantiene la última actualización.",
                    Toast.LENGTH_LONG
                ).show()
                return true
            }
        }
        webView.setDownloadListener { url, _, _, _, _ ->
            try {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
            } catch (e: Exception) {
                Toast.makeText(this, "No se pudo abrir la descarga.", Toast.LENGTH_LONG).show()
            }
        }
    }

    override fun onPause() {
        if (this::webView.isInitialized) webView.onPause()
        super.onPause()
    }

    override fun onResume() {
        super.onResume()
        if (this::webView.isInitialized) webView.onResume()
        if (pendingInterfaceUpdate) applyPendingInterfaceUpdate()
        checkInterfaceUpdate(force = false)
    }

    private fun interfaceFile(): File = File(filesDir, "interface.html")

    private fun bundledInterface(): String =
        assets.open("index.html").bufferedReader(Charsets.UTF_8).use { it.readText() }

    private fun buildNumber(html: String): Int =
        Regex("Build\\s+(\\d+)").find(html)?.groupValues?.get(1)?.toIntOrNull() ?: 0

    private fun currentInterface(): String {
        // La interfaz más nueva manda: la descargada del servidor o la que
        // trae el APK recién instalado, la que tenga el Build mayor. La
        // empaquetada no lleva número Build: si el APK se actualizó, se
        // descarta la guardada para no retroceder a una interfaz vieja y
        // la comprobación del servidor descarga enseguida la última.
        val bundled = bundledInterface()
        val saved = interfaceFile()
        try {
            val prefs = getSharedPreferences("cs240_app", Context.MODE_PRIVATE)
            val versionCode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                packageManager.getPackageInfo(packageName, 0).longVersionCode
            } else {
                @Suppress("DEPRECATION")
                packageManager.getPackageInfo(packageName, 0).versionCode.toLong()
            }
            if (versionCode > prefs.getLong("interface_version_code", 0L)) {
                saved.delete()
                prefs.edit().putLong("interface_version_code", versionCode).apply()
            }
        } catch (_: Exception) {
        }
        if (saved.exists() && saved.length() in 1..MAX_INTERFACE_BYTES.toLong()) {
            val text = saved.readText(Charsets.UTF_8)
            if (isCompleteInterface(text) && buildNumber(text) >= buildNumber(bundled)) {
                return text
            }
        }
        return bundled
    }

    private fun looksLikeInterface(html: String): Boolean =
        html.contains("240 CONTROL SYSTEM") && html.contains(GATEWAY_PREFIX)

    // Completa de verdad: una descarga cortada a mitad («unexpected end
    // of stream») puede contener los textos de arriba y aun así estar
    // truncada; guardarla pisaría la última interfaz buena persistida.
    private fun isCompleteInterface(html: String): Boolean =
        looksLikeInterface(html) &&
            html.trimEnd().endsWith("</html>", ignoreCase = true)

    private fun sha256(text: String): String =
        MessageDigest.getInstance("SHA-256")
            .digest(text.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }

    private fun loadInterface() {
        val html = currentInterface()
        currentInterfaceHash = sha256(html)
        currentInterfaceBuild = buildNumber(html)
        webView.loadDataWithBaseURL(APP_ORIGIN, injectBridge(html), "text/html", "UTF-8", null)
    }

    /**
     * Comprueba en el servidor si la interfaz publicada cambió. Si cambió,
     * la guarda y recarga: la app se actualiza sola según el servidor, sin
     * instalar manualmente cada cambio. Sin conexión no pasa nada: se sigue
     * con la última interfaz guardada.
     */
    private fun scheduleInterfaceRetry() {
        // Un solo reintento en cola: sin esto cada fallo (abrir, volver,
        // ciclo de 30 min) apilaba otro y se multiplicaban las descargas.
        if (updateRetryScheduled) return
        updateRetryScheduled = true
        updateHandler.postDelayed(updateRetry, UPDATE_RETRY_MS)
    }

    private fun checkInterfaceUpdate(force: Boolean) {
        val now = System.currentTimeMillis()
        if (!force && now - lastUpdateCheckMs < UPDATE_CHECK_MIN_INTERVAL_MS) return
        lastUpdateCheckMs = now
        io.execute {
            try {
                // GET seguro de repetir: si la respuesta llega cortada
                // («unexpected end of stream» de OkHttp) se reintenta en
                // el acto por una conexión nueva, sin tocar lo guardado.
                val result = ResilientHttp.execute(
                    method = "GET",
                    url = INTERFACE_URL,
                    headers = mapOf("Cache-Control" to "no-cache"),
                    body = ByteArray(0),
                    retryable = true,
                    connectTimeoutMs = 15_000,
                    readTimeoutMs = 20_000,
                    followRedirects = true
                )
                if (result.status != 200) {
                    scheduleInterfaceRetry()
                    return@execute
                }
                if (result.bytes.size > MAX_INTERFACE_BYTES) return@execute
                val html = String(result.bytes, Charsets.UTF_8)
                if (!isCompleteInterface(html)) {
                    // Descarga truncada o ajena: se conserva la última
                    // interfaz buena y se reintenta; nunca se guarda.
                    scheduleInterfaceRetry()
                    return@execute
                }
                if (sha256(html) == currentInterfaceHash) return@execute
                val downloadedBuild = buildNumber(html)
                if (downloadedBuild in 1 until currentInterfaceBuild) return@execute
                // Persistencia atómica: se escribe y sincroniza el
                // temporal y solo entonces sustituye al bueno. Si el
                // renombrado falla se conserva el anterior intacto; jamás
                // se trunca en sitio la última interfaz que funciona.
                val tmp = File(filesDir, "interface.html.tmp")
                FileOutputStream(tmp).use { out ->
                    out.write(html.toByteArray(Charsets.UTF_8))
                    out.fd.sync()
                }
                if (!tmp.renameTo(interfaceFile())) {
                    tmp.delete()
                    scheduleInterfaceRetry()
                    return@execute
                }
                runOnUiThread { applyPendingInterfaceUpdate() }
            } catch (e: Exception) {
                // Sin conexión o respuesta cortada: se conserva la última
                // interfaz y los datos, y se reintenta pronto hasta que
                // vuelva la red.
                scheduleInterfaceRetry()
            }
        }
    }

    /**
     * Aplica la interfaz descargada sin interrumpir: si el usuario está
     * escribiendo (contraseña, búsqueda, filtros), la actualización queda
     * guardada y se aplica al volver a la app; si no, recarga al momento.
     * Así cada cambio del servidor llega solo, sin reinstalar la app.
     */
    private fun applyPendingInterfaceUpdate() {
        pendingInterfaceUpdate = true
        if (!this::webView.isInitialized) return
        webView.evaluateJavascript(
            "(function(){var a=document.activeElement;" +
            "return a&&(a.tagName==='INPUT'||a.tagName==='TEXTAREA'||a.isContentEditable)" +
            "?'typing':'idle'})()"
        ) { result ->
            if (result == "\"typing\"") {
                Toast.makeText(
                    this,
                    "Hay una actualización guardada: se aplicará al volver a la app.",
                    Toast.LENGTH_LONG
                ).show()
            } else {
                pendingInterfaceUpdate = false
                Toast.makeText(
                    this,
                    "240 Control System se actualizó a la última versión del servidor.",
                    Toast.LENGTH_LONG
                ).show()
                loadInterface()
            }
        }
    }

    /**
     * Puente de acciones: la interfaz pide, el servidor ejecuta y devuelve
     * los datos. Solo se aceptan llamadas a la pasarela oficial.
     */
    private fun validatedApiPath(method: String, url: String): String {
        val uri = URI(url)
        require(uri.scheme == "https") { "Destino no permitido" }
        require(uri.host == "mpejkdzuofwsbdjitonr.supabase.co") { "Destino no permitido" }
        require(uri.path == "/functions/v1/cs240-api") { "Destino no permitido" }
        val query = uri.rawQuery ?: ""
        val encodedPath = query.split("&").firstOrNull { it.startsWith("path=") }
            ?.substringAfter("path=") ?: throw IllegalArgumentException("Destino no permitido")
        val apiPath = URLDecoder.decode(encodedPath, "UTF-8")
        require(apiPath.startsWith("/api/") || apiPath == "/mcp") { "Destino no permitido" }
        val verb = method.uppercase()
        require(verb in setOf("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE")) {
            "Método no permitido"
        }
        if (verb !in setOf("GET", "HEAD")) {
            // Solo consulta de datos del establecimiento del negocio. Las escrituras permitidas
            // son cuenta, administrador, conector IA y sincronizador.
            val denied = listOf(
                "/api/original/", "/api/products", "/api/sales",
                "/api/admin/users", "/api/admin/database"
            )
            require(denied.none { apiPath == it || apiPath.startsWith(it) }) {
                "La aplicación es solo de consulta para los datos del establecimiento del negocio"
            }
        }
        return apiPath
    }

    private inner class ApiBridge {
        @JavascriptInterface
        fun copyText(value: String) {
            runOnUiThread {
                val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                clipboard.setPrimaryClip(ClipData.newPlainText("240 Control System", value))
            }
        }

        @JavascriptInterface
        fun request(id: Int, method: String, url: String, headersJson: String, body: String) {
            io.execute {
                try {
                    val apiPath = validatedApiPath(method, url)
                    val headers = JSONObject(headersJson.ifBlank { "{}" })
                    val authHeader = headers.optString("Authorization").ifBlank {
                        headers.optString("authorization")
                    }
                    val headerMap = linkedMapOf<String, String>()
                    val keys = headers.keys()
                    while (keys.hasNext()) {
                        val k = keys.next()
                        headerMap[k] = headers.optString(k)
                    }
                    // «unexpected end of stream» (OkHttp) ya no llega al
                    // usuario: las lecturas y escrituras idempotentes se
                    // reintentan por conexión nueva; el resto no se repite
                    // a ciegas para no duplicar creaciones.
                    val result = ResilientHttp.execute(
                        method = method,
                        url = url,
                        headers = headerMap,
                        body = body.toByteArray(Charsets.UTF_8),
                        retryable = ResilientHttp.isRetryableRequest(method, apiPath)
                    )
                    val status = result.status
                    val bytes = result.bytes
                    val respHeaders = JSONObject()
                    result.headers.forEach { (k, v) -> respHeaders.put(k, v) }
                    if (apiPath == "/api/auth/select-business" && status == 200) {
                        BusinessNotifications.resetBusinessState(this@MainActivity)
                    }
                    if (apiPath == "/api/auth/logout" || status == 401) {
                        BusinessNotifications.clearAuth(this@MainActivity)
                    } else if (status == 200 && !apiPath.startsWith("/api/platform/")) {
                        BusinessNotifications.rememberAuth(this@MainActivity, authHeader)
                    }
                    BusinessNotifications.processResponse(this@MainActivity, url, status, bytes)
                    val b64 = Base64.encodeToString(bytes, Base64.NO_WRAP)
                    runOnUiThread {
                        webView.evaluateJavascript(
                            "window.__cs240Resolve($id,$status," +
                                JSONObject.quote(respHeaders.toString()) + "," +
                                JSONObject.quote(b64) + ")",
                            null
                        )
                    }
                } catch (e: IllegalArgumentException) {
                    runOnUiThread {
                        webView.evaluateJavascript(
                            "window.__cs240Reject($id," +
                                JSONObject.quote(e.message ?: "Destino no permitido") + ")",
                            null
                        )
                    }
                } catch (e: IOException) {
                    // Corte de red tras los reintentos: mensaje en español
                    // y la interfaz conserva la última actualización con
                    // su reintento automático. Nada de errores técnicos
                    // en inglés («unexpected end of stream»).
                    runOnUiThread {
                        webView.evaluateJavascript(
                            "window.__cs240Reject($id," +
                                JSONObject.quote(
                                    "Sin conexión con el servidor. Se mantiene " +
                                        "la última actualización y se reintentará " +
                                        "automáticamente."
                                ) + ")",
                            null
                        )
                    }
                } catch (e: Exception) {
                    runOnUiThread {
                        webView.evaluateJavascript(
                            "window.__cs240Reject($id," +
                                JSONObject.quote("Sin conexión con el servidor.") + ")",
                            null
                        )
                    }
                }
            }
        }
    }

    private fun injectBridge(html: String): String {
        val bridge = """
<script>
(function(){
  var origFetch = window.fetch ? window.fetch.bind(window) : null;
  // Copiar igual que en la web: si WebView no da navigator.clipboard,
  // se usa el portapapeles nativo de Android.
  try {
    if (!navigator.clipboard || !navigator.clipboard.writeText) {
      Object.defineProperty(navigator, 'clipboard', {value: {writeText: function(v){
        if (window.AndroidApi && AndroidApi.copyText) { AndroidApi.copyText(String(v)); return Promise.resolve(); }
        return Promise.reject(new Error('Portapapeles no disponible'));
      }}});
    }
  } catch(e) {}
  var seq = 0, pending = {};
  window.__cs240Resolve = function(id, status, headersJson, bodyB64){
    var p = pending[id]; if(!p) return; delete pending[id];
    var bin = atob(bodyB64 || ''), bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    var text = new TextDecoder('utf-8').decode(bytes);
    var headers = {};
    try { headers = JSON.parse(headersJson || '{}'); } catch(e) {}
    p.resolve(new Response(text, {status: status, headers: headers}));
  };
  window.__cs240Reject = function(id, message){
    var p = pending[id]; if(!p) return; delete pending[id];
    p.reject(new TypeError(message || 'Sin conexión con el servidor.'));
  };
  window.fetch = function(url, opts){
    opts = opts || {};
    var u = String((url && url.url) || url);
    if (u.indexOf('$GATEWAY_PREFIX') !== 0 || !window.AndroidApi) {
      return origFetch(url, opts);
    }
    return new Promise(function(resolve, reject){
      var id = ++seq;
      pending[id] = {resolve: resolve, reject: reject};
      var headers = {}, h = opts.headers || {};
      if (h.forEach) { h.forEach(function(v, k){ headers[k] = v; }); }
      else { for (var k in h) headers[k] = h[k]; }
      if (opts.signal) {
        if (opts.signal.aborted) {
          delete pending[id];
          reject(new DOMException('Aborted', 'AbortError'));
          return;
        }
        opts.signal.addEventListener('abort', function(){
          if (pending[id]) {
            delete pending[id];
            reject(new DOMException('Aborted', 'AbortError'));
          }
        });
      }
      AndroidApi.request(id, opts.method || 'GET', u,
        JSON.stringify(headers), opts.body ? String(opts.body) : '');
    });
  };
})();
</script>
""".trimIndent()
        val headEnd = html.indexOf("</head>")
        return if (headEnd >= 0) {
            html.substring(0, headEnd) + bridge + html.substring(headEnd)
        } else {
            bridge + html
        }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == FILE_CHOOSER_REQUEST) {
            val uris = if (resultCode == RESULT_OK) {
                WebChromeClient.FileChooserParams.parseResult(resultCode, data)
            } else null
            fileChooserCallback?.onReceiveValue(uris)
            fileChooserCallback = null
        }
    }

    @Deprecated("Deprecated in Android")
    override fun onBackPressed() {
        if (!this::webView.isInitialized) { super.onBackPressed(); return }
        // Atrás cierra primero menús/diálogos/Ajustes abiertos, igual que
        // en la web; solo sale si no hay nada abierto.
        webView.evaluateJavascript(
            "(function(){var open=document.querySelectorAll('details[open]');" +
            "if(open.length){open.forEach(function(d){d.removeAttribute('open')});return 'closed'}" +
            "var s=document.querySelector('.settings-screen.open');" +
            "if(s){s.classList.remove('open');document.body.classList.remove('settings-open');return 'closed'}" +
            "return 'none'})()"
        ) { result ->
            if (result == "\"closed\"") return@evaluateJavascript
            if (webView.canGoBack()) webView.goBack() else finish()
        }
    }

    override fun onDestroy() {
        updateHandler.removeCallbacks(periodicUpdateCheck)
        updateHandler.removeCallbacks(updateRetry)
        if (this::webView.isInitialized) webView.destroy()
        io.shutdownNow()
        super.onDestroy()
    }
}
