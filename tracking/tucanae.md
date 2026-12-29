# Independent star fields in 47 Tucanae

## Local 90 · Selection before access

Use public [HST programme 11677](https://doi.org/10.5270/esa-sqgmtq5), PI Harvey Richer. The [observational survey](https://doi.org/10.1088/0004-6256/143/1/11) includes parallel WFC3/IR fields. Use [the ESA Hubble archive](https://hst.esac.esa.int/) for selection and [MAST](https://mast.stsci.edu/) for calibrated `_flt.fits` files. Original science exposures remain outside Git. This is a relative registration test using already calibrated exposures, separate from dark, bias or flat validation.

The [frozen manifest](tucanae.json) has SHA-256 `f374b033975dc1f6433c0a11179ed88f18b0e32de7c0eedfe76d8507903a5c33`. Select level 2 HST WFC3/IR observations from `ehst.archive` (proposal 11677) of ≥1,000 seconds. Each triple is a reference F160W, source F160W and separate F110W exposure for identifying stars. Use the first polygon edge in the archive footprint for approximate orientation. Pointing, filter and exposure alone determine the selection. Visit 13 had one prior exploratory download and is excluded in full.

- Development uses four pairs across visits 14, 17 and 19. Test a dither, a nearby rotated field, a long offset and a second dither.
- Validation uses six pairs across visits 10, 18, 22, 23 and 24. Visit 10 is a separate field. The other visits overlap the development sky with independent exposures. They include two offsets through intermediate visits and the long direct 24 → 23 comparison. Count repeat exposures explicitly. Use 10o4 against 24u6 as a real non-overlap control in both orders. Never use validation measurements to change the frozen candidate.
- Download only the seven development products first. Keep the 11 validation products untouched until freezing the measurement script. Record hashes on receipt. Verify proposal, target root, filter, exposure, dimensions, finite pixels, available FITS checksums and data identity before and after each run.

## Measurement protocol

Keep `81081153` as the original candidate. Use untouched SCI samples for both engines. Strip sky coordinates from their input copies. Verify the separate WCS controls at the same 169 points used for [Omega Centauri](omega-centauri.md). Never pass F110W, DQ, uncertainty arrays, headers with coordinates or external detections to the registration algorithm.

Measure independent centroids on a 9 × 9 patch with a local outer background and ten Gaussian reweighting steps (σ 1.1 px). Require an isolated 7 × 7 maximum, clean central 5 × 5 DQ, peak above the full-frame median by 10 robust σ, peak above local background by at least 10 ERR and movement below 1.1 px. For each F160W detection project the F110W measurements via WCSLIB and use unambiguous mutual nearest neighbors within one pixel with the second neighbor more than 1.2 pixels away. Compare the two measured F160W centroids of the same F110W detection. Never cut on their discrepancy or on fit residual. The independent passband is an identity check. It cannot provide an absolute plate reference. Test insufficient coverage as a failure.

Use [the existing geometry protocol](omega-centauri.md#relative-field-registration) and [all seed exclusions](unsolved-fields.md#image-thresholds-fixed-before-testing-the-six-reused-pairs). Require at least 32 fit plus check pairs, 250 disjoint external positions after exclusions, RMS strictly below same-star affine and ≤0.5 pixel, no worse p95 in any populated corner, center and at least one populated corner in each pair and all four corners across the split. Report empty regions. A selected affine cannot establish improvement over itself.

Use [the frozen sampling thresholds](field-sampling.md#reused-validation-protocol), exact reference outside overlap and ≤1 float32 step inside. Require ≥100 usable common stars and ≥50 paired widths, median absolute departure of the aperture ratio from unity ≤1% (absolute value after taking the median), FWHM no more than 2% wider than WCSLIB with a SciPy spline and no measurable paired sky SNR deficit against affine, WCSLIB or any successful Siril comparison. Use the original 2,000 draws and seed 42. For validation run five alternating trials per engine, with missing matches counted separately. No claim from a case missing enough independent evidence.

## Development evidence

Selection frozen at `2ea305e5`. The [first seven hashes](tucanae-sha256.json) are local SHA-256 receipts from MAST. No CHECKSUM or DATASUM cards were present. File verification used the manifest fields above, FITS structure, SCI, ERR, DQ and round-trip tests. Five unique science exposures share two witnesses. For a fresh local run with Astropy, NumPy, SciPy, curl and Siril 1.4.6, use an empty results directory. The script creates the last directory itself. It never gives either engine the F110W files or WCS controls.

```sh
python3 tests/tucanae.py "$CACHE" --split development --fetch \
  --prepare "$RESULTS" --compare "$CLI" "$SIRIL"
```

Frozen [sampler](field-sampling.md) CLI `6d7376398c9d92e1cc2524f4b36e8511a71978f9615e2a153e62aae94d2d1f10`. All four means matched independent interpolation exactly across 4,112,784 pixels. All input hashes stayed unchanged. **Exit 1**. The first pair retained an affine model and the fourth increased p95 in one corner from 0.113146 to 0.119115 px. The third pair had no witness in the first corner. Total disjoint corner counts across comparisons were 239, 185, 229 and 203. Every populated corner for pairs 2 and 3 improved.

| Pair | Shared → independent | Affine → measured RMS px | Measured RMS 95% | Matched | Center | Result |
| --- | ---: | --- | --- | ---: | ---: | --- |
| 14d1 → 14dr | 1181 → 1176 | 0.075520 → 0.075520 | 0.072923–0.078583 | 123 | 332 | Tie |
| 14d1 → 17ms | 1031 → 1027 | 0.094287 → 0.069540 | 0.061789–0.078937 | 119 | 325 | Pass |
| 17ms → 19bz | 910 → 903 | 0.223968 → 0.088397 | 0.080764–0.097295 | 107 | 314 | Pass |
| 19bz → 19de | 1131 → 1119 | 0.064603 → 0.063141 | 0.061050–0.065222 | 126 | 327 | Corner loss |

All four passed flux and width controls but lost sky-only SNR against both references. The corresponding affine intervals each included zero. Widths below are the common WCSLIB and Blood Moon star subset. Intervals use paired median differences. This is a different sky from Omega Centauri.

| Pair | Stars / widths | Aperture ratio | FWHM WCS → Blood | SNR Blood | vs WCS | vs Siril |
| --- | ---: | ---: | --- | ---: | --- | --- |
| 1 | 1118 / 128 | 1.000147 | 1.4796 → 1.4911 | 74.484 | −0.361 to −0.148 | −0.894 to −0.503 |
| 2 | 993 / 127 | 1.000684 | 1.4024 → 1.4047 | 74.449 | −0.255 to −0.096 | −0.598 to −0.349 |
| 3 | 862 / 128 | 0.999570 | 1.4169 → 1.4175 | 86.293 | −0.211 to −0.062 | −0.853 to −0.492 |
| 4 | 1070 / 126 | 1.000497 | 1.3821 → 1.3863 | 88.525 | −0.221 to −0.079 | −1.000 to −0.616 |

Each engine ran once per development pair, alternating the first engine. Blood Moon took 0.05 s each with peak RSS ≤24,969,216 bytes. Siril took 0.40–0.42 s with peak RSS ≤58,081,280 bytes. These are exploratory timings. No claim about performance on long sequences. Siril aperture ratios were 1.004862, 1.004350, 1.003785 and 1.004890. Its widths were 1.5167, 1.4205, 1.4551 and 1.3997 px.

### Next test before opening validation

The original five sampling controls with both coordinate sets reproduce the loss even with the telescope coordinates. SciPy spline on measured coordinates is close to WCSLIB but also below Siril. On the combined development sets only, check whether compact, phase-symmetric interpolation can reduce wing errors without changing the mean, input values, aperture, sky region or weights. Test a four-sample kernel with continuous slope and zero-sum symmetric fourth-degree correction, a derivative-corrected six-sample spline, wider cardinal and Lanczos controls. Require constant and linear precision, reflection symmetry, exact integer samples, the same 1% flux and 2% width bounds and all previous SNR checks. Check synthetic faint stars over subpixel phase, including negative backgrounds and correlated noise. Record any trade-off in ringing or centroid bias. A lower sky MAD alone cannot demonstrate accuracy. Keep the 11 reserved products sealed until a development candidate warrants testing.

## Local 91 · Phase and aperture controls

Development failure test. Require unity and linear response, symmetric support and integer interpolation to 3 × 10⁻¹⁵ in double precision. Check the same WCS and Siril intervals and width and flux limits on the combined nine **development** pairs. Use the same covered stars, radii, detection masks, moment and FWHM measurements throughout. Vary only the resampler. First compare the seven controls above, then apply the same symmetric central corrections at the midpoint to the fourth and sixth order centered derivative, local spline, eight-point and Lanczos controls.

Before analytic-source measurements, integrate a normalized circular Gaussian over each pixel, offset by subpixel phases on both axes with σ of 0.6, 0.9, 1.3 and 1.8 pixels. Use a constant negative background. Measure aperture bias relative to the true reference, peak undershoot, centroid and total flux. Require |median aperture error| ≤1% at each width, worst full centroid error ≤0.05 pixel, negative lobes no deeper than 2% of the actual peak in the two-frame mean and total flux within 10⁻⁵. Compare exact aperture-noise amplification including covariance for independent white and spatially correlated inputs. Propagate each circular aperture back onto its original pixels. Report that error even if sky MAD improves. Do not select a method with greater median aperture-noise variance at fixed signal than the local spline without further independent evidence.

### Eight-sample interpolation

[Phase controls](../tests/phase_stars.py) used 512 scrambled Sobol samples with seed 42 plus four edge and midpoint cases. [The comparison](../tests/sampling_controls.py) covered these four pairs and the five Omega Centauri development pairs. No reserved file contributed to selection. Use the same CLI for the maps, an existing development comparison directory (`TUC`), stripped Omega Centauri development images (`OMEGA`), and the first Omega Centauri Siril development trial (`DITHER`). Use new paths for results. Only the coefficient derivation needs mpmath 1.3.0.

```sh
python3 tests/phase_stars.py phase.json
python3 tests/sampling_controls.py "$CLI" "$TUC" "$OMEGA" "$DITHER" local
for family in initial refined
do
  python3 tests/phase_stars.py "$family.json" --family "$family"
  python3 tests/sampling_controls.py "$CLI" "$TUC" "$OMEGA" "$DITHER" "$family" --screen "$family.json"
done
python3 tests/passband.py --print
```

- None of the first 12 controls passed the nine development cases. The quartic correction improved the sky statistic but broadened the first pair by 2.75%. Nine methods increased white or correlated aperture variance compared with the six-tap baseline. Three also produced negative lobes beyond 2%.
- Solve instead for a fractional delay at phase t with offsets −3 through +4. Minimize the integrated squared shift error from DC to 85% of Nyquist (averaged over the band) plus 1/8 of the squared distance from linear interpolation. Constrain the zeroth, first and second moments to 1, t and t². This gives a symmetric shift response and an exact sample on the grid. The [Blood implementation](../src/passband.blood) uses even and odd polynomials derived from this system. It computes the weights once per axis and projected pixel. Replicate neighbors outside the input after the coverage check. Tiled reads include three preceding and four following rows. Retain the old kernel for Solved field.
- In the initial sweep, 20 of 48 constrained candidates met all analytic limits. None passed all nine image cases. The best missed the first Siril interval. The second sweep fixed support at eight samples, checked 24 candidates including repeats and kept 10 passing all development screens. We chose `r4_85_8_2_linear` for the smallest worst width change (2.94% sharper), low ringing, aperture variance and bias. The 2% broadening limit and all other gates stayed fixed. Selection on these data is a source of optimism.
- On the analytic stars, peak undershoot fell from 1.511% to 0.807%. The largest absolute median aperture bias over the four widths was 0.235%. Against two independent unresampled inputs with the same aperture, median aperture variance ratios changed from 0.988263 to 0.981867 for white noise and from 1.000674 to 0.994507 for noise correlated by a σ 0.7 px Gaussian. The full transpose check reproduced the aperture integral within 10⁻¹⁴. These models do not include readout defects, signal-dependent Poisson noise or source blending.
- [Direct matrix inversion](../tests/passband.py) compared with independent 75-digit derivation and the checked-in coefficients at 65,537 phases. Maximum weight error 8.89 × 10⁻¹⁶ or less. All three moment errors ≤5 × 10⁻¹⁶. The old CLI failed the one-step oracle and the eight-tap impulse test. New local binary SHA-256 `9203b519ed6792cf8833160295c71adbf776a9bce98b202592d46a10b483c490`. Of 9,253,764 pixels on both development sets, one differed by one float32 step. All others agreed exactly. Uncovered pixels were exact.

| Pair | Flux ratio | FWHM WCS → Blood | SNR vs WCS | SNR vs Siril |
| --- | ---: | --- | --- | --- |
| 1 | 1.004950 | 1.4796 → 1.4363 | −0.007 to 0.254 | −0.244 to 0.077 |
| 2 | 1.005218 | 1.4024 → 1.3800 | −0.016 to 0.195 | −0.368 to 0.026 |
| 3 | 1.003494 | 1.4169 → 1.3920 | 0.100 to 0.488 | −0.169 to 0.225 |
| 4 | 1.004499 | 1.3821 → 1.3681 | 0.042 to 0.287 | −0.228 to 0.149 |

The 47 Tucanae **development command still exited 1**, for geometry on pairs 1 and 4. Every image-quality gate passed. No change to stellar positions or model selection. Median aperture bias increased on these four pairs and stayed within 1%. The five Omega Centauri development ratios range from 0.993279 to 1.002578. Their intervals against the sky spline all include zero. The dither interval against Siril is −0.197 to 0.127 and against affine is −0.107 to 0.002. The latter is especially close to failure. The first 47 Tucanae timings with eight taps (0.07–0.08 s vs 0.05 s previously) overlap other local jobs. Repeat the cost comparison in isolation.

The first Wasm build failed until the shared unit was listed in `web/build.sh`. The integrated rerun passed `make mac-test web-test` and 300 Blood tests. Both previous checkpoint keys were rejected with every file intact. Calibrated means, reports, session restoration, cancel and retry, undo, bad light and FITS reopen matched the CLI. Mac headless cancel handling took 2.68–3.56 ms during registration and 5.98–10.79 ms during combination. Browser cancellations took 30.31 and 29.36 ms locally.

### Validation commitment

Freeze this sampler, detector, geometry and measurement code. The sampling candidate passes the development screens and merits a separate test. Run the reserved 11 products once for the six comparisons and the non-overlap control. Also rerun the six reused Omega Centauri pairs and report those separately. Keep the two development geometry failures open even if the new exposures pass. Joint fitting will require additional independent exposures.

### Frozen c4390788 · reused Omega Centauri controls

All 6,169,176 pixels matched the reference implementation exactly. All six flux, affine and independent sky checks passed. The [Siril comparison](unsolved-fields.md#matched-runs-without-sky-coordinates) exited 1 because three pairs had no registration in Siril. Both scripts verified the frozen CLI and same input order. Each trial retained 4,118,400 bytes here and 12,356,541–12,356,551 bytes in successful Siril trials.

| Pair | Flux ratio | WCS → Blood FWHM | SNR vs WCS | SNR vs Siril | Blood s median [range] | Siril s median [range] |
| --- | ---: | --- | --- | --- | --- | --- |
| 1 | 0.994816 | 1.3861 → 1.3542 | −0.095 to 0.125 | −0.123 to 0.135 | 0.08 [0.08–0.08] | 0.48 [0.48–0.48] |
| 2 | 1.004341 | 1.4123 → 1.3911 | −0.183 to 0.098 | No match | 0.09 [0.09–0.10] | 0.42 [0.41–0.42] |
| 3 | 1.001208 | 1.4388 → 1.4176 | −0.142 to 0.166 | No match | 0.09 [0.09–0.09] | 0.41 [0.41–0.41] |
| 4 | 1.000638 | 1.4227 → 1.4040 | −0.153 to 0.150 | 1.863 to 3.175 | 0.10 [0.09–0.10] | 0.47 [0.46–0.48] |
| 5 | 0.996978 | 1.4446 → 1.4259 | −0.029 to 0.182 | −0.040 to 0.494 | 0.10 [0.10–0.10] | 0.47 [0.47–0.47] |
| 6 | 1.005221 | 1.4024 → 1.3773 | −0.168 to 0.083 | No match | 0.10 [0.10–0.10] | 0.42 [0.42–0.42] |

Peak RSS at most 29,917,184 and 57,360,384 bytes respectively. Blood Moon completed 30/30 and Siril completed 15/30. The remaining timings are time to failure. The common WCS width sets contained 127, 128, 128, 128, 127 and 126 stars. Changes in which fits are usable also change the reference median.

### Reserved 47 Tucanae results

At `c4390788` and the same CLI digest recorded above, downloaded the [11 reserved products](tucanae-sha256.json) after the freeze. Seven unique F160W lights and four F110W witnesses. All 18 recorded digests matched on recheck. The acquisition dates, centers and filter assignments are in [the locked manifest](tucanae.json). The first pair lies on a separate field. The other five pairs share some sky and exposures. The stated bootstrap intervals do not account for that dependence.

```sh
python3 tests/tucanae.py "$CACHE" --split validation --fetch \
  --prepare "$NEW_RESULTS" --compare "$CLI" "$SIRIL"
```

Both orders of the intentionally unrelated fields were rejected. Both engines completed 30 of 30 matched runs. All 6,169,176 mean pixels agreed with the independent oracle exactly. Every SNR, aperture and width check passed. **The command exited 1.** The first two dithers retained the affine fit and tied it on the external stars. The strict improvement gate failed twice. It passed for the other four. Corner order follows the array quadrants in `omega.regions`. The first and third corners had no checks for pairs 4 and 6. The totals over comparisons were 320, 381, 376 and 444. All populated corners on the quadratic fits improved.

| Pair | Source | Matches / independent | Affine → final RMS px | Final 95% | Worst populated corner p95 px |
| --- | --- | ---: | --- | --- | ---: |
| 1 | 10o4 → 10oe | 165 / 1200 | 0.055172 → 0.055172 | 0.053526–0.056873 | 0.107649 |
| 2 | 24u6 → 24v5 | 108 / 1667 | 0.062658 → 0.062658 | 0.060597–0.064988 | 0.114588 |
| 3 | 24u6 → 18sv | 120 / 1766 | 0.158854 → 0.072971 | 0.067683–0.079069 | 0.114593 |
| 4 | 18sv → 22lp | 98 / 729 | 0.221398 → 0.095040 | 0.084374–0.106273 | 0.103108 |
| 5 | 22lp → 23pn | 111 / 1558 | 0.075031 → 0.064866 | 0.060045–0.071642 | 0.166474 |
| 6 | 24u6 → 23pn | 63 / 528 | 0.228109 → 0.097449 | 0.081824–0.114696 | 0.145067 |

| Pair | Stars / widths | Flux ratio | WCS → Blood FWHM | SNR vs affine | vs WCS | vs Siril |
| --- | ---: | ---: | --- | --- | --- | --- |
| 1 | 1158 / 128 | 1.005976 | 1.4648 → 1.4226 | 0 | 0.056 to 0.458 | −0.326 to 0.136 |
| 2 | 1593 / 128 | 1.004641 | 1.4376 → 1.4097 | 0 | 0.071 to 0.350 | −0.222 to 0.096 |
| 3 | 1675 / 127 | 1.003755 | 1.4484 → 1.4156 | −0.063 to 0.143 | 0.101 to 0.406 | −0.200 to 0.062 |
| 4 | 679 / 128 | 1.003127 | 1.4220 → 1.3957 | −0.158 to 0.236 | 0.103 to 0.487 | −0.399 to 0.105 |
| 5 | 1489 / 127 | 1.004714 | 1.4051 → 1.3937 | −0.030 to 0.044 | −0.006 to 0.241 | −0.250 to 0.085 |
| 6 | 499 / 128 | 1.002576 | 1.4135 → 1.3919 | −0.229 to 0.266 | −0.073 to 0.411 | −0.367 to 0.394 |

The paired Siril intervals span zero. This does not establish exact equivalence. Blood Moon had narrower fitted cores here. Both showed positive median aperture biases. Compare normalized apertures with matched seeing before inferring photometric calibration.

| Pair | Blood s median [range] | Siril s median [range] | Peak RSS bytes Blood / Siril | FWHM Blood / Siril | Median sky SNR Blood / Siril |
| --- | --- | --- | ---: | --- | --- |
| 1 | 0.08 [0.08–0.09] | 0.35 [0.34–0.35] | 25165824 / 57753600 | 1.4226 / 1.5079 | 123.219 / 125.191 |
| 2 | 0.07 [0.07–0.07] | 0.42 [0.42–0.42] | 25100288 / 57688064 | 1.4097 / 1.4650 | 94.778 / 94.573 |
| 3 | 0.08 [0.08–0.08] | 0.42 [0.41–0.42] | 25100288 / 58064896 | 1.4156 / 1.4767 | 87.969 / 87.922 |
| 4 | 0.06 [0.06–0.07] | 0.41 [0.40–0.41] | 26558464 / 57802752 | 1.3957 / 1.4383 | 84.287 / 85.646 |
| 5 | 0.08 [0.08–0.08] | 0.40 [0.40–0.40] | 25100288 / 57901056 | 1.3937 / 1.4223 | 111.125 / 111.828 |
| 6 | 0.05 [0.05–0.05] | 0.39 [0.39–0.40] | 25165824 / 57671680 | 1.3919 / 1.4476 | 88.893 / 90.091 |

Both engines received the same two stripped images. Wall time includes process startup and output, at 0.01 s precision. Retained working files were 4,118,400 bytes here and 12,356,548–12,356,560 bytes in Siril. This is a one-machine, single-thread comparison using [the scripted Siril 1.4.6 options](../tests/field_siril.py). It does not measure a full reduction, peak scratch space or blind identification.

## Local 92 · Registration memory and interpolation time

The new interpolation cost is visible in an alternating comparison against the older six-tap method. Ten trials after a warm-up gave median process wall times of 82.809 → 105.150 ms for the second development pair in Omega Centauri and 59.898 → 84.831 ms for the second in 47 Tucanae. Preserve the final maps, pair lists and masters byte for byte while reducing that overhead. Use [the cost driver](../tests/field_cost.py), empty work paths and the development inputs above. Include a 512 × 512 synthetic pattern with four stars per cell.

```sh
python3 tests/field_cost.py "$FROZEN" "$OPTIMIZED" "$OMEGA" "$TUC" "$NEW" --trials 12
```

- A maximum of 400 stars × 56 patterns gives 22,400 rows per list. The one-based heads, links, counts and center IDs fit in 16 bits. Index arithmetic stays in 64 bits. In the pessimistic case of 9 bins × 64 candidates × four increments for every pattern, the sum is ≤51,609,600. Each vote fits in 32 bits. All measurements and comparisons remain double precision. Test 400 centers, index 399, both 401-center refusals, strongest and weakest vote cutoffs and both corners of the bucket grid. The last bucket touched by the highest legal coefficient has index 6,888. Zero is the first touched by the lowest. The previous large-copy lint advisory cleared.
- Inlining the original general row lookup regressed the Omega Centauri median from 102.924 to 106.202 ms in all ten pairs. Drop that version. Borrow contiguous eight-sample slices only for full interior support. Keep the edge path, exact weight order and overflow fallback. Compute the current output row and column once per span. Inline the coefficient polynomials. Test row extrema, truncated tiles, negative values, all channels and frames without overlap.
- Compare `c4390788` against CLI SHA-256 `7b7f89baeb52106a9a1250892518a0536b4872895fd6fae4944a9650edcb556e`. Same Mac, inputs and one process per timing. Use the high-resolution host clock around `/usr/bin/time -l` and record both max and median RSS. An unrelated public data download continued in the background. All 21 complete masters and 42 reports from both HST sets were identical, including the previously reserved cases. This is a regression rerun.

| Case | Median ms before → after | Median RSS bytes | Max RSS bytes | Faster runs |
| --- | --- | --- | --- | ---: |
| Synthetic field CSV | 42.189 → 39.746 | 16670720 → 13582336 | 16678912 → 13598720 | 12 / 12 |
| Synthetic mean | 60.774 → 53.274 | 17301504 → 14254080 | 17301504 → 16269312 | 12 / 12 |
| Omega field CSV | 39.297 → 37.886 | 23396352 → 22822912 | 25296896 → 22839296 | 12 / 12 |
| Omega mean | 106.549 → 88.333 | 26976256 → 26509312 | 27541504 → 26525696 | 12 / 12 |
| Tucanae field CSV | 19.963 → 19.776 | 20103168 → 19562496 | 20119552 → 19562496 | 10 / 12 |
| Tucanae mean | 86.624 → 67.996 | 25100288 → 25149440 | 28835840 → 25165824 | 12 / 12 |

A separate 12-pair rerun with `--different-kernel` against the historical six-tap binary measured 52.058 → 51.903, 82.166 → 86.860 and 59.383 → 66.535 ms for the three stack cases. The new sampler remains 5.7% and 12.0% slower respectively on the two real pairs, with 196,608 bytes higher median RSS on the latter. The older method failed the four development SNR checks. Cross-kernel trials require different masters but identical reports. Retain the cost alongside the accuracy results.

`make mac-test web-test` passed 301 Blood tests with no large-copy advisory. Synthetic dither, turn, reflection and flip passed, with blank, sparse, unrelated, grid, duplicated, symmetric, shuffled and truncated inputs rejected. The calibrated Mac and web replays passed again. Headless Mac cancellation took 2.40–3.40 ms during registration and 4.98–8.38 ms during combination. Browser cancellations took 36.37 and 32.57 ms. No physical touch or spoken accessibility claim.

## BM-081 · check the four existing failures

29 December 2026. A [current geometry rerun](../tests/field.py) of the four problem pairs with `registration star-field` and `star-pairs` on the coordinate-free SCI inputs reproduced every failure. CLI SHA-256 `ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c`. The two former validation pairs are now known cases. Do not recast these measurements as a new independent validation.

| Split and pair | Internal affine → quadratic check RMS, px | External affine → selected RMS, px | Outcome |
| --- | ---: | ---: | --- |
| Development 1 | 0.051645 → 0.051304 | 0.075520 → 0.075520 | Affine tie |
| Development 4 | 0.064534 → 0.061118 | 0.064603 → 0.063141 | Corner 4 p95 grew from 0.113146 to 0.119115 |
| Validation 1 | 0.149817 → 0.151741 | 0.055172 → 0.055172 | Affine tie |
| Validation 2 | 0.206828 → 0.205007 | 0.062658 → 0.062658 | Affine tie |

For the first two validation pairs the largest internal discrepancies were 0.9211 and 1.0362 px. Their median internal distances were 0.0379 and 0.0465 px. Both largest discrepancies are in check rows. Never select stars by the error in a fit or check row.

Bound the next test to cleaner measurements of already identified stellar peaks. Use the same input pixels, initial seed and candidate order. Compare a five-parameter circular Gaussian plus local sky with a circular Moffat profile of fixed index 2.5 integrated over each pixel. Model the central 5 × 5 signal, require a positive source, source width between one and twelve pixels, profile RMS ≤5% of fitted peak and movement under 1.1 pixels. Reject a pair whose sky-subtracted aperture ratio differs from the common median by over a factor of two. Do this before assigning every fourth retained pair to the check set. No sky positions, plate metadata, cross-filter measurements or transform residuals may affect that choice. Include planted phase, contamination and sparse controls. Keep the 5% and 0.001 pixel improvements and all [original numerical conditions](#measurement-protocol). Evaluate the development screen first. Do not advance a failing method to the other fields. Preserve the existing affine fallback when evidence does not justify a curve.

### BM-081 · Development decision

Reproduce the [profile screen](../tests/tucanae_profiles.py) with `python3 tests/tucanae_profiles.py CLI DEVELOPMENT NEW_REPORT.json` using the four `tests/tucanae.py` development subdirectories and the executable above. Exit 1 is the failed science screen. Without arguments it runs only the planted checks. See [measurements and input hashes](tucanae-profiles.json).

All 81 subpixel phases per method recovered the planted center within 0.000113 px, using finer quadrature for generation. Both methods rejected the impulse and blended peaks. Sparse and concentrated controls failed safely. For the Gaussian, internal affine → quadratic RMS was 0.049752 → 0.048251, 0.078189 → 0.040723, 0.209175 → 0.045399 and 0.054426 → 0.050202 px. Pair one improved only 3.02%, short of 5%. The integrated Moffat retained 5, 6, 3 and 2 pairs against a minimum of 32. Neither method qualified for a new external check. No validation pixels tested with either candidate, no change to the production estimator and no reduction of the corner requirement. Keep BM-081 open for the original two ties and the development regression.

### BM-081 · Bound the undersampling check

The circular profile screen improved development pair one by only 3.02%. The remaining question is whether a common departure from a circular profile biases centers at different positions inside the detector pixels. Test one empirical correction on **only the four development pairs**. No field-coordinate intervention. Keep the two former validation ties and the earlier corner increase as regressions.

Reuse `tucanae_profiles.py`, the same coordinate-free input hashes and `star-pairs` order. Keep the 5 × 5 Gaussian qualification, width, scatter, displacement, peak, flux ratio, spatial coverage and disjointness rules. Set aside every fourth retained pair once. Separately for each detector image, fit a Gaussian times terms of even **total** degree 0, 2, 4 and 6 in the two scaled pixel coordinates. This models centrally symmetric departures, including ellipticity, without allowing a linear offset to masquerade as a shift. Give each training star the same weight after sky and amplitude normalization. Alternate four times with local center, width, amplitude and sky estimation. No check pixels may train the shape. No position, external reference, transform error or F110W data may select a stamp. A failed refinement cannot be dropped or replaced.

Verify subpixel phases, impulse, blend, sparse coverage and independence from the check stamps first. Require ≤0.02 px maximum error on noiseless planted symmetric profiles. Retain the original 5% and 0.001 px improvements for all four pairs, at least 32 pairs and all RMS and maximum-error limits. Require all original external coverage, strict affine and every populated corner criterion before considering application changes. If a stage fails, preserve the measurements, stop there and move on. No other templates or searches on these results.

### BM-081 · Template result

Job 12192, `ff849d5`. Reproduce the planted controls with `python3 -B tests/tucanae_template.py` and append `CLI DEVELOPMENT NEW_REPORT.json` for the four development cases. Both sets of 81 phases passed. Worst errors were 1.25 × 10⁻¹⁵ px without noise and 0.005681 px with the fixed perturbation. Replacing the unused check stamps left the trained profiles and training results identical.

The [development screen](tucanae-template.json) failed. Exactly six initial rejections per pair and no contrast rejections left 117, 113, 101 and 120 matches, identical to the earlier Gaussian screen. Pairs one, two and four each had a failed refinement. None was removed. Pair three alone passed, with 0.205716 px affine, 0.040114 px fitted, 0.039338 px check RMS and 0.145699 px maximum. The all-pairs assertion failed, so no external fits were attempted. Retain the production estimator and the two unresolved affine ties and corner regression. End this investigation.
