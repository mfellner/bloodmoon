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
