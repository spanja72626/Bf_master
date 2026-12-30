[app]
title = Blast Furnace control
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #0F172A
package.name = bfmaster
package.domain = com.sangita_sonai
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
version = 4.0

requirements = python3,kivy,numpy,matplotlib,pillow,kiwisolver,cycler,python-dateutil,pyparsing,six,packaging,fonttools,pyjnius,charset-normalizer==3.3.2

orientation = portrait
fullscreen = 0

android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 28c
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.release_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 1
