package vn.hanngu.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.media.MediaMetadata
import android.media.MediaPlayer
import android.media.session.MediaSession
import android.media.session.PlaybackState
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import org.json.JSONObject
import java.util.Locale

/**
 * Foreground service that plays a study playlist in the background (screen off, other apps open):
 * Chinese clip × repeat → optional Vietnamese meaning (clip, else system TTS) → gap → next item, until the sleep timer ends.
 */
class PlayerService : Service() {
    companion object {
        const val ACTION_START = "start"; const val ACTION_TOGGLE = "toggle"; const val ACTION_NEXT = "next"
        const val ACTION_PREV = "prev"; const val ACTION_STOP = "stop"
        private const val CHANNEL = "playlist"; private const val NOTIF_ID = 7

        @Volatile var pending: Playlist? = null
        @Volatile var listener: ((String) -> Unit)? = null
        @Volatile private var instance: PlayerService? = null

        /** State for the page: {"n":0} when idle. "left" = seconds until the sleep timer, -1 if none. */
        fun stateJson(): String = instance?.state() ?: "{\"n\":0}"
    }

    private val main = Handler(Looper.getMainLooper())
    private var list: Playlist? = null
    private var idx = 0
    private var rep = 0
    private var playing = false
    private var endAt = 0L
    private var player: MediaPlayer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private lateinit var session: MediaSession
    private var wake: PowerManager.WakeLock? = null
    private var focus: AudioFocusRequest? = null
    private var step: Runnable? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        session = MediaSession(this, "HanNgu").apply {
            setCallback(object : MediaSession.Callback() {
                override fun onPlay() = toggle(true)
                override fun onPause() = toggle(false)
                override fun onSkipToNext() = jump(1)
                override fun onSkipToPrevious() = jump(-1)
                override fun onStop() = stopAll()
            })
            isActive = true
        }
        wake = (getSystemService(Context.POWER_SERVICE) as PowerManager)
            .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "HanNgu:playlist").apply { setReferenceCounted(false) }
        tts = TextToSpeech(this) { st ->
            ttsReady = st == TextToSpeech.SUCCESS && tts?.setLanguage(Locale("vi", "VN"))
                ?.let { it >= TextToSpeech.LANG_AVAILABLE } == true
        }
        if (Build.VERSION.SDK_INT >= 26) {
            val ch = NotificationChannel(CHANNEL, "Nghe thụ động", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_START -> pending?.let { pending = null; start(it) }
            ACTION_TOGGLE -> toggle(!playing)
            ACTION_NEXT -> jump(1)
            ACTION_PREV -> jump(-1)
            ACTION_STOP -> stopAll()
        }
        if (list == null) { stopSelf() }
        return START_NOT_STICKY
    }

    private fun start(p: Playlist) {
        if (p.items.isEmpty()) return
        list = p; idx = 0; rep = 0
        endAt = if (p.minutes > 0) System.currentTimeMillis() + p.minutes * 60_000L else 0L
        goForeground()
        halt(); playing = false // new playlist: always start fresh
        toggle(true)
    }

    /** True when a clip was paused mid-way: resume continues from that position. */
    private var pausedMid = false
    private var clipDone: (() -> Unit)? = null

    private fun halt() {
        cancelStep(); player?.release(); player = null; clipDone = null; pausedMid = false; tts?.stop()
    }

    private fun toggle(on: Boolean) {
        val p = list ?: return
        if (on == playing) { publish(); return }
        playing = on
        if (on) {
            if (endAt in 1..System.currentTimeMillis()) endAt =
                if (p.minutes > 0) System.currentTimeMillis() + p.minutes * 60_000L else 0L
            requestFocus(); wake?.acquire(3 * 60 * 60 * 1000L)
            val mp = player
            if (pausedMid && mp != null && clipDone != null) { pausedMid = false; mp.start() } // continue where paused
            else { halt(); playChinese() } // gap / TTS: replay the current clip
        } else {
            // real pause: keep position, repeat count and item
            cancelStep(); tts?.stop()
            val mp = player
            pausedMid = mp != null && clipDone != null && runCatching { mp.isPlaying }.getOrDefault(false)
            if (pausedMid) mp?.pause() else { player?.release(); player = null; clipDone = null }
            wake?.takeIf { it.isHeld }?.release()
        }
        publish()
    }

    private fun jump(d: Int) {
        val p = list ?: return
        idx = (idx + d + p.items.size) % p.items.size; rep = 0
        halt()
        if (playing) playChinese()
        publish()
    }

    private fun playChinese() {
        val p = list ?: return
        if (!playing) return
        if (endAt > 0 && System.currentTimeMillis() >= endAt) { stopAll(); return }
        val it = p.items[idx]
        playAsset(it.audio) { afterChinese() }
    }

    private fun afterChinese() {
        val p = list ?: return
        rep++
        if (rep < p.repeat) { later(p.gapMs / 2) { playChinese() }; return }
        val it = p.items[idx]
        if (p.readVi && it.vi.isNotBlank()) {
            later(300) {
                if (it.viAudio.isNotBlank()) playAsset(it.viAudio) { next() }
                else speakVi(it.vi) { next() }
            }
        } else next()
    }

    private fun next() {
        val p = list ?: return
        rep = 0; idx = (idx + 1) % p.items.size
        publish()
        later(p.gapMs) { playChinese() }
    }

    private fun playAsset(path: String, done: () -> Unit) {
        player?.release(); player = null; clipDone = null
        if (path.isBlank()) { later(400, done); return }
        try {
            val fd = assets.openFd("www/$path")
            player = MediaPlayer().apply {
                setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                setDataSource(fd.fileDescriptor, fd.startOffset, fd.length)
                fd.close()
                setOnCompletionListener { if (playing && clipDone != null) { clipDone = null; done() } }
                setOnErrorListener { _, _, _ -> if (playing) later(300, done); true }
                prepare(); start()
            }
            clipDone = done
        } catch (e: Exception) {
            later(300, done)
        }
    }

    private fun speakVi(text: String, done: () -> Unit) {
        val t = tts
        if (t == null || !ttsReady) { later(300, done); return }
        t.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(id: String?) {}
            override fun onDone(id: String?) { main.post { if (playing) done() } }
            @Deprecated("Deprecated in Java") override fun onError(id: String?) { main.post { if (playing) done() } }
        })
        t.speak(text, TextToSpeech.QUEUE_FLUSH, null, "vi")
    }

    private fun later(ms: Long, f: () -> Unit) {
        cancelStep()
        step = Runnable { if (playing) f() }.also { main.postDelayed(it, ms) }
    }

    private fun cancelStep() { step?.let { main.removeCallbacks(it) }; step = null }

    private fun stopAll() {
        playing = false; list = null
        halt()
        wake?.takeIf { it.isHeld }?.release()
        abandonFocus()
        session.setPlaybackState(PlaybackState.Builder().setState(PlaybackState.STATE_STOPPED, 0, 1f).build())
        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE) else @Suppress("DEPRECATION") stopForeground(true)
        listener?.invoke(state())
        stopSelf()
    }

    override fun onDestroy() {
        cancelStep(); player?.release(); tts?.shutdown(); session.release()
        wake?.takeIf { it.isHeld }?.release()
        if (instance === this) instance = null
        listener?.invoke("{\"n\":0}")
        super.onDestroy()
    }

    // ---- state, media session, notification ----
    private fun state(): String {
        val p = list ?: return "{\"n\":0}"
        val it = p.items[idx]
        val left = if (endAt > 0) ((endAt - System.currentTimeMillis()) / 1000).coerceAtLeast(0) else -1
        return JSONObject().put("n", p.items.size).put("i", idx).put("on", playing).put("left", left)
            .put("zh", it.zh).put("py", it.py).put("vi", it.vi).put("src", it.src).toString()
    }

    private fun publish() {
        val p = list ?: return
        val it = p.items[idx]
        session.setMetadata(MediaMetadata.Builder()
            .putString(MediaMetadata.METADATA_KEY_TITLE, "${it.zh}  ${it.py}")
            .putString(MediaMetadata.METADATA_KEY_ARTIST, it.vi)
            .putString(MediaMetadata.METADATA_KEY_ALBUM, "Hán Ngữ 1 · ${it.src}").build())
        session.setPlaybackState(PlaybackState.Builder()
            .setActions(PlaybackState.ACTION_PLAY or PlaybackState.ACTION_PAUSE or PlaybackState.ACTION_PLAY_PAUSE or
                PlaybackState.ACTION_SKIP_TO_NEXT or PlaybackState.ACTION_SKIP_TO_PREVIOUS or PlaybackState.ACTION_STOP)
            .setState(if (playing) PlaybackState.STATE_PLAYING else PlaybackState.STATE_PAUSED, idx.toLong(), 1f).build())
        getSystemService(NotificationManager::class.java).notify(NOTIF_ID, buildNotification())
        listener?.invoke(state())
    }

    private fun goForeground() {
        val n = buildNotification()
        if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK)
        else startForeground(NOTIF_ID, n)
    }

    private fun pi(action: String, code: Int): PendingIntent =
        PendingIntent.getService(this, code, Intent(this, PlayerService::class.java).setAction(action),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

    @Suppress("DEPRECATION")
    private fun buildNotification(): Notification {
        val p = list
        val it = p?.items?.getOrNull(idx)
        val b = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL) else Notification.Builder(this)
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP), PendingIntent.FLAG_IMMUTABLE)
        val left = if (endAt > 0) " · còn ${((endAt - System.currentTimeMillis()) / 60000).coerceAtLeast(0)} phút" else ""
        return b.setSmallIcon(R.drawable.ic_stat)
            .setContentTitle(if (it != null) "${it.zh}  ${it.py}" else "Hán Ngữ 1")
            .setContentText(it?.vi ?: "")
            .setSubText(if (p != null) "${idx + 1}/${p.items.size}$left" else null)
            .setContentIntent(open)
            .setOngoing(playing)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .addAction(Notification.Action.Builder(android.R.drawable.ic_media_previous, "Trước", pi(ACTION_PREV, 1)).build())
            .addAction(Notification.Action.Builder(
                if (playing) android.R.drawable.ic_media_pause else android.R.drawable.ic_media_play,
                if (playing) "Dừng" else "Phát", pi(ACTION_TOGGLE, 2)).build())
            .addAction(Notification.Action.Builder(android.R.drawable.ic_media_next, "Sau", pi(ACTION_NEXT, 3)).build())
            .addAction(Notification.Action.Builder(android.R.drawable.ic_menu_close_clear_cancel, "Tắt", pi(ACTION_STOP, 4)).build())
            .setStyle(Notification.MediaStyle().setMediaSession(session.sessionToken).setShowActionsInCompactView(0, 1, 2))
            .build()
    }

    /**
     * One focus request / listener for the whole session. A NEW request per play/next made
     * Android treat the old one as another app losing focus -> playback paused right after
     * every play / next / prev press.
     */
    private var resumeOnGain = false
    private val focusListener = AudioManager.OnAudioFocusChangeListener { ch ->
        main.post {
            when (ch) {
                AudioManager.AUDIOFOCUS_LOSS -> { resumeOnGain = false; toggle(false) }
                AudioManager.AUDIOFOCUS_LOSS_TRANSIENT -> if (playing) { resumeOnGain = true; toggle(false) }
                AudioManager.AUDIOFOCUS_GAIN -> if (resumeOnGain) { resumeOnGain = false; toggle(true) }
            }
        }
    }

    private fun requestFocus() {
        val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
        resumeOnGain = false
        if (Build.VERSION.SDK_INT >= 26) {
            val req = focus ?: AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                .setOnAudioFocusChangeListener(focusListener)
                .build().also { focus = it }
            am.requestAudioFocus(req)
        } else @Suppress("DEPRECATION") am.requestAudioFocus(focusListener, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN)
    }

    private fun abandonFocus() {
        val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
        if (Build.VERSION.SDK_INT >= 26) focus?.let { am.abandonAudioFocusRequest(it) }
        else @Suppress("DEPRECATION") am.abandonAudioFocus(focusListener)
        focus = null; resumeOnGain = false
    }
}
