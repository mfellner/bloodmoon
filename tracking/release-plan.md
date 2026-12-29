# Delivery and acceptance through 1.0.0

Use the [frozen register](v1-acceptance.md) to track the 131 requirements. Test local iterations together and follow the [release checklist](../docs/releasing.md) at a publication checkpoint. The targets here group acceptance evidence independently of the preview version number. Follow the [roadmap](roadmap.md) and [editor scenarios](web-ux.md). Each release needs a passing native and web build, a small numerical fixture, failure recovery, a signed local Mac build and a checked Pages deployment. Keep original images read-only. Distinguish a session manifest, an edit recipe and a rendered master.

| Target | Mac and CLI | Browser | Acceptance |
| --- | --- | --- | --- |
| 0.4.0 | Import a directory, persist selection, group exposures, reopen histories | Select local files, relink a portable session, restore settings | Reordered files resolve correctly. Changed, missing or ambiguous files leave current work intact. Recover an interrupted edit. |
| 0.4.1 | Measure sharpness, background, star count and shape, display a filmstrip | Select the same frame through a quality plot | Known synthetic stars, blank skies, outliers, exclusions and reference choice |
| 0.4.2 | Classify and match lights, darks, bias and flats, build masters | Review roles and calibration before stacking | Compare calibrated pixels, reject bad flats and mismatched geometry |
| 0.4.3 | Resumable jobs, cancellation and progress | Cancellable previews and mobile interaction | Cancel during each phase, verify no partial file replaces an original |
| 0.5 | Shared alignment, residuals, normalization, weighting, rejection and drizzle | Same choices within explicit memory bounds | Dithered and rotated fields, fractional offsets and border coverage |
| 0.6 | Solve and preserve WCS, annotate catalogs and calibrate photometry | Coordinates, overlays and aperture report | Known sky positions including RA wrap, flux standards and invalidated geometry |
| 0.7 | Masks, separated layers, adaptive denoising and PSF controls | Same reversible operations | Recombine layers, compare residual noise and star flux |
| 0.8 | Bounded disk-backed sequences and GPU profiling | Bound live allocations and provide fallback guidance | Repeatable peak memory and float error on large data |
| 0.9 | Batch scripts, conversions and benchmark runner | Portable recipes and fixture replay | Run identical inputs in native and Wasm, reject unsupported scripts explicitly |
| 1.0.0 | Signed release and reproducible Siril comparison | Published compatibility matrix and verified mobile experience | Complete DSLR, mono narrowband and moving-object datasets. Record SNR, FWHM, sky, color, photometric error, residuals, time, storage, crash recovery and manual actions. |

Only mark a milestone complete when the evidence covers the whole row. A synthetic fixture can test a change without qualifying the release. Track real-device and accessibility checks separately from emulation.

## Evidence for 0.4.0 and later milestones

See the [real M13 field comparison](m13.md) for a repeatable five-exposure test, measured offsets, timings and a one-pixel difference with Siril.

- The CLI calibration allocation check ran `calibrate LLLLLLLLLLLD mean` with 12 copies of a float FITS conversion of the Orion sample. Moving buffers into role groups and streaming calibrated means decreased peak RSS from 694,845,440 to 300,941,312 bytes in one run. The same-image dark deliberately yields zero. Nonzero tests cover interleaved roles, order and matched reference positions.

- Installed Mac integration selected one of three lights at a 2.5 px FWHM limit, undid the filter and matched two M42 frames to produce a 96 × 96 mono stack. Native keystroke simulation did not reliably enter the numeric field. Pasting worked. Headless rendering leaves recent files unchanged.
- The alignment CSV matched byte for byte between Chromium and the CLI for a 90° rotation of a 96 × 96 synthetic field. It recovered three stars and zero RMS at six decimals. A four-star fixture with a quarter-pixel offset returned 0.25 px with integer shift and 0.00 px with centroid refinement. These inlier residuals do not independently validate geometric accuracy.

- Applying a 2.5 px FWHM ceiling to three synthetic FITS exposures in Chromium retained one and Undo filters restored all three. Native coverage includes unknown shapes, earlier manual exclusions, calibration roles and a displaced reference.
- Mac filmstrip review shows five neighbors in wide windows. In Chromium, selecting the second FWHM bar changed the selected frame from 2.35 to 2.83 pixels. Negative sky and unavailable shape data have distinct tests.

- The native stack job test pauses after 131,072 of 160,000 samples, ignores a selection change, cancels and verifies original pixels, then restarts and resumes. Jobs also check modification times after reading. Pause state is memory-only. Build 21 also checks interruption between blocks of rows in memory.

- On Apple silicon, median integration of 12 copies of a float32 RGB FITS conversion of `assets/orion.jpg` fell from 261,554,176 to 53,116,928 bytes maximum resident memory (0.15 s to 0.12 s, one warm run with `/usr/bin/time -l`). Output was byte-identical. Native tests force 16-sample tiles across channel boundaries. Web tests compare eight FITS reducers against decoded PPM and reject truncated data. A Chromium sigma export on three 96 × 96 FITS files matched the CLI. This does not cover alignment, calibrated stacks or out-of-core output.

- Portable `.bmedits` files retain up to 64 undo and redo states, independently of `.bmoon` stack selection. Native and browser tests restore a middle revision and reject mismatched inputs or file-based steps. The input check uses dimensions and a rolling checksum of float samples. It is not proof of authenticity. Explicitly enable Auto-save edits for one local recovery slot. A fresh editor test restored +1.25 EV and undid to zero in Chromium. A MemFs restart recovered a rotation, undid it and erased the slot. Neither saves pixels or resumes an interrupted integration.

- Catalog photometry at radius 4 on a solved three-star field produced a byte-identical CSV in Chromium and the CLI. Two standards at 11.00 and 11.02 and an equal-flux unknown returned 11.01 with a reference RMS of 0.01. The viewer marked all three positions. Tests cover invalid identifiers and a 10× flux ratio. This does not establish accuracy on real standards.

- Constant drift registration restored a peak of 100 from four moving impulses whose unregistered peak was 25. A 96 × 96 three-frame translated field produced byte-identical downloaded Chromium and CLI FITS masters. This assumes evenly spaced sources and known motion in the input grid.

- On synthetic FITS with three Gaussian stars, Match group kept the two M42 exposures and excluded M45. Best reference selected the sharper M42 exposure at 2.35 pixels. Matching uses the DATE-OBS calendar date without a local observing-night offset. The ranking is a heuristic based on square root of count, eccentricity and major-axis width.

Run `make app web-test` and then `SIRIL_CLI=/path/to/siril-cli node web/compare.mjs` to repeat the offline reference checks. The harness generates all fixtures in a temporary directory with an isolated Siril configuration. The following comparisons used Blood 0.0.25, Siril 1.4.6 and Apple silicon.

| Input and operation | Native vs Siril maximum absolute error | Native vs Wasm |
| --- | ---: | ---: |
| 16 × 16 RGB pattern, each mirror, 180° rotation, crop | 0 | 0 |
| Same pattern, 2 × 2 average binning | 5.96 × 10⁻⁸ | 0 |
| Four 64 × 64 frames each of synthetic RGB, mono and moving signal, unregistered mean | 0 | 0 |

The moving fixture averages a shifting signal. It tests neither moving-object registration nor a real comet workflow. These checks do not qualify the 1.0 release.

- The unaligned CLI mean of twelve copies of the 1280 × 1280 Orion RGB sample dropped from 268,992,512 to 72,187,904 bytes of maximum resident memory on Apple silicon. The input command was `/usr/bin/time -l bloodmoon stack mean output.fit` followed by the same input path twelve times. The FITS files compared byte for byte with `cmp`. This measures one process, not GPU speed or browser memory. GPU validation remains open.

- The native and Wasm tests reconstruct a synthetic field from complementary detail layers. A uniform field stayed constant after three Gaussian deconvolution iterations. Chromium restored RGB when undoing a star mask. Test nebula contamination and real noise before quantitative use.

- The three-star manual TAN fixture crosses 360° RA. At (8.25, 8) the CLI gave 359.99083333°, 0°. Astropy read the same position and passed strict FITS verification. The browser displayed 359.9908°, 0°. Automatic identification, online catalogs, distorted fields and independent photometric standards remain open.

- Fractional shift testing recovered 0.25 px from asymmetric stars. Chromium and the CLI produced a 64 × 64 RGB drizzle from 32 × 32 exposures. Subpixel translation, median sky normalization, noise weighting and rejection maps are available. Rotation and uniform scale now use inverse-mapped polygon footprints. A rotated square with direction vector (0.64, 0.48) covered 2.56 output pixels within 10⁻¹⁰ in a unit test. Distortion correction and comparisons across real fields remain open.

- Session manifests restore stack choices in both apps. The live WebKit test restored 2 of 3 frames after adding them in reverse. Session files omit pixels and editing histories.
- A 32 × 32 RGB pair with alternating values (12,22) and (14,24) divided by 255 matched Siril 1.4.6 using `stack seq rej 0 0 -nonorm` for all 3,072 float samples. Siril sum normalized the output while Blood Moon sum retained physical units.
- With a constant dark of 2 and a flat alternating 1 and 3, CLI and Chromium masters both gave (22,14) divided by 255. Unknown shape metrics remain unavailable. Filename suggestions require review. Matching by sensor metadata, multi-night groups, recovery and resumable jobs remain open.

## Guided identification check

An independent Astropy TAN fixture at RA 359.999°, Dec 23.5° with CD rows (-0.0004, 0.0003) and (0.0003, 0.0004) produced seven matches in the Mac CLI and Chromium. On the 160 × 160 synthetic image, Astropy read the exported solution and located a withheld eighth star to 0.000030 pixels. A symmetric five-star pattern was rejected. Real catalog validation remains open.

## Estimating the point-spread function

The circular profile estimator measured 2.9786 px on the eight-star Astropy fixture with Gaussian variance 1.6 px² (expected 2.97864). The initial implementation returned 2.1419 on the Orion JPEG, where the processing history is unknown. All five M13 frames and their field-correlated mean failed the isolated-star check. Do not rely on automatic PSF fitting on crowded or noisy data. The Mac and browser pipelines support an explicit width for these cases. Build 25 fits the background jointly and reported 2.2478 on the same JPEG. The [Feder star comparison](feder.md#check-automatic-stellar-width) documents independent on-sky fits and selection bias.

## DNG input check

Independent tifffile fixtures used 80 × 60 uint16 samples in five-row strips, BGGR, both byte orders and both direct and preview-plus-SubIFD layouts. Astropy confirmed all 4,800 sample values and BAYERPAT for each of the four FITS outputs. Chromium opened the big-endian SubIFD, selected the file pattern, produced RGB and undid to the mosaic. Native tests reject invalid compression streams, truncated data and oversized fixtures. The [Library of Congress TIFF tag reference](https://www.loc.gov/preservation/digital/formats/content/tiff_tags.shtml) documents the directory fields.

Build 23 also reads packed 10-, 12- and 14-bit rows and padded tiles. Unit tests cover an odd width with nonzero padding bits and truncated data at all three depths. For a camera check, use the CC0 originals from [raw.pixls.us](https://raw.pixls.us/) by repository ID, verify the SHA-256 digest and run `bloodmoon process camera.dng mosaic.fit`. Compare the full FITS array without flipping or active-area cropping against rawpy's LibRaw `raw_image` and tifffile's raw CFA page with imagecodecs. Every sample matched both readers. The Pentax export from Chromium matched the native FITS byte for byte. The other two exceed the browser's 12 MP per-frame limit.

| ID and camera | Storage | Shape and pattern | SHA-256 |
| --- | --- | --- | --- |
| 2768 Pentax K10D | 12-bit strip, big endian | 3936 × 2624 RGGB | `e7ea961edfea725ad2753f261d20da5e6addd5d641e5bcbc373999710f27941f` |
| 4169 Raspberry Pi IMX477 | 12-bit tile, little endian | 4056 × 3040 BGGR | `57be25b3d1dc98a84a3e79ffb2486b06d2747d22d16fc6c9baac0262331d34b8` |
| 1564 Lumia 950 XL | 10-bit strip, little endian | 4992 × 3744 GRBG | `b941427cea25c3e3b6136f143adfc514fede9854e5ab3f84a8ebacc95c4f1731` |

Build 24 adds [lossless JPEG per ITU T.81 Annex H](https://www.w3.org/Graphics/JPEG/itu-t81.pdf#page=136). Three more CC0 negatives from [raw.pixls.us](https://raw.pixls.us/) matched every LibRaw sample. For an independent check, decode the SOF3 blocks with imagecodecs, reshape each to its sensor tile dimensions, assemble in row-major order and apply tag 50712 to the decoded codes when present. Both Blackmagic cameras encode two sensor rows per JPEG row and use a 4,096-entry table. The Pentax strip uses two interleaved components. These fixtures cover individual files, not a complete night of calibrated DSLR imaging.

| ID and camera | Storage | Shape and pattern | SHA-256 |
| --- | --- | --- | --- |
| 873 Pentax K-5 II | 14-bit strip | 4992 × 3284 BGGR | `aa41f0d9ab8d3e21e468b4c61d4d1ddae6a4fbe37f629b78159246cbb94dd56b` |
| 2433 Blackmagic Pocket Cinema Camera | 12-bit tiles | 1952 × 1112 GBRG | `0ce97c657f9f1084cc25f313854bd1d1d8579a76f6b6bde2d2f19b5bceede4c4` |
| 7316 Blackmagic Micro Cinema Camera | 12-bit tiles | 1952 × 1104 GBRG | `7d359fe7cecd38ce6f791d945ab973735fd161740bac3b5843d92fb556ef7047` |

### Translated stacks

The [M13 replay](m13.md#aligned-fits-tiles) now includes aligned sigma in both runtimes, restart from a saved tile and a paired memory comparison. Translations read row windows after fitting the transforms. Registration still needs a reference and one decoded light, and output stays resident. Rotation, calibration and drizzle need separate memory tests.

### Per-date calibration

Astropy fixture with three constant float lights (10, 33, 12) from dates A, B, A and two raw darks (19, 2) from dates B, A. Subtracting per date then averaging all three gives 32/3. Checked every pixel with NumPy and matched the entire downloaded FITS to the CLI. Verified the date-specific MAD warning blocks integration. Also test invalid calendar days, missing masters, orphan masters and session recall. Physical observing nights spanning midnight remain a separate validation case.

The native window was exercised using an isolated bundle identifier. Scan, Match across nights, Separate masters by FITS date and MAD showed the missing-count warning for March 1. Selecting Mean and retrying produced 10.6667 with zero scatter. The public iPhone WebKit emulation matched the CLI FITS byte for byte. The Mac job test repeats this path with a checkpoint. See the [prealigned calibration memory test](m13.md#prealigned-calibration-memory-check) for recovery evidence.

### Local standard colors

Generate five 160 × 160 Gaussian stars with Astropy TAN positions spanning RA zero. Scale the red plane by 0.5 and blue by 1.6. Supply four expected flux ratios, tripling the fourth red ratio to simulate an incorrect standard. Mac CLI and WebKit agreed on every FITS byte. The phone layout displayed three accepted stars with red gain 2 and blue gain 0.625. The fifth star, omitted from fitting, recovered R/G 1.25 and B/G 0.875. NumPy verified unchanged green samples and both corrected planes. This verifies the arithmetic and outlier check. Standards observed through known filters are still needed.

## Siril pixel math

The offline comparison runner uses a 16 × 16 RGB float32 pattern and Siril 1.4.6 set32bits. Native, Wasm and Siril matched exactly for fmul 1.25, offset −655, threshlo 10000 and threshhi 50000. A second 11 × 7 mono ramp from −0.2 to 1.2 checked clipping and both signs of offset. In iPhone WebKit, loading the four commands as one .ssf exposed four editable steps and the processed master matched CLI bytes. The importer continues to reject unknown commands, paths and unsupported options.

## Noise checks

Test a 1024 × 768 synthetic RGB frame with NumPy default_rng(108), independent Gaussian noise σ 2, 4 and 8, a linear background, a Gaussian star and bright spikes every thirtieth row and column intersection. The second-difference estimates were 2.004, 4.021 and 8.048 over 65,536 differences per plane. At (518,375) with radius 6, NumPy reproduced the net flux, sky σ, sky contribution to flux error and ratio within 1e−10 relative on each plane. iPhone WebKit displayed 70.0978 on green and retained the measurement across a screen stretch. See also the [moving target caveat](moving-target.md#sky-contribution-to-aperture-error).

## Mac accessibility pass

Build 19 exposes named toolbar buttons, frame and adjustment checkboxes, and selected states for registration choices and thumbnails. In a separate test copy with the [Feder crops](feder.md), the Mac accessibility tree reported frame 2 changing from checked to unchecked, its preview changed to excluded, and activating that preview kept it excluded. Switching from Translation to No alignment moved the selected state. All seven icon controls in Develop reported names. Check spoken feedback with VoiceOver separately, including the image canvas, keyboard zoom and focus order.

## Distorted sky coordinates

Use the [Astropy SIP test header](https://github.com/astropy/astropy/blob/main/astropy/wcs/tests/data/sip.fits) on a 256 × 256 float image. Set the 25 centers to the Cartesian product of x = 16.2, 70.3, 127, 185.11, 239.005 and y = 16.3, 85.88, 127, 167, 241.7. Add a Gaussian at each with height 500 and variance 1.6. Use Astropy `WCS.all_pix2world` at origin zero, assign every standard magnitude 12 and measure at radius 4.

Ignoring distortion displaced the predicted positions by up to 1.4032 pixels. The Mac CLI's maximum per-axis sky difference was below 3 × 10⁻¹⁴ degrees. Inverting the catalog recovered all 25 detector positions within 10⁻⁹ pixels. Chromium and the deployed iPhone-sized WebKit editor downloaded the same 25 measurements as the CLI across all ten numeric columns. The display caps annotations at 24. This checks an existing solution on synthetic stars. It leaves fitting new distortion coefficients and on-sky accuracy open. See [Astropy on inconsistent headers](https://docs.astropy.org/en/stable/wcs/note_sip.html) for why the reader requires matching CTYPE and SIP metadata.

## Apple silicon build verification

Run `make mac-test` from the checkout. The [Mac workflow](../.github/workflows/mac.yml) uses the [macOS 26 arm64 runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) and checks the pinned toolchain archive and dependency lock. [Bundle smoke tests](../tests/mac.sh) move a copy to a temporary path with a space, check its ad-hoc signature, architecture, resources and version, stack copies of the Orion sample and compare the FITS payload, try to overwrite the master, export PNG and render both workspaces. This does not install over an existing app. Release signing, notarization, a clean Gatekeeper launch and manual testing with VoiceOver and physical touch devices remain separate checks.

A separate local run unpacked the pinned release archive into a fresh environment and fetched all twelve locked dependencies. Launch originally failed outside the standard installation path because the sample lookup depended on a previously installed copy. Build 27 uses the running bundle's resource directory. Both offscreen workspace renders succeeded at 2340 × 1600 pixels from the relocated app with an empty HOME. macOS logged a sandbox extension warning for the temporary bundle during the offscreen check. The signature check and both renders still passed. Keep the clean-home check in the smoke test.

Build 28 resolves the running executable through macOS before finding Resources. This also covers the installed `~/.local/bin/bloodmoon` symlink, which the earlier bundle lookup treated as a standalone command. The relocated smoke test now checks direct and symlink launches. Separate installed symlink runs from an empty directory with a temporary HOME rendered Light and Process without the sandbox warning.

## Quadratic astrometry

[Field distortion experiments](field-fit.md) cover ideal, noisy and real measurements, two rejected fits against Gaia DR3 and an accepted fit with simulated extra distortion.

## Cross-midnight calibration

Build 29 adds a noon UTC boundary alongside shared masters and calendar dates. Run `blood test` for timestamp validation, Gregorian rollover, missing metadata, unsupported time scales, session relinking and in-memory dark subtraction. For the editor check, prepare five constant 32 × 32 mono FITS frames. Give them the same OBJECT, INSTRUME, GAIN, EXPTIME of 60 and SET-TEMP of −10.

| Role | DATE-OBS | Value | Night |
| --- | --- | ---: | --- |
| Light | 2024-02-29T23:59:59.12 | 10 | Feb 29 |
| Light | 2024-03-01T22:30:12 | 33 | Mar 1 |
| Light | 2024-03-01T01:03:00 | 12 | Feb 29 |
| Dark | 2024-03-02T03:12:34 | 19 | Mar 1 |
| Dark | 2024-03-01T11:59:59Z | 2 | Feb 29 |

In Chromium, select Night, translation and mean. Pin the third light and exclude the first. Save the session and reload. Add the originals in reverse order and restore the list. Selection, night label, pin, exclusion, two-minute duration and settings matched. In a separate WebKit phone layout run include all five and turn alignment off. MAD must warn about too few darks. Select mean darks. All 1,024 samples of the exported FITS matched the CLI with `--masters=median:mean:median:night`, yielding (8 + 14 + 10) / 3. This uses synthetic times. Full-night field validation remains open.

### Build 32 · Reversible matching and split UTC cards

[Real CCD run](holomon.md) · [Acceptance ledger](verification.md). The new test reproduces missing-target selection loss. The second fixture uses the two separate observation cards and refuses non-UTC clocks even after sensor trim. Calibration with next-night masters is a shared-mode arithmetic check only. No full-night interactive or strict calibration gate is closed.


## Local files during startup

The [startup sequence](web-ux.md) failed on build 32 when a quick Stack request lost to the Orion sample. Build 33 disables controls until the editor is initialized, then lets the first explicit Open, drop or Stack request interrupt the sample. Delay the initial engine load and release it after choosing a local file or two lights. Verify the selected document and frame list survive, with no error from an obsolete fetch. A second local read must leave the active job alone. Retest cancellation, reverse relinking, a failed input, Undo, export and reopen after startup. The [evidence ledger](verification.md) separates preview results from release gates.

## Content-checked restart

Run `make mac-test web-test`. The [installed-format regression](../tests/recovery.py) makes two disposable FITS copies of the bundled image. The original implementation reused a stale master after changing a mantissa byte near the end of one exposure and restoring its modification time. A new reduction proves that byte affects the output. Require a nonzero exit, no output, unchanged sources and exact retry after restoring the original. The test also runs against the relocated bundle on CI. The in-memory host stops during validation, reopens a partially saved stack, checks progress and verifies that the old frame stays visible during the final scan.

A second regression replaced a source after the first tile, restored the original after the final check failed, and then recovered mixed tiles. The final check now quarantines that set. A fresh name must work. Truncated tiles, wrong checksums, changed settings, reordering and old manifests must all fail before publication. The manifest uses a bounded input buffer. It binds the ordered file contents and settings. Each tile still carries a checksum for accidental corruption. A checkpoint is local working data. Use one writer and leave all inputs unchanged.

On the [Holomon night](holomon.md), build 34 development code ran the clean 353-light mean in 4.569 s with 39,272,448 bytes peak RSS. Interruption after one tile and restart took 5.955 s for the restart, with 42,467,328 bytes peak RSS and 8,705,827 checkpoint bytes. All 2,174,144 pixels equalled NumPy. Both files had SHA-256 `e3093756c31d99904f0226d4c811212bd23cad31b946625c167441fa4eccc437`. This is a single local trial. It establishes recovery fidelity. A speed comparison still needs matched repeats and latency measurements.

A third test interrupts the process before the final scan. After a successful first tile, replace one source, try a second tile, discard the job and restore the original. The first implementation silently restored a wrong pixel. Require refusal on that read and reuse of only the verified first tile. An equal-length header swap between layout parsing and the first scan must fail before creating a manifest. Scan boundaries must not affect the digest. The decoder checks an in-memory block table built during the initial scan. This guards against accidental changes. Do not have another program edit the originals.

## Review throughput

Use the [whole-night experiment](holomon.md#whole-night-quality-and-review). Require a lower median elapsed time on five alternating pairs, byte-identical CSV, matching selection and reference, and identical green-plane star detection when unrelated red and blue planes change. Compare mono and RGB on the same artificial field. After an automatic preview, the linear FITS download must be unchanged. Record the slowest step with the p95. An offscreen measurement alone leaves the live interaction milestone open.

### Worker startup

Use the [cold launch and retry procedure](web-ux.md#worker-startup-and-recovery) after a change to the engine or browser adapter. Keep the 30-start gate, count hidden restarts as failures, record the runtime and distinguish live deployments from loopback checks. Preserve CLI and native regression checks even for changes confined to the browser.

## Bayer FITS through registration

Use the [Whirlpool comparison](bayer.md). Refuse mixed sensor phases and duplicate metadata, preserve raw masters and verify direct color conversion leaves the WCS intact. Require exact native and Wasm fixture agreement, field error at most one float32 rounding step and identical bytes after checkpoint replay. Repeat on a different camera with dark, bias and flat controls before making a field-color claim.

### Landscape review

Run the [viewport and contact checks](web-ux.md#landscape-review-and-pinch-zoom), then test both orientations on a phone. Require an unobscured selected frame, reference and inclusion state. Verify that pinch, pan and rotation never create an aperture or change an exposure flag. Record any target smaller than 44 CSS pixels and confirm access with touch and assistive technology.

### Lossless Rice rows and night calibration

Repeat [the NGC 1365 trial](lco-night.md) on the identified inputs. SHA-256 must agree before and after the test. Require all 49 subframe controls rejected with no output. Check every retained detector sample, the calibrated mean, saturation counts, original and replay hashes, and negative output samples. Keep errors against the independent reference separate from differences against Siril. Check an incomplete heap, overlapping rows, wrong tile dimensions and out-of-range settings. Test the compressed image on phone and desktop within their pixel limits.

## Concurrent image exports

Run `make mac-test` or run `python3 tests/collision.py "$(command -v bloodmoon)"` from the repository root. The test works in a new temporary directory with generated copies of the bundled Orion sample. Never point a replacement test at an original exposure.

The earlier check looked for the output before encoding and then unconditionally renamed the completed image over the chosen path. Two of four simultaneous writers reported success in the first failing trial. Require exactly one success per trial, three explicit collision failures, a complete result matching the successful writer, no staging files left from that trial and no change to the input.

The CLI and Mac app stage new images beside the destination, close them and request a non-replacing rename on macOS. Where unavailable, a hard link can claim an unused name. A filesystem unable to do either returns an error. The Mac save dialog checks the underlying file identity for the open photo, the review list and the stack inputs. A failure test used a second name for the same file. The CLI also refuses to use `--force` on an input or its alias.

Three groups of four processes on one Mac each produced one winner, three refusals and exactly the expected FITS. Symlink, hard link, broken link, direct and recipe-based calibration, explicit replacement of an independent copy and retry checks passed. The in-memory tests covered a late arrival and an occupied temporary name. This gate covers new local image exports. Deliberate replacement of an existing output, non-image sidecars, network shares, removable filesystems, low-space and power-loss behavior need separate tests. Avoid external changes while replacing a file.

## Alignment reports and storage

A two-frame alignment report with 61 MP [NGC 1365](lco-night.md) lights took 2.210 s in the Mac event handler. It now submits to the stack worker. The worker keeps one reference, processes one additional light at a time and produces private CSV text. The main thread checks the live selection and inputs before saving it. A canceled report never publishes a late result. Session files use the same destination checks.

Reproduce with `python3 tests/report.py CLI RAW PAIRS`. Use the NGC 1365 public files and [Omega Centauri](omega-centauri.md) development directory. A simulated save dialog supplies a disposable filename. The offscreen scene, keyboard handler, calculations, disk reads and writes are real. Require submission and redraw within 100 ms, cancel and worker idle within 500 ms and exact CLI bytes. These cases cancel in the initial read, then retry. Each row is one observation.

| Input | Submit | Slowest redraw | Cancel | Idle after cancel | Complete including retry |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two NGC 1365 lights, translation | 0.026 ms | 14.091 ms | 8.466 ms | 13.386 ms | 2.531 s |
| Two Hubble fields, solved field | 0.017 ms | 12.601 ms | 7.426 ms | 17.394 ms | 64.245 ms |

Both reports matched the corresponding `bloodmoon registration` output byte for byte. Mac and CLI measurements share one engine. The [independent registration comparison](omega-centauri.md) addresses accuracy. During a save, an unreadable row, changed source, newly occupied name, removed destination, locked destination, same-size same-time edit, replaced destination or new dangling symlink must keep other work intact.

### Concurrent saves

A test with four 16 MiB replacements of one disposable CSV reproduced **four reported successes** after a pre-write identity check. The replacement path now stages the entire file first, locks the old file without blocking, compares metadata on its descriptor and pathname and checks the prior BLAKE3 digest. The single successful writer produced exactly its own 16 MiB payload. Three attempts reported a conflict. The same one-winner rule held for four concurrent new and existing CSV and `.bmoon` saves. Locks are advisory. A program ignoring the lock can still make a last-moment change after the final check. Keep other writers away from a destination being replaced.

### Raw report source checks

Local 110 after `72e3d59`. A raw Mac report could publish a measured position from an obsolete exposure if an in-place change restored its original modification time. A [real file test](../tests/report_guard.py) changed only the FITS start time of a disposable light after the first measurement. With identical size, inode and nanosecond modification time, the old path returned success and replaced the previous CSV. Run `python3 tests/report_guard.py CLI` in the same environment as the UTC checks.

Raw reports now verify distinct files in one-MiB steps before and after the measurements. The still-image reader checks the bytes of each actual decoded snapshot against the first pass, polling cancellation between hash chunks. A SER capture shares a whole-file digest across its rows for both scans. SER frames are range reads, so a change restored entirely between scans is still a risk for that format. The final UI check compares paths, indices, stamps and settings. The files are never locked against outside edits. Concurrent edits after the final byte check can still require a new report.

Both the persistent edit and an edit restored immediately after reading light two returned the changed-source error. The previous CSV remained intact each time. Retry matched CLI output. The memory filesystem test separately forces matching stamps. Local `make mac-test` passed 348 tests, checking, lint, packaging, relocation, renders and CLI. SHA-256 `97983fcde7505f9b260ec13c85ef287e7739974bd8f03c4064d3e61042de6fa2`. Web was unchanged.

One run of `tests/report.py` with `--holomon`, offscreen at 760 × 590, simulated save dialog and real worker, files and publication. Milliseconds, maxima within each scenario. All three CSVs matched the CLI. The calibrated case retained its one unmatched light. Four-way simultaneous saves to existing and new targets each produced exactly one winner for CSV and session. Removed, edited, replaced, locked and broken-link destinations remained protected.

| Input | Submit | Slowest redraw | Cancel | Idle after cancel | Total with retry |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two NGC 1365 lights | 0.018 | 12.303 | 8.386 | 13.359 | 1517.036 |
| Omega Centauri field pair | 0.019 | 12.306 | 8.575 | 23.555 | 76.982 |
| Holomon, 368 files with calibration | 0.609 | 15.296 | 9.867 | 15.496 | 9034.223 |

### Disk image failures and retry

Run `python3 tests/media.py CLI PAIRS` on macOS. This creates private 160 MiB disk images and mounts them without opening Finder. It verifies the mount and its size before filling it. The original measurements below used `--fs APFS HFS+ ExFAT`. Test source bytes stay unchanged. HFS+ and APFS supported exclusive rename and hard links. On this Mac both operations returned `ENOTSUP` on exFAT, leaving a new export impossible even after freeing space. On that error, Blood Moon now exclusively creates an empty destination only after staging the complete result. It locks that file and checks that both the pathname and open descriptor still identify the same empty reservation before replacing it. An occupied name, lost reservation or changed identity fails closed.

| Disk image | Measured writable bytes before failure | Staged bytes at interruption | Four-process FITS trials |
| --- | ---: | ---: | ---: |
| APFS | 2,097,152 | 16,777,216 | 3 |
| HFS+ | 2,097,152 | 16,777,216 | 3 |
| exFAT | 3,145,728 | 0 | 3 |

The test sent SIGKILL only to its own writer while a temporary file was present. The old CSV survived and a retry left the abandoned stage unchanged. The test removed its own temporary file. On each volume there was too little space for a FITS or the larger replacement. Both failed, with no new destination, no changed CSV and no additional temporary file. After space was freed, writes, reopen and overwrite rejection passed. FITS SHA-256 was `e39730b0ae62fe06023d0636fd31df8130edb7906c6e8e795a43a4603bff1bd8` on all three. Every four-process FITS trial had one success and three explicit refusals with a complete result matching the successful writer.

These are disk images on one Mac. Physical disconnects, power loss, network volumes and hostile concurrent pathname changes remain unverified. A forced exit can leave a hidden staging file. A crash in the short reservation interval can leave a zero-length destination on filesystems without exclusive rename or hard links. Choose a new name and verify the result after retry. The tests do not guarantee durable writes after a power cut.

A second disk-image run repeated FITS recovery and all nine simultaneous FITS trials. For each of the three filesystems, the CSV and session harnesses also tested ordinary replacement, same-length edits with restored modification time, a held lock, a new late arrival and both sets of four competing writers. There was exactly one success per four writers with no additional staging files. The session reopened in the CLI with source order reversed. The CSV matched `registration field`.

### BM-126 · Siril recipe interchange

Compare scripts on the reference engine before accepting an operation. On 29 December 2026 Siril 1.4.6 rejected the negative angle and equal thresholds. A bare 90° or 270° turn preserved the input extent, losing part of a rectangular image. No-crop versions exchanged width and height and matched NumPy rotations in storage order for 11 × 7 mono, 16 × 12 RGB and 10 × 7 RGB. Marking TOP-DOWN and BOTTOM-UP did not change those arrays. Negative inversion and valid paired thresholds matched float32 subtraction and clipping. The `nozero` command disagreed with a floor on small positive values, so it remains unsupported.

[The importer](../src/migration.blood) still refuses any unsupported line and never executes input commands. It now supports eleven command names including `neg` and `thresh`. The latter creates two independently editable steps. Enforce the full 64-step limit after expansion. A single invalid line, file operation, unverified rotation or threshold pair leaves the prior history intact. [Detailed mapping](../docs/command-line.md#siril-recipe-import).

Run `make mac-test web-test`, then run these controls with the same build and a local Playwright installation.

```sh
BLOODMOON_CLI="$cli" SIRIL_CLI="$siril" node web/compare.mjs
node tests/recipe_browser.cjs "$cli"
```

CLI `2e43011761dfef2edfa7a575d94aa58d25d82fb80d2d1b4dfdbf3fbc10c3dfbc`. [The comparison](../web/compare.mjs) tested all eleven commands including signed 11 × 7 mono and RGB inputs. The 12 new reductions included both channel counts, all three full-frame rotations, both math operations, and a chain ending in a crop. Maximum difference was zero for all twelve against both Siril and Wasm. The earlier binxy difference was 5.960464477539063 × 10⁻⁸ against Siril. All other control samples were exact. An invalid script could not replace a prior result. Four native controls included memory-host undo, bypass, failed replacement and preset reopen. [Chrome at 1170 × 800 then 760 × 590 and touch WebKit at 390 × 844 then 844 × 390](../tests/recipe_browser.cjs) exercised the file pickers, failed replacement, undo, redo, export and reopen of a 77 × 53 signed pattern. Both 20,160-byte files were identical to the CLI. No requests left the local site. No physical input claim.
