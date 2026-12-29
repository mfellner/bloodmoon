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
