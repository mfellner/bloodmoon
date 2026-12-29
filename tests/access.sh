#!/bin/sh
set -eu
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cp -R src "$scratch/"
cp tests/access.blood.in "$scratch/src/test_access.blood"
sed -n '/^priv fn review_fixture()/,/^}/p; /^priv fn access_fixture()/,/^}/p' src/review_tests.blood >> "$scratch/src/test_access.blood"
cp package.lock "$scratch/"
sed '/^pub fn main()/,$d' src/main.blood > "$scratch/src/main.blood"
sed 's/"bloodmoon_magnify",/"bloodmoon_magnify","ui_mac_a11y_create","ui_mac_a11y_update","ui_mac_a11y_destroy","ui_mac_a11y_root_children","accessibilityRole","accessibilityValue","accessibilityTitle","accessibilityLabel","isAccessibilitySelected","isAccessibilityEnabled","accessibilityPerformPress","accessibilityChildren","boolValue","performActionForItemAtIndex:","title","bloodmoon_ax_test",/' package.blood > "$scratch/package.blood"
cd "$scratch"
blood pkg fetch
blood build -o probe
HOME="$scratch" ./probe
echo "AppKit File menu extraction, observation report after keyboard scrolling, names, selected workspace and frame, disabled navigation and history, lock, alignment selection, reports, edit, export presets and press passed at both sizes"
