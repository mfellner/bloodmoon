#!/bin/sh
# Run from the checkout root with the public Holomon directory as argument.
set -eu
test "$#" -ge 1
case "$1" in /*) raw=$1 ;; *) raw="$PWD/$1" ;; esac
test -d "$raw"
test "$(find "$raw" -maxdepth 1 -type f -name '*.fit' | wc -l)" -eq 420
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cp -R src "$scratch/"
cp "$(dirname "$0")/steps.blood.in" "$scratch/src/steps.blood"
cp package.blood package.lock "$scratch/"
sed '/^pub fn main()/,$d' src/main.blood > "$scratch/src/main.blood"
(
    cd "$scratch"
    blood pkg fetch >&2
    blood build -o measure >&2
)
shift
case "${1:-}" in
    --default|--compact)
        HOME="$scratch" "$scratch/measure" "$raw"/*.fit --headless-render "$scratch/view.png" --frames 420 "$1"
        ;;
    "") "$scratch/measure" "$raw"/*.fit ;;
    *) exit 2 ;;
esac
