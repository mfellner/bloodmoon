#!/bin/sh
set -eu
rm -rf build/site build/web/src
mkdir -p build/web/src build/site
cp web/package.blood web/package.lock build/web/
cp web/bridge.blood build/web/src/
for unit in frame process operations tone color alignment sequence detail delivery measure ser quality observing calibration integration sky sip field_fit masks running catalog tiles drops residuals correlation defect radial reject plate flatcheck psf dng lossless session master_tiles chart bands; do
    cp "src/$unit.blood" build/web/src/
done
(
    cd build/web
    blood pkg fetch
    blood build --target wasm32-unknown-unknown --emit cdylib -o ../site/engine.wasm
)
cp -R site/blood site/style.css site/guide.css site/moon.png site/cover-mobile.jpg build/site/
cp assets/orion.jpg assets/banner.png LICENSE build/site/

sh landing/build.sh
