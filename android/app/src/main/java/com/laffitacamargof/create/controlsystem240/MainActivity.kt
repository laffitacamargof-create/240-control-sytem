package com.laffitacamargof.create.controlsystem240

import android.annotation.SuppressLint
import android.content.Intent
import android.content.Context
import android.print.PrintAttributes
import android.print.PrintManager
import android.webkit.JavascriptInterface
import android.net.Uri
import android.os.Bundle
import android.webkit.CookieManager
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import android.app.Activity
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.content.ContentValues
import android.util.Base64
import java.io.File

class MainActivity : Activity() {
    private lateinit var webView: WebView
    // Web consultation uses the same official interface as the desktop web client.
    private val appUrl = "https://240-control-sytem-git-feat-android-rel-c1ca37-control-system240.vercel.app/"
    // GitHub Pages redirects to this exact Hugging Face Space. Do not trust
    // the entire huggingface.co host: another Space must open outside the app.
    private fun isTrustedUrl(uri: Uri): Boolean {
        if (uri.scheme != "https") return false
        val path = uri.encodedPath ?: "/"
        return when (uri.host) {
            "laffitacamargof-create.github.io" -> path.startsWith("/240-control-sytem/")
            "huggingface.co" -> path.startsWith("/spaces/francilaffita1027/controlsystem240")
            "francilaffita1027-controlsystem240.hf.space" -> true
            "240-control-sytem-git-feat-android-rel-c1ca37-control-system240.vercel.app" -> true
            else -> false
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        webView = WebView(this)
        setContentView(webView)

        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.databaseEnabled = true
        webView.settings.loadsImagesAutomatically = true
        webView.settings.javaScriptCanOpenWindowsAutomatically = false
        webView.settings.setSupportMultipleWindows(false)
        webView.settings.allowFileAccess = false
        webView.settings.allowContentAccess = false
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            webView.settings.safeBrowsingEnabled = true
        }
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, true)

        webView.addJavascriptInterface(ReportPrintBridge(), "AndroidPrint")
        webView.webChromeClient = WebChromeClient()
        webView.webViewClient = object : WebViewClient() {
            private fun handleNavigation(uri: Uri): Boolean {
                if (isTrustedUrl(uri)) return false
                if (uri.scheme == "https" || uri.scheme == "http") {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                    return true
                }
                return true
            }

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                return handleNavigation(request.url)
            }

            @Deprecated("Deprecated in Android")
            override fun shouldOverrideUrlLoading(view: WebView, url: String): Boolean {
                return handleNavigation(Uri.parse(url))
            }
        }

        if (savedInstanceState != null) webView.restoreState(savedInstanceState)
        else webView.loadUrl(appUrl)
    }


    private inner class ReportPrintBridge {
        @JavascriptInterface
        fun savePdf(base64: String, requestedName: String) {
            if (base64.length > 32_000_000) {
                runOnUiThread { Toast.makeText(this@MainActivity, "El PDF supera el límite de descarga móvil.", Toast.LENGTH_LONG).show() }
                return
            }
            try {
                val bytes = Base64.decode(base64, Base64.DEFAULT)
                if (bytes.size > 24_000_000) throw IllegalArgumentException("El PDF supera 24 MB.")
                val safeName = requestedName.replace(Regex("[^A-Za-z0-9._-]"), "_")
                    .let { if (it.endsWith(".pdf", true)) it else it + ".pdf" }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val values = ContentValues().apply {
                        put(MediaStore.Downloads.DISPLAY_NAME, safeName)
                        put(MediaStore.Downloads.MIME_TYPE, "application/pdf")
                        put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/240 Control System")
                        put(MediaStore.Downloads.IS_PENDING, 1)
                    }
                    val resolver = contentResolver
                    val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                        ?: throw IllegalStateException("Android no pudo crear el archivo en Descargas.")
                    try {
                        resolver.openOutputStream(uri)?.use { it.write(bytes) }
                            ?: throw IllegalStateException("No se pudo escribir el PDF.")
                        values.clear()
                        values.put(MediaStore.Downloads.IS_PENDING, 0)
                        resolver.update(uri, values, null, null)
                    } catch (error: Exception) {
                        resolver.delete(uri, null, null)
                        throw error
                    }
                } else {
                    val directory = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS)
                        ?: throw IllegalStateException("No está disponible el almacenamiento de la aplicación.")
                    if (!directory.exists()) directory.mkdirs()
                    File(directory, safeName).writeBytes(bytes)
                }
                runOnUiThread { Toast.makeText(this@MainActivity, "PDF guardado en Descargas / 240 Control System: " + safeName, Toast.LENGTH_LONG).show() }
            } catch (error: Exception) {
                runOnUiThread { Toast.makeText(this@MainActivity, "No se pudo guardar el PDF: " + error.message, Toast.LENGTH_LONG).show() }
            }
        }

        @JavascriptInterface
        fun printHtml(html: String) {
            if (html.length > 8_000_000) {
                runOnUiThread { Toast.makeText(this@MainActivity, "El informe es demasiado grande para imprimir.", Toast.LENGTH_LONG).show() }
                return
            }
            runOnUiThread {
                val printView = WebView(this@MainActivity)
                printView.settings.javaScriptEnabled = false
                printView.settings.domStorageEnabled = false
                printView.webViewClient = object : WebViewClient() {
                    override fun onPageFinished(view: WebView, url: String) {
                        try {
                            val manager = getSystemService(Context.PRINT_SERVICE) as PrintManager
                            val adapter = view.createPrintDocumentAdapter("240-Control-System-Informe")
                            val attributes = PrintAttributes.Builder()
                                .setMediaSize(PrintAttributes.MediaSize.ISO_A4)
                                .setResolution(PrintAttributes.Resolution("pdf", "PDF", 300, 300))
                                .setMinMargins(PrintAttributes.Margins.NO_MARGINS)
                                .build()
                            manager.print("240 Control System - Informe", adapter, attributes)
                        } catch (error: Exception) {
                            Toast.makeText(this@MainActivity, "No se pudo abrir la impresión PDF: ${error.message}", Toast.LENGTH_LONG).show()
                        }
                    }
                }
                printView.loadDataWithBaseURL(appUrl, html, "text/html", "UTF-8", null)
            }
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        webView.saveState(outState)
        super.onSaveInstanceState(outState)
    }

    @Deprecated("Deprecated in Android")
    override fun onBackPressed() {
        if (this::webView.isInitialized && webView.canGoBack()) webView.goBack()
        else super.onBackPressed()
    }

    override fun onDestroy() {
        if (this::webView.isInitialized) webView.destroy()
        super.onDestroy()
    }
}
