# Offline field identification

## Outcome and acceptance

A user with an imported all-sky catalog can locate an unknown field, inspect the solution and keep or undo it on the Mac and web. The CLI should build a portable index and solve the same frame locally. A rejected solution must preserve pixels and any earlier solution. No uploading input frames or looking up stars at solve time. Keep the existing guided 5–24 star fit available.

[The 0.6 gates](verification.md) apply. Require zero false accepted fields, at least 95% of the declared reserved positives solved and ≤0.5 pixel held-out positional RMS for each accepted field. Treat a wrong sky position, a wrong parity or an accepted ambiguous match as a failure even if its own training residual is small. A no-match result counts against completeness on every positive. Report center and corner distributions independently. Record wall time, peak RSS, index size, query cost, cancellation, retry, undo, export and reopen. A working index alone does not close calibrated color, moving-object validation or the independent 0.5 registration gates.

## Data split decided before opening images

Use the [Hipparcos Main Catalog from NASA HEASARC](https://heasarc.gsfc.nasa.gov/W3Browse/star-catalog/hipparcos.html). Acknowledge ESA Hipparcos and Tycho, the CDS compilation I/239 and NASA HEASARC. The [archived table](https://heasarc.gsfc.nasa.gov/FTP/heasarc/dbase/tdat_files/heasarc_hipparcos.tdat.gz) is 14,808,803 bytes, SHA-256 `e0e1e94344ada0010a1843c03cd4fc0e5276d28c5e2770bd86b7361ecc0fe10d` for this receipt. Use the ICRS `ra_deg` and `dec_deg` at J1991.25, including the cosine convention for proper motion. Use one fixed epoch near the observing period for the index. Reserve every fifth HIP number for checks. No held-out star may seed or refine a fit. Record missing coordinates and proper motions. Distribute code and checksums, leaving the catalog opt-in.

Use [calibrated TESS full-frame images](https://heasarc.gsfc.nasa.gov/docs/tess/data-products.html) archived at [MAST](https://archive.stsci.edu/tess/bulk_downloads/bulk_downloads_ffi-tp-lc-dv.html). Funding for the TESS mission is provided by the NASA Science Mission Directorate. Read each public sector list as text and select file names only. Do not execute a download script. For each camera and detector sort calibrated products by exposure timestamp, choose zero-based index `floor(count / 3)`. If the archive flags this cadence with nonzero DQUALITY, try up to four successive cadences and record all skips. An inaccessible or unusable detector is reported, never silently replaced by another field. Pin checksums on receipt.

| Set | Sectors | Cameras | CCDs | Positive fields |
| --- | --- | --- | --- | ---: |
| Development | 1 | 1–4 | 1–4 | 16 |
| Reserved | 15, 19, 23 | 1–2 | 1–4 | 24 |

Use the central science detector array without collateral rows or columns, document exact storage coordinates from the reduction convention and verify dimensions. Retain the original headers for an independent WCSLIB test only. Supply plain float32 pixels with no celestial cards, labels, center, roll, angle, scale or instrument hint. Record and mask any non-finite science pixels explicitly. A detection copy with masked positions must never be treated as calibrated photometry. Keep originals untouched. Freeze source, index, input selection and tolerances after development and before reading reserved images. At least 23 of the 24 reserved fields must solve. Check disjoint footprints using the reference WCS. Do not count repeat, mirrored or synthetic copies as independent fields.

## Engineering sequence

1. Build a deterministic, versioned index of spatially distributed stellar patterns in Blood. Include validation for truncated records, impossible positions, repeated identifiers and damaged lookups. Keep the index reusable across architectures and independent of file paths.
2. Search measured star patterns at unknown scale, rotation and parity. Reject contradictory identities. Verify a candidate with additional stars outside the seed, distributed across the detector. Refine the tangent projection and field distortion only when supported by independent evidence. Avoid retaining a false solution after a failed fit.
3. Exercise an empty field, noise, a repeated lattice, an ambiguous pair of catalogs, mirrored data, wrap near zero right ascension and near-pole fields. Require explicit failures and an unchanged document on every invalid, ambiguous or cancelled request. Validate FITS export outside the checkout with Astropy and the CLI.
4. Use the same Blood core from the CLI, Mac and Wasm. Keep the host generic and access entirely local after import. Test activation, cancellation and recovery in compact and default sizes, keyboard navigation, phone emulation and assistive technology where available.

## Local 100 · Pre-image reference freeze

`python3 tests/hipparcos.py hipparcos.tdat.gz reference --fetch` uses NumPy and Astropy and requires a fresh output directory. The [sector selection](tess-plan.json) is SHA-256 `c6a89c600dac06e8b5bce2c55f95efff659c382741ab11ca4183a6042357cc17`. It includes the source list digests and the ordered alternatives. No detector pixels opened at this point.

J2019.0 uses a unit vector plus a constant tangential velocity over 27.75 Julian years. This neglects perspective acceleration, parallax and binarity. For ranking only, use V − 0.8 (V−I) where available and V for the 1,143 otherwise usable stars without a color. No passband calibration is implied. Of 118,218 entries, 263 lack positions, 263 lack motions, one lacks V and 1,275 lack V−I. These sets overlap. There are 263 exclusions in total. The largest arithmetic difference against Astropy's distance-free propagation was 4.07 × 10⁻⁷ mas across 1,365 checks, including high proper motions, the RA wrap and the poles. This tests the calculation, not physical accuracy. Check the actual projection against withheld stars and the archive solution.

| File | Rows | SHA-256 |
| --- | ---: | --- |
| `index.csv` | 94,364 | `6013902a861917198bc99f612e5dc6e25570048bb46e8a4d34b316f460aadfee` |
| `check.csv` | 23,591 | `897e7d27b08a1bdc6cadd8bf7b1443796ec6defe7f4ea85763e98a79ab0a752e` |

No reserved image retrieval until a second freeze fixes the solver and evaluation procedure. Next verify sector 1 headers, pixel coordinates, footprints and archival checksums. Then strip all headers except image structure before trying to identify any field.
