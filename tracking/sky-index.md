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

### Detector admission and initial failures

The archive selection and catalog code were frozen locally at `5342d3a7dec4a81872e4f1e2ad39fe3ff2cfde5b`. [The TESS data products specification](https://archive.stsci.edu/missions/tess/doc/EXP-TESS-ARC-ICD-TM-0014.pdf#page=17) describes the calibrated array in extension 1 and Table 4's science bounds. Require four consecutive 512-column outputs beginning at column 45 and ending at 2092, rows 1–2048 inclusive. In NumPy this is `[0:2048,44:2092]`. Exposure values remain float32 in electrons per second. Feed only the primary image and structural cards to the solver. Store any non-finite mask outside the input.

The first CCD had `CHECKSUM` without `DATASUM`. Astropy `verify_checksum()` reported failure on both image extensions. Independently summing the unmodified bytes of each complete HDU, including padding, returned 0xffffffff on all three. Check the full sum and any separate data sum on every download. A flipped byte in an image must fail, as must a damaged header. Keep digests independent of the FITS header fields.

On a 9 × 9 detector grid of the first development exposure, fitting the archive distortion with affine terms alone left 15.63 px RMS and 49.87 px maximum deviation. Quadratic left 1.20 px RMS. Cubic left 0.21 px RMS and 1.05 px maximum. Fourth order left 0.092 px RMS at that tangent point, before centering error. The solver must recover its own field, projection and supported order.

### Development search

The first native index took 0.64 s and 60,784,640 peak bytes in a single exploratory run. Its 15,045,356 bytes contain 94,364 catalog stars and 532,525 five-star patterns. [Independent matrix solves](../tests/sky_index.py) verified every index reference, coordinate, quantized coefficient and CRC. Maximum absolute coefficient 0.999999511, as required by the largest-area basis. The initial query produced 638 candidate groups for CCD 1 of camera 1. Archive WCS comparison identified 415 roots within 1.5 pixels, representing 83 distinct true correspondences. There were 186 distinct wrong pairs outside five pixels. Never accept a pattern by itself.

Require a distributed seed consensus, one-to-one correspondences, independent non-seed stars and an unambiguous fit before touching a document. Keep all original held-out requirements. The external check must use the original WCS and all reserved HIP positions inside each detector independently of whether that source was detected. Evaluate a spatial grid as well. These comparisons test geometry and cannot establish absolute calibrated flux.

### Disjoint rows and full pilot

The second index version omits zero-based rows 4, 9, 14 and so on from every pattern and fit. These 18,872 internal check stars are distinct from the 23,591 external HIP numbers that are absent from the file entirely. The binary contains all 94,364 catalog rows and 426,066 patterns in 12,490,340 bytes, SHA-256 `626153d109bac8d0d9630f061291b6715e83a04ad838126ad3156ecfdb47a796`. Initial build time 0.60 s, peak 55,803,904 bytes. All patterns passed the independent matrix and star exclusion checks. The first field then had 47 distinct true roots and 140 distinct wrong pairs outside five pixels. A mirrored synthetic detector passed, with noise, lattice and two identical separated fields refused.

**Development gate failed.** [The pilot](tess-pilot.json) used [these calibrated science files](tess-development.json) from sector 1 without skips and without pointing metadata. CLI `68b3338fa969540db8822169c2ed6c3541f264c517c9877325b83641a6966ab2` identified 16 fields and preserved all 67,108,864 pixels. All parities matched. Only 15 met both external RMS limits. Median process time 79.35 ms, maximum peak 92,110,848 bytes. These are exploratory timings with other work running. There are 1,294 check positions including one repeated HIP star. Six pairs of adjacent cameras overlap along detector edges. Do not count these development fields as disjoint. The code records every pair and leaves the strict check failing after completing all comparisons.

The first reference harness queried stars to 15° and accepted unconverged off-camera inverse coordinates returned by WCSLIB. A forward round trip caught twelve on camera 2 CCD 1. Requiring convergence also caught extrapolation outside the footprint. Now bound the footprint on the sphere and tangent plane using the SIP derivative and a dense grid, require convergence and check every inverse by forward projection. This change affects admission of off-camera positions only. No detector area, star inside a detector or RMS limit is dropped.

On camera 2 CCD 1 the archive specifies ninth-order SIP. Its 89 external positions disagree with the blind result by 3.94672 px RMS. Grid RMS 6.55283 px, worst quarter-corner RMS 23.85407 px, maximum 92.07520 px. [An independent intensity check](../tests/tess_profiles.py) considers a peak within three pixels of either prediction, requires a unique isolated source, rejects clipped cores and uses a robust local Gaussian fit. Across all cameras it measured 1,062 profiles. On that detector, 67 of 89 qualified, with 1.23756 px RMS against the archive and 0.21909 px against Blood Moon. The other 22 positions are unverified by this diagnostic. The original failure stands. No reference substitution, camera exclusion, tuning against reserved data or claim of improved absolute astrometry.

Review found the pilot wrote nominal-scale pixel RMS into `BMRMS`, which existing readers treat as arcseconds. The perturbed synthetic test failed at 0.03633 instead of over 1.9979 arcseconds. After repair measure fit residuals on the sky in arcseconds and invert the fitted projection for actual pixel residuals. Keep `BMVRMS` in pixels and record the independent match count as `BMCHECK`. The unit test, including rotation, and the mirrored, duplicate, noise and lattice controls now pass.

Next exercise the same implementation in the two editors, with undo, replay after reopening without an index, corrupt indexes and cancellation. Keep all original detectors in the audit. Before reserved testing, use new fields with separated footprints for an additional independent test, preserve the original disjointness and archive failures, and compare with independent centroid measurements.

### Editor integration and additional field selection

**29 December 2026, local source.** Create a portable index and use Measure → Identify sky from index… in either editor. CLI commands and fit units are [documented here](../docs/command-line.md#identify-an-unknown-wide-field). The numerical implementation, index reader, commands and UI logic are all Blood. The web worker uses the existing generic packed file interface. The old guided fit remains available.

- The CLI under test, SHA-256 `14438d15ddd1464f5721764b257070f9001e0f61c02cece12dd9ed9751b03220`, regenerated the identical 12,490,340-byte BMSKY002 index. The earlier creation timing was 0.60 s, 55,361,536 peak resident bytes. The new reader also validates every vote against the catalog geometry. A fresh checksum on an incorrect lookup used to pass. That control now fails closed. NumPy independently checked 426,066 patterns. Truncation, invalid ranges, source aliases, overwrite refusal, retry, export and reopen passed outside the checkout.
- The [Mac worker test](../tests/blind_ui.py) uses the real background thread and a headless Mac host. It checks P, Escape, immediate retry, removal of an index copy during final verification, successful retry, retained zoom, pan and screen stretch, Undo, Redo and history restore after removing both copies. At 760 × 590 and 1170 × 800 respectively, start took 0.93/1.05 ms, p95 paint 18.65/20.91 ms and cancel through paint 40.51/43.63 ms. Seventeen paints per size. A separate regression caught backward progress on the last partial pass. All 106 transitions now advance.
- [Browser test](../tests/blind.cjs) on local Chrome and Playwright touch WebKit. Matching and preview cancellation took 13.0/7.5 and 11.0/15.0 ms through the next animation frame. A late synthetic activation originally said Cancelled after a finished solve. It now preserves the actual status. Each browser rejected a damaged index without losing its solution, completed both undo directions, exported and then restored its saved edits with only the original. No external requests. The same bytes were recovered each time. This exercises an engine and viewport emulation. Physical phones and spoken VoiceOver remain open.
- Matched before and after images against the saved pre-feature builds. [Pixel comparisons](../tests/compare_editor.py) covered 361/571 pt at 2× on Mac. All six web photo rectangles remained unchanged before and after applying the edit, with widths 659/349/267/135/270/175 px at 1440 × 900, 760 × 590, 390 × 844, 320 × 568, 844 × 390, 568 × 320. The 35 px phone action failed the touch check. All four visible sky actions now reach 44 px. Verify keyboard and actual speech separately.
- On sector 1 camera 1 CCD 1 the fit used 269 stars. Fit RMS 2.0706″, 60 checks at 0.10341 px. Center 319.52051°, −41.11659°. Mac, CLI, Chromium and WebKit exported FITS SHA-256 `80d585cd886f5e6bccae6444040630731164d6db2ac16cf287d48d472367cbc8`. All 16 Wasm files matched all CLI bytes. Integrated CLI median wall time 129.5 ms, maximum resident 91,979,776 bytes, concurrent local work. No speed claim. The same 15/16 passed and the same independent discrepancy remains. No detector dropped.

**Predeclare a separate challenge.** Use camera 1 only, all CCDs of sectors 3, 5, 7, 9 and 11. Selecting widely spaced pointings in one camera avoids depending on adjacent camera edges. See the [MIT camera geometry](https://tess.mit.edu/observations/sector-3/) and [MAST FFI archive](https://archive.stsci.edu/tess/bulk_downloads/bulk_downloads_ffi-tp-lc-dv.html). Use the same one-third cadence rule, checksum checks, reference, tolerances and evaluation. Require ≥19/20, zero false or inaccurate acceptances and full disjointness. Do not mix this denominator into the original 23/24 requirement. Both sets must pass independently. No refit on either. Keep the original development and reserved failures visible.

[The new ordered selection](tess-spaced-plan.json) is SHA-256 `b4f9088dcb417c39e55e5b462772c9926c8f57dbe0276f860b44308a67b57d38`. Sector 3 listing returned 503. Read all 41,488 public object keys under `tess/public/ffi/s0003/` from the [STScI public mirror on AWS](https://registry.opendata.aws/mast-tess/). Its digest covers the sorted 20,608 matching calibrated basenames, each followed by LF. The other four digests cover published sector list bytes, with 19,136/17,488/18,464/19,968 calibrated products. Sector 1 camera 1 CCD 1 was byte-identical on the two services. These lists and sector 1 are the only TESS inputs used at this freeze. The archive files on the two new sets have not been opened.

[The separation test](../tests/tess_separation.py) bounds angular change using the operator norms of the SIP derivative bound and CD matrix. Gnomonic inversion cannot increase the corresponding tangent displacement. Cover each complete array, including the outer half pixel, by spherical chord balls. Require pairwise separation of the two covers and no shared external star. Subdivide up to 512 × 512 cells before returning inconclusive. The known-gap, overlap, touching edges, distorted corner, near-pole, RA wrap and 44-column offset controls passed. It certifies 114/120 development pairs and refuses precisely the six known edge conflicts. Test within and across each new set. Do not count inconclusive pairs as disjoint.

### Reproduce this freeze

Use an Apple silicon Mac, the pinned Blood toolchain, Node 22+, Playwright, Python with NumPy, Astropy, SciPy and Pillow. Use empty destination directories, the same raw cache and the same build throughout. `--fetch` opts in to public data downloads. Add `--mirror` to use STScI on AWS. Run the tests independently so a strict failure does not hide later results.

```sh
make mac-test web-test
bin=build/BloodMoon.app/Contents/MacOS/bloodmoon
python3 tests/hipparcos.py hipparcos.tdat.gz reference --fetch
"$bin" sky-index reference/index.csv wide.bmsky
python3 tests/tess.py raw development --fetch
python3 tests/tess_solve.py "$bin" wide.bmsky reference/check.csv raw development pilot
python3 tests/tess_profiles.py reference/check.csv raw pilot
python3 tests/tess_separation.py raw reference/check.csv
node tests/tess_wasm.mjs development wide.bmsky pilot
python3 tests/sky_index.py reference/index.csv wide.bmsky --exercise "$bin" development/field01.fit pilot/field01.fit
python3 tests/blind_ui.py development/field01.fit wide.bmsky pilot/field01.fit native
node tests/blind.cjs development/field01.fit wide.bmsky pilot/field01.fit browser
```

Repeat `tess.py` and `tess_solve.py` with `--spaced` and then `--reserved` using fresh image and report directories. Repeat the profile and Wasm checks on each. Run separation with `--spaced`, `--reserved` and finally both flags for the cross-set audit. Original development accuracy and separation commands intentionally return nonzero while these gates fail. No weakening the criteria on retry.

### Frozen start

Source `3b87909ccedab837009b3058b27836545c1f82a8` rebuilt byte-for-byte identical to the CLI above. Sector 15 camera 1 CCD 1 returned DQUALITY 2048 on all five listed times. The acquisition test exited nonzero with no eligible cadence. Record it as unavailable in the original denominator. Continue the other detectors in order with the same reader and cutoff. No sixth choice, no use of flagged pixels for fitting, no rounding down of the required number.

### Unavailable detector reporting

`tests/tess_inventory.py` first failed at the complete inventory call. It now checks immediate refusal, continued enumeration with one synthetic empty detector, an intervening flagged exposure and a simulated read error. The latter must stop the run. The ordinary acquisition tool records `unavailable.json`, extracts only eligible fields and still exits nonzero for an incomplete corpus. The solve and separation tools recompute exclusions from the originals and return nonzero after reporting available results. Keep using the frozen executable and unchanged accuracy checks. Labelling a detector unavailable requires all five listed attempts. An archive or transport failure cannot supply that evidence.

### Five separated sectors · frozen run

**Failed completeness on 29 December 2026.** On clean `3b87909ccedab837009b3058b27836545c1f82a8` with the frozen index and executable, 18/20 solved versus 19 required. All 18 passed parity and both positional gates. `tess_solve.py --spaced` exited nonzero. Command-line and Wasm both reported no unique match for field 14 (sector 9 CCD 2, 66 external stars) and field 19 (sector 11 CCD 3, 84). Neither wrote a false solution. These fields are still part of the denominator. No change of scale, time, seed list or reference after the run.

[Input receipts](tess-spaced.json) cover 710,956,800 bytes, all first cadences eligible, zero masked pixels. The [full per-field results](tess-spaced-results.json) retain the two refusals and all center, grid and corner statistics. The separation test certified 190/190 pairs within the set and 320/320 pairs against development, with no external stars in common. Checks across the original reservation still depend on that inventory.

| Metric across accepted fields | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| External positions, 1,244 total, RMS px | 0.04619 | 0.07180 | 0.13055 |
| 33 × 33 grid RMS px | 0.04858 | 0.07790 | 0.12300 |
| Center RMS px | 0.03989 | 0.06126 | 0.10137 |
| 72 corner regions, RMS px | 0.02802 | 0.07981 | 0.29102 |
| Wasm identification ms | 76.08 | 84.16 | 147.15 |

A single grid position was off by 0.77539 px. RMS is not a bound on individual errors. Over **all 20** CLI launches elapsed time ranged from 62.5 to 114.6 ms with a 102.0 ms median. Peak RSS ranged from 73,891,840 to 91,308,032 bytes with a 91,258,880 median. One run each, background downloads active. Wasm timers cover identification inside the test harness, excluding export and browser interaction. All 18 Wasm FITS streams matched their CLI bytes. The independent profile diagnostic kept 1,025 stars. Across fields its median RMS was 0.09080 px against archive coordinates and 0.10583 px against solved coordinates, maxima 0.38744 and 0.39141 px.

Preserve these assessments for regression checks. For future search improvements use new development cases and a separately declared untouched challenge. No parameter tuning against these outcomes.

### Original reservation · frozen run

**Failed on 29 December 2026.** The original 23-of-24 gate has **16 accurate solutions, two inaccurate acceptances, two no-matches and four unavailable fields**. Frozen CLI and Wasm from `3b87909c`. The reporting changes at `a8ffef81` allowed the run to continue after recording unavailable detectors. An independent run through the updated inventory reproduced every receipt and stripped file. The acquisition, solve and two separation commands all exited nonzero.

[Forty archive receipts](tess-reserved.json) cover 1,421,930,880 bytes. Sector 15 camera 1 CCDs 1 through 4 were flagged 2048 on each of five consecutive attempts. None were used for fitting. The other 20 fields needed no masking. There was no transport failure. [The full results](tess-reserved-results.json) retain the original denominator and all failures.

| Field in stripped order | Sector, camera, detector | Outcome | External RMS px | Grid RMS px | Worst corner RMS px |
| --- | --- | --- | ---: | ---: | ---: |
| 05 | 19, 1, 1 | No match, 80 witnesses | — | — | — |
| 06 | 19, 1, 2 | Accepted, failed grid | 0.36028 | 0.64659 | 2.28834 |
| 07 | 19, 1, 3 | No match, 67 witnesses | — | — | — |
| 18 | 23, 2, 2 | Accepted, failed both | 1.19322 | 1.59859 | 5.84063 |

All 18 accepted products matched between CLI and Wasm and both refusals agreed. Over the accepted fields, 1,443 external positions were tested. Median / maximum RMS in pixels was 0.08800 / 1.19322 for witnesses, 0.09320 / 1.59859 on the grid, 0.07392 / 0.16965 at center and 0.09738 / 5.84063 across the 72 corners. The largest grid offset was 24.50487 px. CLI time over 20 attempted fields was 74.7 / 115.9 / 135.9 ms minimum, median and maximum. Peak RSS was 74,432,512 / 91,283,456 / 91,963,392 bytes. Wasm identification on the accepted fields took 73.53 / 83.79 / 148.84 ms. Single samples, concurrent background work.

The separate intensity check selected 1,171 profiles. In field 06 it kept 56/72 stars and measured 0.52304 px against the archive and 0.32448 px against the fitted sky. In field 18 it kept 77/88 and measured 0.60072 and 0.12846 px. This diagnostic shares measured stars with the external comparison, loses coverage and cannot overturn either failure.

Only 506/510 available pairs in the reservation and against development were certified. Four camera edges conflict, one external star shared. Comparing the separated challenge internally and against all available other fields certified 910/910 pairs. Neither number certifies the missing detectors. Leave the 0.6 gate open. Seek independent development evidence for completeness and edge behavior, check external reference errors and predeclare a new untouched sample before future evaluation. Do not optimize the solver on this sample or revise the thresholds.

### BM-100 · Frozen eligibility check

29 December 2026, job 12041 at `6a3670b`. The [40 original receipts](tess-reserved.json) were byte-identical to `950860e`, SHA-256 `c2e7ad9fd5d53bb65a002a95806775821880d19cc4062a7116fc5d1fbd455211`. Checked file sizes, complete SHA-256 digests, detector identity and HDU 1 `DQUALITY` with Astropy. For each of the 24 groups the names match the [plan](tess-plan.json) in order through the first eligible cadence or the fifth refusal.

Rechecked the four missing groups independently with HTTPS range reads from the [STScI public mirror](https://registry.opendata.aws/mast-tess/). For each camera 1 CCD and each of the five sector 15 filenames use the mirror path in [the acquisition test](../tests/tess.py) and request bytes 0 through the byte before the science data, inclusive. All 20 returned HTTP 206 with range `0-20159/35547840`. All 403,200 header bytes matched the checked originals. Every science header still had value 2048. [NASA's sector 14–19 release notes](https://ntrs.nasa.gov/citations/20205008496) describe a **prediction** of stray light near the camera. The flag alone does not establish that the pixels are corrupted. The preregistered rule requires zero.

**Blocked at 20 eligible fields out of 24, below 23 even with perfect identification.** Do not reuse flagged pixels, a sixth cadence, a different field or the separate challenge to supply a missing result. A corrected official product would require a new provenance review while retaining the original receipt. No new solve or parameter search. The 16 accurate fields, two inaccurate acceptances, two no-matches, edge conflicts, development discrepancy and separate 18/20 result all stand.
