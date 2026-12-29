# Bayer FITS · Whirlpool and pattern charts

## Reproduce the comparison

Use an empty working directory outside the image collection to download the two public archives. Retain the archives unchanged. The [test](../tests/bayer.py) checks their SHA-256 digests, extracts inputs into a private temporary directory and compares stored samples with Astropy, NumPy and SciPy. Run from the checkout after `make mac-test web-test`. Pass absolute paths to both archives.

```sh
python3 tests/bayer.py build/BloodMoon.app/Contents/MacOS/bloodmoon \
  "$HOME/Downloads/Bayer_test_pattern_v6.tar.gz" \
  "$HOME/Downloads/OriginStack-sample-whirlpool.zip"
```

| Source | SHA-256 |
| --- | --- |
| [Han Kleijn v6 charts](https://free-astro.org/download/Bayer_test_pattern_v6.tar.gz) linked by [Siril](https://siril.readthedocs.io/en/stable/file-formats/FITS.html) | `8fc1861d26596a69f7523c7e83d38ddd5458eb7952af4d81896c5bc6c72d854f` |
| [OriginStack Whirlpool ZIP](https://github.com/hd152/originstack/releases/download/sample-whirlpool-1/OriginStack-sample-whirlpool.zip) from the [sample guide](https://originstack.site/try-sample-data.html) | `2cd0234daff6cc08a0f88d3d82a07be6f0276313fa1e87d29b9534f4f30e76b7` |

## What failed and what changed

An odd trim origin was previously rejected. A valid crop now updates the pattern. A malformed offset still fails, as does a calibration file with a different resolved phase. Match the exact detector region yourself because shifts by an even number of rows or columns preserve phase.

Two unaligned lights lost their sensor pattern. A shift on raw samples also mixed different colors. Store the resolved pattern on a detector-grid master and convert a calibrated light to RGB before registration. Drizzle resamples even when alignment is off. A duplicate Bayer keyword must stop automatic conversion, with explicit manual selection still available for an individual file. A rejection image contains counts and carries no pattern.

The first interpolation trial missed the one-float32-step criterion. On the calibrated pair, 1,448,457 samples differed with a maximum distance of two steps. The engine now averages detector neighbors in double precision and rounds to float32 once per interpolated sample. A second failure dropped sky coordinates and units during demosaicing. Direct conversion now removes obsolete Bayer cards while retaining the original sky grid. An integrated master has separate metadata rules.

## Field results

- All nine charts matched the independent per-channel masked convolution exactly, including edges, offsets and row direction. Tiny synthetic tests cover two-row and odd-height sensors, every plane and one-sample tiles.
- The 41 RGGB FITS lights each contain 3056 × 2048 pixels and 25 seconds of exposure. The unaligned mean preserved the sensor pattern. All 6,258,688 samples equaled a double-precision mean rounded to float32. Reopening a 73 × 44 crop from column 501, row 401 after a clockwise quarter turn gave 9,636 exact RGB values against independent interpolation and rotation.
- The sample dark is 30 seconds. Strict night calibration rejected the mismatched set. The original arithmetic test used the first and last light with a prescribed fractional displacement of (0.5, −0.75) pixels, first without calibration and then with the sample bias and flat. Both RGB masters agreed at every one of 18,776,064 samples. The calibrated checkpoint replay was byte-identical.
- These tests measure arithmetic. The displacement is prescribed. They do not measure registration residuals, flat-field accuracy, physical color or SNR. The master flat is a test input. The supplied headers lack some camera settings needed to validate a strict match.

## Browser workflow

Add the first and last lights. Choose Mean with no alignment. Save master, reopen the FITS and select Process → Debayer. Verify Use file pattern, apply it, then undo and compare the raw master to the CLI. The two-light case runs in memory. All 41 lights now fit the ranged FITS workflow below.

With Playwright, Chrome and WebKit installed, extract the public ZIP into a separate directory. Point the test at the directory containing `Light0001.fits` and `Light0041.fits`. It checks both input hashes and compares three downloads against the SHA-256 values of the CLI exports. Recreate those in an empty directory with the following commands. The first and last downloads should both match `raw.fit`. Use the Process-only FITS export to compare with `color.fit`.

```sh
bloodmoon stack mean raw.fit "$M51/Light0001.fits" "$M51/Light0041.fits"
bloodmoon process raw.fit color.fit debayer=auto
shasum -a 256 raw.fit color.fit
```

Run from the checkout after `make web-test`.

```sh
node tests/whirlpool.cjs "$M51"
node tests/whirlpool.cjs "$M51" https://bloodmoonastro.com
```

OriginStack in an isolated Chrome profile with a 10 GiB storage quota reached post-processing on the complete sample and offered a 73.5 MB linear FITS. An earlier private profile ran out of browser storage. Neither observation establishes a speed comparison. Keep the end-to-end comparison open until the same inputs, algorithms and export are measured on both.

## ISO conflicts and the complete field

Local `372d115d084fb2d9f83700df07fdab27fdeca0c5`, 29 December 2026. The archive has 41 lights at ISO 500, bias at 200, flat at 23 and a 30 s dark for 25 s lights. The earlier calibrated result reproduced the arithmetic with these files. That pairing fails the later ISO check. Leave the source headers alone. Use matching calibration exposures for science. For this recovery trial only, retain all 41 lights and exclude the incompatible calibration files explicitly.

Two old tests failed. First, the two-light raw and Debayer downloads had different SHA-256 values. After removing the single `ISOSPEED = 500` card in memory and restoring header padding, the outputs matched the prior verified files byte for byte. The raw master retained all 6,258,688 samples and the color file all 18,776,064. The registered RGB export including sky coordinates was unchanged. Chrome desktop and WebKit phone emulation passed export, Undo, crop, rotation and reopen. Second, the pair now correctly refuses the archive bias and flat before starting its checkpoint. The positive fractional-shift check uses a generated gradient flat and spatially varying synthetic bias at the same ISO as the real lights. Both uncorrected and synthetic-correction branches matched every RGB value. No claim about the field calibration follows.

Reproduce the full-field check with a fresh `out` directory and the extracted ZIP. Keep the 43-file [manifest](whirlpool.json), which omits the wrong-duration dark. The CLI and ranged Wasm tests start by rejecting input 43 and then input 42, in both alignment reports and stacking. They drop neither light nor reference. Use `registration shift` for a lights-only report. The initial test tried a calibrated report with only light roles, which the CLI correctly refused.

```sh
cli="$PWD/build/BloodMoon.app/Contents/MacOS/bloodmoon"
out=$(mktemp -d)
python3 -B tests/registered_nights.py whirlpool "$M51" "$out/m51.fit" "$cli"
node tests/night_ranges.mjs whirlpool "$M51" "$out/m51.fit" build/site/engine.wasm shift "$out/m51.csv"
node tests/night_browser.cjs whirlpool "$M51" "$cli" "$out/m51.fit" chrome desktop shift "$out/m51.csv"
node tests/night_browser.cjs whirlpool "$M51" "$cli" "$out/m51.fit" webkit phone shift "$out/m51.csv"
```

The integer displacement was zero throughout. SciPy and NumPy reproduced 18,776,064 of 18,776,064 linear RGB samples from the original lights using the reported maps. The 1,733-byte CSV had SHA-256 `f46463c499929f622d4b5d4836dfe8b5c9f424a6c6b8611db171171cf68693e7` and the master `cafcc8027dfba06663726010511f06820753a8072f57f453fa5d9e0c7b445db9`. Wasm used 252,116,992 bytes of linear memory. Both editors let the observer inspect each conflict, exclude, undo and exclude again. They preserved the pin and zoom, wrote a 4,980-byte session, relinked in reverse order and produced the exact report and master after cancellation. A first automation expected an actionable Review button on the already selected error. It is intentionally hidden in that case. The tests now check its visibility before inspecting its label.

| One local run | Arrow p95 | Cancel | Retry |
| --- | ---: | ---: | ---: |
| Desktop Chrome 158 | 5.38 ms | 37.64 ms | 26.975 s |
| WebKit 27.2 phone emulation | Touch | 40.61 ms | 17.889 s |

Other checks ran concurrently. These are recovery observations. No hardware phone, astrometric, comparative speed, color or noise advantage is established.
