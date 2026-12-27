[app]
title = Wawasan Weather
package.name = wawasanweather
package.domain = org.puchong.hike
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0.0
requirements = hostpython3==3.10.13,python3==3.10.13,kivy==2.3.1,requests==2.31.0
orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.logcat_filters = *:S python:D

[buildozer]
log_level = 2
warn_on_root = 1