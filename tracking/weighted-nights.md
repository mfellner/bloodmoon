# Noise-weighted FITS nights

## Acceptance and scope fixed before implementation

Start with the exact light order selected in Stack. Preserve each calibrated channel's sky, neighbor noise estimate, weight, registered footprint and reference level. Do not normalize the input, omit negative samples, add a dark implicitly or replace a missing neighbor by zero. A complete run must leave the last result, pin and original files untouched until successful publication.

1. Reproduce the memory limit and refusal of restart or large browser input. Measure 10 and 100 fixed-size FITS lights. Use identical input order in both executables, warm them first and alternate five pairs. Require under 10% peak RSS growth for 10× the count once accounting for the manifest, a smaller 100-frame peak and exact FITS bytes. Report median and range, storage used and wall-time tradeoffs. Check an independent NumPy reduction including mixed noise, constant frames, sky offsets and samples outside display range. Require all output within one float32 rounding step.
2. Share a Blood survey and weighted tile reducer between the native and range-driven browser paths. Measure one light at a time after detector correction, before geometric resampling. Use the existing two-pass histogram and neighbor noise estimator. Preserve channel order, raw Bayer without alignment and interpolation masks when aligned. Test partial rows, RGB boundaries, the selected reference, calibration including flats and a compressed sequence.
3. Exercise interruption in calibration, noise and integration. Require p95 action time ≤100 ms, worst cancellation ≤500 ms, successful retry and byte-identical result after checkpoint recovery. Reject changed inputs, stale tiles, corruption and unsafe collisions. Keep the memory path tested for non-FITS and explicit recipes.
4. Verify the installed-format bundle locally, CLI outside the checkout, native screens at both sizes and a large range-only browser run in desktop Chromium and WebKit phone emulation. Exercise review, pause or cancellation, selection, restart, export and reopen. Keep the real-device, accessibility, second independent camera, long-night timing, temporary output and per-night correction-map limits tracked separately until exercised.

## Evidence

Append source revisions, failed experiments, matched measurements and exact commands here. Preserve prior measurements in [Holomon](holomon.md#pause-during-calibration-and-noise-estimation) and [the verification ledger](verification.md).
