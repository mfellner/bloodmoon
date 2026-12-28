#!/bin/sh
# Exercise AppKit without user input in a temporary build of the same source.
set -eu
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cp -R src "$scratch/"
cp tests/pinch.blood.in "$scratch/src/test_pinch.blood"
cp package.lock "$scratch/"
sed '/^pub fn main()/,$d' src/main.blood > "$scratch/src/main.blood"
sed 's/"bloodmoon_magnify",/"bloodmoon_magnify","target","action","bloodMoonMagnify:",/' package.blood > "$scratch/package.blood"
cd "$scratch"
blood pkg fetch
blood build -o probe
HOME="$scratch" ./probe
echo "AppKit recognizer attachment, dispatch, coalescing and cancellation passed"
