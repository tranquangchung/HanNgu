plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "vn.hanngu.app"
    compileSdk = 34
    defaultConfig {
        applicationId = "vn.hanngu.app"
        minSdk = 24
        targetSdk = 34
        versionCode = 3
        versionName = "1.0.2"
    }
    // Signing key kept inside the project (on /data) so a machine reset (which wipes
    // ~/.android/debug.keystore) no longer changes the key and breaks app updates.
    // Standard Android debug credentials (not secret).
    signingConfigs {
        getByName("debug") {
            storeFile = rootProject.file("keystore/hanngu-debug.keystore")
            storePassword = "android"; keyAlias = "androiddebugkey"; keyPassword = "android"
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    androidResources { noCompress += listOf("mp3") }
}
dependencies {
    implementation("androidx.webkit:webkit:1.11.0")
}
