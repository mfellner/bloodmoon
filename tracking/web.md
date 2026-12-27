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
