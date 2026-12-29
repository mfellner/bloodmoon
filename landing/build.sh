#!/bin/sh
set -eu
# Match blood-lang.org's framework snapshot. Keep third-party sources in build/.
rev=c5a040364734a80a847bca44cd63f6c66fcfdd15
mkdir -p build/landing
rm -rf build/landing/editor build/landing/builder
cp -R landing/builder landing/editor landing/workspace.blood landing/home.css build/landing/
# Embed only validated release metadata in the static site. Source archives
# have no .git directory and must not inherit a parent repository's revision.
version=$(sed -n 's/^priv const VERSION: str = "\([0-9.]*\)"$/\1/p' src/main.blood)
test -n "$version"
grep -Fq "Blood Moon $version  /" src/main.blood
grep -Fq "<key>CFBundleShortVersionString</key><string>$version</string>" assets/Info.plist
commit=
if [ -e .git ]; then commit=$(git rev-parse --verify HEAD); fi
if [ -n "${GITHUB_SHA:-}" ] && [ "$GITHUB_SHA" != "$commit" ]; then
    echo "Checkout does not match the workflow commit" >&2
    exit 1
fi
printf 'namespace astro_site\npriv const RELEASE: str = "%s"\npriv const COMMIT: str = "%s"\n' \
    "$version" "$commit" > build/landing/builder/release.blood
sed 's/^namespace bloodmoon$/namespace astro_editor/' src/chart.blood > build/landing/editor/chart.blood
sed 's/^namespace bloodmoon$/namespace astro_editor/' src/session.blood > build/landing/editor/session.blood
sed 's/^namespace bloodmoon$/namespace astro_editor/' src/migration.blood > build/landing/editor/migration.blood
sed 's/^namespace bloodmoon$/namespace astro_editor/' src/bands.blood > build/landing/editor/bands.blood
sed 's/^namespace bloodmoon$/namespace astro_editor/' src/export_intent.blood > build/landing/editor/export_intent.blood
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

# Cache the shell and the two modules as a single revision. Include both
# host modules so worker changes also invalidate the browser's cached URL.
cd ../site
revision=$(cat editor.wasm engine.wasm host/*.mjs *.css | cksum | cut -d' ' -f1)
for page in app/index.html docs/index.html; do
    sed -E "s#/(style\\.css|guide\\.css|editor\\.wasm|host/dom\\.mjs)\"#/\\1?v=$revision\"#g" "$page" > "$page.new"
    mv "$page.new" "$page"
done
