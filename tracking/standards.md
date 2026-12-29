# Johnson B and V standard fields

## What the observer should be able to do

Open the original public standard exposure, measure an offline list of reference and target stars on the linear image, and export a calibrated report. A target marked `?` must never enter the zero point. Make suspect standards visible and leave the last good output intact on failure. A reference image decoded outside the app may isolate photometry error but cannot pass the original-file workflow.

## Local 102 · Plan fixed before reading image data

Use [Las Cumbres Observatory standards](https://lco.global/observatory/photometric-standards/) with public [science archive](https://archive.lco.global/) identifiers, filenames, dates, exposure times and archive MD5 values in [the plan](standards-plan.json). Credit the LCO network and BANZAI pipeline. Select 2024 level 91 Sinistro STANDARD observations from the first up to 100 results per object and band at discovery, same instrument and request, B 90 s and V 60 s within eight minutes. Take the earliest B time then lowest B and V identifiers within that sample. The fixed IDs govern reruns. This is a feasibility sample from fields with at least nine isolated tabulated stars. It does not represent random weather, instruments or skies.

The independent reference is the [Landolt and Stetson catalogue combined by Pancino et al. (2022), Table 5](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/A%2BA/664/A109?format=html&tex=true), accessed through [CDS VizieR](https://vizier.cfa.harvard.edu/). Use the Gaia EDR3 positions at epoch 2016.0 with no motion correction in this test. These coordinates can have moved by the date of observation. Do not use any magnitudes or zero points stored by the image pipeline. Reference data are downloaded separately and are not distributed here.

| Set | Field | B | V | Standards | Held out |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | RU149 | 77949077 | 77948997 | 36 | 18 |
| Development | L92 | 77397972 | 77398024 | 7 | 4 |
| Validation | SA95 | 68194040 | 68194154 | 11 | 5 |
| Validation | SA104 | 71517399 | 71517429 | 6 | 3 |
| Validation | SA110 | 73267311 | 73267319 | 7 | 3 |
| Validation | L113 | 75189343 | 75189397 | 7 | 4 |

Before downloading exposures, select stars using only the catalogue and LCO center. Require a Gaia ID, flags HighQual 1, BinFlag and VarFlag 0, at least three measurements in each band and each error ≤0.020 mag, 13 ≤ B ≤ 18, 13.3 ≤ V ≤ 17.5. Use offsets <0.19° in both equatorial coordinates. Reject another listed object within 15″ in that coordinate plane if less than four magnitudes fainter in either reported band. This cannot exclude all companions. In order of increasing table ID hold out the second star and every third thereafter in each field. No star crosses fields. Two queries returned the same data in different orders. Reference SHA-256 over 237,459 data rows sorted by numeric ID and three header lines with LF separators is `0a8ebc6e4e212d7d69ecb869f7bc02d130d33d6eabe3851ca5504ee7c9eb5e9f`. Derived JSON hashes are `530630c5451bc3a2aa387e8714fdbc92cf33fbaa8b809504262f4a85f2738659` for development and `e61ac116221354a7ee4337f3d38247b0ec4b899a9b1bafbfb70f42b0fbfe8a3d` for validation.

## Gates

- Retain all six pairs and all held-out targets in the denominator. Require every target measured and **≤0.05 mag RMS per band in each field**. Report B−V errors separately with a ≤0.05 mag RMS goal per field. No fitted color slope using targets, post hoc trimming or substitution. Report reference errors, sample size, bias, scatter, worst residual, spatial and color trends, and limitations of uncertainty estimates. Success would apply to these B and V reports only. RGB calibration and DSLR color have their own tests.
- Measure the original CLI first at radius 8 px and compare against an independent pixel calculation. On unsupported compression make a separate science image with Astropy and preserve the original rejection. Do not conflate an independent decode with a native pass. Verify the detector mask, physical units, orientation, usable WCS, flux and every pixel before relying on an importer. Require exact agreement on decoded float32 data with the published reference reader. No silent loss of masks or changes to originals.
- Test duplicate standards, a contaminated annulus, saturation, missing stars, a clipped region, malformed tables and insufficient independent support. Require an explicit error or visible exclusion, never mislabel a poor fit as valid. Verify identical Mac, CLI and Wasm reports, cancel, retry and unchanged linear data after display stretch, export and reopen. Keep legacy reports compatible for valid isolated stars.
- Freeze source, selection and any estimator before opening validation images. Record the baseline, all failures and candidate results without retuning on that set. Record any use of external preparation steps. A missing exposure or unreadable image remains a failure.

## Reproduce the sample

Use a fresh output directory for each run, Python 3, Astropy, NumPy and SciPy. Omit `--fetch` for offline repetition. Add `--reference-only` to verify selection without fetching any image data.

```sh
python3 tests/standards.py originals targets --fetch --split development
python3 tests/standards.py originals withheld --fetch --split validation
```

## Development baseline and row decoding

[All four public files](standards-development.json) matched the MD5s in the archive and the same SHA-256 values on a second read. Each contains the [BANZAI](https://lco.global/documentation/data/BANZAIpipeline/) science image, a source table, a bad-pixel image and an [uncertainty image](https://lco.global/documentation/data/pixel-uncertainties/). **All four SCI extensions failed both embedded checksum tests.** Astropy and an independent 32-bit one's-complement sum agreed. Each `DATASUM` and `ZDATASUM` was 0. The stored compressed data sums for RU149 B, V and L92 B, V were 104,748,251 / 3,394,331,145 / 388,007,090 / 640,791,514. Each `CHECKSUM` copied the `ZHECKSUM` string. This does not establish why they disagree. Preserve the originals, surface any invalid checksum and keep a separate integrity failure even when two readers agree.

`3b87909c` rejected the original products and the single dithered test HDU. For a diagnostic, Astropy copied the decoded SCI plane to a separate primary float32 FITS. With radius 8 on this copy the CLI agreed with independent WCSLIB positions to 10⁻⁶ px, NumPy aperture sums to 10⁻⁷ absolute plus 10⁻¹¹ relative, and calibrated magnitudes to 10⁻⁸. All 130 measurements had positive net flux and no flagged pixels in the aperture or sky annulus. None exceeded the declared saturation level. The baseline uses the unweighted annulus mean, integer centers, a median zero point and no color term.

| Field | Checks | Quantity | Bias | RMS | Worst absolute | Reference RMS |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| RU149 | 18 | B | +0.030925 | 0.051146 | 0.124257 | 0.003078 |
| RU149 | 18 | V | +0.003955 | 0.051251 | 0.108968 | 0.003533 |
| RU149 | 18 | B−V | +0.026970 | 0.065340 | 0.182927 | 0.004686 |
| L92 | 4 | B | −0.002969 | 0.010657 | 0.013501 | 0.005058 |
| L92 | 4 | V | −0.006489 | 0.008740 | 0.014192 | 0.004310 |
| L92 | 4 | B−V | +0.003521 | 0.007331 | 0.013518 | 0.006645 |

Units are magnitudes, measured minus catalogue. Reference RMS is the root mean square of the reported errors for the checks, combining B and V as independent for this estimate. It omits correlation and observational uncertainty. The [assessment](standards-baseline.json) includes individual residuals in list order, sample scatter and simple slopes against B−V and each coordinate in thousands of pixels. Color uses V positions for those slopes. The RU149 B residual slope was +0.09014 mag per magnitude of B−V. L92 has just four checks. Do not select or correct targets using these residuals. RU149 fails all three RMS gates and neither field passes the original-file workflow.

### Local 103 · Individual compressed images

The shared Blood [row reader](NOTES.md#compressed-fits) now reads unsigned mask values and dithered float32. To isolate the codec, copy **one complete original image extension** at a time after a fresh empty primary. The three extensions of all four files agreed with Astropy on all 201,326,592 decoded samples, including negatives and large positive values. The test also checked the SCI WCS, date, saturation and exposure. The original science products are still rejected by generic conversion. The test exits nonzero after reporting the eight checksum failures. The CLI that first passed the pixel comparison was built before a lint-only header lookup change. The integrated binary repeated all 12 exact results and the same eight checksum failures.

```sh
python3 tests/standard_reports.py "$baseline" originals baseline --baseline
python3 tests/standard_images.py "$bin" originals --slices
python3 tests/float_rice.py "$bin" --keep generated
node tests/float_rice.cjs generated
```

Next implement explicit plane selection and report checksum status. Preserve existing file and document state on refusal. Verify the selected SCI, BPM and ERR separately against these originals before using them to calibrate a catalogue. Keep validation unopened.

### Local 104 · Explicit extraction

The observer can inspect individual image extensions without replacing an open photo or changing a recipe. Use the [CLI steps](../docs/command-line.md#extract-one-image-from-an-observation), **File → Extract FITS Image** on Mac or **Measure → Extract a FITS image** in the browser. The independent [original image audit](../tests/standard_images.py) reads the compressed tables and the reconstructed data separately. It checks all four development observations. The general converter must still refuse them.

| Required evidence | Local result |
| --- | --- |
| SCI, BPM and ERR from the original observations | Each of 12 float32 files had 16,777,216 exact samples against Astropy, including negative values and integer bit flags. Science WCS, date, exposure, object, filter and saturation matched. |
| Integrity | All four SCI extensions failed both embedded checks. All four BPM and all four ERR extensions lacked complete checks. Reports, warnings and saved cards agreed with Astropy. **The archive integrity gate still fails.** |
| No unintended output | No replacement with an existing name or `--force`. Late arrivals and changed sources refused. Interrupted writes, non-finite samples, cancelled completed files and a changed staging entry covered. |
| Desktop interaction | The AppKit menu probe dispatched all three commands. Both window sizes exercised the separate worker offscreen. With RU149 B 77949077, the 760 / 1170 point runs measured paint p95 2.70 / 3.75 ms and maximum 42.59 / 39.73 ms. Keyboard cancel took 2.13 / 3.12 ms. Worker replies drained in 0.92 / 0.98 ms after cancel. Temporary files were gone. Retry, SHA-256 agreement with CLI, reopen and undo/redo of the separate edit passed. |
| Browser interaction | Local Chrome 1440 × 900 and 760 × 590. Playwright WebKit emulation 390 × 844, 844 × 390, 320 × 568 and 568 × 320. Synthetic files and the same RU149 B original. Three downloads matched CLI for each. No cancelled download or external request. The canvas remained identical. A 23 px WebKit selector failed the original check. All four controls now measure at least 44 px per side and can scroll fully into view. |

Reproduce from a fresh output directory with the [development downloads](standards-development.json) in `originals`, an installed Astropy, Playwright, a built local site and the chosen CLI in `$bin`. The image audit is expected to exit with the eight recorded issues after completing all comparisons. Inspect its output. Any earlier abort or different failure requires investigation.

```sh
python3 tests/planes.py "$bin" --keep generated
obs=originals/cpt1m013-fa01-20241213-0241-s91.fits.fz
for key in SCI BPM ERR
do
  "$bin" plane "$obs" "$key" "generated/real-$key.fit"
done
node tests/planes.cjs generated renders originals
python3 tests/planes_ui.py "$bin" native --source "$obs"
python3 tests/planes_ui.py "$bin" synthetic
sh tests/access.sh
python3 tests/standard_images.py "$bin" originals
```

These are local tests. The AppKit probe dispatches real menu actions without showing system file dialogs. No spoken VoiceOver, physical phone, deployment or photometric pass follows from this result. The next step is a separate read-only catalogue workflow using SCI, BPM and ERR together. Preserve integrity warnings, report limiting noise, prove comparison-star independence and keep the original radius-8 history. Freeze the estimator and tests before retrieving any validation exposures.

### Local 105 · Development and candidate design

The radius-8 measurement above remains the baseline. Before opening the reserved exposures, use the four development files to design a **separate observation report**. Read the original compressed SCI, BPM and ERR together. Ordinary image reports keep the existing aperture and column meanings. Reject duplicate sky positions even if their names differ. Open no network connection from the editor.

On the public development fields only, NumPy comparison of integer, fractional and Gaussian-weighted estimates showed sensitivity to aperture width, background and position. RU149 B had a median local sky near 13,070 and median peak above sky near 980 in recorded units. Some faint apertures had substantial uncertainty. One L92 standard differed by over 0.4 mag in the original B report. A pilot using the existing Measure default of 6 px, recentering and fractional area predicted RU149 check RMS around 0.036 B, 0.039 V and 0.044 B−V. At radius 8 it still failed with 0.052, 0.052 and 0.080. The pilot used development check magnitudes to assess alternatives, so its apparent improvement is **exploratory**.

For the candidate, keep one explicit radius per report. Compare 6 px and 8 px on development. Register 6 px as the sole validation setting for all fields before inspecting any validation pixels. Keep [all original gates](#gates). Do not use any target magnitude or a fitted target color term.

- Read a maximum of 128 identified positions. Check WCS and saturation metadata. Bound the stamp radius to three times the requested 3–32 px aperture. Fail on overlaps, duplicate positions, out-of-bounds stamps, saturated or flagged aperture samples, unusable errors, low significance or an implausible shift. No partial table on failure.
- Use a 2r to 3r sky ring around the prediction. Require at least 75% usable support after masks, saturation and three rounds of 3.5 scaled MAD rejection. Record counts. Use four Gaussian-weighted centroid updates with σ = 2r/3, limited to 1.5r about the prediction. Integrate exact circle and pixel intersections. Estimate variance from squared ERR values, including the sky mean. Report counts and statistical uncertainties. Do not claim that these include all systematic errors.
- Use a median-seeded Huber fit (eight passes, transition at 2σ, 0.02 mag floor in quadrature) for the comparison zero point. Flag and retain references beyond 4σ with zero final weight. Require a strict majority and at least three included references. Print used and rejected counts, residuals, RMS and warnings. Require positive flux, SNR ≥5, shift ≤r/2 and matched aperture positions. Keep the existing independent-check RMS gate of 0.05 mag per band and per field.
- Compare positions against WCSLIB to 10⁻⁶ pixel, flux and propagated noise against independent reference calculations to 10⁻⁶ relative and magnitudes to 10⁻⁶ mag. Require identical exported tables across CLI, offscreen Mac and browser. Audit existing edits, input hashes, cancellation, retry, collisions, malformed files and comparison-independent targets. Verify profile timing and peak memory separately. No validation retrieval until the final candidate and oracle are frozen.

### Development measurements and reproduction

On 29 December 2026 the candidate CLI SHA-256 `ecd851e1745d539b99fad60640d9391cb69697f85a828655895640ab7a9d81dd` read the four original files directly. Each run measured 54 stars per RU149 image and 11 per L92 image. The [6 px results](standards-development-report.json) and [8 px diagnostic](standards-development-radius8.json) retain the original denominators, residuals, reference uncertainties, fitted RMS, timing and color and spatial slopes. The [baseline](standards-baseline.json) remains separate. These checks were available during development. They cannot establish accuracy on unseen fields.

| Field | Checks | Band | 6 px bias | 6 px RMS | 6 px worst | 8 px RMS | 8 px worst |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| RU149 | 18 | B | +0.018893 | 0.035712 | 0.095076 | 0.052422 | 0.147606 |
| RU149 | 18 | V | −0.002531 | 0.039256 | 0.084420 | 0.052199 | 0.109977 |
| RU149 | 18 | B−V | +0.021424 | 0.043460 | 0.101444 | 0.079743 | 0.208851 |
| L92 | 4 | B | −0.000760 | 0.006961 | 0.010086 | 0.009003 | 0.012989 |
| L92 | 4 | V | −0.001892 | 0.006493 | 0.008794 | 0.016384 | 0.030330 |
| L92 | 4 | B−V | +0.001131 | 0.006554 | 0.008649 | 0.019725 | 0.037551 |

Bias is measured minus published. Worst is the largest absolute residual in magnitudes. At 6 px the fit retained 35/36 and 36/36 comparisons in RU149 B and V, 6/7 in each L92 image. Three comparison measurements were labeled outliers. All target checks remain. RU149 B retained reference RMS 0.068098 mag. Individual targets can be wrong even when the group RMS passes. The **8 px run failed** all three RU149 thresholds. SCI still fails its internal checks in all four observations, and BPM and ERR still lack complete checks. Keep that failure independent of the aperture experiment.

The [algorithm](NOTES.md#masked-observation-photometry) additionally rejects ambiguous detector limits and WCS cards, respects a lower MAXLIN and refuses incompatible ERR labels. This was fixed before validation. A synthetic count above MAXLIN but below SATURATE, two contradictory SATURATE cards and duplicated coordinates each exposed an earlier acceptance. A low-count regression printed 0.0000025 in place of about 0.000002504. The revised notation preserves relative precision. Removing all targets or reordering them leaves the other CSV rows byte-equivalent in the generated case. Independent SciPy vertical quadrature, WCSLIB astrometry and NumPy statistics check the fractional sum, centroid, width, noise, roles and fit. The uncertainties omit spatial correlation, changes of PSF across the field, errors in individual catalogue magnitudes, blends, proper motions and color terms.

Use a new folder name for every run. Use Python 3.11 or later with NumPy, SciPy and Astropy. Install Playwright and its WebKit browser and make Chrome available for the interaction checks. Run `make mac-test web-test` first and keep `bin` set to the absolute path of the tested executable. The last line should exit with the three reported RU149 failures. A different failure requires investigation.

```sh
python3 tests/observed.py "$bin" --keep generated
python3 tests/standard_reports.py "$bin" originals reports --observation --radius 6
python3 tests/observed_ui.py generated mac --originals originals --reports reports
node tests/observed.cjs generated web originals reports development
sh tests/access.sh
python3 tests/standard_reports.py "$bin" originals diagnostic --observation --radius 8
```

The `results.json` file includes the independent integer diagnostic and per-star positions for local review. `metrics.json` omits those arrays. The report runner writes its measured failures before returning nonzero. A diagnostic made from a different image can never qualify as a pass. Reserve the eight validation exposures until a clean rebuild reproduces this executable and all four development CSV files.

### Candidate build and controls

The direct Blood build used the linker’s ad-hoc signature. The packaged CLI uses the app identifier and the local app signature. Direct comparison of those two executables failed. Rebuilding each with its own name and signing procedure reproduced each byte for byte. The **packaged CLI SHA-256 for validation** is `7b1e872a58b9030e036597e18969039a72d4c216d3cd5ec6de5898829b8ba157`. The two builds produced identical CSVs and scientific metrics on all four development observations. Packaged CLI elapsed 0.0652–0.2019 s per observation, maximum 46,628,864 resident bytes in one pass per file with overlapping local work. No matched competitor timing yet.

Before opening the validation exposures, freeze this source, the oracle and radius 6 for SA95, SA104, SA110 and L113, 15 distinct target stars, B and V. Retain all [gates](#gates), timestamps, reference lists, downloaded checksums and refused fields. Run the independent integrity audit even when the science thresholds fail. Do not select among apertures on those fields.

The Mac offscreen test at 760 × 590 and 1170 × 800 matched all four field and two generated reports, including sub-microcount data. Both masked requests failed without output. Across these 12 successful trials the largest paint p95 was 43.37 ms, longest turn 48.96 ms, cancel 3.09 ms and worker drain after cancellation 0.19 ms. Each trial pauses, cancels, detects a changed list, retries and exercises an independent edit’s undo and redo. An AppKit probe activated the command via accessibility after keyboard scrolling. OS file dialogs and spoken VoiceOver still need live verification.

Chrome and WebKit ran local file pickers and downloads using the four public development observations plus the generated file. The worker also compared the low-count file. A bad list after a successful result left the accepted summary and file intact. Cancel, retry, focus, history, preview stretch, canvas equality and zero external requests passed. Hit tests covered two desktop windows and four emulated phone layouts including the two 320-point orientations. No physical phone result is implied.

### Frozen validation build

Freeze `466110553083b429fafaf18ac6914da699d5643b`, the checked-in tests, [planned IDs](standards-plan.json), [catalogue split](#local-102--plan-fixed-before-reading-image-data) and radius 6 before any reserved observations are retrieved. The exact packaged executable chosen above was reproduced twice in three consecutive clean-source relinks. SHA-256 `7b1e872a58b9030e036597e18969039a72d4c216d3cd5ec6de5898829b8ba157`. The clean copy passed 340 Blood tests, checking, lint, Mac and web suites, all four development reports, the generated controls and both desktop and emulated mobile browser paths.

**Build reproducibility issue.** The first clean app had digest `ef7f8cc78d262b545f8b65c1347d3b74d4cdce53e32f641dc006330986c3b8d8`. The same source reproduced this variant as well. A byte inspection found identical compiled text, data and dynamic bindings. One import stub and 434 Objective-C stubs selected between two slots both bound to `libobjc/_objc_msgSend`. The other differences were the UUID and signature. Both variants produced identical development reports, including the first clean build. Keep the originally selected digest for this study. Verify the actual installed binary by digest. Do not assume successive ad-hoc builds always have one file digest.

### Held-out B and V observations

On the frozen build at radius 6, all 15 independent targets were measured in both bands from the [eight original files](standards-validation.json). All four fields met the declared RMS limits in both bands and B−V. Each cell below shows RMS / signed mean residual / largest absolute residual in magnitudes. Positive means a fainter measurement than the catalogue.

| Field | Targets | B | V | B−V |
| --- | ---: | --- | --- | --- |
| SA95 | 5 | 0.023319 / −0.007919 / 0.033151 | 0.013076 / +0.007234 / 0.023389 | 0.023414 / −0.015153 / 0.044506 |
| SA104 | 3 | 0.031469 / +0.027158 / 0.041527 | 0.024997 / +0.000103 / 0.034000 | 0.048979 / +0.027055 / 0.067064 |
| SA110 | 3 | 0.040552 / +0.012320 / 0.065753 | 0.030270 / −0.006713 / 0.037902 | 0.021427 / +0.019032 / 0.032845 |
| L113 | 4 | 0.021475 / +0.003429 / 0.029633 | 0.012096 / −0.002308 / 0.017588 | 0.014941 / +0.005737 / 0.022642 |

Pooled RMS was 0.028830 / 0.020106 / 0.028528. The [full results](standards-validation-report.json) include residuals, sample scatter, reference errors, slopes and hashes. Catalogue error RMS ranged from 0.007129 to 0.013042 in B, 0.004510 to 0.010714 in V and 0.008435 to 0.015970 for B−V assuming independent errors. The largest absolute slopes were 0.181 mag per thousand x pixels, 0.052 per thousand y pixels and 0.145 per mag of B−V. With three to five targets per field these are diagnostics. Stars share a fitted zero point, and catalogue, flat and color errors may correlate. Individual absolute errors exceeded 0.05 in SA104 color and SA110 B. Do not promise this precision for every star or extend this result to DSLR color, other filters, or other cameras.

All 92 star measurements matched the separate WCS, aperture and noise calculation. The SA95 B report excluded one reference and used ten. No target was removed. Original CLI wall time ranged from 0.0589 to 0.0825 s per file, median 0.06885 s, peak 45,432,832 resident bytes. One pass with concurrent local work, with no speed comparison. At both Mac offscreen sizes the eight observations and two generated controls matched after cancel, bad list, retry, undo and redo. Highest paint p95 was 53.99 ms and maximum cancel 3.49 ms. Chrome and WebKit matched all eight downloads and one control each. The worker also matched the low-count control.

**Integrity failed.** Archive MD5 and local SHA-256 matched. All 402,653,184 SCI, BPM and ERR samples agreed exactly with Astropy. All eight SCI extensions failed both embedded checks, and BPM and ERR lacked complete checks. All reports exposed these states. Keep this failure separate from the accuracy measurement. No revised estimator was tried on these data.

After [acquiring the sample](#reproduce-the-sample), set `bin` to the packaged executable. Run the tests separately. The second command should report 16 failures after 24 exact comparisons. When using the frozen checkout itself, supply `--receipts withheld/receipts.json` to both commands.

```sh
python3 tests/standard_reports.py "$bin" originals reports --split validation --observation --radius 6
python3 tests/standard_images.py "$bin" originals --split validation
```

### BM-102 · Check for a corrected archive product

Job 12069, 29 December 2026. Queried the [LCO archive](https://archive-api.lco.global/frames/) individually for all twelve IDs in the [original plan](standards-plan.json). Each has one provider version. All twelve dates, filenames, requests, filters, exposure times and MD5s still agree. The original failures stand. Do not repeat the successful target measurements.

Before opening a recent product, limit the integrity check to the most recent matched B and V pair in the original **development** field RU149. Job 12075 queried up to 100 public 2026 `STANDARD` level 91 results per filter before 29 December. Of 15 eligible Sinistro pairs, latest B first, both from request 4491484, use B 101343025 (90 s, provider MD5 `54e292db99603506c165ccad51d538e5`) and V 101342847 (60 s, `908db214389693e6dbba15e85fdaa702`). Check the stored HDUs on the unmodified files and keep failures. No magnitude fit, new target list or substitution. If the underlying distribution still fails, stop and retain the integrity gap.

Job 12084 at `23ac21e`. Both unmodified products matched their catalog byte counts and provider MD5. Astropy returned **2 (absent)** for both CHECKSUM and DATASUM in PRIMARY, SCI, CAT, BPM and ERR in each file. The [ten HDU results and original file hashes](standards-ru149-integrity.json) preserve that distinction from a present checksum with the wrong value. The complete embedded check failed. End this archive investigation. Retain the original photometric measurements and the integrity failure. BM-102 stays open.
