[app]

# Universal Android (phones/tablets) + Android TV (Leanback) build specification for Heroes of Envel
title = Heroes of Envel
package.name = heroesofenvel
package.domain = ru.envel.game

source.dir = .
source.include_exts = py,png,jpg,wav,ogg,ttf,json
source.exclude_dirs = tests,tools,docs,dist,build,.git,.github,.agents,android,__pycache__
source.exclude_patterns = *.spec,*.bat,*.ico,*.md

version = 1.0.0

# Uses python-for-android v2024.01.21 (Python 3.11.5) + custom pygame 2.6.1 SDL2 recipe + pyjnius (Android TV detection!)
requirements = python3,pygame,pyjnius

orientation = landscape
fullscreen = 1

# App Icon, Loading Splash & Android TV Banner
icon.filename = %(source.dir)s/assets/android/icon.png
presplash.filename = %(source.dir)s/assets/android/presplash.png
presplash.color = #0b0d16

# Android SDK / API targets (Android 7.0+ through Android 15 + Android TV / Google TV!)
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True
android.wakelock = True

# SDL2 bootstrap + pinned p4a LTS release + local pygame 2.6.1 recipe
p4a.bootstrap = sdl2
p4a.branch = v2024.01.21
p4a.local_recipes = ./android/p4a_recipes

# Universal Android + Android TV Leanback intent, banner & hardware feature flags
android.add_resources = assets/android/tv_banner.png:drawable-xhdpi/tv_banner.png
android.extra_manifest_application_arguments = android/tv_app_args.txt
android.extra_manifest_xml = android/tv_manifest_extra.xml
android.manifest.intent_filters = android/tv_intent_filters.xml

[buildozer]
log_level = 2
warn_on_root = 1
