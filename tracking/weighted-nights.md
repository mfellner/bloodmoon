# Noise-weighted FITS nights

## Acceptance and scope fixed before implementation

Start with the exact light order selected in Stack. Preserve each calibrated channel's sky, neighbor noise estimate, weight, registered footprint and reference level. Do not normalize the input, omit negative samples, add a dark implicitly or replace a missing neighbor by zero. A complete run must leave the last result, pin and original files untouched until successful publication.

1. Reproduce the memory limit and refusal of restart or large browser input. Measure 10 and 100 fixed-size FITS lights. Use identical input order in both executables, warm them first and alternate five pairs. Require under 10% peak RSS growth for 10× the count once accounting for the manifest, a smaller 100-frame peak and exact FITS bytes. Report median and range, storage used and wall-time tradeoffs. Check an independent NumPy reduction including mixed noise, constant frames, sky offsets and samples outside display range. Require all output within one float32 rounding step.
2. Share a Blood survey and weighted tile reducer between the native and range-driven browser paths. Measure one light at a time after detector correction, before geometric resampling. Use the existing two-pass histogram and neighbor noise estimator. Preserve channel order, raw Bayer without alignment and interpolation masks when aligned. Test partial rows, RGB boundaries, the selected reference, calibration including flats and a compressed sequence.
3. Exercise interruption in calibration, noise and integration. Require p95 action time ≤100 ms, worst cancellation ≤500 ms, successful retry and byte-identical result after checkpoint recovery. Reject changed inputs, stale tiles, corruption and unsafe collisions. Keep the memory path tested for non-FITS and explicit recipes.
4. Verify the installed-format bundle locally, CLI outside the checkout, native screens at both sizes and a large range-only browser run in desktop Chromium and WebKit phone emulation. Exercise review, pause or cancellation, selection, restart, export and reopen. Keep the real-device, accessibility, second independent camera, long-night timing, temporary output and per-night correction-map limits tracked separately until exercised.

## Local 80 · 29 December 2026

Compared the `e0a4af26` executable with the working tree based on `c70b476e`. That intervening commit freezes two dataset plans only. All builds use the pinned toolchain and local 0.4.13 build 59 metadata. These are measurements of locally built app bundles, not a new installation or a published release.

### Detector-space weight and memory

The old CLI refused `resume weighted`. The large web path rejected Noise weighted at review. In the first tiled version, 420 copies of a compressed exposure moved eight exact zero samples by about −2.69 × 10⁻¹⁰. The previous native reducer had the same rounding defect. Applying the difference of the sky levels before weighting fixed it. One survey request then exceeded the intended piece size. Large browser surveys now read unaligned data in pieces of at most 131,072 samples. See the [numerical conventions](NOTES.md) and [browser limits](../docs/web.md#large-fits-stacks).

Use the public [Holomon roster](holomon.json). Select the nearest 5 or 50 sixty-second exposures on each side of UTC midnight, plus the same five biases, five darks and five flats. Use shared masters and no registration. This is a fixed-size performance and parity case. It does not certify strict equipment matching. Each pair gets the same ordered originals, one warm-up per binary and five alternating measurements on the same Apple silicon Mac. Time is elapsed wall time including startup and writing. Peak RSS is from `/usr/bin/time -l`. Ranges are observed min to max. Background acquisition of other public data could affect throughput.

| Lights | Input bytes | Path | Seconds, median [range] | Peak RSS bytes, median [range] |
| ---: | ---: | --- | --- | --- |
| 10 | 108,820,800 | Before | 0.2572 [0.2452, 0.2603] | 238,813,184 [238,813,184, 238,845,952] |
| 10 | 108,820,800 | Tiled | 0.2418 [0.2414, 0.2423] | 70,205,440 [70,205,440, 70,205,440] |
| 100 | 500,731,200 | Before | 1.4545 [1.4437, 1.5198] | 1,015,037,952 [1,015,021,568, 1,015,054,336] |
| 100 | 500,731,200 | Tiled | 1.3823 [1.3749, 1.4111] | 71,467,008 [70,352,896, 72,253,440] |

For ten times as many lights, median peak grew 1.80% and the highest observed peak grew 2.92%. A first attempt needed 92,094,464 bytes and 1.6205 s for 100 lights. A later one still grew over 10% at the highest peak despite a good median. Reserving only the actual maps and using one denominator for unregistered pixels passed both checks. A separate five-pair run measured 1.4859 to 1.2993 s and 1,015,021,568 to 70,352,896 median bytes at 100. Do not extrapolate to many calibration groups or large output mosaics. Each group can still hold two detector maps and the output remains resident.

The exact FITS SHA-256 values across pairs were `c400eb4a8d650d65d5a0336dd5b3a34986ae8461b5212a1bdea99c684c3197ae` and `04d0d727a1a9b5fc5b2980bf4a53db52b969d29ad9597d085ac5aead3e914b10`. Independent NumPy weighed six synthetic frames per case at 11 × 7 mono, 257 × 255 RGB and 367 × 385 RGB. Maximum absolute error was zero on the full arrays. A crop recipe through the memory path stayed within one float32 rounding step. Exhaustive signed and offset 16-bit tests cover all 65,536 codes, non-unit scale and a truncated tail. Native and browser tests include RGB, raw CFA, aligned edges, negative values, compressed rows and invalidated sources.

### Interruption and retry

- Killed only the test CLI after the first and fifth published tiles of the 100-light calibration. The checkpoint occupied 8,697,067 bytes on completion. Changing the order, changing the method, flipping a bit in a temporary source copy with size and mtime preserved, and corrupting a tile all stopped publication. An existing output was left untouched. Restart, complete replay and uninterrupted output matched exactly. A separate plain `resume weighted` also matched `stack weighted`.
- In the Mac host test, 16 lights plus the same 15 calibration frames at 760 × 590 and 1170 × 800 yielded identical FITS `80dccaaf40c6bcf74689f473b73637e6f9be518d3ce2297473b3050e06ce93ec`. Five paired warmed medians in ms changed from 492.23 to 474.63 compact and 511.44 to 499.54 default. The separate retry medians were 434.97 and 460.33. Worst cancellation including one turn and a redraw was 6.90 ms across flat measurement, map building, sky measurement and integration. All measured turn p95 values were below 100 ms. Peak observed retry turn was 55.28 ms checking originals. Pausing, cancellation, retained view, reference and last good data are tested on float TIFF as well as FITS.
- See [the matched controls](editor-controls.md#sky-reference-without-alignment) and [browser exercise](web-ux.md#weight-a-night-without-alignment). The browser and Mac use the same Blood survey and tiled reduction. Small browser jobs and explicit CLI recipes still have an in-memory implementation.

### Repeat locally

With `before` pointing to an exported `e0a4af26` source tree and `oldcli` its built binary, run the following from the candidate checkout. `raw` is the read-only, hash-checked Holomon directory. Use a fresh directory for `views` and an unused file for `reference`. The browser test takes a reference FITS made with the old CLI on these 100 lights with light 18 moved to the front, then the 15 calibration frames. The test verifies its fixed SHA-256 before opening a page.

```sh
make mac-test web-test
cli="$PWD/build/BloodMoon.app/Contents/MacOS/bloodmoon"
python3 tests/weighted_night.py "$raw" "$oldcli" "$cli" --reference "$reference"
python3 tests/turns.py "$raw" --baseline "$before" --pairs 5 --compact
python3 tests/turns.py "$raw" --baseline "$before" --pairs 5
python3 tests/turns.py "$raw" --baseline "$before" --renders "$views"
node tests/night_browser.cjs weighted "$raw" "$cli" "$reference" chrome desktop off
node tests/night_browser.cjs weighted "$raw" "$cli" "$reference" webkit phone off
node tests/landscape.cjs
node tests/group_recovery.cjs "$cli"
```
