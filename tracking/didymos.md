# Didymos · independent moving-object comparison

BM-102 and BM-128 through BM-130. Keep the failed [Apophis](apophis.md), [ON](2024-on.md) and [MK](2024-mk.md) evidence intact. This is a separate NASA Planetary Data System collection, a different object, camera and observing night. Use the published calibrated, signed detector exposures as the common starting point. Do not mix the filters, precondition values, replace frames, recenter the inputs, select by fit residual or use the agency's measured target positions for the alignment.

## Input selection before any FITS access

Credit T. Lister, the Las Cumbres Observatory global telescope network, NASA's DART mission and PDS Small Bodies Node. [Calibrated collection 1.0](https://doi.org/10.26007/cned-dh53), [processing description](https://pds-smallbodies.astro.umd.edu/holdings/pds4-dart_teleobs-v2.0/data_lcogtcal/overview.txt), [31 July 2022 observations](https://pds-smallbodies.astro.umd.edu/holdings/pds4-dart_teleobs-v2.0/data_lcogtcal/lcogt_1m0_10_fa16_20220731/). Keep the images and scratch files private.

Screen the shortest pre-impact observing night in each of two calibrated collections. Jobs 11174–11200. The [Lowell collection](https://doi.org/10.26007/8atd-n740) had 46 science exposures on 20 December 2020. The full 0.15° cone around 168.085°, +10.065° contained only nine eligible control stars against twelve required. The initial 260 px sky span assumed 0.24″ per pixel. The [LMI guide](https://pds-smallbodies.astro.umd.edu/holdings/pds4-dart_teleobs-v1.0/document_ldt/lowell_dart_uncalibrated_calibrated_sis_v1.0.pdf) and 2045 × 2049 extent indicate 0.36″ per pixel. That gives 173.5 px on the sky, about 145.5 after reported pointing change. Stop. No Lowell pixels inspected.

Use all 66 LCOGT Sinistro fa16 exposures numbered 146–211. This is the shortest pre-impact Sinistro camera night in the PDS collection. The 4096 × 4096 planes are float32 and nominally 150 seconds. The program alternated triples. Use all 33 w observations for development and reserve all 33 rp observations until the measurement code, reference, binary and failure tests are fixed. The bands cover the same field on the same night. The second band is withheld, not a second night. The [input list](didymos-inputs.json) SHA-256 is `24028c7e9524b6a02c2c55d29e3fedb1d18834a5e5262d286b848fd1645abb58`. Jobs 11204, 11225 and 11226. All labels matched their published digests. Four altered files and an incomplete roster failed before any pixel download.

Jobs 11215 and 11218. A single Horizons query for 66 epochs failed. Two blocks of 33 worked. With [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html) JPL#240, preliminary Sutherland site K91, mean 0.389″ pixels, reported pointings and [ESA/Gaia/DPAC DR3](https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=I/355/gaiadr3) within 0.37° of 342.419°, −20.938°, the endpoint changes predict 229.03 and 227.70 pixels respectively. The nearest projected stars were 31.95 and 34.79 pixels away. Maximum three-sigma radial uncertainty 0.00142″. These catalogue estimates cannot establish detector coordinates. Verify the actual site, time scale, pointing, WCS and detector on the observations.

## Measurement protocol

Start with the first w file. Check archive MD5 and record SHA-256. Require every available embedded check, exact length and agreement with the PDS label. Validate every plane with Astropy. Compare CLI data, metadata and reopened signed FITS. Require refusal of altered, truncated and substituted sources and output collisions. Keep any missing integrity cards visible. Recheck all hashes before and after each run. Use the validated calibrated inputs unmodified. Keep costs for external calibration separate.

Require the [existing identification tests](2024-on.md#independent-calibration-and-position-protocol) on every observation with independent Gaia stars, a topocentric ephemeris and fitted centroids. Report the exact clock and variance model before using the reserved band. Apply the fixed [full and gapped trials](apophis.md#user-outcome-and-tests), retaining eleven exposures at each end for the latter. Keep the same two marks for all four motion methods. Do not count the marks in the interior RMS. Retain all failures, including failed positions in either band. If the required marks cannot be established, record that failure. No search for replacement exposures.

Use the same [paired protocol](2024-on.md#matched-detector-workflow--bm-128-through-bm-130), full geometry and signed precision. One warm-up, five alternating pairs, plain and time-refined, launch through reopen. Record failures, position error, width, SNR, sky, flux, resource use, assisted stages, interventions, interruption, recovery and replay. Compare independent bilinear sampling with each application's actual transform. Distinguish scripted Siril assistance from the native GUI. Preserve all [fixed thresholds](verification.md#decision-criteria).

Reproduce the metadata check with `python3 -B tests/didymos_inputs.py "$cache" --fetch`. Omit `--fetch` for offline use.

## BM-102 · conflicting clocks and site

Jobs 11242, 11249–11258, 11263, 11274 and 11277. The first 25,920-byte PDS FITS header identified request 2958450. Cross-check all 66 [raw observatory headers](https://archive-api.lco.global/frames/53015237/headers/) against all 66 PDS labels. These are metadata checks. Neither the other FITS arrays nor the rp pixels were required. The observatory's [FITS dictionary](https://lco.global/documentation/data/fits-headers/) specifies that MJD-OBS and DATE-OBS should agree. **They disagree on every frame.** On the first exposure, MJD-OBS is 12.75244 s earlier. DATE-OBS and UTSTART agree at the millisecond. UTSTOP minus UTSTART equals EXPTIME. Both PDS times are correct to the published hundredth of a second by truncation. These fields are internally consistent but may share one instrument clock.

Use DATE-OBS plus half EXPTIME, as in the [existing UTC specification](NOTES.md), also for the independent prediction. Test sensitivity to MJD-OBS separately. Use the [LCO-assigned MPC code](https://lco.global/observatory/sites/mpccodes/) K91 for cpt, doma, 1m0a. The header latitude differs from the Horizons location by approximately 0.0332°. Compute positions using both locations and keep the geocenter control. No adjustments of timestamps or coordinates using the target fit.

| Filter | MJD minus DATE, minimum / median / maximum s | Predicted angular shift from clock difference, arcsec | From site difference, arcsec |
| --- | ---: | ---: | ---: |
| w | −13.23636 / −12.60396 / −11.60296 | 0.18606 / 0.20442 / 0.22005 | 0.01597 / 0.01610 / 0.01615 |
| rp | −13.30132 / −12.83000 / −12.10028 | 0.19635 / 0.20656 / 0.21582 | 0.01595 / 0.01611 / 0.01615 |

Jobs 11280 and 11284. At 0.389 arcsec per pixel the clock disagreement alone shifts a prediction by about 0.48–0.57 pixel. The site changes it by up to 0.042 pixel. Geocentric predictions differ from K91 by 8.39–23.44 arcsec. This is separate from the reported orbit uncertainty. Keep absolute time uncertainty open. Compare displacement to independent detector fits, excluding manual marks, without weakening the 0.5-pixel RMS or any identity limit. These measurements do not certify instrument clock accuracy.

[Clock audit](../tests/didymos_clock.py) and [sky references](../tests/didymos_sky.py). Ten altered shutter, clock, duration, site, label and band controls and five modified reference controls failed. Replaying offline reproduced both SHA-256 digests. The 573-star catalogue has 90 prospective control stars in the full cone. Per-frame support is unverified. Run in a new private folder, omitting `--fetch` on repeat.

```sh
python3 -B tests/didymos_clock.py "$cache" --fetch --record "$work/clocks.json"
python3 -B tests/didymos_sky.py "$cache" "$work/sky.json" --fetch
```

Clock SHA-256 `61453b787887dc6f3beeeb5a17d32e7d62d073f81c260bab96fef7ad6ce9bbf1`. [Reference](didymos-sky.json) SHA-256 `02dd3de8ecf5c207be6d338cb4fcf3e929a86ded0e033ca15b6efca8b487073c`.

## First development exposure

Jobs 11228, 11298 and 11300. Product 0146 from the locked w group has 67,135,680 bytes and SHA-256 `3a39e856d71e696c26bcf983503ef366b8a2f982355a90f6386f20dd52623869`. The archive MD5 matched. Both stored FITS checks passed independently. The single primary 32-bit floating plane has 16,777,216 finite samples from −36.74756 to 163664.51563, including 26,506 negative values. The e92 file carries RLEVEL 91. Retain the filename, original header and signed data exactly. The PDS processing description notes the extra astrometric pipeline stage. An external digest alone did not authorize a corrupted image. A truncated product, substitution, altered exposure time and a payload mutation with and without a replacement MD5 all failed.

Use [the integrity check](../tests/didymos_files.py) after the [clock audit](../tests/didymos_clock.py). The manifest requires full membership, all raw clock and site fields, archive and embedded checksums, signed geometry and WCS. Keep a download only after checks pass. Use the same command offline without `--fetch` and a fresh receipt path. Do not fetch rp before the code lock.

```sh
python3 -B tests/didymos_files.py "$cache" w "$work/w.json" --fetch
```

## Detector reference before the first measured position

Use the [signed single-plane CLI audit](../tests/didymos_cli.py). Require unchanged physical values and metadata after conversion, full FITS reopen and a second identical copy. Compare the stored bits, including the sign of zero. Exercise collision and a short last word. Converted FITS omit source checksums. The original acquisition audit verifies both cards before any use.

For each [position](../tests/didymos_positions.py), read the primary TPV WCS using Astropy. Compare against the same independent Gaia DR3 grid and previously fixed [Apophis reference](../tests/apophis_positions.py). Fit the 24 brightest eligible controls on the chip more than 25 pixels from the predicted asteroid. Require ≥12 usable controls. Retain the stellar-only leave-one-out tests, target identity, secondary veto and profile limits. Track residuals relative to the first actual detector centroid. Quantify the absolute and first-relative effects of both timing and site discrepancies separately. Never choose the time model by its agreement with the tracking results.

These calibrated planes have gain one, a sky pedestal and no per-pixel error or bad pixel extension. Assume variance max(z, 0) + RDNOISE² using calibrated counts z. Mask samples at or above the lesser of SATURATE and MAXLIN. No variance rescaling against the field residuals. Record unmodeled calibration error, residual bad pixels, correlated noise and unknown shutter latency. Job 11310. [Planted TPV field](../tests/didymos_controls.py) passed signed, variance and nonlinear cases, with 24 controls. A target shifted by 2.2 pixels failed identity. A nonlinear central sample failed the mask requirement. Neither changed any field fit.

```sh
python3 -B tests/didymos_controls.py
python3 -B tests/didymos_cli.py "$cli" "$cache" w "$work/w.json" "$work/w-cli.json"
python3 -B tests/didymos_positions.py "$cache" w "$work/w.json" "$work/w-positions.json"
```

## First development result and comparison controls

Jobs 11345 and 11348 with `335eb3e`, CLI SHA-256 `3d3d19b91a0eaa33a0fde36064df734314d31d391b6b87094009b038d1af9435`. The first 16,777,216 detector samples, including 26,506 negatives, matched the reopened CLI result bit for bit. Output SHA-256 `5722f739cdbc0688bb0915bf173fff56c70b38a50dba58d2fbed0183f1da71d7`. Product 0146 passed all independent position checks with 23 fitted control stars. Fitted target SNR 99.18, FWHM 7.958 px, radial uncertainty 0.04789 px, raw prediction distance 0.2112 px and corrected distance 0.3188 px. These are one measurement and an estimated uncertainty. They cannot establish a track.

Jobs 11338, 11351, 11356, 11360, 11370 and 11409. The first harness passed a calibration role argument despite using pre-calibrated data, which the CLI correctly refused. The [comparison](../tests/didymos_trial.py) now uses the direct registration report and `stack mean`. All four methods use the same two marked positions. Only a specific numbered target rejection counts as such. A generic process failure or partial report cannot pass. In the [planted series](../tests/didymos_trial_checks.py) the 45-second exposures span midnight with a 240-second gap. Ordinal drift failed. UTC constant and refined passed. Invalid endpoints prevented both tracks. A flagged interior measurement prevented a pass. Both programs produced full and gapped plain and tracked results. The signed Blood Moon means were within one float32 rounding step of the independent reference.

Jobs 11420 and 11424. [Interruption](../tests/didymos_recovery.py) passed on both planted paths. Blood Moon was stopped after at least two published tiles. Reordering, corruption of a source copy with restored modification time and tile corruption each failed. Retry, collision check and full replay preserved the warm result. Stop Siril after its plain sequence appears or the first tracked plane is written. Start again from a fresh directory, including a new PSF measurement. Both retries matched the warm pixel digests. These are disposable test files. Report the observations separately.

```sh
python3 -B tests/didymos_trial_checks.py "$cli" "$siril"
python3 -B tests/didymos_trial_checks.py "$cli" "$siril" --interruption
```

## Paired development protocol

Use the [driver](../tests/didymos_workflow.py) on the original calibrated primary HDUs. There is no separate extraction, synthetic clock or fit to a measured brightness ratio. Require matching checksums, CLI digest, signed ingest results, independent positions and original order. Check the executable, helper scripts, input and report receipts before accepting a saved trial. Record an explicit slot and engine for each trial, verify the warm file and require identical pixel digests across that arm before reporting comparative timing. Never replace a failed attempt with a faster trial. Preserve interrupted trial directories.

The [quality check](../tests/didymos_quality.py) uses the frozen Apophis aperture, background, width, bootstrap and shift controls. Compare signed means to SciPy bilinear interpolation at each engine's own offsets. Use the actual signed registration CSV for Blood Moon and the 3 × 3 Siril sequence matrix checked against the PSF measurements for assisted Siril. Use the existing 65,535 multiplier only for a tracked Siril result with a recorded range conversion per light. Report plain Siril against unchanged samples as written. Do not assign units or fit a normalization to force agreement. Missing endpoint fits block both tracked arms. A failed interior reference prevents a position pass, even when a diagnostic comparison can be measured. Preserve failed controls from either program.

Jobs 11587, 11588 and 11595. The test initially lacked a driver and scoring module. The first scoring run read zero entries in the sequence matrix and missed the planted 18.01 px displacement. The corrected test reads the homogeneous matrix after `H` and verifies its linear terms, x polarity and y polarity. Jobs 11598, 11607 and 11612. [The synthetic regression](../tests/didymos_workflow_checks.py) ran both nine-light and six-light selections, plain and tracked, one warm and five pairs each. All 48 attempts completed. Both tracked arms met the synthetic position, width and flux limits. All Blood Moon signed means passed. Siril lost negative samples and failed the sampling check in all four cases. Plain scale remains unverified. Changed input order, altered positions, swapped trial evidence and a modified memory report were refused. Both interrupted paths recovered with the prior digests and intact inputs. These are harness controls, separate from the field comparison.

Job 11304 failed on a stalled transfer after seven verified files. Job 11590 starts with those files, checking their length, archive MD5, embedded FITS checks and SHA-256. Retry only incomplete or stalled transfers up to three attempts total per invocation. Remove the partial temporary copy before another transfer. No retry on integrity failure. Preserve the same 33 w products. The rp pixels remain reserved.

```sh
python3 -B tests/didymos_workflow_checks.py "$cli" "$siril"
python3 -B tests/didymos_files.py "$cache" w "$work/w.json" --fetch
python3 -B tests/didymos_cli.py "$cli" "$cache" w "$work/w.json" "$work/w-cli.json"
python3 -B tests/didymos_positions.py "$cache" w "$work/w.json" "$work/w-positions.json"
for action in reports paired quality recovery
do
  python3 -B tests/didymos_workflow.py "$action" w "$cli" "$siril" "$cache" \
    "$work/w.json" "$work/w-cli.json" "$work/w-positions.json" "$work/w-results" || break
done
```

A completed driver only records measurements. Read both position and quality failures before drawing any conclusion. After checking the development run, freeze the executable, inputs, 48 local test scripts and measurement receipt before the first rp image transfer.

### Matched receipt checks

The [receipt reader](../tests/didymos_receipt.py) requires separate completed quality and recovery records, each referring to the original protocol and trial list. Check the original files, full and gap selections, motion reports, refusal records, warm outputs, all five pairs, interruptions and retries before writing the development receipt. An ineligible endpoint is recorded as a blocked tracked trial. A trial that refused still appears in the totals. A complete record can describe a failed measurement.

Jobs 12010–12018 and 12193. [Planted receipt cases](../tests/didymos_receipt_checks.py) rejected swapped measurements, a changed warm result, a lost negative, omitted failed endpoint and incomplete refusal records. The complete planted driver repeated both full and gapped trials. Preserve Siril's planted scale and negative control failures. No astronomical result follows from these controls.

Run from the same directory as the development commands above. Keep the validation directory empty until the development receipt is reviewed and the lock committed. The stamp covers all 48 workflow scripts, this reader, both binaries, the sky and source manifests and the exact development report. Use `check` again before every validation stage.

```sh
python3 -B tests/didymos_receipt_checks.py
python3 -B tests/didymos_receipt.py development "$cli" "$siril" "$cache" \
  "$work/w.json" "$work/w-cli.json" "$work/w-positions.json" "$work/w-results" tracking/didymos-development.json
python3 -B tests/didymos_receipt.py freeze "$cli" "$siril" "$cache"
python3 -B tests/didymos_receipt.py check "$cli" "$siril" "$cache"
```

For the reserved run replace `w` with `rp` in the acquisition, CLI, position and reduction calls. Repeat the receipt command with `validation` and a fresh `tracking/didymos-validation.json`. Preserve the development and validation receipts separately.
