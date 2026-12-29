#!/usr/bin/env bash
# Builds the universal Android + Android TV APK for Heroes of Envel inside WSL Ubuntu / Linux!
set -euo pipefail

echo "=== Heroes of Envel — Android & Android TV APK Builder ==="

# 1. Install system dependencies if missing
sudo apt-get update
sudo apt-get install -y \
    python3 python3-pip python3-venv git zip unzip openjdk-17-jdk \
    autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
    libtinfo6 cmake libffi-dev libssl-dev automake ccache

# 2. Copy Android TV banner into android/res/drawable-xhdpi/tv_banner.png
mkdir -p android/res/drawable-xhdpi
cp -f assets/android/tv_banner.png android/res/drawable-xhdpi/tv_banner.png

# 3. Create isolated venv with Buildozer + Cython
if [ ! -d ".venv_android" ]; then
    python3 -m venv .venv_android
fi
source .venv_android/bin/activate
pip install --upgrade pip wheel cython buildozer

# 4. Build universal debug APK (arm64-v8a + armeabi-v7a, phones + Android TV!)
buildozer -v android debug

echo ""
echo "=== ГОТОВО! APK собран в папке bin/ ==="
ls -lh bin/*.apk
