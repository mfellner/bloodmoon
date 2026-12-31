#!/bin/sh
set -eu
rm -rf build/site build/web/src
mkdir -p build/web/src build/site
cp web/package.blood web/package.lock build/web/
cp web/bridge.blood web/ranges.blood web/plane_bridge.blood build/web/src/
for unit in frame rice observation sinistro observed stellar_aperture process operations tone color sensor_color alignment long_pairs passband guides sequence detail delivery measure ser quality review_scan observing timing motion_fit motion_profile calibration integration sky sip sky_geometry detector detector_trim field_fit joint field_graph field_system camera camera_projection joint_fit joint_run asterisms pattern_seed masks running catalog tiles drops residuals correlation defect radial reject plate sky_index blind_search blind_consensus blind_fit blind_solution blind_recipe flatcheck psf dng camera_ifd cr2 arw lossless session master_tiles chart bands; do
    cp "src/$unit.blood" build/web/src/
done
(
    cd build/web
    blood pkg fetch
    blood build --target wasm32-unknown-unknown --emit cdylib -o engine.wasm
)
# WABT is build-only. Keep the tool and unlinked binary out of Pages.
mkdir -p build/link
if ! cmp -s web/link/package-lock.json build/link/package-lock.json ||
   ! cmp -s web/link/package.json build/link/package.json ||
   [ ! -f build/link/node_modules/wabt/index.js ]; then
    cp web/link/package*.json build/link/
    (cd build/link && npm ci --no-fund --no-audit --ignore-scripts --prefer-offline)
fi
cp web/link/*.mjs build/link/
node build/link/static-calls.mjs build/web/engine.wasm build/site/engine.wasm
cp -R site/blood site/style.css site/tokens.css site/guide.css site/moon.png site/cover-mobile.jpg build/site/
cp assets/orion.jpg assets/orion-stack-*.jpg assets/banner.png LICENSE build/site/

sh landing/build.sh
