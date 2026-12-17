#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p build/{Moshi.iconset,app/Contents/{MacOS,Resources}}
# The local Command Line Tools supply duplicate SwiftBridging declarations.
flags=()
inc=/Library/Developer/CommandLineTools/usr/include/swift
if test -e "$inc/bridging.modulemap" && grep -qs SwiftBridging "$inc/module.modulemap"; then
  touch build/empty
  .venv/bin/python -c 'import json, os, sys; print(json.dumps(dict(version=0,roots=[{"type":"file","name":sys.argv[1],"external-contents":os.path.abspath("build/empty")}])))' "$inc/bridging.modulemap" >build/map.json
  flags=(-vfsoverlay build/map.json)
fi
swiftc -target arm64-apple-macos13.0 "${flags[@]}" -O native/main.swift -o build/app/Contents/MacOS/Moshi
swiftc "${flags[@]}" native/icon.swift -o build/icon
build/icon
for s in 16 32 128 256 512; do
  sips -z $s $s build/logo.png --out "build/Moshi.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) build/logo.png --out "build/Moshi.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns build/Moshi.iconset -o build/app/Contents/Resources/Moshi.icns
cp native/Info.plist build/app/Contents/
.venv/bin/python native/notices.py
bash pack-engine.sh
mv build/dist/MoshiEngine build/app/Contents/Resources/
if [ -d 墨识.app ]; then mv 墨识.app "build/previous-$(date +%s)"; fi
mv build/app 墨识.app
codesign --force --sign - 墨识.app
