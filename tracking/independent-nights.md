# Two independent camera nights

## Before downloading images

We acknowledge observations from the Las Cumbres Observatory global telescope network and the Gordon and Betty Moore Foundation's support for the 0.4 m upgrade. Obtain the public raw files directly from the [science archive](https://lco.global/documentation/data/archive/). Follow the [observatory terms](https://lco.global/observatory/acknowledgments/) and use the [FITS definitions](https://lco.global/documentation/data/fits-headers/). This repository carries acquisition metadata and checksums only.

The two manifests were frozen after searching public metadata, before opening their pixels. Both use RLEVEL 0, UTC times and the archive's observing day. Include all EXPOSE, SKYFLAT, BIAS and DARK records for that camera and day. Each row gives archive ID, DATE_OBS, OBSTYPE, EXPTIME, FILTER, use and the archive version checksum. Alternate target lights in time order within each filter, starting with development. Use only the development set while implementing. Reserve even-numbered exposures for a single frozen evaluation. Hash each original with SHA-256 and verify the provider's checksum. Record missing exposures and failed checks as such.

| Site and public plan | Target | Lights | Split | Calibration candidates and controls |
| --- | --- | ---: | --- | --- |
| [Sutherland](sutherland-plan.json), sq39, 11 March 2026 | WISE J151344.9-591600, zs | 46 × 300 s | 23 + 23, each 6 before and 17 after midnight | 89 candidates, 75 controls |
| [Cerro Tololo](m83-plan.json), sq43, 23 May 2026 | M83 | 18 each in B, V and rp at 300 s, 17 H-alpha at 600 s | 36 + 35, each filter brackets midnight | 114 candidates, 41 controls |

Plan SHA-256 in table order is `93731c79c1ae112c9a73f7f8a0c1b7d35519b25149723135cd53335011789175` and `a8413d1d17283085f1bd335accd9275455242f3877cc6d7f49e74f975ae92eaf`.

## Failure cases and acceptance

- Match by actual UTC timestamp, including the noon boundary. Some M83 morning calibrations start after 12 UTC. Count them separately even when DAY_OBS agrees. Match dimensions, origin, detector, gain, binning, set temperature, actual duration, target and filter according to role. Labels come from independent header inspection. Require zero false inclusions and exclusions. Reject subframes on the wrong grid, other bands, a missing group and the 300 s darks for 600 s lights. Do not repair original headers.
- Require a complete target sequence with matched bias, dark and flat masters on an independent camera. Use medians, bias-correct the flat and divide by its float64 mean. Subtract the matched dark and divide by the normalized flat. Preserve negatives. If overscan prevents a valid flat, establish the common science region independently on development data, document it and use exactly that region throughout validation. No trimming based on the held-out results.
- Independently check the integer samples, header cards and calibrated pixels with Astropy and NumPy. Require exact integer values, at most one float32 rounding step after calibration and identical completed, interrupted and replayed masters. Fail safely on changed input and on invalid flats. Verify restored selection, pin, quality flags, result, export and reopen on the CLI and both Mac sizes. Measure p95 interaction ≤100 ms and maximum cancel acknowledgement ≤500 ms. Record actual browser admission limits.
- Keep registration and calibrated color separate. Require the [field, photometry, uncertainty and comparison gates](verification.md) on independent positions and data. A successful detector-space reduction alone cannot satisfy them.

## Sutherland development protocol · 29 December 2026

Header survey of all 187 non-validation originals on `d78d95ab`. The [observatory camera page](https://lco.global/observatory/instruments/qhy600-delta-rho-350/) documents full-frame and central 30 arcminute modes. The observed `CONFMODE` distinguishes `central30x30` from `full_frame`. Both carry `CCDSEC=[1:9600,1:6422]` with unknown `DETSEC` and `ROI`. The central 2400 × 2400 frames have matching DATASEC and TRIMSEC over the entire input. Use that grid without clipping or resampling. Do not infer the physical offset of an arbitrary crop from a header that reports the entire detector. Never substitute a full-frame master. Use actual timestamps and the noon UTC split. All 187 are in the 11 March group.

| Selection | Include | Exclude |
| --- | --- | --- |
| Science | 23 development lights of 300 s in zs spanning midnight. Hold 23 other lights sealed. | 8 autofocus, 1 ET Ori and 1 Orion Nebula exposure |
| Matched central masters | 34 biases, 10 darks of 300 s and 5 zs flats | 30 other-band central flats |
| Full detector | None | 30 biases, 10 darks and 35 flats |

Before evaluating the held-out lights, record the exact input hashes and independently classify the development set. Test a synthetic same-size mode conflict, missing and duplicate mode cards, wrong master time and damaged flat. Pass only with zero wrong selections, no publication on failure and the same result after correcting the selection. Compare the 72-input development run, 72-input reserved run and 95-input combined run separately. Use the arithmetic mean of calibrated lights in detector space. Confirm every decoded integer sample against CFITSIO through Astropy, compare the normalized results to a float64 accumulator with the stated float32 gate, and count negative and saturated samples. Record physical versus emulated interactions separately.

The 49 calibration files make this a second test of turn time, restart storage and per-group memory. Keep the existing 100 ms p95 and 500 ms maximum response limits. Do not carry timing claims from the smaller Holomon frames. First test the original compressed layout. If a reader limit prevents this, record it before changing the implementation. Keep the [full release criteria](verification.md) open.
