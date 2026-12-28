#!/bin/sh
# Use a hidden window and a private pasteboard. Never send input to Finder.
set -eu
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cp -R src "$scratch/"
cp tests/drop.blood.in "$scratch/src/test_drop.blood"
cp package.lock "$scratch/"
sed '/^pub fn main()/,$d' src/main.blood > "$scratch/src/main.blood"
sed 's/"bloodmoon_magnify",/"bloodmoon_magnify","setDelegate:","NSPasteboard","pasteboardWithUniqueName","releaseGlobally","clearContents","writeObjects:","setString:forType:","fileURLWithPath:","draggingEntered:","draggingUpdated:","performDragOperation:","prepareForDragOperation:","class_getMethodImplementation",/' package.blood > "$scratch/package.blood"
mkdir "$scratch/night"
for name in 'M 42 #1.jpg' 'field-%-Δ.jpg' 'night/02.jpg' 'night/01.jpg' 'night/.skip.jpg' 'night/log.txt'; do cp assets/orion.jpg "$scratch/$name"; done
cd "$scratch"
scratch=$(pwd -P)
blood pkg fetch
blood build -o probe
HOME="$scratch" ./probe "$scratch/M 42 #1.jpg" "$scratch/field-%-Δ.jpg" "$scratch/night"
