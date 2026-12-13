# Hán Ngữ 1

A Chinese learning app for Vietnamese speakers, following the **Hán Ngữ 1** textbook. Three versions share the same web content: **Web**, **Android** and **iOS**.

The app UI is in Vietnamese.

## Features
- **Lessons:** each lesson has dialogues and new words with characters, pinyin and Vietnamese meanings. Tap a word to hear it.
- **Pinyin chart:** play every syllable in all 4 tones.
- **Character dictionary:** look up a character to see its meaning, examples and an explanation.
- **Passive listening (playlist):**
  - Each item plays the Chinese N times, then optionally reads the Vietnamese meaning, then moves on to the next item.
  - Includes a sleep timer.
  - On Android it keeps playing with the screen off. A media player on the lock screen and in the notification shade (Previous / Play-Pause / Next / Stop) also responds to headset buttons. Pause keeps the position, and playback resumes on its own after a call.

## Project layout

```
web/        the web version (index.html + content JSON + audio): the source of truth
android/    Android app (WebView running web/ + PlayerService for background playback)
ios/        iOS app (WKWebView running the same web content)
data/       source data: lessons, characters, dictionary, schemas
tools/      Python scripts that generate data and audio and package the app assets
```

`tools/build_app_assets.py` copies the content of `web/` to:
- `android/app/src/main/assets/www`
- `ios/HanNgu/www`

Edit `web/` only, then re-run the script. Set `AUDIO_CMN_SYLLABS` to the `24k-abr/syllabs` folder of audio-cmn first.

## Run the web version

```bash
cd web && python3 -m http.server 8000
# open http://localhost:8000
```

## Build for Android

Requirements: JDK 17, Android SDK 34 and Gradle 8.9. `android/env.sh` looks for them in `.toolchain/` (`jdk17`, `sdk`, `gradle-8.9`). If `JAVA_HOME` / `ANDROID_HOME` are already set, it uses those instead.

```bash
cd android
source env.sh
gradle assembleRelease
# → app/build/outputs/apk/release/app-release.apk
```

The signing key is fixed at `android/keystore/hanngu-debug.keystore` (standard debug passwords), so every new build installs over the previous one.

## Build for iOS

See [ios/README.md](ios/README.md). It needs a Mac with Xcode 15 and xcodegen.

## Audio sources
- Native-speaker audio comes from the **audio-cmn** project (Chen Wang, Yue Tan), licensed **CC BY-SA**.
- The scripts in `tools/` generate the remaining audio with TTS.
- Lesson content follows the Hán Ngữ 1 textbook and is for personal study only.

## Credits and licenses

Hán Ngữ 1 is a free, non-commercial study companion. The lesson order follows the *Hán ngữ 1 (3rd edition)* textbook so learners can study alongside the book; it does not replace the book.

- **Native-speaker audio:** [audio-cmn](https://github.com/hugolpz/audio-cmn) (syllables by Chen Wang, HSK words by Yue Tan), licensed [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Files are used unchanged apart from compression.
- **Synthesized speech** for dialogues and Vietnamese meanings: [OmniVoice](https://github.com/k2-fsa/OmniVoice) (k2-fsa).
- **Stroke counts** checked against [Unicode Unihan](https://www.unicode.org/charts/unihan.html).

The same credits are shown in the app under *Giới thiệu & nguồn tài liệu* (bottom of the home screen).

## Install (Android)

Download the latest `HanNgu-x.y.z.apk` from [Releases](https://github.com/tranquangchung/HanNgu/releases), open it on your phone and allow installing from this source when Android asks. Android 7.0 or later.
