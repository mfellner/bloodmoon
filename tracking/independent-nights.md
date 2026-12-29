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
