# Track a moving object through a gap

## Field plan fixed before retrieving pixels

Use the [Las Cumbres Observatory public science archive](https://archive.lco.global/) and its [search filters](https://lco.global/documentation/archive-documentation/). The [fixed inventory](apophis-plan.json) contains the four 15 March 2021 Apophis requests with at least 15 w-band images in the first 100 EXPOSE results for Apophis at reduction level 91. Selection uses only archive metadata. SHA-256 `b0138bed068ae6824a6210814af4e187661b74884d397b7f9a4b165d2f50fc41`. Credit the LCO network, observers and reduction pipeline. Preserve each archive checksum. Do not redistribute exposures, temporary URLs or personal information.

| Split | Request | Site | Camera | Frames | Baseline |
| --- | ---: | --- | --- | ---: | --- |
| Development | 2417311 | Siding Spring | kb88 | 28 | 10:09:04.305–10:24:42.268 UTC |
| Validation | 2417312 | Haleakalā | kb82 | 15 | 10:08:55.661–10:16:52.235 UTC |
| Validation | 2417313 | Haleakalā | kb27 | 15 | 10:08:43.441–10:16:33.256 UTC |
| Validation | 2417314 | Siding Spring | kb24 | 15 | 10:09:01.117–10:17:13.042 UTC |

All four groups follow the same object on one date with overlapping intervals. Keep the 45 validation images unopened during development. These are separate cameras with some common sky and weather. Further dates and targets are required for generalization. Test all primary frames. A failed download, lost calibration support, ambiguous identification or missing frame stays in the denominator. This trial uses pipeline-reduced input. The full raw-to-result comparison remains separate.

## User outcome and tests

A photographer can register a moving target after omitting a bad exposure or pausing acquisition. Preserve the existing pixels-per-included-light setting for regular sequences. Add a separate UTC rate in pixels per minute using exposure midpoints. Never silently reinterpret existing lists. The first included light fixes the origin. Report missing, ambiguous or unusable timing, keep the current edit, and allow correction, cancellation, retry, verified session replay and export. Use the same Blood calculation for CLI, Mac and browser. Mark or type positions on two frames, keep masks and preview stretch separate from scientific measurements, and check the visible prediction.

1. Establish a failure with skipped frames and unequal exposures across midnight. Include month, year and leap-day boundaries, fractional seconds, separate clock cards, bad clocks, non-UTC scales, ambiguous exposure duration, duplicate timestamps, a lost target and a changed restart input. Check ordinal mode byte for byte. Require exact native and Wasm FITS agreement for deterministic tests and ≤10⁻⁶ pixel error against independent time interpolation on the synthetic tracks.
2. On each real camera evaluate the complete track and a fixed gap case omitting the middle third. Keep the first floor(N/3) and last floor(N/3) lights. Do not substitute individual exposures. Compare the same endpoints using ordinal motion and elapsed-time motion, with and without local refinement. Require correct object identity, all included positions accounted for, ≤0.5 pixel held-out positional RMS per camera and no unreported swaps. Exclude both manual endpoints from the accuracy statistic. Use an independent [JPL Horizons topocentric ephemeris](https://ssd-api.jpl.nasa.gov/doc/horizons.html), header WCS when reliable and independent image centroids. Quantify registration, timing and centroid uncertainties. Separate sky motion, tracking by the mount, terrestrial parallax and pointing drift.
3. Exercise the matched [Siril comet workflow](https://siril.org/tutorials/comet/) or record exactly which components are scriptable. Siril 1.4.6 command help here lists register, seqapplyreg and seqpsf. A sequence with externally supplied transforms must be labeled as such. It cannot certify the native GUI workflow. Repeat the matched portions five times per validation sequence with identical crops and inputs, report failures and manual steps, peak RSS, storage, wall time, RMS and p95 motion error, width, flux, sky and SNR. Check unregistered means separately. Preserve the [release criteria](verification.md) and do not infer an end-to-end advantage from a partial comparison.

Next retrieve only the development request, check archive hashes and detector products, identify the object independently and predeclare the exact reference estimator and tolerance before downloading any validation exposure. Record all externally prepared inputs.

## First development exposure and extension versions

The original kb88 frame 38847798, SHA-256 `b21b1143caa21361e62dd66bbe87982cc0d056f07061f99e5cc43fb477671123`, failed explicit SCI selection on `46611055`. The image extensions in this product have EXTVER 1. The 2024 standards omit that keyword. Under the [FITS standard](https://fits.gsfc.nasa.gov/standard40/fits_standard40aa-le.pdf#page=21) both describe version 1. Only a single version-1 instance of each named extension is supported, in the original order. Text values, duplicate version cards and alternative versions are refused, including on an unselected extension. Ordinary conversion continues to reject multiple images.

The independent test checked all 6,236,268 samples of each image against Astropy. All were exact, including SCI −6976.201 to 77703.48 and BPM 0 to 3. Geometry, WCS, date, limits and exposure survived. The archived bytes matched the inventory MD5. **The observation still fails internal integrity checks.** Astropy and Blood Moon agreed on failed CHECKSUM and DATASUM in SCI and missing checks in BPM and ERR. Keep this failure visible when using this observation for diagnostics.

| Output | SHA-256 |
| --- | --- |
| SCI | `d0c1239ec3a2d9c27aefe993ac48928f385f3051ffdeb45f97ac172b37c6bdde` |
| BPM | `ab92c45833e2ee3fcb6e0afe88e2099ae8e2e47bf9024735601bc2292fa6259d` |
| ERR | `b284f73ee7888db29a00d7c999529c6db0ab447101611854f2c86e5ad04e5d5e` |

The offscreen Mac tests at 760 × 590 and 1170 × 800 matched those outputs after cancellation, changed input, retry and reopen. Paint p95 12.68 and 13.51 ms, maximum 42.98 and 37.68 ms. Cancel took 1.86 and 2.56 ms. The two desktop Chrome and four phone WebKit layouts passed with the same original, a bad file, retry, checksum messages, no cancelled download and no change to the open image. The ordinary and explicitly versioned generated observations returned identical FITS bytes. All four earlier standard reports still matched their frozen CSVs.

For the first frame run these commands from the checkout with Python 3.11+, NumPy, SciPy, Astropy, Playwright and a built site. Set `bin` to the absolute path of the CLI. Keep generated files in a new scratch directory outside the repository. The last line should return nonzero with the two recorded embedded failures after all three exact comparisons.

```sh
work=$(mktemp -d)
python3 tests/apophis.py "$work/raw" "$work/first" --first --fetch
file=coj0m405-kb88-20210315-0103-e91.fits.fz
python3 tests/planes.py "$bin" --keep "$work/generated"
for key in SCI BPM ERR
do
  "$bin" plane "$work/raw/$file" "$key" "$work/generated/real-$key.fit"
done
python3 tests/planes_ui.py "$bin" "$work/native" --source "$work/raw/$file"
node tests/planes.cjs "$work/generated" "$work/web" "$work/raw" "$file"
python3 tests/apophis_images.py "$bin" "$work/raw" "$work/first/receipts.json" "$work/audit" --first
```

Omit `--first` on both Python archive steps and use fresh output directories for the full development group. Never count an exact decoding test as a tracking accuracy result.

### Full development decode

The first full run on `88433e0` stopped on exposure 38847870 at zero-based (148,1344) and (1672,1754). The separately rounded scale and offset gave float32 bit patterns `371e47ba` and `bdb331a0`. Independent decimal multiply-add, rounded first to binary64 and then binary32, gave `371e47b9` and `bdb3319f` as did Astropy on Apple silicon. The difference reached 7.45 × 10⁻⁹. Recover the dithered sample with `std.f64.fma`. Preserve the integer detector path. The original implementation also failed a generated cancellation case, returning zero for −1.752509 × 10⁻¹⁶.

On [all 28 frames](apophis-development.json), 523,846,512 decoded samples matched Astropy exactly with the corrected build. All 84 native [FITS hashes and check states](apophis-development-audit.json) matched the browser engine. **56 embedded checks failed** on the 28 science images. All 56 mask and error images lack complete checks. No failed check was repaired. All headers report WCSERR 0. This needs an independent positional check. All 36 planes of the 12 B/V observations still matched their reference reader and the 12 reports matched their prior hashes. Preserve the failures in both sets.

The corrected build passed 342 Blood tests, checking, lint, `make mac-test` and `make web-test`. Repeat the generated tests above, selecting exposure 38847870 in place of the first frame for the native and browser tests. The generated case checks 52 scaled samples with 120-digit decimal arithmetic. The full-frame browser test ran both Chrome and WebKit. Offscreen Mac at 760 and 1170 points matched all three exports, including after cancellation and retry. Highest paint p95 was 13.53 ms and cancel took at most 2.58 ms. These timings measure image extraction only.

```sh
python3 tests/apophis.py "$work/raw" "$work/development" --fetch
python3 tests/apophis_images.py "$bin" "$work/raw" "$work/development/receipts.json" "$work/all"
# The image audit above records 56 failed checks and returns nonzero.
node tests/apophis_wasm.mjs "$work/raw"
```

Next verify the elapsed-time model on a generated sequence spanning midnight. Establish an independent positional reference on kb88. Keep all other cameras unopened.

### UTC motion through gaps

Local 107, after `6fb85d3`. The [generated test](../tests/timed.py) spans 29 February to 1 March. Midpoints are 0, 20, 90 and 150 s from the first exposure, with different durations and split and combined time cards. The first run rejected the new option. With equal increments between endpoints the peak at the reference pixel fell from 123.5 to 65.9607086. The original ordinal output still has SHA-256 `4e1e4a1bd89b0af36da8985ae3ce768526b46ee172b38ca99efc5cd8f3490cf1`. The elapsed mean recovered 123.5 and matched the reference interior exactly, also after omission and with centroid refinement. A nonzero bias between lights was subtracted without advancing the clock.

Native CLI, in-memory and range-based Wasm produced identical FITS. Timing tests also cover 2000, 2100, the 2016 UTC insertion, nanosecond fractions and an independent fractional displacement within 10⁻⁶ pixel. The first tiled attempt lost the clock when discarding unrelated metadata. Retain only timing cards on the timed path. The validator rejects duplicate or conflicting clocks, absent or invalid exposure, bad scale, reversed and repeated midpoints. Reusing the checkpoint with changed units or input failed. Unchanged retry matched the prior output. A lost peak stopped the job without publishing a master.

Mac and web offer a separate UTC rate and preserve the existing per-light rate while switching. A non-first pin did not reorder the timed job. The native test cancelled after pausing, preserved the previous image and retried. Chrome and WebKit selected the endpoints by click or tap, saved a verified session, reopened it with reversed file selection and matched the CLI session and exported master. A bad UTC scale led to the correct source row. Exclusion, undo and retry passed with the gapped master. CSS originally serialized the last marker as (65.000032,55.000032). Preserve both input percentages as custom properties. Test at 10⁻⁶ detector pixel before layout and within half a CSS pixel after layout.

For the matched renders the changed area was confined to Setup at 1170 × 800 and 760 × 590 on Mac and desktop web, and in WebKit at 390 × 844, 844 × 390, 320 × 568 and 568 × 320. Offscreen Mac and emulated phones only. The Mac render harness set the same alignment, coordinates, rate and panel on a temporary copy. Neither the review canvas nor the photo controls changed. Physical devices and spoken accessibility remain open.

The local integrated `make mac-test web-test` ran 345 tests. The fractional test brought `make test` to 346 with checking and zero lint findings. Packaged executable SHA-256 `5b2821ee93707532a266b8e43f4b4e09b7381b13aeea26e8b206ec24e35a131b`. Run from the checkout after building. Set `bin` to the packaged executable and use fresh output directories.

```sh
python3 tests/timed.py "$bin" --keep "$work/timing"
node tests/timed.mjs "$work/timing"
node tests/timed.cjs "$bin" "$work/timing" "$work/screens"
```

**Development field failure.** On the 28 kb88 SCI images and the prescribed gap of 18 retained images, use detector marks (1130,217) and (1125,219) over 937.963 s. Both constant-rate modes completed. Both refined modes stopped on each run. The new timed error identifies light 9. In its 25 × 25 search patch the brightest pixel at (1129,216) is 7.86 robust sky deviations above background. A second pixel at (1128,221) has 87% of the excess, triggering the 75% ambiguity guard. Smoothing at σ 1.6 produced one maximum above one original sky deviation. This is diagnostic only. Next test an estimator that distinguishes extended single peaks from two stars and independently verifies the track. Preserve ordinal output, the failed field result and the 0.5-pixel limit.

### Independent positions before opening the other cameras

Local 108 on `39fba83`. The [reference script](../tests/apophis_positions.py) uses the locked raw files only. It never reads a tracker position or output. Credit NASA/JPL [Horizons](https://ssd.jpl.nasa.gov/horizons/manual.html), ESA/Gaia/DPAC and CDS [VizieR I/355](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=I/355/gaiadr3). Python 3.12.8 with NumPy 2.5.5, SciPy 1.18.1 and Astropy 8.0.3. Reproduce in a new directory. Omit `--fetch` with a populated cache. The reference request sends only public observatory coordinates and public midtimes for asteroid 99942, plus a separate catalogue cone. No image upload. Store the cache outside the checkout. Compare numeric table hashes and orbit in the [receipt](apophis-development-positions.json). A revised orbit requires a new comparison.

```sh
python3 tests/apophis_positions.py "$work/raw" "$work" "$work/positions" --fetch
```

1. Use the UTC exposure midpoint and the site's geodetic longitude, latitude and recorded height. Compare astrometric ICRF positions from the observer and Earth center at the same epochs. Check returned coordinates and times within 0.2 ms. Treat height as an approximation to ellipsoidal height. Telescope shutter delay and clock calibration are unknown. This precision describes query rounding only. Require a combined three-sigma ephemeris uncertainty ≤0.1 arcsec.
2. Use each SCI header's TAN solution at zero-based FITS indices. Fit at most 24 isolated G 12–15.5 control stars with Gaia DR3 proper motions from epoch 2016, RUWE <1.4, |parallax| <10 mas, and position and motion errors ≤1 mas or mas/year. The 4,008-source cone reaches G <18.5. Unmodeled stellar parallax is bounded by the cut on the reported value. Require ≥12 controls above SNR 12, quadratic design condition ≤100, prediction weight norm ≤1 and stellar leave-one-out radial RMS ≤0.5 pixel with no star over 1 pixel. The target never contributes to the correction. Use the correction only to test identity.
3. Fit a two-dimensional elliptical Gaussian and a sloping background with soft-L1 loss on a 21 × 21 patch. Use ERR and unmasked BPM pixels, require a clean central 5 × 5 and at least 400 good samples below the linearity and saturation limits. Reject bounded or singular fits. Require target amplitude SNR ≥8, formal radial error ≤0.4 pixel, ordinary reduced chi-square ≤3, width 0.6–1.7 times the median control width, no positive six-sigma matched residual at radii 4–9 pixels, no catalogue star within 12 pixels of the prediction and identification within 1.5 pixels of the corrected ephemeris. Synthetic negative controls cover a second source, nonlinear core, mask and edge. Unknown sources below the catalogue limit and correlated noise remain risks.
4. For every camera, both full and gapped, round only the two independent endpoint centroids to the nearest detector pixel. Use identical marks for each method. Score the actual source offsets from light one against fitted positions relative to light one. Exclude both marks from RMS, retain the first fit's shared uncertainty and report absolute centroid differences separately for methods that measure them. Fail a swap or a missing measurement. Do not remove difficult frames, recenter the errors, subtract estimated variance or use the independent positions as corrections. Require the original ≤0.5 pixel gate per camera and subset.

**Development measurements.** The offline repeat matched the numeric receipt exactly. All 28 objects and 672 of 672 controls passed. At 0.57035 arcsec/pixel median, the geocenter differed by 41.81–43.59 arcsec from Siding Spring. In first-frame coordinates the target moved (−56.681, −61.687) pixels. Changing pointing and plate geometry contributed (+51.543, +64.252). Measured detector displacement was (−4.725, +2.277) over 937.963 s. These data do not establish the mount's commanded rate.

Stellar RMS using headers alone ranged from 0.439 to 1.460 pixels, despite all headers reporting success. Leave-one-out RMS ranged from 0.108 to 0.262 pixels. The target matched the corrected ephemeris at 0.439 pixel RMS, maximum 0.693. Using only headers gave 0.429 pixel RMS for this target. Target FWHM was 5.39–6.44 pixels, amplitude SNR 14.35–19.04 and formal radial error 0.179–0.247 pixel. The nearest catalogue star was 46.36 pixels away or farther. The fitted uncertainty is conditional on the noise model and excludes orbit, timing and plate systematics. These are identification results. The actual registration gate remains open.

### Check the offsets used for each light

Local 109 on `0281081`. The CLI initially refused the motion option on `registration`. The web engine did too, and the Mac report rejected moving-target mode. The motion CSV now uses the stack's own registration reference and offsets. Keep the assigned unit and the actual sequence order. Require one row per included light, no row for the masters and empty position cells when the first mark is absent. Test the reference even if the user pins the last light.

The synthetic [UTC tests](../tests/timed.py) above cover raw and corrected reports in all four modes. All eight CSVs matched the native CLI byte for byte in memory and through range reads in WebAssembly. A lost peak or invalid clock left no partial CSV on standard output. Mac memory-host checks cancelled both reports after light two, retried and checked changes of unit, rate and mark before publication. Chrome and touch WebKit exported the same file after marking the target. An initial browser test tried to export from Frames. A second test clicked before a resize settled. Select Setup and let layout finish before measuring the image.

Matched renders at 1170 × 800 and 760 × 590 on Mac and Chrome, plus 390 × 844, 844 × 390, 320 × 568 and 568 × 320 on WebKit showed changes confined to Setup. All touch tests used emulation. Native renders were offscreen. The user-facing [guide](../docs/command-line.md#motion-report) describes the coordinate and sign conventions. Local `make mac-test web-test` passed 347 tests, checking, lint, packaging, relocation, CLI round trip, native renders, both WebAssembly builds and the worker. Packaged executable SHA-256 `7b5bfe25fcff5c5a5ca038644666cd25d3120f9666fcacd72c701f217e8d7a8a`.

[Measured development baseline](apophis-motion-baseline.json) using the two rounded marks and the editor's five-place ordinal rate. The [driver](../tests/apophis_motion.py) checks steps and predicted positions independently, recovers the displacement from measured positions and keeps the errors from the actual applied offsets. Absolute errors over 1.5 pixels trigger identity review. The return status checks refined UTC in both subsets. Each alternative retains its own score and pass flag. A procedural comparison is not an overall acceptance claim.

| kb88 method | Full RMS / p95 in px | Gap RMS / p95 in px |
| --- | ---: | ---: |
| Constant per light | 0.850555 / 1.136686 | 0.865611 / 1.380060 |
| Refined per light | Lost at 9 | Lost at 9 |
| Constant per minute | 0.849525 / 1.134003 | 0.845892 / 1.285947 |
| Refined per minute | Lost at 9 | Lost at 9 |

```sh
python3 tests/apophis_motion.py "$bin" "$work/all" "$work/positions" "$work/motion"
```

The baseline exits nonzero. No method passed. The field failures, invalid embedded checksums and unmet distribution requirements remain open. Next protect native raw reports against same-size input changes, then test broad sources without changing ordinal stacking.

### Windowed UTC measurements on the development camera

Local 111 after `05a5cd4`. The [synthetic test](../tests/motion_profiles.py) requires centroid RMS ≤0.25 pixel, first-relative displacement RMS ≤0.4 pixel and each error <0.75 pixel in two 32-light series. Also require no accepted negative control, gradient bias <0.15 pixel, gradient RMS <0.25 pixel, independent mean within one float32 rounding step at every pixel, and exact restart and Wasm FITS. On the old build, a close pair and a streak were accepted, and the broad series stopped on light 30. The first windowed implementation passed 29 negatives but accepted a four-pixel defect and three flat cores added during review. It also reached the 24-update limit on real light 27. The measured center step in a separate reproduction was 1.007 × 10⁻⁸ pixel at that point. Keep the 10⁻⁸ tolerance, allow 48 updates and reject flat peaks before subtracting the sky slope.

Use [windowed centers](NOTES.md#utc-target-position) for marked UTC only. The Mac preview and stack agree on a noisy single peak that still triggers ordinal refusal. The first test run with the new implementation passed 349 tests, with one lint advisory. After marking the moment accumulator copyable, `make mac-test web-test` repeated with 349 passes, zero lint, and the packaging, relocation, renders, linked and unlinked engines and worker checks. Native SHA-256 `189ffe5b47a4c3fe9ea17299f7e0510eba6cd88b10a79069fb996651325b128c`.

| Test input | Centroid RMS, px | Displacement RMS, px | Largest displacement error, px | Mean pixels identical to SciPy / total |
| --- | ---: | ---: | ---: | ---: |
| Synthetic narrow | 0.04098 | 0.05276 | 0.09556 | 14,334 / 14,336 |
| Synthetic broad | 0.14525 | 0.15103 | 0.38696 | 14,332 / 14,336 |

All six differing values were one float32 step from SciPy using the exported offsets. Both noise-plus-slope series passed, with bias 0.01916 and 0.02252 pixel. All 35 negative controls failed as intended. The [Wasm comparison](../tests/motion_profiles.mjs) matched both synthetic CSVs and both means byte for byte in both memory and range execution. It also tested six negative cases as reports and stacks. Reusing an old marked UTC checkpoint failed without changing it. Old constant UTC and refined ordinal checkpoints matched a fresh calculation. Chrome and touch WebKit repeated the synthetic marks, motion report, relink, export and reopen tests.

| kb88 [development result](apophis-motion-development.json) | Measured / included | Scored | RMS, px | p95, px | Maximum, px | Mean error X, Y, px |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full, refined UTC | 28 / 28 | 26 | 0.155090 | 0.254980 | 0.383345 | −0.01170, −0.10601 |
| Gap, refined UTC | 18 / 18 | 16 | 0.175231 | 0.289278 | 0.383345 | −0.00170, −0.11992 |

The first centroid differed by 0.04016 pixel and the last by 0.31701. No absolute centroid differed by more than 0.408 pixel. The nominal uncertainties on the independent displacements were 0.269–0.318 pixel and share the first measurement. The algorithms use the same photons. A small difference does not establish that either has that absolute accuracy. The Y bias, single-night dependence and invalid embedded checksums remain limitations. The [other methods](apophis-motion-baseline.json) still miss the threshold or fail on light 9. Native and Wasm range reports agreed on every row and refusal in the eight trials.

```sh
python3 tests/motion_profiles.py "$bin" --keep "$work/profiles" --prior "$previous_bin"
python3 tests/apophis_motion.py "$bin" "$work/all" "$work/positions" "$work/motion-new"
node tests/motion_profiles.mjs "$work/profiles" "$work/all" "$work/motion-new"
```

Use local `05a5cd4` for the optional prior build. Next exercise the real end-to-end stack, compare Siril on the same files, freeze all measurement procedures and verify a clean build before opening any validation pixels.

### Field review, cancel and retry

Local 112, before checking other cameras. In the 28-light kb88 run, a long X rate filled the field, hiding Y. Cancelling registration produced an unrelated preview warning. The synthetic missing-target report exposed an internal ordinal. Check [controls](editor-controls.md#moving-target-rates--local-112) and [report recovery](web-ux.md#retry-a-motion-report--local-112). The fix retains the exact rate and first mark. After cancelling, the selected light must remain visible and retryable within 500 ms. Require no transfer off the loopback origin, unchanged source digests and byte-identical motion report and exported FITS. Use the same CLI invocation as [the motion audit](../tests/apophis_motion.py) with `stack mean` in place of `registration`.

```sh
# Use a new directory for the two CLI means. Keep their names kb88-full.fit
# and kb88-gap.fit. Each case uses the ids in motion.json, in order.
mkdir "$work/field-shots"
for case_name in kb88-full kb88-gap; do
  for engine in chrome webkit; do
    node tests/apophis_browser.cjs "$work/all" "$work/motion-new" "$work/means" "$case_name" "$engine" "$work/field-shots"
  done
done
```

| Browser and case | Review, ms | Report, ms | Cancel, ms | Retry to master, ms |
| --- | ---: | ---: | ---: | ---: |
| Chrome, full | 1828 | 1566 | 42.70 | 3325 |
| Touch WebKit, full | 1816 | 1459 | 39.02 | 2815 |
| Chrome, gap | 1326 | 944 | 37.39 | 2321 |
| Touch WebKit, gap | 1318 | 937 | 39.10 | 1817 |

Single local runs including event dispatch, not latency distributions. The first Chrome run overlapped a short synthetic browser test. The browser loaded all 28 or 18 unmodified science planes, checked the report, cancelled at registration, switched viewport, retried and downloaded the unedited master. The test reopens that file in a new editor state. The original acquisition and calibrated raw files are separate tests. WebKit exercised phone layouts through emulation. No physical phone result.

Native SHA-256 `addae7f1e3050d140472fcf5dbb5d5283c1299513e785dad4ee3fcf8289f8974` after `b3735df`. Integrated `make mac-test web-test` passed 350 cases, zero lint, packaging, relocation, CLI round trip, native renders, both WebAssembly builds and worker checks. Repeated both synthetic profiles, 35 negative controls, UTC and ordinal restart, relink, memory, range and eight real CSV comparisons including the expected refusals. Unmodified full FITS SHA-256 `e4c8226a265ebba18dfaf7eca497f564b22e2543c86f7660bcbb970ef2461e2f`, gapped `835dfff1f327efdecfd2d91eec41839ccfb7ded61a82ea09759810e5df201897`. The earlier and new CLI executables agreed. Known limitations include the embedded checksums and the bias above.

After revising the browser guide, the local web suite and the same four flows passed again. Cancellation ranged from 36.53 to 43.45 ms. Each downloaded CSV and FITS matched the new executable. Next compare raw signed means with Siril and record its input scaling explicitly.

### Recreate every science sample from the report

Local 113 after `cc6db27`. Compare the signed mean to a separate SciPy implementation using the exported offsets. Require every sample within one float32 rounding step, including partial coverage. Apply order-one interpolation with a constant NaN outside the image, round each light to float32, count finite samples, sum in float64 and round the mean once. Require the exact status for a refusal and no partial FITS. Preserve the existing CLI outputs.

The nine-decimal CSV failed on both kb88 cases. The new report uses round-tripping numbers for every motion column and preserves the nine-place representation where exact. This changes neither the transformation nor the stack. [The independent comparison](../tests/apophis_means.py) checks the source hashes, camera lists, CSV, command status, FITS type and all pixels. The regression also exercises 10⁻¹² pixel per light and a non-terminating fraction with and without a bias.

| Case | Previous exact | Previous >1 step | Largest difference, steps | Now exact | Negative samples | Lights per pixel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | 6,207,585 | 12 | 105 | 6,236,268 | 1,285 | 1–28 |
| Gap | 6,208,549 | 26 | 57 | 6,236,268 | 1,372 | 1–18 |

```sh
python3 tests/apophis_motion.py "$bin" "$work/all" "$work/positions" "$work/precise"
python3 tests/apophis_means.py "$bin" "$work/all" "$work/precise" "$work/means-precise"
```

Packaged CLI SHA-256 `1fa9aa8fc071c48a77de2ecd097b135618f9357c8373b08619a585978230e9b5`. The [master hashes](#field-review-cancel-and-retry) were unchanged. Integrated Mac and web suites passed 351 tests, zero lint, packaging, relocation, renders, both WebAssembly builds and worker checks. Native and both Wasm paths matched all synthetic CSVs, including calibrated and uncalibrated tiny shifts. The range engine repeated all eight kb88 cases. Chrome and touch WebKit repeated the two field cases each, with exact CSV and FITS and cancellation in 38.13–45.26 ms.

The first offscreen compact Mac run passed cancellation, retry, CSV and every pixel after reopening. Its FITS digest differed. A repeat isolated an additional HISTORY card describing generic export choices. Preserve both the failure and the original metadata in the next check. No validation pixels opened.

### Save and reopen the same master

Local 114 after `19db045`. Mac Save master now uses the stack writer on the original integrated frame. It keeps existing header records and bypasses the photo export step. The [regression](editor-controls.md#save-the-integrated-file--local-114) reproduced the extra history entry before the fix. Keep ordinary export settings, history and original-file protection.

The [driver](../tests/apophis_mac.py) builds an [offscreen Mac scene](../tests/apophis_mac.blood.in) with real worker, files and publication. Only the save-panel replies are simulated. Select light two, pin light three, retain detail view and centre, mark the target and use UTC. Inject P and Escape while a report is in flight, then immediately retry. Do the same for registration. Preserve the previous image and review state. Cancel Save master, retry with incompatible photo preferences, reopen the result and compare the entire CSV and FITS to the executable. Require p95 paint, submission and save below 100 ms and cancel and worker stop below 500 ms. Check every source digest at entry and exit.

```sh
python3 tests/apophis_mac.py "$bin" "$work/all" "$work/precise" "$work/means-precise" "$work/mac"
```

| Run | Paint p95, ms | Slower cancel, ms | Worker stopped, ms | Save, ms | Peak RSS, bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 28, compact | 2.407 | 13.306 | 17.743 | 16.949 | 208,977,920 |
| 28, default | 4.052 | 13.447 | 18.440 | 21.739 | 217,989,120 |
| 18, compact | 2.946 | 10.487 | 15.477 | 10.145 | 208,617,472 |
| 18, default | 3.338 | 13.114 | 18.114 | 23.902 | 216,825,856 |

Single integrated runs per layout. Save includes the simulated cancellation. Timings omit user deliberation and do not establish native panel accessibility. The controls compare file content as well as pixels. All four outputs had the matching [full or gap hash](#field-review-cancel-and-retry), including after reopening. Local Chrome and emulated touch WebKit repeated both cases with cancellation in 36.85–43.00 ms. All 12,472,536 samples still matched the independent calculation.

Packaged executable SHA-256 `a4a10aaef9944ec1d33d597483242b6332a1ecf37117c6e3cdfa4b84cea10b06`. Integrated suites passed 352 tests, zero lint, packaging, relocation, both headless renders, Wasm, worker and prior tracking cases. macOS logged a sandbox extension warning on the relocated copy before writing both verified renders. This is a local ad hoc bundle, with distribution and clean-install checks outstanding.

### Matching Siril · development protocol

Keep kb82, kb27 and kb24 unopened. Develop the runner on manufactured sources and kb88. Test both a signed mean without alignment and a moving-target mean. Limit the comparison to the scriptable portion of [Siril 1.4.6](https://siril.readthedocs.io/en/stable/Commands.html). Its [comet workflow](https://siril.org/tutorials/comet/) has additional GUI steps. A single `seqpsf` invocation did not emit every position. Instead run PSF per light within a 25 × 25 box at the common two-mark prediction. Test X and Y axis conventions independently. Require a centroid per light. Use only these measurements for an externally prepared Siril shift sequence, followed by linear resampling and mean with no normalization or rejection. Label manual and external assistance explicitly. Never insert the independent fit or Blood Moon shifts into that sequence. Use direct `stack mean` on the same unaltered inputs in Blood Moon.

Check both position sets with the [existing procedure](#independent-positions-before-opening-the-other-cameras) and the frozen 0.5-pixel limit. Retain all failed attempts. Compare the signed means and their range, including zeros and negatives, to an independent implementation before comparing sky noise. A four-image pilot loaded by Siril scaled the original samples by 1/65535. Multiplication by 65535 restored the first resampled image within 0.001 input unit. The input and resampled files had negative samples but the mean had none. Test this conversion on known inputs. Record clipping separately. Measure aperture flux, width, scatter in empty apertures, sky uniformity and uncertainty. Keep all steps and measurement settings fixed before opening the other cameras.

On validation, time at least five repetitions per camera, case and application, alternating order with the same cache policy. Include script creation and external coordination in elapsed time. Report individual engine peak RSS separately from driver overhead, generated file sizes, latency and input hashes. Compare only matched stages. A difference in output scaling, an unresolved identity, a lost image, failed accuracy or unmeasured interaction blocks a superiority claim.

### Matched development results · local 115

CPU benchmark of Blood Moon 0.4.13 build 59 at `3b95dfd` and Siril 1.4.6 on this Apple silicon Mac. Both apps used their normal CPU scheduling. No other task benchmark ran at the same time. Neither interface was operated manually. This measures a headless stack after the two marks have been chosen. It excludes acquisition, calibration, solving, display and download. A scriptable Siril workflow using external coordinates is a separate comparison from operating the comet GUI.

**Reproduction.** Run [the controls](../tests/apophis_controls.py) and [the driver](../tests/apophis_bench.py) after the [mean test](#recreate-every-science-sample-from-the-report). Use the same CLI for the reports, means and benchmark. [Field metrics](../tests/apophis_quality.py) use NumPy, Astropy and SciPy. Every output directory must be new.

```sh
python3 tests/apophis_controls.py "$bin" "$siril"
python3 tests/apophis_bench.py "$bin" "$siril" "$work/all" "$work/positions" "$work/precise" "$work/means-precise" "$work/comparison" --repeat 5
```

- In each case use all included lights from the inventory. Create fresh read-only copies and hash them immediately before timing, with no extra warm-up. Verify their hashes after each operation. Reverse the order of the four reductions on even trials. Record five attempts per reduction, including startup, any script generation, the orchestration between processes and saving the master. Exclude fixture copies, subsequent independent calculations and file verification. Report the larger engine peak RSS of the two serial processes using macOS `time -l`. The Python harness is outside that measurement. Count logical generated bytes after exit, excluding input copies and driver logs. This is retained workspace size, not a measure of peak temporary space.
- Both tools receive two common rounded positions and the same rate. There is one timed Blood Moon command. The assisted Siril track uses one script with a load, a 25 × 25 box and a PSF measurement for each light, then a second script with `seqapplyreg` and `stack`. External code predicts box centres from the headers, reads Siril’s 0.01-pixel positions, subtracts 0.5 from X and converts Y to height − 0.5 − Y, then writes the opposite X and positive Y displacements into an R0 shift sequence. Five synthetic subpixel sources checked both axes and every registered centroid to within 0.05 pixel. For unregistered means both apps use one invocation. Two input marks were supplied programmatically. No trial estimates human step count or accessibility.
- Keep the original signed input. For Siril registration check the conversion by 65,535 and keep clipped output in the record. On the direct unregistered signed mean a single gain did not describe all the rows. The number of samples exactly equal to one changed with CPU parallelism in a diagnostic run. Do not compare sky or flux for that arm. For a second matched control, precondition both tools' files with the same float32 `(SCI + 32768) / 262144`, reject any endpoint outside (0,1), and invert the affine transform in float64 after stacking. Report the input rounding and the effect on the independent stack. The controls supplement the signed experiment.
- Check every mean against independent order-one interpolation with the **method's own** transforms. The one-float32-step criterion tests agreement with this sampler. Other interpolation implementations can differ. Keep the full-coverage and partial-coverage counts. A difference alone does not establish an incorrect transformation. Measure positional RMS and p95 on non-endpoints against the independent reference, with a separate absolute identity check.
- Compare each tracked result with the independently shifted mean. Fit an elliptical Gaussian with a tilted sky to a 21 × 21 patch. Report equal-area FWHM. Integrate a radius-nine aperture on an 8 × 8 subpixel grid, subtracting median sky at radii 13–18. Measure sky level and aperture scatter on the same 1,228 positions, 64 pixels apart, at least 128 from the frame edge and 64 from the target. Report the p95 minus p05 sky level. Use 1.4826 × MAD of the sky aperture sums for a correlation-sensitive sky-only SNR. The 5th–95th percentiles over 512 fixed-seed resamples condition on the measured flux. They omit source shot noise, spatial dependence and systematics. Faint field sources contribute to the scatter. Keep the 1% flux and 2% width comparisons, all failures, and each individual timing. The w band alone cannot validate color.

[Raw timing and quality record](apophis-development-comparison.json), SHA-256 `92003cae7dd95ce7cbf6adc589e8ec039c1cc6c39919ccedfb1e04dba881c507`. All 80 timed reductions completed and every arm repeated the same pixels. FITS headers from the external tool can change between runs. Times below are medians with full ranges. Memory and generated bytes are medians of the five runs in decimal MB. The 28-light inputs totalled 699,148,800 bytes, the 18-light inputs 449,452,800 bytes.

| Input | Method | Time, s | Peak RSS, MB | Generated MB | RMS / p95, px | FWHM, px | Flux | Sky span | Sky SNR |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 28 | Blood Moon mean | 0.493 (0.485–0.512) | 18.9 | 24.9 | — | 6.153 | 4668 | 2.552 | 48.24 |
| 28 | Siril mean | 0.177 (0.170–0.181) | 753.2 | 25.0 | — | Scale unresolved | — | — | — |
| 28 | Blood Moon UTC | 1.228 (1.217–1.233) | 38.2 | 24.9 | 0.155 / 0.255 | 5.984 | 4731 | 2.219 | 55.57 |
| 28 | Assisted Siril | 1.562 (1.479–1.676) | 1411.3 | 724.1 | 0.097 / 0.175 | 6.002 | 4741 | 2.237 | 54.67 |
| 18 | Blood Moon mean | 0.332 (0.329–0.333) | 18.9 | 24.9 | — | 6.306 | 4735 | 2.469 | 42.79 |
| 18 | Siril mean | 0.152 (0.143–0.166) | 502.9 | 25.0 | — | Scale unresolved | — | — | — |
| 18 | Blood Moon UTC | 0.816 (0.812–0.820) | 38.2 | 24.9 | 0.175 / 0.289 | 5.961 | 4859 | 2.097 | 48.52 |
| 18 | Assisted Siril | 1.048 (1.039–1.113) | 1160.9 | 474.4 | 0.109 / 0.201 | 5.992 | 4862 | 2.087 | 49.55 |

The independently shifted averages had FWHM 6.005 and 5.995, aperture flux 4738 and 4876 and sky SNR 55.15 and 49.32. The 28 unstacked apertures had mean 4713 with sample standard error 77, which does not account for trends. The 28-light tracking SNR intervals were 52.15–58.62 and 52.02–58.95. The 18-light intervals were 45.72–51.83 and 46.40–52.24. They overlap. Do not rank noise rejection by these values.

Both preconditioned means were pixel-identical for each case. Preparation took 0.855 and 0.522 s and introduced at most 0.00390625 input unit of rounding. On this representation Siril mean was faster at 0.177 and 0.145 s versus 0.496 and 0.332 s. The corresponding tracked medians were 1.530 and 1.038 s for assisted Siril, 1.250 and 0.821 s for Blood Moon. Assisted Siril RMS changed to 0.137 and 0.142 pixel. Blood Moon stayed at 0.155 and 0.175. The signed, tracked Siril results contained no negatives. The two scaled controls retained negative values after unit restoration. Sampling differences remain. All compared tracked apertures passed 1% relative flux and 2% width checks. The independent ephemeris and centroid uncertainties, one object and checksum limitations still apply.

Blood Moon used less engine memory and disk and completed the assisted comparison's tracking task faster. Siril located this object closer to the independent reference in both representations. Both methods have lower errors than the 0.5-pixel ceiling on the development camera. This is not a validation or GUI result. Next reduce the residual bias using manufactured asymmetric profiles and maintain all negative controls. Preserve the existing development record and freeze the downstream procedure before retrieving other cameras.


### Compact elliptical sources · local 116

**Failure and change.** The previous estimator missed the prescribed 0.15-pixel displacement bound on simulated Moffat wings. It also missed both kb88 development goals and the 0.05-pixel axis bias goal. On a noiseless rotated source on an inclined sky its squared error was 1.8954 × 10⁻⁶ against a 10⁻⁸ limit. Only after the existing peak, isolation, significance, moment and search-radius checks pass, [refine the center](NOTES.md#moving-target-times) by at most half a pixel. Fit an elliptical Gaussian with a tilted baseline and robust residual weighting. Keep the accepted measurement when confidence is inadequate. A 32-step trial gave 0.0965 and 0.1185 px, missing the gap goal. A separate diagnostic found three windows needed 33–38 updates. The final cap is 64 with the same tolerance. Constant and per-light paths are unchanged. Existing marked UTC checkpoints refuse safely and require a new destination.

The [synthetic test](../tests/elliptic_motion.py) adds two series of 64 exposures, varying orientation, sky slope, signal level and shape with a time gap and positive outliers on alternate frames. Major-axis Gaussian-equivalent σ runs from 1.7 to 2.95 pixels. Minor-to-major ratio is 0.72 to 0.93. Every metric below is in pixels. Both marks are excluded from displacement RMS. Centroid results include every light. The bias column gives the magnitude of the mean centroid error.

| Profile | Method | Centroid RMS | Max | Bias | Displacement RMS |
| --- | --- | ---: | ---: | ---: | ---: |
| Gaussian | Window | 0.078399 | 0.201155 | 0.008009 | 0.104105 |
| Gaussian | Refined | 0.063447 | 0.189610 | 0.008032 | 0.065181 |
| Moffat β 3.5 | Window | 0.081756 | 0.185475 | 0.005290 | 0.200013 |
| Moffat β 3.5 | Refined | 0.060232 | 0.142926 | 0.005458 | 0.107727 |
| Both | Required | ≤0.09 | ≤0.24 | ≤0.025 | ≤0.15 |

The earlier narrow test worsened slightly, from 0.05276 to 0.05380 px displacement RMS, within its gate. The broad test reached 0.15056. All 35 negative cases still refused. Native CSVs and means for both new series matched range Wasm. On **kb88 development** the two marked UTC runs achieved 0.045989 and 0.048616 displacement RMS against ≤0.10 and ≤0.11. The respective p95 errors were 0.074474 and 0.077523. Mean errors (−0.01925, −0.02569) and (−0.01534, −0.02894) stayed inside ±0.05. Constant drift still failed and per-light refinement still refused light nine. The independent Python estimator uses error weights and masks, a different loss, fitting procedure and patch, but both estimators use elliptical Gaussians and **the same photons**. Agreement does not establish absolute astrometry or orbit accuracy.

All 12,472,536 samples matched independent resampling exactly. Full and gapped masters retained 1,283 and 1,386 negatives. Their SHA-256 values were `4890ccf7c360928c7c58fdea2ff30bc4211eec2e71bd2423c9a8b548ff083b95` and `cae6cc8f8819d08dd336ea368308ed83ea9b3c64a4f92969e768a9bda36eb27c`. Four offscreen Mac exercises and four local Chrome / touch WebKit exercises repeated report, cancellation, retry, save and reopen with identical outputs. Worst Mac paint p95 4.184 ms, cancellation 14.043 ms and worker stop 19.049 ms. Browser cancellation 36.56–39.74 ms. The integrated suites passed 354 tests, zero lint, packaging, relocation, renders, both WebAssembly builds and worker checks. All 84 original Wasm planes and embedded check states matched the earlier native audit. Its integrity failures stand.

```sh
python3 tests/motion_profiles.py "$bin" --keep "$work/profiles" --prior "$previous"
python3 tests/elliptic_motion.py "$bin" --keep "$work/elliptic" --development "$work/precise"
node tests/motion_profiles.mjs "$work/profiles" "$work/all" "$work/precise" "$work/elliptic"
```

Use a prior CLI from `3b95dfd` and new scratch directories. Regenerate the development report, means and UI checks with the candidate CLI before comparing engines.

### Repeated comparison and validation lock

[Development results](apophis-profile-comparison.json), SHA-256 `d842640a3239e423de055596837b4fa6d28e7e4c1cce3da27f170a34c8d6864c`. Same hardware, methods and Siril version as [local 115](#matched-development-results--local-115). Packaged CLI SHA-256 `2ed18d79fa5d5915e9fb50317e390c7fed0ca375d00b29494227f5af75a71783`. All 80 reductions completed and repeated their pixels. Below are signed science inputs with five trials each. Report median and range, median engine peak RSS and retained logical storage in decimal MB.

| Lights | Method | Time, s | Peak RSS, MB | Generated MB | RMS / p95, px | FWHM, px | Flux | Sky span | Sky SNR |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 28 | Blood Moon mean | 0.490 (0.486–0.505) | 19.0 | 24.9 | — | 6.153 | 4668 | 2.552 | 48.24 |
| 28 | Siril mean | 0.175 (0.173–0.185) | 753.2 | 25.0 | — | Scale unresolved | — | — | — |
| 28 | Blood Moon UTC | 1.241 (1.209–1.260) | 38.4 | 24.9 | 0.046 / 0.074 | 5.998 | 4754 | 2.229 | 55.15 |
| 28 | Assisted Siril | 1.510 (1.408–1.697) | 1411.4 | 724.1 | 0.097 / 0.175 | 6.002 | 4741 | 2.237 | 54.67 |
| 18 | Blood Moon mean | 0.333 (0.331–0.335) | 19.0 | 24.9 | — | 6.306 | 4735 | 2.469 | 42.79 |
| 18 | Siril mean | 0.144 (0.139–0.147) | 502.9 | 25.0 | — | Scale unresolved | — | — | — |
| 18 | Blood Moon UTC | 0.823 (0.821–0.837) | 39.4 | 24.9 | 0.049 / 0.078 | 5.985 | 4872 | 2.092 | 48.54 |
| 18 | Assisted Siril | 1.049 (1.018–1.095) | 1160.6 | 474.4 | 0.109 / 0.201 | 5.992 | 4862 | 2.087 | 49.55 |

Tracked intervals for sky SNR overlap in each camera subset. Preconditioned input preparation took 0.832 and 0.521 s. Both unregistered means then matched the reference. Siril finished the means in 0.173 and 0.148 s versus 0.497 and 0.332 s for Blood Moon. Assisted tracking took 1.496 and 1.045 s with 0.137 and 0.142 pixel RMS versus 1.264 and 0.826 s with 0.046 and 0.049 pixel RMS for Blood Moon. All eight tracking configurations met the 1% flux and 2% width bounds. The unresolved signed-mean scale, negative clipping in signed Siril tracking and differences from the order-one sampler remain. The development result favors this estimator for displacement on these lights. It does not settle another night, an independent object or the full GUI workflow.

**Lock before download.** Build this revision in a new checkout and repeat the integrated suites and development controls. Record the exact executable before retrieving any of the 45 validation images. Use it throughout. Keep the [reference rules](#independent-positions-before-opening-the-other-cameras), [matched reductions](#matching-siril--development-protocol), inputs and order unchanged. Require all six camera/subset combinations. Include failures, skips and reference gaps in the denominator. A failed embedded check stays an integrity failure even with matching archive and plane hashes. Check all 135 planes with the independent decoder and Wasm. Run the independent positions twice, including offline replay. Run all four motion methods, use the same two marks, test ≤0.5 pixel displacement RMS separately on 13 full and eight gap non-endpoint positions per camera. Keep the 1% flux, 2% width, signed range, repeatability and one-rounding-step criteria. Repeat each timed arm five times on signed and preconditioned inputs. Exercise report, cancellation, retry, save and reopen on Mac and each browser for every completed master. No retuning on these cameras. A subsequent fix needs new unseen evidence.

```sh
python3 tests/apophis.py "$work/raw" "$work/validation" --split validation --fetch
receipts="$work/validation/receipts.json"
planes="$work/planes"
positions="$work/positions-val"
motion="$work/motion-val"
means="$work/means-val"
python3 tests/apophis_images.py "$bin" "$work/raw" "$receipts" "$planes" --split validation
node tests/apophis_wasm.mjs "$work/raw" validation "$planes/audit.json" "$receipts"
python3 tests/apophis_positions.py "$work/raw" "$work" "$positions" --split validation --receipts "$receipts" --fetch
python3 tests/apophis_positions.py "$work/raw" "$work" "$work/replay" --split validation --receipts "$receipts"
cmp "$positions/positions.json" "$work/replay/positions.json"
python3 tests/apophis_motion.py "$bin" "$planes" "$positions" "$motion" --split validation
node tests/motion_profiles.mjs "$work/profiles" "$planes" "$motion" "$work/elliptic"
python3 tests/apophis_means.py "$bin" "$planes" "$motion" "$means" --split validation
python3 tests/apophis_mac.py "$bin" "$planes" "$motion" "$means" "$work/mac-val" --split validation
python3 tests/apophis_bench.py "$bin" "$siril" "$planes" "$positions" "$motion" "$means" "$work/bench-val" --repeat 5 --split validation
```

Run each step separately. Investigate any nonzero status and retain the record. Use [the browser driver](../tests/apophis_browser.cjs) with `"$planes" "$motion" "$means" "$case" "$engine" "$work/screens-val"` for each completed case. Use `kb82-full`, `kb82-gap` and the same suffixes for kb27 and kb24 with `chrome` and `webkit`. Missing masters count as failures.

### Clean local build and freeze

Frozen revision `81292a4854d9d0c8667e9479e062595ff74944c5`. The first independent build gave `90469e3a66b97d0eb4cc47209ae4f7d730db3c47f554f6d4781a55fe65707078`, which failed byte identity. Like the [standards build](standards.md), identical program instructions, data and dynamic bindings accompanied two interchangeable addresses for libobjc's message send. Checked one general stub and all 434 differing Objective-C stubs. Two further links gave the same first variant and then exactly the preselected `2ed18d79fa5d5915e9fb50317e390c7fed0ca375d00b29494227f5af75a71783`. Repeated the native suite, development tests, Mac runs, browsers, comparator controls and exact report and master checks using that final artifact before the first validation download. Kept the first result and its failed comparison. Verification used local Git metadata, two browser engines and 48 route and viewport combinations. Both panels launched separately from the installed bundle. The CLI outside the checkout rejected repeated times and collisions, then matched the original CSV and reopened both saved means. macOS still reported a sandbox-extension warning for a relocated ad hoc copy. No signing or distribution gate is closed.

## Held-out cameras · 29 December 2026

**Input integrity failed.** The 45 [downloads](apophis-validation.json) total 634,852,800 bytes. Each matched its preselected LCO archive digest. In every science extension both CHECKSUM and DATASUM failed. Masks and uncertainty planes had neither verified. See all 90 [failures and individual plane hashes](apophis-validation-audit.json). The cause is unresolved. Preserve the warnings and use these results for diagnosis only. A matching archive download cannot certify the original observations.

Used the frozen local 116 executable above and the same revision's worker. The audit exited 1 after saving the failures. Against Astropy all 135 planes matched sample for sample, including the unsigned masks. Numeric observations, clocks, filter and astrometric cards tested on SCI survived. The second extraction failed safely at each existing output. Wasm reproduced the CLI's extracted files and checksum states for all 841,896,180 samples. No input changed.

### Independent positions

The online and offline runs gave byte-identical [metrics](apophis-validation-positions.json) and full per-frame fits (SHA-256 `57379dc78c50f677646f324b6322540f0fb8f138fb1c11a128e94739069fec1a`). JPL #220, combined reported three-sigma uncertainty at most 0.022 arcsec. All 45 targets passed the independent identification checks. The rejected three stellar fits stayed in the count. The table gives pixel units for positional errors.

| Camera | Accepted controls | Header RMS, maximum frame | Leave-one-out RMS, maximum frame | Target vs corrected ephemeris, RMS / maximum | Target formal radial error, range | Minimum amplitude SNR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| kb82 | 360/360 | 1.885 | 0.135 | 0.123 / 0.198 | 0.047–0.083 | 22.51 |
| kb27 | 357/360 | 0.733 | 0.148 | 0.224 / 0.324 | 0.063–0.101 | 15.75 |
| kb24 | 360/360 | 1.530 | 0.158 | 0.143 / 0.281 | 0.078–0.128 | 20.58 |

Every header reported success, yet some uncorrected fields exceeded a pixel of stellar RMS. The local plate fits identify the object. Registration is scored against the independent detector centroids. Keep the shared first measurement, clock, PSF and noise-model uncertainty in view. Full and gapped trials reuse data and all three cameras follow the same object on the same night.

### Held-out motion and saved pixels

[All 24 reports](apophis-validation-motion.json) had 15 rows for full trials and ten for the gapped subsets. Each used the same two marks for all four methods. Compare the RMS on 13 or eight independent interior positions in pixels. The two constant columns give per-frame and per-minute predictions without refinement. The two refined columns use the local target measurement. The last two columns separate source offsets relative to the reference from the actual fitted positions.

| Camera / subset | Constant frame | Refined frame | Constant UTC | Refined UTC | UTC offset p95 / max | UTC centroid RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| kb82 full | 0.809 | 0.109 | 0.809 | 0.036 | 0.051 / 0.057 | 0.023 |
| kb82 gap | 0.723 | 0.100 | 0.723 | 0.035 | 0.051 / 0.057 | 0.027 |
| kb27 full | 1.086 | 0.244 | 1.086 | 0.112 | 0.136 / 0.141 | 0.033 |
| kb27 gap | 1.245 | 0.241 | 1.254 | 0.119 | 0.137 / 0.141 | 0.025 |
| kb24 full | 0.475 | 0.143 | 0.475 | 0.022 | 0.035 / 0.044 | 0.025 |
| kb24 gap | 0.561 | 0.110 | 0.561 | 0.024 | 0.038 / 0.044 | 0.028 |

Both constant methods missed the 0.5-pixel limit in five of six trials. Both refinements passed six of six. The refined UTC profiles gave the smallest measured RMS in each subset. Two cameras had identical rounded start and end coordinates, while kb27 shifted one whole pixel horizontally between the marks. A 0.131-pixel kb27 reference error enters each subsequent reported displacement. These fields do little to test fast motion across a detector. They support local refinement of a nearly stationary peak. Do not infer the best choice of time convention from this set alone.

The Wasm range worker reproduced all four report variants on all six subsets. The [six signed means](apophis-validation-means.json) agreed exactly with the independent SciPy interpolation and averaging at all 37,417,608 positions, including 8,144 negative values. This separates the resampling check from measurement of the positions, which have their own uncertainty.

### Recovery on the held-out fields

[Local interaction measurements](apophis-validation-ui.json). One run per subset and configuration. Each report and FITS download matched the frozen CLI. All completed the cancellation, retry, save and reopen checks.

- **Mac.** Local offscreen scenes, real worker and disk reads, simulated file panel responses. Maximum paint p95 across six sequences was 2.98 ms at 760 × 590 and 4.84 ms at 1170 × 800. Worst cancel was 15.23 ms and worker stop 20.23 ms. Peak process memory reached 218,988,544 bytes. These runs precede the later source-check changes.
- **Chrome.** 1170 × 800 then 760 × 590. Median time to review 1,058 ms, report 706 ms, cancel 37.92 ms, retry 1,569 ms. Longest cancel 38.97 ms.
- **WebKit with touch emulation.** 390 × 844 then 844 × 390. Median review 1,059 ms, report 791 ms, cancel 38.97 ms, retry 1,563 ms. Longest cancel 46.85 ms. Both browsers returned to the starting size and reopened the downloaded master in a fresh page.

The browser runs overlapped independent local correctness tests. Use the values as response checks, with no speed ranking between engines. No live production deployment, physical phone, VoiceOver session or native file panel is implied.

### Matched held-out reductions

[Full 240-run comparison](apophis-validation-comparison.json), SHA-256 `e653042e4a759a9d53054c1b21e36ccdaaa5b93d7aea55be60499d67e45aac17`. Same [development protocol](#matching-siril--development-protocol), computer, signed and preconditioned inputs, Blood Moon executable and Siril 1.4.6. Five trials per configuration. Alternated tool order. All 240 produced a master and repeated their respective pixels. The 36 individual comparison checks that failed remain in the file. The earliest integrity failures above still apply.

The table uses **Blood Moon / Siril** in each cell. The first pair is elapsed time for an unregistered mean. All remaining columns refer to tracking. Siril tracking used its PSF fits and an external sequence transformation step. Measurements include that step. They do not measure native comet controls. Report median elapsed time, median peak engine memory, median retained generated files in decimal MB, interior registration RMS, fitted width and a sky-aperture SNR estimate. Sky span is the 95th minus 5th percentile of the grid sky measurements. See the JSON for timing ranges, every run, input size, scales, uncertainty and flux.

| Signed input | Mean, s | Tracking, s | Peak, MB | Files, MB | RMS, px | FWHM, px | Sky SNR | Sky span |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| kb82-full | 0.284 / 0.139 | 0.682 / 0.995 | 40.7 / 1085.2 | 24.9 / 399.5 | 0.036 / 0.047 | 3.392 / 3.398 | 52.56 / 52.14 | 1.84 / 1.83 |
| kb82-gap | 0.203 / 0.123 | 0.468 / 0.676 | 40.7 / 533.8 | 24.9 / 274.7 | 0.035 / 0.047 | 3.419 / 3.425 | 45.58 / 46.59 | 1.94 / 1.90 |
| kb27-full | 0.288 / 0.144 | 0.691 / 0.977 | 40.7 / 1085.4 | 24.9 / 399.5 | 0.112 / 0.109 | 3.769 / 3.769 | 60.06 / 60.24 | 2.25 / 2.23 |
| kb27-gap | 0.204 / 0.124 | 0.473 / 0.675 | 40.7 / 533.9 | 24.9 / 274.7 | 0.119 / 0.116 | 3.851 / 3.856 | 50.16 / 50.84 | 2.38 / 2.41 |
| kb24-full | 0.289 / 0.143 | 0.693 / 0.969 | 40.7 / 1085.4 | 24.9 / 399.5 | 0.022 / 0.044 | 4.221 / 4.219 | 53.38 / 54.30 | 1.91 / 1.92 |
| kb24-gap | 0.204 / 0.125 | 0.472 / 0.676 | 40.7 / 509.2 | 24.9 / 274.7 | 0.024 / 0.032 | 4.216 / 4.218 | 46.98 / 47.49 | 2.04 / 1.99 |

**Accuracy and cost.** Median tracked time was 28.5–31.5% lower for Blood Moon here. Both tracked methods met 0.5-pixel RMS, 1% flux and 2% width bounds. Largest absolute flux and width errors against the independent stack were 0.401% and 0.558% for Blood Moon and 0.292% and 0.560% for assisted Siril (rounded up). On the two signed kb27 subsets Siril had the smaller registration RMS by about 0.003 pixel. The differences are small relative to uncertainty in the reference positions. Sky SNR estimates for Blood Moon were lower in five of six signed trials, by up to 2.2%. The bootstrap intervals overlapped on all six. This evidence does not establish a general SNR or photometric advantage.

**Sampling.** Siril finished all unregistered means faster. Its signed mean scale is unresolved, so do not compare flux for those outputs. The assisted signed tracks lost 8,038 negative samples relative to the signed reference using their own transforms. Their samples also differed from order-one interpolation. A difference from this particular sampler alone is not proof of inferior image quality. All Blood Moon arms met the sampler and signed-range checks.

**Preconditioned control.** The added input preparation took 0.293–0.447 s per series. Maximum input rounding was 0.0078125 in original units. The two unregistered means now both met the sample checks, with Siril again faster. All tracked configurations again met the displacement, flux and width bounds. The assisted interpolation still differed. Sky SNR intervals overlapped in all six trials.

| Preconditioned input | Mean, s | Tracking, s | Peak, MB | Files, MB | RMS, px | FWHM, px | Sky SNR | Sky span |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| kb82-full | 0.295 / 0.142 | 0.686 / 1.058 | 40.7 / 1085.4 | 24.9 / 399.5 | 0.036 / 0.069 | 3.392 / 3.404 | 52.58 / 52.16 | 1.84 / 1.87 |
| kb82-gap | 0.205 / 0.127 | 0.470 / 0.643 | 40.7 / 534.1 | 24.9 / 274.7 | 0.035 / 0.047 | 3.419 / 3.429 | 45.62 / 45.23 | 1.94 / 1.91 |
| kb27-full | 0.292 / 0.144 | 0.694 / 0.964 | 40.7 / 1085.4 | 24.9 / 399.5 | 0.112 / 0.168 | 3.769 / 3.773 | 60.04 / 60.68 | 2.24 / 2.23 |
| kb27-gap | 0.203 / 0.129 | 0.473 / 0.632 | 40.7 / 533.9 | 24.9 / 274.7 | 0.119 / 0.189 | 3.851 / 3.845 | 50.41 / 49.70 | 2.38 / 2.41 |
| kb24-full | 0.290 / 0.138 | 0.692 / 0.979 | 40.7 / 1085.1 | 24.9 / 399.5 | 0.021 / 0.096 | 4.221 / 4.233 | 53.53 / 54.46 | 1.91 / 1.89 |
| kb24-gap | 0.205 / 0.126 | 0.472 / 0.639 | 40.7 / 534.1 | 24.9 / 274.7 | 0.024 / 0.100 | 4.216 / 4.229 | 46.97 / 47.10 | 2.04 / 2.02 |

**Next independent test.** Freeze new inputs before opening any more target pixels. Require good embedded integrity evidence and a second date with substantial detector motion. Include an unassisted workflow and repeat the signed-range control. Preserve this failure record and keep all target choices independent of validation residuals.
