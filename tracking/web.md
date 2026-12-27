# Web release plan

## Goal

Open https://bloodmoonastro.com/ on a computer or phone and start with the actual Orion image. Let a photographer inspect, combine, develop and export their own exposures locally. Guide Mac users to the source install. Keep native features intact.

## Delivery sequence

1. Share byte decoding, operation parsing, calibration-independent processing, tone, registration, integration and measurements between Blood targets. Compile a separate image-only package to wasm32 with pinned Blood 0.0.25 and LLD.
2. Run bounded jobs in a worker. Use a fresh instance per job, transfer pixel buffers, reject excessive inputs and leave the last successful image available on failure. Never upload local files.
3. Build a responsive editor around the photo. Keep the eclipse mark, coral controls, near-black canvas and live channel histogram. Use native HTML controls and Canvas for keyboard support, accessible labels, touch and downloads without a WebGPU requirement. Support undo, comparison, screen stretch, recipe exchange, stack review, photometry and named exports.
4. Publish the guide, credits and build notices with the app. Build a clean Pages artifact in CI, run engine smoke tests and deploy main to the existing custom domain. Enable HTTPS after certificate issuance.
5. Exercise the local and deployed editor in real browsers, including narrow layouts, opening files, editing and saving. Verify sample and local-file behavior, DNS, HTTP redirects, GitHub links, documentation and native regression checks.

## Scope

Keep project state in the tab. Persist only display preferences. Use the existing text recipe format for interoperability. Focus on bounded browser stacks and single-image work. Large datasets, SER review, batch export, local calibration file paths and native integration stay in the Mac app and CLI. Offline installation, persistent projects and tiled processing are separate follow-ups. No accounts, remote processing service or unsigned Mac binary distribution.

## Release evidence · 2026-12-28

- [First production build](https://github.com/mfellner/bloodmoon/actions/runs/52189693431) built and tested the image-only Blood package on Linux and deployed to [bloodmoonastro.com](https://bloodmoonastro.com/). Pages has an approved certificate for the apex and www with HTTPS enforcement enabled.
- Inspected local Chromium layouts at 1280 × 720 and 390 × 844. Changed exposure, rotated Orion and downloaded a 1280 × 1280 RGB16 PNG. Selected three local images, excluded the middle one and combined two into a floating-point FITS master.
- On the deployed site, opened a 1280 × 1280 mono FITS created with the Mac CLI. Confirmed automatic display stretch. Set exposure to +1 EV and downloaded an edited 16-bit PNG. The downloaded file matched the CLI result byte for byte.
- All 41 native tests passed. Type checking, lint and Mac app build passed. The [web tests](../web/test.mjs) cover no imports, Orion decode, exact rotation and mean pixels, recipe application, codecs, photometry, file count, malformed files and dimension mismatch.
- Phone checks used browser viewport emulation. Physical iOS and Android devices remain unverified. See [build and deployment](../docs/web.md) for reproduction.
