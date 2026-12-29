# Web release plan

[Published 0.4.13 build 62](verification.md#published-0413-build-62) passed 48 revision and layout checks and 30 simulated Safari starts. [Current limits](../docs/web.md#limits) include large sensor overviews and the [mixed-night timeout](independent-nights.md#build-62-release-repeat). Physical phones and spoken VoiceOver still need testing. For current controls see [the editor guide](https://bloodmoonastro.com/docs/). The sequence below records the original delivery plan.

## Goal

Visit [Blood Moon Astro](https://bloodmoonastro.com/) on a computer or phone and open the [editor](https://bloodmoonastro.com/app/) with the Orion sample. Let a photographer inspect, combine, develop and export their own exposures locally. Guide Mac users to the source install. Keep native features intact.

## Delivery sequence

1. Share byte decoding, operation parsing, FITS calibration, processing, tone, registration, integration and measurements between Blood targets. Compile a separate image-only package to wasm32 with pinned Blood 0.0.25 and LLD.
2. Run bounded jobs in a worker. Use a fresh instance per job, transfer pixel buffers, reject excessive inputs and leave the last successful image available on failure. Never upload local files.
3. Build a responsive editor around the photo. Keep the eclipse mark, coral controls, near-black canvas and live channel histogram. Use native HTML controls and Canvas for keyboard support, accessible labels, touch and downloads without a WebGPU requirement. Support undo, comparison, screen stretch, recipe exchange, stack review, photometry and named exports.
4. Publish the guide, credits and build notices with the app. Build a clean Pages artifact in CI, run engine smoke tests and deploy main to the existing custom domain. Enable HTTPS after certificate issuance.
5. Exercise the local and deployed editor in real browsers, including narrow layouts, opening files, editing and saving. Verify sample and local-file behavior, DNS, HTTP redirects, GitHub links, documentation and native regression checks.

## Homepage and phone layout

The second rollout adds a separate homepage generated in Blood with the framework snapshot used by [blood-lang.org](https://blood-lang.org/). The first screen serves static HTML, a hashed stylesheet and artwork. On phones, the eclipse and title are stacked using a 135 KiB version of the README artwork. The editor uses a split viewport, touch controls and pinch zoom. The standalone guide remains at `/docs/`.

## Scope

The web editor supports bounded FITS stacks with tiled calibration and alignment, including per-night master settings. The tab keeps working pixels. The FITS preview preference and optional recovery history use local storage. Exchange `.bmoon` sessions, `.bmedits` histories and recipes with the Mac app. Large datasets, restartable processing, SER review, batch export and local calibration paths stay on Mac. See [browser limits and deployment](../docs/web.md) and [release verification](../docs/releasing.md).

## Release evidence · 2026-12-28

- [First production build](https://github.com/mfellner/bloodmoon/actions/runs/52189693431) built and tested the image-only Blood package on Linux and deployed to [bloodmoonastro.com](https://bloodmoonastro.com/). Pages has an approved certificate for the apex and www with HTTPS enforcement enabled.
- Inspected local Chromium layouts at 1280 × 720 and 390 × 844. Changed exposure, rotated Orion and downloaded a 1280 × 1280 RGB16 PNG. Selected three local images, excluded the middle one and combined two into a floating-point FITS master.
- On the deployed site, opened a 1280 × 1280 mono FITS created with the Mac CLI. Confirmed automatic display stretch. Set exposure to +1 EV and downloaded an edited 16-bit PNG. The downloaded file matched the CLI result byte for byte.
- All 41 native tests passed. Type checking, lint and Mac app build passed. The [web tests](../web/test.mjs) cover no imports, Orion decode, exact rotation and mean pixels, recipe application, codecs, photometry, file count, malformed files and dimension mismatch.
- Verified the homepage and editor at 320 and 390 CSS pixels in Chromium. With WebKit’s iPhone 15 emulation, followed Open editor, edited exposure and downloaded a 1280 × 1280 RGB16 PNG. Physical iOS and Android devices remain unverified. See [build and deployment](../landing/README.md) for reproduction.

## Blood editor migration · 2026-12-28

- [x] Generate all three pages with Blood Web and move interaction logic into [the editor module](../landing/editor/). Keep CSS and the [browser API adapter](../browser-host/) separate. The adapter is JavaScript written for this project.
- [x] Keep both WebAssembly modules free of host imports. Drive the editor and engine together in CI. Check the integer channel field, reversible rotation, rollback, escaped filenames and stack exclusion.
- [x] Default floating-point exports to Pipeline unless a source was explicitly selected. Verify that a FITS file with samples from −2 to 4 retains its range.
- [x] Stack two of three local exposures in Chromium, reopen the resulting FITS with the CLI, try a malformed input and measure a star. Export a named 16-bit PNG in WebKit with iPhone 15 emulation.
