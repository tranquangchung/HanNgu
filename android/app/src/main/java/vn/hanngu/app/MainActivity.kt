package vn.hanngu.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.webkit.WebViewAssetLoader

/** Hosts the offline study UI (assets/www) in a WebView; playlist playback is delegated to [PlayerService]. */
class MainActivity : Activity() {
    private lateinit var web: WebView
    private val stateListener: (String) -> Unit = { json ->
        runOnUiThread { web.evaluateJavascript("window.plNative&&plNative($json)", null) }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val loader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()
        web = WebView(this).apply {
            setBackgroundColor(Color.WHITE)
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mediaPlaybackRequiresUserGesture = false
            webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                    loader.shouldInterceptRequest(request.url)

                // Links outside the bundled pages (credits, GitHub) open in the browser.
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    if (request.url.host == "appassets.androidplatform.net") return false
                    runCatching {
                        startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, request.url))
                    }
                    return true
                }
            }
            addJavascriptInterface(Bridge(), "HN")
        }
        setContentView(web)
        if (savedInstanceState != null) web.restoreState(savedInstanceState)
        else web.loadUrl("https://appassets.androidplatform.net/assets/www/index.html")

        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        PlayerService.listener = stateListener
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        web.saveState(outState)
    }

    override fun onResume() {
        super.onResume()
        PlayerService.listener = stateListener
        stateListener(PlayerService.stateJson())
    }

    override fun onDestroy() {
        if (PlayerService.listener === stateListener) PlayerService.listener = null
        web.destroy()
        super.onDestroy()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack() else @Suppress("DEPRECATION") super.onBackPressed()
    }

    /** Called from JavaScript as window.HN.* */
    inner class Bridge {
        @JavascriptInterface
        fun startPlaylist(json: String) {
            PlayerService.pending = Playlist.parse(json)
            send(PlayerService.ACTION_START)
        }
        @JavascriptInterface fun toggle() = send(PlayerService.ACTION_TOGGLE)
        @JavascriptInterface fun jump(d: Int) = send(if (d > 0) PlayerService.ACTION_NEXT else PlayerService.ACTION_PREV)
        @JavascriptInterface fun stop() = send(PlayerService.ACTION_STOP)
        @JavascriptInterface fun state(): String = PlayerService.stateJson()

        private fun send(action: String) {
            val i = Intent(this@MainActivity, PlayerService::class.java).setAction(action)
            if (action == PlayerService.ACTION_START && Build.VERSION.SDK_INT >= 26) startForegroundService(i)
            else startService(i)
        }
    }
}
