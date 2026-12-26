package io.github.nivetha200111.betaal

import android.content.Intent
import android.os.Bundle
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/** Hands text shared from other apps to Flutter, and steps aside when the reader goes back from the cover. */
class MainActivity : FlutterActivity() {
    private var channel: MethodChannel? = null
    private var shared: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        // Reopened from the recent apps list, the old intent comes along again. That isn't a new share.
        val again = savedInstanceState != null || intent.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY != 0
        if (!again) shared = textIn(intent)
        super.onCreate(savedInstanceState)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        channel = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "betaal/phone").apply {
            setMethodCallHandler { call, result ->
                when (call.method) {
                    "takeShared" -> result.success(shared.also { shared = null })
                    "stepAside" -> result.success(moveTaskToBack(true))
                    else -> result.notImplemented()
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        shared = textIn(intent) ?: return
        channel?.invokeMethod("shared", null)
    }

    private fun textIn(intent: Intent): String? =
        if (intent.action == Intent.ACTION_SEND) intent.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString() else null
}
