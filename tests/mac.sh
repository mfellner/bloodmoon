#!/bin/sh
# Exercise a relocated bundle without installing into the user's home directory.
set -eu
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
app="$scratch/Blood Moon.app"
ditto build/BloodMoon.app "$app"
codesign --verify --deep --strict --verbose=2 "$app"
bin="$app/Contents/MacOS/bloodmoon"
test "$(lipo -archs "$bin")" = arm64
test "$("$bin" --version)" = "Blood Moon $(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")"
for asset in orion.jpg BloodMoon.icns Credits.rtf LICENSE; do
    test -s "$app/Contents/Resources/$asset"
done
python3 tests/recovery.py "$bin"
python3 tests/session.py "$bin"
python3 -B tests/linked_inputs.py "$bin"
python3 tests/calibrated_report.py "$bin"
python3 tests/collision.py "$bin"
cd "$scratch"
mkdir "$scratch/home"
export HOME="$scratch/home"
"$bin" process "$app/Contents/Resources/orion.jpg" light.fit mono
"$bin" info light.fit | grep '1280 x 1280 x 1'
cp light.fit second.fit
"$bin" stack mean master.fit light.fit second.fit
cmp light.fit master.fit
if "$bin" process second.fit master.fit rotate=90; then
    echo "Unexpected replacement of an existing master" >&2
    exit 1
fi
cmp light.fit master.fit
"$bin" process master.fit share.png
test "$(sips -g pixelWidth share.png | awk '/pixelWidth/ {print $2}')" = 1280
"$bin" gui --panel=light --headless-render "$scratch/editor.png" --frames 3
ln -s "$bin" "$scratch/bloodmoon"
"$scratch/bloodmoon" gui light.fit second.fit --panel=stack --headless-render "$scratch/stack.png" --frames 4
for image in editor.png stack.png; do
    test -s "$image"
    sips -g pixelWidth -g pixelHeight "$image"
done
if cmp -s editor.png stack.png; then
    echo "Stack and Develop rendered the same pixels" >&2
    exit 1
fi
