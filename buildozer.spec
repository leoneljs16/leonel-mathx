[app]

title = Test Kivy
package.name = testkivy
package.domain = org.testkivy
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf

version = 0.1.0
version.code = 1

requirements = python3,kivy==2.3.1

orientation = portrait
fullscreen = 0

android.archs = arm64-v8a, armeabi-v7a
android.debug = 1
android.accept_sdk_license = True

license = MIT
author = Leonel
homepage = https://github.com/

[buildozer]
log_level = 2
warn_on_root = 0
