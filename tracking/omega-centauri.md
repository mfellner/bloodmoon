# Omega Centauri field checks

## Inputs and credit

We used public NASA/ESA Hubble Space Telescope WFC3/IR observations from [MAST](https://archive.stsci.edu/), operated by STScI, program 11928, PI V. Kozhurina-Platais. STScI is operated by AURA for NASA. See the [WFC3 calibration report](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/documentation/instrument-science-reports-isrs/_documents/2013/WFC3-2013-14.pdf) and [geometric distortion calibration](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/uvis-and-ir-distortion-calibration). These are native F160W FLT products, 1014 × 1014 pixels, each about 253 seconds. The [exposure list and digests](omega-centauri.json) contain the first and third exposures of visits 01, 04 and 07 for development and 02, 05 and 09 for validation. The split was fixed from archive metadata before retrieval. Plan SHA-256 `66bed6b19214efbd05ef35a1eeb53c9a5ded383bf74ff20ac0bfd73eae008f4e`. The fields overlap. This tests unseen exposures of the same cluster.

Reference positions come from Häberle et al., [oMEGACat II](https://doi.org/10.3847/1538-4357/ad47f5), [astrometry.fits](https://doi.org/10.5281/zenodo.11104046), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The input has 1,482,835 entries. The script selects the authors’ high-quality proper-motion subset, propagates the relative motions from 2002.5 and applies a common motion estimated from 527 sources in the same sky area. This estimate uses data from the European Space Agency’s [Gaia mission](https://www.esa.int/Science_Exploration/Space_Science/Gaia), processed by the Gaia Data Processing and Analysis Consortium. National institutions, especially those in the Gaia Multilateral Agreement, fund DPAC. The query and the two medians in milliarcseconds per year appear in the [script](../tests/omega.py). See the [Gaia DR3 source model](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html). The direct bright Gaia sample was unsuitable for this detector. Only 3–10 sources per development frame had unflagged 5 × 5 neighborhoods.

## Frozen plate test

Run the following on Apple silicon with Python 3, Astropy, NumPy, SciPy and curl. Set `CLI` to the executable, `DATA` to a public-data cache and `RESULTS` to a new work directory. The explicit fetch flag downloads the catalog and six source files per split. Later archive reprocessing can change bytes. Stop if a digest differs. The repository contains no images or source catalogs.

```sh
python3 tests/omega.py "$CLI" "$DATA" "$RESULTS" --split development --fetch
python3 tests/omega.py "$CLI" "$DATA" "$RESULTS" --split validation --fetch
```

Extract SCI into single-image FITS, unchanged in electrons per second. Check all samples and the WCS at 169 points. For the independent measurements, reject any peak with DQ flags in the central 5 × 5 pixels. Use 7 × 7 local maxima above 500 electrons per second, an outer background estimate and ten Gaussian-weighted centroid iterations. Use the archive WCS only to associate catalog entries within one pixel with the next candidate beyond 1.2 pixels. This favors unambiguous sources. Catalog positions and reference plate calibrations can share systematic errors. This test measures a field fit with known correspondences. It cannot establish blind identification or absolute astrometric accuracy.

Select 64 positions near the centers of an 8 × 8 grid without sorting by fit error. The two fits train on the same 48. Reserve every fourth position for model selection. Require at least 15% and 0.001 pixel improvement and no miss above two pixels on the supplied stars. Compare the resulting FITS with Astropy on at least 500 **other** measured stars per exposure. Require at least 40 in each outer corner and the center. A corner is the outer quarter of the width and the outer quarter of the height. The center is the middle half on both axes. Require RMS below linear and at most 0.5 pixel with no increase in the 95th percentile in any corner. Require all output pixels unchanged. The reported intervals use 1,000 resamples of the occupied grid cells conditional on the fitted plate. They omit systematic catalog and association errors.

CLI 0.4.28 rejected all six development CSVs at 12 decimal places. For example, `ibcj01ttq` needs 4,347 bytes. Rounding to nine places made all six operations work in a diagnostic run. The test retains all twelve places. The candidate accepts the 64-star recipe and its bypass marker in edit history. Other operations retain their original bounds. The source CSV limit remains 32 KiB.

## Field results

The same local development CLI for 0.4.29 and the same numerical script ran on both splits, SHA-256 `8351b0b27929ad6853ae586226902e662334082a83e74c602d54b1e0a2205700` and `0a699dd4b41f6ab0403cc039e91c74042e3b6fb557d8b48a1c1fe9320b607144` respectively. Each pair below gives linear then quadratic error in pixels. The 16 checks are separate from the additional stars. The last column compares the largest of the four corner percentiles under each model. Each individual corner improved in every exposure.

| Exposure | Split | Additional stars | Check RMS | Additional RMS | 95% interval | Worst corner p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ibcj01ttq | development | 2011 | 3.7635 → 0.2610 | 3.0655 → 0.1917 | 0.1830–0.2003 | 8.2642 → 0.3988 |
| ibcj01u9q | development | 1821 | 3.8208 → 0.2380 | 3.0816 → 0.1908 | 0.1810–0.2013 | 8.6913 → 0.4108 |
| ibcj04jdq | development | 1964 | 3.8813 → 0.1449 | 3.1618 → 0.1933 | 0.1831–0.2024 | 8.8206 → 0.3907 |
| ibcj04jtq | development | 1924 | 3.9173 → 0.2168 | 3.1439 → 0.2023 | 0.1928–0.2110 | 8.8642 → 0.3968 |
| ibcj07e0q | development | 2006 | 3.9320 → 0.2585 | 3.0956 → 0.1963 | 0.1859–0.2064 | 8.9187 → 0.4456 |
| ibcj07elq | development | 1914 | 3.7939 → 0.2224 | 3.1162 → 0.2158 | 0.2021–0.2295 | 8.6189 → 0.5117 |
| ibcj02dhq | validation | 1930 | 3.9101 → 0.2002 | 3.0962 → 0.1927 | 0.1836–0.2022 | 8.6207 → 0.4659 |
| ibcj02dxq | validation | 1952 | 4.0016 → 0.1834 | 3.1919 → 0.1897 | 0.1790–0.1987 | 8.8007 → 0.5307 |
| ibcj05pfq | validation | 1935 | 3.8387 → 0.1775 | 3.2225 → 0.1996 | 0.1874–0.2124 | 8.9143 → 0.4103 |
| ibcj05pvq | validation | 1984 | 3.7072 → 0.2547 | 3.1045 → 0.1911 | 0.1807–0.2009 | 8.6622 → 0.3454 |
| ibcj09k8q | validation | 1805 | 3.7859 → 0.1252 | 3.0695 → 0.1970 | 0.1872–0.2076 | 8.2187 → 0.4404 |
| ibcj09koq | validation | 1983 | 3.5834 → 0.1755 | 3.0879 → 0.1850 | 0.1767–0.1942 | 8.3287 → 0.3865 |

All FITS data were identical to the native science arrays. No original changed. On the first development exposure, desktop Chrome and phone-sized WebKit accepted the 4,347-byte CSV, refused a nine-pixel change to a check star, kept the successful solution, and passed Undo and Redo. Export matched CLI bytes before and after restoring the full edit history in a fresh page. Run `node tests/omega.cjs "$RESULTS"` after the development trial, with Playwright available. Append the production origin to test a matching deployed build.

Each plate was fitted independently. The six held-out exposures share sky with the development set. Joint registration, independent absolute coordinates, matched photometry and new targets need their own tests.

## Relative field registration

The differential test uses the same program, SCI extraction, catalogue, epoch correction and independently measured DQ-clean centroids as the plate test above. The eight [additional WFC3/IR exposures](omega-pairs.json) were excluded from the earlier work. Their SHA-256 manifest is `5ee5166366e0c0a9b1c5a9814979a9abdb5b78ea9570fc4908ae77e973a0b95a`. Freeze the following comparison before opening those eight pixel arrays. The [harness](../tests/field.py) specifies five development pairs and six validation pairs including a dither at the same roll and multiple rotations. The CLI receives both solved images, including all SCI samples. It receives no catalogue identifiers or external positions.

Use at least 32 unique pairs on an adequately populated reference. Use the same fit stars for affine and quadratic registration. Keep every fourth pair for choosing the model, with a threshold of more than 5% and 0.001 pixel improvement over affine on those checks. Require RMS at most 0.5 pixel in both groups, no error above 1.5 pixels, a nonsingular affine and a bound below 0.5 on the norm of the relative derivative across the entire detector. Refuse missing plates, blank images, stale headers, deliberately shifted stars, sparse and degenerate fields and unstable maps. Wrong source pixels cannot be corrected by WCS alone.

Compare the fitted coordinates and signed residuals to NumPy least squares within 1e-8 pixel. For external validation, intersect independent star IDs in the two exposures. Remove every star within four pixels of **any** model or check pair in either image. Require at least 250 external stars per pair, strictly lower RMS than the affine on those same stars, at most 0.5 pixel RMS and no worse p95 in every populated outer quarter by outer quarter corner of the reference. Require the central half by half and at least one populated corner per pair and coverage of all four corners across the experiment. Report empty regions explicitly. A successful dither cannot establish precision at a corner outside the overlap. Percentile intervals use 2,000 resamples of the accepted external stars with replacement and seed 42. Catalogue errors, spatial correlations and repeat observations limit the interpretation of these intervals.

```sh
python3 tests/field.py "$CLI" "$DATA" "$RESULTS" --split development --fetch
python3 tests/field.py "$CLI" "$DATA" "$RESULTS" --split validation --fetch
```

On development, ranking the brightest four stars first gave RMS 0.073442 pixel on the dither. The brightest reference peaks had higher residuals. Selecting ranks four through eight first when present gave 0.057412 pixel on that pair and 0.080123–0.089570 on the four rotated pairs. The linear residuals were 0.083275 and 2.062168–3.981321 respectively. Independent corner counts were 90, 108, 163 and 150. All controls passed. Freeze the development CLI SHA-256 `baf201e4592cdee1a82f5464ea8ab563411edf1748fa91b91bd214539b721f99` and test SHA-256 `34a18a59ef135b2dd5aeb3b1f7d92b44eba49496a98f0be09766702bcba524c4`.

### Held-out differential results

The frozen CLI and harness above passed each pair. The table counts external star comparisons after exclusion. The corner column lists counts in low-x low-y, high-x low-y, low-x high-y and high-x high-y order. All values for RMS, its 95% resampling interval and the largest measured corner p95 are pixels.

| Reference to source | Pairs | External | Affine RMS | Field RMS | Interval | Corner counts | Largest p95 |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: |
| ibcj03k7q → ibcj03kdq | 301 | 830 | 0.075670 | 0.052123 | 0.050395–0.053982 | 0, 0, 62, 63 | 0.103002 |
| ibcj03k7q → ibcj07efq | 331 | 915 | 3.998587 | 0.103237 | 0.094803–0.113096 | 53, 13, 15, 11 | 0.208550 |
| ibcj03k7q → ibcj06z9q | 313 | 858 | 2.507236 | 0.090176 | 0.080857–0.100769 | 2, 43, 3, 58 | 0.131920 |
| ibcj03kdq → ibcj08j0q | 331 | 890 | 4.107966 | 0.095895 | 0.088831–0.103941 | 22, 0, 36, 28 | 0.255936 |
| ibcj01u3q → ibcj06zpq | 339 | 898 | 2.889216 | 0.090730 | 0.081934–0.102201 | 21, 7, 24, 61 | 0.188226 |
| ibcj06zjq → ibcj08j0q | 346 | 967 | 5.078854 | 0.110766 | 0.102901–0.119794 | 39, 49, 26, 42 | 0.227502 |

Across 5,358 external comparisons all 21 populated corners improved. Counts of two and three in two regions are weak evidence. Three corners had no qualifying measurements. External center counts were 292, 298, 301, 295, 297 and 300. One local run per pair measured 0.02–0.03 s through the CSV report and 18,939,904–19,185,664 bytes peak RSS with concurrent checks. These are solved fields from one detector. This test checks the coordinate model. Flux, noise, sampling and the end-to-end comparison with Siril need separate measurements.

## Sampling a registered pair

The first solved-field stack implementation used bilinear interpolation with a double-precision accumulator. [The independent test](../tests/field_stack.py) compares against SciPy on the original FITS. Require a maximum of one float32 rounding step on interpolated means, unchanged uncovered samples and the reference WCS within 1e-10 degree. Compare checkpoint replay byte for byte. Test a conflicting restart, missing header, wrong image, concentrated field and an empty light. A synthetic zero dark checks equivalence of detector correction paths. Two horizontal reflections exercise the non-tiled mean and median. The browser test checks the residual overlay, header and 20-column report, saved session replay in reverse file order, named master download and reopen against CLI bytes.

The initial development CLI `ae84eff886164d3d2911a6ee3638e413bb5e41b14e3ebea2a92aa97c4c48db22` with test `749f22e18f1b6d8930ce7c71351a636ef96fdd74590c013f7218c45132b9e3d5` matched SciPy exactly on all 5,140,980 samples. Coverage was 570,190, 858,163, 672,951, 818,720 and 560,902 second-frame contributions. The 3-pixel aperture retained median fractions 0.980541, 0.989198, 0.987418, 0.984105 and 0.981952 of the mean of the input apertures. These exceed the desired one percent flux error. Chrome desktop and mobile WebKit agreed with the CLI on the second pair, including 60 displayed check stars at 0.069 pixel RMS.

For the next sampler, keep the same star selection, 3-pixel circular aperture and 5–7 pixel local annulus. Require median aperture flux within 1% of the mean of independent input measurements on each pair. Require no SNR loss beyond measurement uncertainty relative to the affine with the same sampler. Estimate sky-only SNR as net flux divided by 1.4826 times the sky median absolute deviation and the square root of aperture pixels. Calculate the paired median difference interval by 2,000 resamples with seed 42. A negative upper endpoint fails. Estimate circular Gaussian FWHM by nonlinear least squares inside three pixels for the first 128 external positions with edge clearance, requiring 50 usable paired fits after rejecting parameters at their bounds. Separate stars can enter the fit in a crowded field. Report the fractions and widths. The metric excludes shot noise and correlated resampling noise. It is not a calibrated magnitude measurement. Keep the validation stacks unopened until freezing the sampler.

### Cubic sampling protocol

The initial bilinear mean left between 1.08% and 1.95% less flux inside a radius of three pixels. Use separable Catmull–Rom cubic convolution only for solved-field alignment. Preserve negative lobes, evaluate with double precision and extend the nearest edge for supported coordinates within the image. Never extend the coverage mask itself. If overshoot alone would exceed the finite float32 range, use the convex bilinear sample. Retain the former interpolation for all existing modes. The checkpoint key separates the two samplers.

An impulse initially missed both negative lobes. Extending the kernel increased an interior-extremum test from below 24 to 24 occupied rows including offset. Bounding the squared terms by sign kept the original limit. The cubic implementation passed 227 tests including the signed impulse, constant-gradient, extreme-value and edge cases. A separate NumPy calculation uses the piecewise convolution kernel as a function of distance from each tap. The five development means were identical at all 5,140,980 samples. The same apertures returned 0.990506, 1.000093, 0.998380, 0.997673 and 0.992423 of the input mean. All passed the preceding SNR and width controls.

Freeze CLI `c6b8b4a14b6abe3ad23d158871c73ae50b69760de9732734aa9b4f0c04cefac6` and test `e54a5145e67d3faf8a73cc68baa2e075c568cd6491a78081708550651425096d`. Run both splits on the prepared images from `tests/field.py`. Use an empty results directory.

```sh
python3 tests/field_stack.py "$CLI" "$RESULTS" "$STACKS" --split development
python3 tests/field_stack.py "$CLI" "$RESULTS" "$STACKS" --split validation
node tests/field.cjs "$RESULTS" "$CLI"
```

### Held-out mean stacks

The frozen sampler matched the independent calculation exactly on 6,169,176 float32 samples. The second exposure covered 756,257, 838,297, 791,702, 838,886, 845,488 and 886,816 pixels respectively. The other pixels were exactly the reference. Each single CLI mean took 0.05–0.06 s, using 28,770,304–28,819,456 bytes peak RSS. The same six pairs appear in the same order as in the [coordinate test](#held-out-differential-results). SNR, local sky scatter and FWHM each give the affine baseline followed by the solved-field result. Scatter is in electrons per second and FWHM in pixels.

| Pair | Stars | Flux ratio | SNR | Median SNR difference interval | Sky scatter | Paired widths | FWHM |
| --- | ---: | ---: | --- | --- | --- | ---: | --- |
| 1 | 807 | 0.991717 | 36.011 → 35.737 | −0.023 to 0.074 | 22.534 → 22.610 | 128 | 1.4177 → 1.4168 |
| 2 | 889 | 1.001503 | 21.652 → 38.013 | 11.595 to 14.713 | 25.867 → 22.437 | 116 | 1.2740 → 1.4378 |
| 3 | 821 | 0.999220 | 29.657 → 38.267 | 5.030 to 6.574 | 23.416 → 21.546 | 113 | 1.3908 → 1.4641 |
| 4 | 858 | 0.998231 | 20.218 → 37.494 | 12.456 to 15.363 | 25.406 → 22.060 | 119 | 1.2746 → 1.4734 |
| 5 | 868 | 0.995056 | 26.517 → 35.409 | 4.994 to 6.982 | 24.626 → 22.487 | 117 | 1.3235 → 1.4694 |
| 6 | 926 | 1.001153 | 18.159 → 38.518 | 15.880 to 19.352 | 26.432 → 21.826 | 120 | 1.2642 → 1.4407 |

The median of paired differences differs from subtracting two medians. On the dither the two SNR medians decreased slightly, and the paired interval contains zero. All rotated pairs improved in sky-only SNR, but their fitted cores were wider. A poor alignment can leave the core of one exposure with a displaced companion. The single Gaussian and a small aperture cannot establish better resolution. Repeat against a well registered external reference. All six median aperture errors were below 1%. No broad photometric or cross-camera accuracy claim follows.

## Comparison with Siril and an independently resampled reference

Use the [same prepared pairs](#relative-field-registration), a new workspace for each mode and the [comparison driver](../tests/field_siril.py). Run both splits separately. The driver reports failures after attempting every pair. A command with any unregistered pair or insufficient matched widths exits with a failure. The following validation runs both had failures.

```sh
python3 tests/field_siril.py "$CLI" "$SIRIL_CLI" "$RESULTS" "$SIP_WORK" --split validation --mode sip
python3 tests/field_siril.py "$CLI" "$SIRIL_CLI" "$RESULTS" "$PLAIN_WORK" --split validation --mode plain
```

On the same Apple silicon Mac, one fresh process per candidate and five paired runs in alternating order per image pair and mode. Filesystem caches were warm from preparation, with no excluded warmup trials. Time and peak process RSS include command startup but exclude initial staging, copies, checksum comparisons and statistical analysis. Retained storage counts generated files other than logs. It excludes inputs and the precreated script and configuration. One Blood Moon command uses `--field`. One Siril 1.4.6 command runs an eight-line script with 32-bit files, one CPU thread, fixed reference 1, [global homography and unclamped cubic interpolation](https://siril.readthedocs.io/en/stable/preprocessing/registration.html) and an unnormalized mean with zero observed rejected samples. Siril saves intermediate images and may run different kernels. This is a comparison of these workflows, with different output conventions.

The independent baseline projects all reference pixel centers through both original WCS solutions with Astropy and wcslib. Only the second image is resampled using a SciPy cubic B-spline. For the plain registration trial these are median sky-only aperture SNR, paired Gaussian width in pixels and median aperture flux fraction. The Siril column uses the reference sample positions. Its normalized output is multiplied by 65,535 for a **diagnostic** flux comparison. Conditioning the output to the unit interval loses negative and high samples. This scale cannot recover them. Compare dimensionless SNR and observed profile widths independently.

| Pair | Blood Moon | Independent WCS | Siril plain |
| --- | --- | --- | --- |
| 1 | 35.737 / 1.4168 / 0.991717 | 36.24 / 1.3764 / 0.993163 | 36.373 / 1.4119 / 0.995974 |
| 2 | 38.013 / 1.4348 / 1.001503 | 38.005 / 1.4151 / 1.003027 | Unmatched |
| 3 | 38.267 / 1.4671 / 0.99922 | 38.885 / 1.4416 / 1.000024 | Unmatched |
| 4 | 37.494 / 1.4671 / 0.998231 | 37.741 / 1.44 / 0.999858 | 29.686 / 1.3047 / 0.976557 |
| 5 | 35.409 / 1.4704 / 0.995056 | 36.445 / 1.4444 / 0.9958 | 35.93 / 1.4979 / 0.994792 |
| 6 | 38.518 / 1.4316 / 1.001153 | 38.737 / 1.4088 / 1.004932 | Unmatched |

In the held-out plain trial all 30 Blood Moon processes completed. Median 0.06 s, range 0.05–0.09 s, maximum RSS 28,803,072 bytes, maximum retained 4,121,280 bytes. Siril completed 15 of 30, all five on pairs 1, 4 and 5. Median 0.48 s and range 0.47–0.49 s on the successes, maximum RSS 58,327,040 bytes and maximum retained 12,376,711 bytes. Siril was slightly sharper with higher SNR on pair 1. Relative to the independent WCS solution Blood Moon gave 1.4–2.9% wider fitted cores on these pairs. This is an open image-quality issue.

With `-disto=image` Siril confirmed distortion use on each trial and completed 25 of 30, failing to match pair 3. Successful median 0.50 s, range 0.48–0.52 s, maximum RSS 74,907,648 bytes, maximum retained 12,373,842 bytes. Reference coordinates predicted by the exported WCS differed from the original sample positions by medians of 1.85–2.36 pixels. Only 43, 30, 18, 25 and 28 of 128 WCS-centered widths survived in pairs 1, 2, 4, 5 and 6. All fall below the required 50. Report this as an incomplete comparison. The raw pixel and WCS-centered diagnostics remain separate. On the first development pair, peak locations in the first exported registration image matched 99.9% of the original positions within one pixel, versus 22% of positions projected with its new header. A separate `seqplatesolve` trial on a development pair required a pixel size. With the [18 μm pitch](https://www.stsci.edu/hst/instrumentation/wfc3/instrument-design) and equivalent focal length from the header the catalog request timed out. It produced no registered output.

Across all five development pairs, each repeated five times per mode, Blood Moon completed 50 trials. Siril completed five plain registrations and 15 with distortion. These totals cannot establish a general advantage across instruments or algorithms. The script, source, times, filtering, missing outputs and failed thresholds all matter for interpreting a comparison.

### Solved field follow-up at `6171965`

The [BM-090 repeat](field-sampling.md#bm-090-decision) closes the earlier width deficit on all six original pairs while meeting the aperture and SNR limits. The historical numbers above describe the prior sampler. Both Siril modes still have incomplete comparisons. See the [complete per-pair results](solved-sampling.json) for failure counts and uncertainty.
