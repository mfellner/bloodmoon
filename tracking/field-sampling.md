# Field resampling and independent sky coordinates

## Local 89 · 29 December 2026

**Question.** On [the six measured cases](unsolved-fields.md#matched-runs-without-sky-coordinates), every paired bootstrap interval against the sky-coordinate reference was negative. The dither was also below Siril. Separate the error in the coordinate transformation from the error in sampling at that position. Use the original **development** split only to make choices. A measurement against existing validation inputs must be marked reused. Require a fresh independent sequence before claiming improvement generally.

**Protocol before measurement.** Keep the frozen Star patterns fit, full candidate exclusion, catalog positions, aperture radius 3 px, local MAD in a 5–7 px annulus, 2,000 paired median bootstrap draws with seed 42, original Gaussian width fit and common interior stars. Use the same raw science arrays twice. The first mapping is from `registration star-field` on header-free copies. The second comes from the independent WCSLIB inverse of the astrometric headers. The latter is a measurement control and never a production input to Star patterns. Cross both with the current Catmull–Rom sampler and SciPy's interpolating cubic spline. Keep the two physical images and the entire selection fixed between tests. Require ≥100 usable common stars and ≥50 paired widths, with no new clipping or normalization. Check sample agreement on the union of every measured patch.

**Alternatives.** Test local cubic Hermite derivatives from a centered fourth-order difference, a pair of cubic spline slope equations with centered boundary derivatives, and a normalized Lanczos-3 approximation corrected to reproduce the first moment. Each local alternative has six taps per axis. Compare integer, signed, linear, symmetry and extreme-value cases. Screen candidates against median aperture bias ≤1%, no additional sky-only SNR loss beyond uncertainty, and median FWHM within 2% of the independent reference or sharper. Verify the same behavior on tiled and resident paths, match the CLI, Mac and Wasm, include all edge rows, invalidate incompatible checkpoints and retain responsive controls. A different kernel cannot fix a wrong match. Continue investigating any deficit and preserve the original comparison.

### Development controls

Protocol frozen at `44b0006f`. [The independent driver](../tests/field_sampling.py) takes stripped development copies and their original controls from [the pixel matching check](unsolved-fields.md). `$DITHER` is trial 0 of the first development pair from `field_siril.py --mode stars`. Use an empty, new output path each time.

```sh
python3 tests/field_sampling.py "$CLI" "$DEVELOPMENT" "$OUTPUT" --compare "$DITHER"
```

Take the paired median difference in sky-only SNR against WCSLIB with a SciPy cubic spline. Negative means worse here. Both old columns use Catmull–Rom, with the original fit and with sky coordinates substituted. The last three columns use the local spline with the original star fit. Aperture ratio is the median across stars of output flux divided by the mean flux from the two input apertures. Width change uses the median fitted FWHM of common stars relative to the sky spline.

| Second exposure | Stars / widths | Old, stars | Old, sky | Local spline, stars | Aperture ratio | Width change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ibcj01u9q | 464 / 126 | −0.391 to −0.174 | −0.355 to −0.118 | −0.119 to 0.101 | 0.990951 | −0.83% |
| ibcj04jdq | 707 / 128 | −0.344 to −0.130 | −0.305 to −0.089 | −0.038 to 0.106 | 1.001187 | +0.40% |
| ibcj04jtq | 571 / 128 | −0.325 to −0.048 | −0.288 to −0.008 | −0.010 to 0.143 | 0.998909 | +0.06% |
| ibcj07e0q | 690 / 128 | −0.547 to −0.289 | −0.507 to −0.221 | −0.105 to 0.094 | 0.998833 | −0.53% |
| ibcj07elq | 472 / 127 | −0.465 to −0.203 | −0.470 to −0.191 | −0.044 to 0.102 | 0.993902 | +0.04% |

Using telescope coordinates with the original sampler left every deficit significant. With the same fitted coordinates, every local spline interval against the old sampler is positive. Against Siril on the dither the interval changed from −0.272 to −0.073 to an interval spanning zero (−0.056 to 0.127). These paired comparisons do not establish equal efficiency or absolute photometric accuracy. Stellar crowding and correlated resampling noise affect this sky-only statistic.

The first-moment corrected Lanczos-3 control also met the development thresholds. Choose the local cubic because it needs only arithmetic with the same six samples. For values a through f, use the centered derivatives at b and e as boundary conditions. Solve the two equations with diagonal 4 and off-diagonal 1 for derivatives at c and d. Evaluate the c to d Hermite interval in double precision. This is a local approximation, without a global spline prefilter. Read through three rows after and two before the integer part of the projected coordinate. Keep the estimator and matching unchanged.

### Integrated development check

The independent higher-order oracle failed against the earlier binary. The new implementation matched all 5,140,980 float32 outputs exactly. The 11 development and reused validation **Solved field** means were byte-identical to their prior controls. Signed linear ramps, unit and symmetric response, overflow fallback, edge and short-tile tests passed. A prior Star patterns checkpoint refused to resume, with unchanged manifest and tiles and no output. The new checkpoint reproduced its result.

`make mac-test web-test` passed 298 tests with the existing large-copy advisory. A calibrated pair with nonzero dark, report, failed light, relink, undo, cancellation, retry and FITS reopen ran locally. At two Mac headless sizes, cancel handling took 2.77–3.79 ms during registration and 5.66–7.77 ms during combination. Browser cancellations took 32.47 and 33.92 ms with desktop and phone emulation. These are local observations. Physical touch, VoiceOver and the installed build are separate checks.

### Reused validation protocol

Before replay, freeze this revision and binary. Use [the same six pairs](unsolved-fields.md#matched-runs-without-sky-coordinates), separate working directories and the same five alternating trials. Check against the same-kernel affine baseline and independent implementation in `field_stack.py`. In `field_siril.py` require at least 100 stars, 50 paired widths, ≤1% aperture bias, SNR upper interval endpoint ≥0 against WCSLIB and every completed Siril result, and median FWHM ≤102% of WCSLIB. Record every missing comparison separately. Independent observations are still required.

### Frozen 81081153 · 6 reused Omega Centauri pairs

CLI SHA-256 `6d7376398c9d92e1cc2524f4b36e8511a71978f9615e2a153e62aae94d2d1f10`. Same input order and [commands](unsolved-fields.md#image-thresholds-fixed-before-testing-the-six-reused-pairs). `field_stack.py` exited 0. Of 6,169,176 output pixels, 6,169,175 agreed exactly. On pair 1 at zero-based (919, 923) the independent matrix multiplication and convolution yielded 40.583927 and Blood Moon yielded 40.58393. The difference is one float32 step (3.8146973 × 10⁻⁶). Re-evaluating the fitted coefficients and both cubic axes as exact fractions of their binary values followed by the two float32 roundings reproduced the Blood Moon value. Every uncovered pixel remained identical to the reference.

The WCS columns below use WCSLIB with a SciPy cubic spline and no fit to the measured star positions. All changes are paired bootstrap intervals for the median difference in sky-only SNR (Blood Moon minus control). SNR values in the column before the intervals are separate medians. Widths use the intersection of valid fits, in pixels.

| Pair | Stars / widths | Flux ratio | Sky scatter | SNR WCS → Blood | vs affine | vs WCS | FWHM WCS → Blood | vs Siril |
| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- |
| 1 | 641 / 128 | 0.992708 | 21.2184 | 30.727 → 30.854 | −0.040 to 0.058 | −0.040 to 0.102 | 1.3823 → 1.3856 | −0.054 to 0.086 |
| 2 | 706 / 128 | 1.001691 | 20.9286 | 32.409 → 31.823 | 10.243 to 12.619 | −0.069 to 0.069 | 1.4123 → 1.4093 | No match |
| 3 | 655 / 128 | 0.999834 | 20.2067 | 32.347 → 32.406 | 4.735 to 6.537 | −0.036 to 0.128 | 1.4388 → 1.4396 | No match |
| 4 | 688 / 128 | 0.999285 | 20.8097 | 31.240 → 30.996 | 10.587 to 13.189 | 0.026 to 0.210 | 1.4227 → 1.4253 | 1.905 to 3.305 |
| 5 | 698 / 128 | 0.996040 | 21.6528 | 28.544 → 28.599 | 5.050 to 6.497 | −0.010 to 0.196 | 1.4444 → 1.4462 | 0.046 to 0.489 |
| 6 | 750 / 125 | 1.001183 | 20.9825 | 31.461 → 32.302 | 13.288 to 16.482 | 0.015 to 0.148 | 1.4030 → 1.4112 | No match |

All numerical thresholds passed in the completed comparisons. The maximum absolute median aperture bias was 0.7292%. The largest broadening relative to WCSLIB was 0.58%. Paired widths against Siril were 1.4148 → 1.3856, 1.2962 → 1.4253 and 1.4994 → 1.4462. The second of those is broader here, with a higher SNR and less aperture bias. Compare the [original measurements](unsolved-fields.md#frozen-5cfb7c92--six-reused-pairs). Each Siril output reproduced its previous flux, scatter, SNR and width to the reported precision.

| Pair | Blood Moon s median [range] | Peak bytes | Siril 1.4.6 successes | Siril s median [range] | Peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.06 [0.06–0.06] | 27918336 | 5/5 | 0.49 [0.48–1.79] | 57589760 |
| 2 | 0.07 [0.07–0.07] | 26836992 | 0/5 | 0.42 [0.41–0.42] | 47431680 |
| 3 | 0.07 [0.07–0.07] | 26836992 | 0/5 | 0.41 [0.41–0.42] | 47022080 |
| 4 | 0.07 [0.07–0.07] | 27607040 | 5/5 | 0.46 [0.46–0.47] | 57131008 |
| 5 | 0.07 [0.07–0.07] | 26836992 | 5/5 | 0.47 [0.47–0.47] | 57114624 |
| 6 | 0.07 [0.07–0.07] | 26869760 | 0/5 | 0.42 [0.42–0.42] | 47054848 |

**Incomplete comparison.** `field_siril.py` exited 1 on missing registration for pairs 2, 3 and 6. Timings for those Siril attempts are time to failure. All 30 Blood Moon runs completed. On the common cases, retained files were 4,118,400 bytes here and 12,356,541–12,356,551 bytes in Siril. These are final working files, excluding shared inputs. They do not measure peak scratch space. Wall time precision was 0.01 s. Repeated images on one machine cannot prove general superiority. Independent scenes, joint multi-image constraints and full-night comparisons remain open.

## BM-090 · Solved field comparison

The original [width deficit](omega-centauri.md#comparison-with-siril-and-an-independently-resampled-reference) concerned `--field`. Star patterns and Joint stars already use the eight-tap kernel. Job 11475 reproduced all five original development means with `f65a334`, CLI SHA-256 `bef6638f97912c82307fdc21521d5da3ca1cb1283b8a60597aa633c389245be7`. Zero sample differences against independent four-tap interpolation. Job 11488. A planted TAN field used the previous kernel in memory and on disk. A shift of (0.375, 0.625) pixels places the last coefficient outside the four-tap neighborhood.

**Bound before implementation.** Use the existing [eight-tap interpolation](tucanae.md#eight-sample-interpolation) unchanged for Solved field. Keep the plate, catalog, centroids, maps and selections fixed. Change the solved checkpoint identity. Refuse an old partial reduction without overwriting it, and verify recovery with the earlier program. No changes to the other alignment modes. Verify failures on the old binary first.

Use [the frozen sampling protocol](#reused-validation-protocol) on the original five development pairs, then the six original comparison pairs after a code lock. This is a repeat on known images. Keep all [sampling thresholds](tucanae.md#measurement-protocol). Require reference-only pixels unchanged, ≤1 float32 step against the independently solved taps, ≥100 stars and ≥50 paired widths, |median aperture ratio − 1| ≤1%, FWHM ≤102% of WCSLIB and no significant loss in paired sky-only SNR against same-kernel affine, WCSLIB or each completed Siril control. Use 2,000 draws, seed 42, upper endpoint ≥0 for the 95% difference interval. Measure the broadening on the original six means against the matching WCSLIB stars. Keep the raw and sky-referenced Siril results separate. Incomplete Siril registrations and low coverage remain failed comparisons. No new development targets or coefficient search after this check. Use five alternating trials of the original plain command on the comparison split and check the original distortion option separately.

### BM-090 development and code lock

Jobs 11492 and 11493 confirmed the old CLI failed the new numerical test and accepted a same-version checkpoint. After switching Solved field only, job 11495 passed [the direct and tiled control](../src/field_stack_tests.blood). The [checkpoint check](../tests/solved_checkpoint.py) found unchanged registration and pair reports on the first development pair, both cross-version attempts failed without changing checkpoints or creating output, and both producing binaries restored a missing tile and their own complete means. The new key suffix is `field/band85-8-64`.

Jobs 11497, 11499 and 11501. Five original development pairs matched all 5,140,980 pixels from the separate reference calculation. Median aperture ratios 0.993623, 1.002611, 0.999653, 1.000806, 0.995439. All affine and WCS tests passed. 127–128 paired WCS widths per image. All narrower. One plain Siril 1.4.6 run per pair failed on pairs 2–5. The comparison exited 1, with no numerical failure on measured cases. The interval against the successful Siril result was −0.147 to 0.151.

Freeze this commit, CLI SHA-256 `a2b9b48cccfe6eb7c10c652d85c774772e4e9acd6bca3a6aec246a677f8a13f7`, [field stack](../tests/field_stack.py) `7b4799916191317fa8083671b1d63d1825235bc8f7de73752a39bc9e1dd7b7ab`, [paired check](../tests/field_siril.py) `8329b10aa6f156465d9abbfe31297e320b7cb18980d26041b67a42b581749b9c`, independent [solver](../tests/passband.py) `3e69df07381b755182ef88343ccab9cca4b90dc4c5ea6d84d69b24c1be09e6ad`. Do not select or refit the kernel using the six known comparison pairs.
