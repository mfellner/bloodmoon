#!/bin/sh
# Check the installed bundle outside the checkout. Never replace the app,
# reuse a running instance or terminate any process by name.
set -eu
app="$HOME/Applications/Blood Moon.app"
test -d "$app"
test ! -L "$app"
codesign --verify --deep --strict "$app"
for key in CFBundleIdentifier CFBundleVersion CFBundleShortVersionString; do
    test "$(plutil -extract "$key" raw assets/Info.plist)" = \
         "$(plutil -extract "$key" raw "$app/Contents/Info.plist")"
done
test "$(readlink "$HOME/.local/bin/bloodmoon")" = "$app/Contents/MacOS/bloodmoon"
version=$(plutil -extract CFBundleShortVersionString raw assets/Info.plist)
grep -Fq "const VERSION: str = \"$version\"" src/main.blood
scratch=$(mktemp -d)
original=$PWD
cd "$scratch"
if [ "$(bloodmoon --version)" != "Blood Moon $version" ]; then rmdir "$scratch"; exit 1; fi
for panel in light stack; do
    mkdir "$panel"
    swift "$original/tests/launch-installed.swift" "$app" "$scratch/$panel" "$panel"
done
# Delete only our own test homes, after both new processes have exited.
cd "$original"
rm -rf "$scratch"
