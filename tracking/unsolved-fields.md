# Registration from stars without a plate solution

## Active queue · 29 December 2026

1. **Measure a relative map.** Provide a separate opt-in CLI report and pair table from the pixels alone. The solved Field command must still require trustworthy sky coordinates. Keep the existing subpixel, correlation and similarity estimators unchanged. Detect coincidences across rotations, shifts, detector aspect and smoothly changing scale. Reject ambiguous, concentrated, sparse and unrelated patterns. Publish all fit and check residuals in original pixel coordinates.
2. **Apply the map.** Use the same Blood model on the Mac, CLI and browser. Mark an unresolved exposure and keep the last master, settings and selection. Check cancellation, retry, undo, reverse relinking, checkpoint integrity and an explicit choice of registration. Keep solved registration opt-in. Measure reference retention, reversible FITS export, response, flux, width and sky SNR on the same stars and matched Siril inputs before claiming an imaging improvement.
3. **Fit a sequence.** Beyond independent pairs, connect observations by measured stars across several exposures. Fix the reference frame and reject disconnected or ambiguous groups. Validate a joint model against independent star tracks, with a specific comparison to the pairwise maps. Do not mark the [roadmap item](roadmap.md) complete from solving a pair. Keep the [science gates](verification.md) and label reused data.

## Before development

Baseline `29dc3a4` on the five [Omega Centauri development pairs](../tests/field.py). Each comparison keeps the original WFC3/IR SCI pixels and removes all sky metadata from disposable copies. The existing `registration field` correctly refused all five. Similarity returned unmatched five times. Affine singular values from the original solved-field model sampled on an 11 × 11 grid range from 0.902 to 1.120. Maximum departures from a linear map are 0.43 pixels on the dither and 12.01–21.92 pixels on the rotations. This explains why a global similarity approximation alone cannot suffice.

Use an index of local four-star patterns in detector coordinates. Barycentric coordinates within each group allow a linear change of basis. Accumulate support for unique point correspondences. Reject ambiguous votes, regular grids and folded maps. Use these candidates only to predict where to look for real centroids. Fit the final model in Blood with the same QR solver, derivative, support, residual and model-selection checks as the solved-field report. Bound candidate count and query cost. Keep the two paths distinct. This is relative registration, with no assertion of celestial coordinates.

### Acceptance

- Remove all header hints. Require zero false positives on a blank image, a sparse strip, independently shuffled texture, a regular grid, a nonoverlapping field and malformed inputs. Verify no published file or fictitious sky metadata after failure. Check synthetic rotations, scale, dither, shear, reflection, curvature, noise and missing sources. Test detector edges and repeat determinism. Preserve all prior solved-field results.
- Retain the [earlier numerical protocol](omega-centauri.md#relative-field-registration). At least 32 unique measured pairs over six or more coarse cells spanning 45% of each dimension. Every fourth pair held out from the final fit. Require >5% and >0.001 pixel check improvement to choose curvature. RMS ≤0.5 pixel for fit and check, maximum error ≤1.5 pixels and no folds. NumPy coordinates, coefficients applied to every star and signed residuals must agree to 1e−8 pixel.
- External assessment excludes every star within four pixels of a fit or check point in either frame. Require ≥250 external stars per pair, strictly lower RMS than the affine on those stars, RMS ≤0.5 pixel and no worse corner p95 in every populated corner. Require the central region and at least one populated corner for every pair and all four corners across each split. Report per-pair coverage, empty regions and the 2,000-sample bootstrap interval with seed 42. A failed gate stays in the ledger.
- Use only the original five development pairs until the algorithm and script are frozen. Evaluate the original six held-out pairs once for this new command. These exposures were used to validate the earlier WCS-assisted method. Label the reuse. Require additional independent images for broader claims. Validate positional performance separately from image quality and absolute plate solving.

## Local 86 · Development and freeze

The first attempt recovered all five development pairs but also accepted a perfect grid and a duplicated cluster. Residuals near zero on those two controls illustrate that precision cannot distinguish two possible offsets. The final candidate detects repeated translation vectors and half-turn centers among the measured points in either plane. It rejects both cases, the opposed-cluster test, independent fields, a narrow strip, blank data, a shuffled image and a short file. A separate stress run with seed 86424 tested 16 unrelated fields at each of 80, 160, 320 and 640 simulated sources with no accepted match.

[Local patterns](../src/asterisms.blood) use at most four isolated stars from each of 100 cells. Each star contributes up to 56 patterns from its nearest eight neighbors. Query only neighboring bins with at most 64 items each. The 400 × 400 vote table needs at most 1,280,000 bytes. Keep unique mutual matches. [A provisional model](../src/pattern_seed.blood) tests at most 560 triples, then progressively fits the consensual points. Measure the final centroids again using the same search radius, profile, spatial checks and solver as the [plate-guided report](../src/joint.blood).

The [test](../tests/star_field.py) removes every sky card from disposable inputs. Four synthetic grids of irregularly placed stars with missing sources and noise produced coordinate RMS 0.002174 pixels for the dither, 0.005494 for a turn with shear, 0.002717 for the mirrored curved field and 0.009648 for the half-turn. Repetition gave identical rows. Solved-field registration continued to reject the unlabelled inputs.

### Independent positions

The [earlier external-coordinate test](../tests/field.py) already excluded fitted and checked centroids. On development, using just that mask gave 615, 921, 760, 875 and 623 comparisons. Strengthen independence by also removing everything within 5.2 pixels of any possible seed peak in either exposure. Independently detect the peaks with a 7 × 7 maximum filter, threshold 2.4 sigma above the median minus one histogram bin. This covers the 2.5 sigma seed threshold and 1.1 pixel centering allowance. Retain the original numerical and coverage gates. All reported results below use both exclusions.

Reference `ibcj01ttq`. RMS, intervals and p95 in pixels. The four counts refer to low x and low y, high x and low y, low x and high y, high x and high y. Zero marks an empty test region. The maximum is over populated corners only.

| Source | Pairs | External | Affine RMS | Field RMS | 95% resampling interval | Corners | Center | Max corner p95 |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: |
| ibcj01u9q | 231 | 492 | 0.083897 | 0.057602 | 0.055059–0.060250 | 0, 0, 49, 0 | 231 | 0.096234 |
| ibcj04jdq | 340 | 743 | 2.855693 | 0.089390 | 0.081293–0.097749 | 25, 33, 6, 41 | 224 | 0.270232 |
| ibcj04jtq | 271 | 609 | 2.029231 | 0.082758 | 0.075177–0.091103 | 42, 0, 51, 0 | 246 | 0.151695 |
| ibcj07e0q | 324 | 712 | 4.007622 | 0.090301 | 0.084542–0.096580 | 4, 9, 23, 43 | 241 | 0.246879 |
| ibcj07elq | 229 | 501 | 3.734035 | 0.088797 | 0.081161–0.097545 | 0, 50, 0, 39 | 196 | 0.196532 |

The solved-field development rerun with its original mask preserved the earlier RMS and corner counts. Freeze CLI SHA-256 `fc11f954e2f5164ebeac2a6c5bb09ddbcb35d29d30a0008cbbdbdc760109f9f6`, `tests/star_field.py` SHA-256 `e9220602997a55519400a611152d138a384aa9773ed03da60c925160fa2e431c` and `tests/field.py` SHA-256 `4fb9180761041516ddc4a49ae6fafebe5040317efeb95957959023f74808ced1` before evaluating the six previously reserved pairs. Use the same [input, credit and catalog protocol](omega-centauri.md#inputs-and-credit), Astropy, NumPy and SciPy. Provide a fresh output directory per invocation.

```sh
python3 tests/star_field.py "$cli" "$hst" "$controls" --split synthetic
python3 tests/star_field.py "$cli" "$hst" "$development" --split development --fetch
python3 tests/star_field.py "$cli" "$hst" "$evaluation" --split validation --fetch
```

## First evaluation of the frozen star-only model

Local revision `2c63a02208bb9ecf4bd2387b21f63c05673e6d98`. All six pairs passed on the first run with the three recorded hashes. The exposures had been used for the earlier solved-field evaluation. This run withheld them from development of the star-only model. No plate information was supplied. The external seed mask is stricter than the original plate-guided assessment, so its counts and error distributions differ. Keep the same-contributor image quality comparison separate.

| Reference to source | Pairs | External | Affine RMS | Field RMS | 95% resampling interval | Corners | Center | Max corner p95 |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: |
| ibcj03k7q → ibcj03kdq | 301 | 660 | 0.075181 | 0.052160 | 0.050063–0.054183 | 0, 0, 50, 56 | 232 | 0.101798 |
| ibcj03k7q → ibcj07efq | 331 | 729 | 4.035475 | 0.107466 | 0.096840–0.119167 | 41, 11, 12, 9 | 235 | 0.209055 |
| ibcj03k7q → ibcj06z9q | 313 | 682 | 2.540820 | 0.093985 | 0.082669–0.106178 | 2, 37, 3, 51 | 234 | 0.141559 |
| ibcj03kdq → ibcj08j0q | 331 | 716 | 4.116475 | 0.099487 | 0.091263–0.108866 | 19, 0, 29, 26 | 226 | 0.258215 |
| ibcj01u3q → ibcj06zpq | 339 | 724 | 2.882760 | 0.095818 | 0.085540–0.109527 | 14, 7, 23, 50 | 230 | 0.181616 |
| ibcj06zjq → ibcj08j0q | 346 | 788 | 5.144174 | 0.115829 | 0.105626–0.126219 | 30, 45, 25, 35 | 231 | 0.240540 |

These are 4,299 external comparisons. Low-x low-y, high-x low-y, low-x high-y and high-x high-y counts total 106, 100, 142 and 227. A single star can recur across pairs. No case showed worse p95 in any populated corner. Empty corners and the partly shared corpus limit generalization. The CSV describes relative coordinates only. The first implementation neither connects a sequence through intermediate frames nor supplies an absolute sky solution.

## Local 87 · Apply the map

The CLI now accepts `--star-field` on `stack`, `calibrate` and `resume`. Choose **Star patterns** in **Stack → Setup** on Mac or web. The previous `26da799` CLI refused this flag. Solved field correctly failed on the stripped copies and remains a separate choice. Explicitly connecting an old solved-field checkpoint to a star-only job must fail. A preview or CSV never applies the map to the original.

### Development and recovery

- The integrated Mac and web suites passed with 296 tests. The CLI SHA-256 was `2976f2001f4521a7d7ecd18c1555aa07ab24d0bede08f95282bc8727c55b313b`. In [the NumPy comparison](../tests/field_stack.py) all 5 × 1,028,196 output samples matched exactly. All five median aperture ratios were 0.990416–1.000081. The dither's paired sky-only SNR difference included zero. Four rotations improved over the affine comparator on that metric. Three of five median fitted widths were broader than the affine baseline, so a signal gain alone is insufficient to claim improved resolution.
- Tested the reference alone carrying coordinates and only the other light carrying coordinates. Kept only the reference grid. Tested two checkpoint replays, rejected method changes, blank and sparse lights and Drizzle, forced in-memory mean and median via a double mirror, applied a zero dark and a nonzero synthetic pattern. A separate float32 subtraction agreed with calibrated maps and output pixels. These detector corrections test the pipeline on real pixels. The calibration frame was synthetic.
- The first recovery test lost the failed frame after a dark and a reference reorder. Preserve the ordinal of the unmatched light through the fit and flag a blank reference when it alone has no centers. On two blank images ask for more stars without accusing a particular frame. The regression checks retained zoom, reference and last good pixels, plus an explicit retry. The old solved-field development and six validation means were also checked using regular source files.
- [Mac](../tests/star_ui.py) used the actual view and worker offscreen at 760 × 590 and 1170 × 800. Reloading a saved list against reversed paths, pausing and cancelling in registration and combination, retry, FITS save and reopen retained the pin, selection, stretch and detail. Star-only registration turns peaked at 40.03 ms and combination at 63.09 ms across the two raw and two calibrated trials. Escape took ≤6.43 ms in these trials. This measures the harness event loop, not input-to-photon latency on a physical display.
- [Chrome and emulated WebKit](../tests/field.cjs) checked reverse relinking and cross-client session replay, 60 withheld check stars at 0.069 pixel RMS in the preview, full CSV agreement to 1e−8, cancellation in 37.22 and 29.01 ms, retry, export and reopen. A blank third light failed at its own row. Keyboard or touch review, exclusion, undo, re-exclusion and retry produced the two-light reference bytes. Both calibrated reports matched the CLI within tolerance and calibrated FITS matched byte-for-byte. The test rejected external requests or writes.
- On the first one-trial, no-plate comparison, Blood Moon produced all five development means and Siril 1.4.6 completed the dither only. The comparison exited nonzero for the four missing outputs. This says nothing about alternative Siril settings or quality on missing results.

### Image thresholds fixed before testing the six reused pairs

Use the [previous mean protocol](omega-centauri.md#held-out-mean-stacks) and the extra exclusion around **all possible seed peaks** in both exposures. Use external positions beyond four pixels from fit and check positions and 5.2 pixels from seed candidates. Keep ≥250 positions, ≥100 valid paired apertures and ≥50 paired widths per comparison. Require every output sample within one float32 rounding step of independent cubic interpolation, and exact reference values outside valid coverage. Require median aperture ratio within 1% of unity. The paired median difference in sky-only SNR against a fitted affine must have a nonnegative upper 95% bootstrap bound (2,000 draws, seed 42). Report median widths, scatter, point counts and every failure. No width or SNR claim on rejected samples.

Use [the comparison driver](../tests/field_siril.py) on the same stripped exposures. Five fresh alternating trials per pair, one CPU thread in Siril, homography with cubic interpolation, first image pinned, no normalization, no distortion from headers. Use sky headers only in a separate WCSLIB reference. Report all attempts, failures, timings, peak memory, retained files and the paired aperture, width and SNR data where both succeeded. Original pairs were already used for positional testing and the solved benchmark. A broader claim requires new fields. No physical input, signing, release or absolute astrometry gate closes from this experiment.

```sh
python3 tests/field_stack.py "$CLI" "$PIXELS" "$MEANS" --star-field --split development
python3 tests/star_ui.py "$CLI" "$PIXELS" "$MAC" --dark "$MEANS/development/pattern.fit"
node tests/field.cjs "$PIXELS" "$CLI" star-field "$CAPTURES" "$MEANS/development/pattern.fit"
python3 tests/field_stack.py "$CLI" "$RESERVED" "$MEANS" --star-field --split validation
python3 tests/field_siril.py "$CLI" "$SIRIL_CLI" "$RESERVED" "$COMPARISON" --mode stars --split validation
```

`PIXELS` and `RESERVED` are the respective outputs of `star_field.py`. Use new output directories. The frozen measurement scripts have SHA-256 `be3b8453ac773ac8cc4cbd2a7b3cb3f9aa88f2c1853333f40c331c4b8a236439` and `9f3669e6c598d23ee2629db38f47fc85e2089b68946609822028223e792dd06b`.

### Frozen 5cfb7c92 · six reused pairs

All six image comparisons passed the stated affine and independent interpolation criteria. All 6,169,176 output values agreed exactly. Pair numbers follow [the locked validation order](../tests/field.py). Widths are median Gaussian FWHM in pixels, scatter is the local sky MAD × 1.4826, SNR uses only sky noise. Differences are paired median bootstrap intervals. A difference of medians is a different statistic.

| Pair | Reference → source | Valid common pixels | Apertures | Flux ratio | Affine → Blood SNR | 95% change | Sky scatter | Paired widths | Affine → Blood FWHM |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| 1 | ibcj03k7q → ibcj03kdq | 756257 | 641 | 0.991572 | 30.372 → 30.271 | −0.022 to 0.077 | 21.659 | 128 | 1.4235 → 1.4271 |
| 2 | ibcj03k7q → ibcj07efq | 838297 | 706 | 1.000818 | 17.334 → 31.191 | 9.933 to 12.310 | 21.106 | 116 | 1.2606 → 1.4398 |
| 3 | ibcj03k7q → ibcj06z9q | 791702 | 655 | 0.999127 | 24.097 → 31.614 | 4.356 to 6.180 | 20.524 | 113 | 1.4970 → 1.4554 |
| 4 | ibcj03kdq → ibcj08j0q | 838885 | 688 | 0.997307 | 17.277 → 30.855 | 10.522 to 12.503 | 21.094 | 118 | 1.2785 → 1.4556 |
| 5 | ibcj01u3q → ibcj06zpq | 845488 | 698 | 0.995039 | 21.778 → 28.321 | 4.474 to 6.044 | 21.783 | 117 | 1.3465 → 1.4703 |
| 6 | ibcj06zjq → ibcj08j0q | 886816 | 750 | 1.000229 | 14.883 → 31.826 | 12.976 to 15.762 | 21.146 | 120 | 1.2565 → 1.4434 |

### Matched runs without sky coordinates

Same Apple silicon host and inputs per pair, one CLI run or one Siril 1.4.6 script per trial, five alternating fresh processes. No enforced cache flush or foreground app isolation. The first pair is a dither. Wall time range with median in parentheses, RSS is the maximum reported by `/usr/bin/time -l` in bytes. Files retained by each successful run totalled 4,118,400 bytes for Blood and 12,356,541–12,356,551 bytes for Siril, excluding copied inputs and logs. A failed Siril attempt left a 381-byte sequence file. All repeats for each application and pair agreed on completion and pixel hashes. The comparison exited nonzero for three missing outputs.

| Pair | Blood seconds | RSS | Siril completions | Siril seconds | RSS |
| --- | --- | ---: | ---: | --- | ---: |
| 1 | 0.06–0.07 (0.06) | 29605888 | 5/5 | 0.48–0.51 (0.49) | 57229312 |
| 2 | 0.07 (0.07) | 26869760 | 0/5 | 0.42–0.43 (0.43) | 47022080 |
| 3 | 0.07 (0.07) | 26869760 | 0/5 | 0.41–0.42 (0.41) | 47054848 |
| 4 | 0.07 (0.07) | 29769728 | 5/5 | 0.47–0.48 (0.47) | 57114624 |
| 5 | 0.07–0.08 (0.07) | 26886144 | 5/5 | 0.47–0.48 (0.48) | 57262080 |
| 6 | 0.07 (0.07) | 26918912 | 0/5 | 0.42–0.43 (0.43) | 47316992 |

Matched outputs use the pinned pixel grid. The Siril first registered frame reproduced original values within 0.000402 at p99.9 after multiplying by 65535. Each common case had 128 widths. The intervals are Blood minus Siril.

| Pair | Siril flux ratio | Siril sky scatter | Siril SNR | Paired SNR change, 95% | Siril → Blood FWHM |
| --- | ---: | ---: | ---: | --- | --- |
| 1 | 0.996980 | 21.408 | 30.780 | −0.298 to −0.139 | 1.4148 → 1.4271 |
| 4 | 0.975269 | 22.665 | 24.488 | 1.469 to 2.810 | 1.2962 → 1.4512 |
| 5 | 0.994646 | 22.133 | 28.527 | −0.301 to 0.056 | 1.4994 → 1.4709 |

Blood completed all 30 attempts with lower peak memory and wall time in the three common cases. Siril completed 15. **The no-loss comparison fails.** On the dither, Blood lost measurable SNR to Siril. Against a separately solved WCSLIB projection with interpolating cubic B-splines, all six intervals were negative (−0.382 to −0.128, −0.465 to −0.189, −0.285 to −0.037, −0.328 to −0.095, −0.323 to −0.112 and −0.306 to −0.063). This reference had more information and used a different kernel. Isolate geometry from interpolation on the development fields. Compare fitted widths on common stars and aperture bias at the same time. Freeze new settings before a new independent test. Never count failures as low-quality output.

At the frozen revision the four browser workflows and web suite passed again. Desktop and phone cancellation measured 32.68 and 32.79 ms respectively. The local matched gallery contains 32 pairs with 64 checksummed images. Both Chrome and WebKit loaded all comparisons and switched between individual views.

The [controlled resampling experiment](field-sampling.md) follows this baseline. Keep the measurements above as evidence for the original four-sample implementation.
