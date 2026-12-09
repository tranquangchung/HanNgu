package vn.hanngu.app

import org.json.JSONObject

/** One sentence/word to play: Chinese clip [audio], optional Vietnamese meaning clip [viAudio] (asset paths under www/). */
data class Item(val zh: String, val py: String, val vi: String, val src: String, val audio: String, val viAudio: String)

data class Playlist(
    val items: List<Item>,
    val repeat: Int,       // times each Chinese clip is played
    val gapMs: Long,       // pause between items
    val minutes: Int,      // sleep timer, 0 = none
    val readVi: Boolean,   // read the Vietnamese meaning after the Chinese
) {
    companion object {
        fun parse(json: String): Playlist {
            val o = JSONObject(json)
            val arr = o.getJSONArray("items")
            val items = (0 until arr.length()).map {
                val x = arr.getJSONObject(it)
                Item(x.optString("zh"), x.optString("py"), x.optString("vi"), x.optString("src"),
                    x.optString("a"), x.optString("va"))
            }
            return Playlist(items, o.optInt("rep", 1).coerceIn(1, 5), o.optLong("gap", 2) * 1000,
                o.optInt("min", 0), o.optBoolean("vi", false))
        }
    }
}
