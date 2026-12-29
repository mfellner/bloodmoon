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
