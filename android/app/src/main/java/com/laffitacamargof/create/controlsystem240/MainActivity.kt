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

class MainActivity : Activity() {
    private lateinit var webView: WebView
    private val appUrl = "https://laffitacamargof-create.github.io/240-control-sytem/"
    private val trustedHosts = setOf(
        "laffitacamargof-create.github.io",
        "control-sytem-240.vercel.app"
    )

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
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val uri = request.url
                val host = uri.host ?: return true
                if (uri.scheme == "https" && host in trustedHosts) return false
                if (uri.scheme == "https" || uri.scheme == "http") {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                    return true
                }
                return true
            }
        }

        if (savedInstanceState != null) webView.restoreState(savedInstanceState)
        else webView.loadUrl(appUrl)
    }


    private inner class ReportPrintBridge {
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
