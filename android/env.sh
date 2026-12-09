# Build env for HanNgu Android. Usage (from android/): source env.sh
# JDK 17 and an Android SDK are expected in ../.toolchain unless JAVA_HOME / ANDROID_HOME are already set.
HANNGU_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export JAVA_HOME="${JAVA_HOME:-$HANNGU_ROOT/.toolchain/jdk17}"
export ANDROID_HOME="${ANDROID_HOME:-$HANNGU_ROOT/.toolchain/sdk}"
export GRADLE_USER_HOME="${GRADLE_USER_HOME:-$HANNGU_ROOT/.toolchain/gradle-home}"
export PATH="$JAVA_HOME/bin:$HANNGU_ROOT/.toolchain/gradle-8.9/bin:$PATH"
