#!/bin/sh
set -eu
# Match blood-lang.org's framework snapshot. Keep third-party sources in build/.
rev=c5a040364734a80a847bca44cd63f6c66fcfdd15
mkdir -p build/landing
rm -rf build/landing/editor build/landing/builder
cp -R landing/builder landing/editor landing/workspace.blood landing/home.css build/landing/
mkdir -p build/site/host
cp browser-host/dom.mjs browser-host/task.mjs build/site/host/
cd build/landing
if [ ! -d .blood-web/.git ]; then git init -q .blood-web; fi
if [ "$(git -C .blood-web rev-parse --verify HEAD 2>/dev/null || true)" != "$rev" ]; then
    git -C .blood-web fetch -q --depth 1 https://github.com/anomalyco/blood-web.git "$rev"
    git -C .blood-web checkout -q --detach "$rev"
fi
rm -rf dist
blood build astro_site.main -o generate
./generate
cp -R dist/. ../site/
blood build astro_editor.main --target wasm32-unknown-unknown --emit cdylib -o ../site/editor.wasm
