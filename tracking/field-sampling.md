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
