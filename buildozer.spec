[app]

title = MATH-EduX6e
package.name = mathedux
package.domain = org.leonelmathx
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json,js,css,woff2
source.exclude_dirs = .git,.github,apk,docs,site,T6,tests,__pycache__
source.exclude_files = TestKivy.apk,mathedux-debug.apk,mathedux-release.apk,release.keystore,requirements.txt

version = 0.2.0
version.code = 2

requirements = python3,kivy==2.3.1

orientation = portrait
fullscreen = 0

android.archs = arm64-v8a, armeabi-v7a
android.debug = 1
android.accept_sdk_license = True

license = MIT
author = Leonel
homepage = https://github.com/leoneljs16/leonel-mathx

[buildozer]
log_level = 2
warn_on_root = 0
