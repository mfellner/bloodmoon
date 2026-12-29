#!/bin/sh
# Render the bundled sample at both window sizes without reading user settings.
set -eu
test "$#" -ge 1
mkdir "$1"
out=$(cd "$1" && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
mkdir "$scratch/home"
cp -R src package.blood package.lock "$scratch/"
# Only change the initial window size in the disposable compact harness.
python3 - "$scratch/src/studio.blood" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
for old,new in (('let width: f32 = 1170.0','let width: f32 = 760.0'),
                ('let height: f32 = 800.0','let height: f32 = 590.0')):
    assert s.count(old)==1
    s=s.replace(old,new)
p.write_text(s)
PY
(cd "$scratch" && blood pkg fetch && blood build -o compact)
for n in 001 002 003; do cp assets/orion.jpg "$scratch/M42-$n.jpg"; done
panels=${2:-"light stack export"}
image=${3:-}
for w in 1170 760; do
    if test "$w" = 1170; then bin=build/BloodMoon.app/Contents/MacOS/bloodmoon
    else bin=$scratch/compact; fi
    for panel in $panels; do
        set --
        if test "$panel" = stack; then set -- "$scratch"/M42-*.jpg
        elif test -n "$image"; then set -- "$image"; fi
        dest=$out/$panel-$w
        HOME="$scratch/home" "$bin" gui "$@" "--panel=$panel" --headless-render "$dest@2x.png" --frames 4
        sips --resampleWidth "$w" "$dest@2x.png" --out "$dest.png" >/dev/null
        test -s "$dest.png"
    done
done
