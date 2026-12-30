# Native iOS feasibility and implementation handoff

Research snapshot · 2026-12-28 · Blood 0.0.25 · No iOS target has shipped or been added.

**Start with a simulator app that opens Orion and adjusts its stretch.** The goal is a native iPhone and iPad editor with as much code as possible in Blood, ideally including the UIKit host. Keep scientific work in the existing engine. The first decision is whether Bone Native can display changing pixel buffers efficiently. Android is a possible later use of this research.

## What we proved

The investigation used the working tree at `605ea61f5be83986d1cc18d8232c391247d23123` with local edits including `src/session.blood`. Preserve unrelated work. Temporary checkouts and binaries are disposable.

- The root package produced an ARM64 iOS archive with Mach-O platform 2 and minimum iOS 17.4. The root manifest still links AppKit and depends on ui.desktop. An archive can have unresolved symbols, so use a separate mobile entry point.
- The engine subset from [web/build.sh](../web/build.sh) plus [web/bridge.blood](../web/bridge.blood) compiled unchanged and linked against the iPhoneOS SDK with the exported `_bm_run` symbol retained. This was a link test only.
- Bone Native's default Rain entry compiled with the same compiler and linked into an ARM64 iOS Simulator executable. The linker needs `_bone_main` as its entry point. The default `_main` failed.
- **Still unverified** — combining both in one application, bundling and launching it, callbacks, real image output, physical devices, performance, memory pressure, signing for distribution and App Store review. No upstream benchmarks were reproduced. The observed deployment target is provisional.

## Reproduce the engine check

Run from the repository root with Xcode selected. Read [AGENTS.md](../AGENTS.md) and the [pinned Blood skill](https://github.com/anomalyco/blood/blob/v0.0.27/skills/blood/SKILL.md) before editing Blood. The documented local skill path was absent on this Mac. Check the source list against web/build.sh if it has changed. Only the staged copy uses the web package manifest.

```sh
(
  set -eu
  blood --version
  xcrun --sdk iphoneos --show-sdk-path
  stage=$(mktemp -d)
  echo "$stage"
  mkdir "$stage/src"
  cp web/package.blood web/package.lock "$stage/"
  cp web/bridge.blood "$stage/src/"
  for unit in frame process operations tone color alignment sequence detail delivery measure ser quality observing calibration integration sky sip field_fit masks running catalog tiles drops residuals correlation defect radial reject plate flatcheck psf dng lossless session master_tiles chart bands; do
    cp "src/$unit.blood" "$stage/src/"
  done
  cd "$stage"
  blood pkg fetch
  blood build --target aarch64-apple-ios --emit staticlib -o engine.a
  xcrun --sdk iphoneos clang -target arm64-apple-ios17.4 -dynamiclib \
    -Wl,-u,_bm_run engine.a -o engine.dylib
  nm -g engine.dylib | grep _bm_run
)
```

The dylib is a diagnostic artifact. Prefer a single Blood build with direct calls into the engine for the app. Avoid two copies of the runtime and duplicate entry points. The web bridge uses length-prefixed files, UTF-8 recipes, an 8192-byte metadata reservation and web-specific limits of 12 MP per file and 24 MP per stack. It is an example of isolation, not a required mobile interface.

## Reproduce the UIKit check

Run in a temporary directory. The pinned checkout defaults to Rain. This abbreviated link command is specific to that example. Use the upstream packaging script for a runnable bundle after reviewing it, including its generated files and signing steps.

```sh
(
  set -eu
  stage=$(mktemp -d)
  echo "$stage"
  git clone https://github.com/tuancookiez-hub/bone-native.git "$stage/bone"
  cd "$stage/bone"
  git checkout --detach 62e308b4627df822d3c3582d2ec6b8d4f42e28ba
  blood pkg fetch
  blood build entry --emit staticlib --target ios-sim-arm64 -o test.a
  xcrun --sdk iphonesimulator clang -target arm64-apple-ios17.4-simulator \
    test.a -o Rain -Wl,-e,_bone_main -Wl,-dead_strip \
    -framework UIKit -framework Foundation -framework QuartzCore \
    -framework CoreGraphics -framework CoreText -framework AudioToolbox \
    -framework AVFAudio -framework MediaPlayer -framework UserNotifications -lobjc
  file Rain
  # Next experiment, not yet run
  # bash tools/iphone.sh sim examples/rain
)
```

Device and simulator binaries require different SDKs and targets even on Apple silicon. Bone uses `ios-arm64` for devices. Its [build script](https://github.com/tuancookiez-hub/bone-native/blob/62e308b4627df822d3c3582d2ec6b8d4f42e28ba/tools/iphone.sh) shows how to build without maintaining an Xcode project.

## Community code to study

All three inspected snapshots have MIT licenses. Retain copyright and license notices for copied code, review third-party notices and record the exact upstream revision and local changes. No dependency has been selected or vendored.

### First choice for UIKit

[Bone Native at 62e308b](https://github.com/tuancookiez-hub/bone-native/tree/62e308b4627df822d3c3582d2ec6b8d4f42e28ba) matches Blood 0.0.25. Compare [our macOS bindings](../src/macos.blood) with these files in that checkout.

- `bone/kit.blood` declares UIApplicationMain and Objective-C methods. Follow the typed signatures and callback registration through `entry/` and the package FFI allowlists.
- `bone/host.blood` creates UIKit views and updates them. Look at UIImageView and image_named. Verify a path for mutable previews before adopting the view abstraction.
- `bone/pickphone.blood` implements UIDocumentPickerViewController import and export as copies, Photos and delegate callbacks. Study how it retains results and returns work to the main thread.
- `examples/rain/` shows state, messages and rendering. Check gesture support on both iPhone and iPad. The optional alarm feature uses Swift and is irrelevant here.

Start with a pinned checkout for the experiment. If the framework's image view is restrictive, adapt only the app lifecycle, bindings and picker patterns. Keep a tiny Swift host as a fallback if a concrete interop issue warrants it. Document any such tradeoff before expanding it.

### Other references

- [Venule at 62e2bb4](https://github.com/samar-58/venule/tree/62e2bb43f34ac8c19a471d81a7a593ec927b60e8/ios) uses an Objective-C iOS host and GPU rendering. Study PhoneImages.m, PhoneFiles.m and VenuleViewController.m for texture handling, file integration and rendering. Its package specifies 0.0.23 and blood-toolchain.toml also pins a compiler revision.
- [Blood Native standalone at d59710d](https://github.com/erkamyaman/blood-native/tree/d59710d488156f813edd339dabb127d3f6e6f8d7/standalone/ios) uses Swift for Renderer, Wire, ImageOps, Pickers, LiquidView and other services. Study Plasma's native controls and sharing independently of the earlier React Native approach. Its README specifies Blood 0.0.23.
- [Plasma announcement](https://x.com/erkamyaman_ng/status/2137469050657882319), [Venule demo](https://x.com/samardotdev/status/2137386976827593002) and [community discussion](https://x.com/Ldataengineer/status/2137504628832878647) are leads. Treat reported speed, size and TestFlight claims as upstream reports. BloodKit, Vein, NativeScript plugins and other pure-Blood demos remain unverified. Search and animation benchmarks do not predict FITS throughput.

## Proposed implementation order

1. **Launch the host.** Package Rain in the disposable checkout and verify it starts in a simulator. Create a minimal separate `ios/` package with Info.plist, build.sh, assets and Blood files for startup, UIKit and editor state. Keep products under build/. Reuse the tiled icon. Proposed Make targets are ios-sim, ios-run, ios-test and ios-device. Keep the root lock and desktop entry intact.
2. **Prove the pixel path.** Bundle [Orion](../assets/orion.jpg), decode it with Blood and draw a bounded RGBA preview through Core Graphics and UIKit. Add one native stretch slider. Check row stride, channel order, alpha, orientation, pixel scale and buffer lifetime when swapping images. Confirm the old frame can be released. Measure repeated updates before adding Metal.
3. **Prove the science.** Use the shared operation and develop paths. Keep planar float32 samples, including negatives and values above one, until an explicit tone or integer conversion. Test a tiny synthetic RGB FITS with distinct channels against the CLI. Check undo, bypass, failed replay, histogram and Pipeline versus Screen export. See [numerical conventions](NOTES.md).
4. **Open and save.** Import JPEG and FITS through Files, handle cancellation and corrupt input, export to a fresh destination and offer a share sheet. Check overwrite rejection, temporary file cleanup and reopening exported FITS. Preserve the current document on failure. Never force overwrite an original.
5. **Exercise touch and memory.** Test pinch around the focal point, pan, fit, rotation, safe areas, compact iPhone sheets and iPad split layouts. Move heavy processing off the main thread, discard stale previews and support cancellation. Profile a real device before promising large stacks.
6. **Expand after measurements.** Consider Metal for display stretch and overlays, then calibration, registration, tiled stacking, session recovery and interruption handling. Keep scientific algorithms and codecs in shared Blood and avoid duplicating editor replay logic.

A 24 MP RGB float32 frame alone takes 288 MB (about 275 MiB). A full RGBA8 preview adds 96 MB before undo, scratch buffers or GPU copies. Start with downsampled previews and inspect [tiles](../src/tiles.blood) and [master tiles](../src/master_tiles.blood). Record peak memory, slider latency, first usable frame and cancellation behavior with image dimensions, hardware, OS and build mode.

## Evidence to leave for the next handoff

Record exact commands, simulator and device versions, screenshots, numerical comparisons and remaining gaps here or in the matching release tracker. Follow [repository checks](../AGENTS.md) for affected targets, including make web-test for shared changes and the [release checklist](../docs/releasing.md) for a release. Keep private exposures, signing credentials, generated binaries and local preferences out of Git.
