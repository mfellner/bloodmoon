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
