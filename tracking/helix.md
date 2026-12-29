# Helix Nebula · SII

## Holdout plan · 29 December 2026

One independent complete night for [BM-062](v1-acceptance.md) and BM-128 through BM-130. Retain the [two previous NGC 896 results](ngc896.md) including the OIII guide overlap and both SNR deficits. Keep the [large camera check](large-web.md) separate. No previous target, camera, filter or calibration files are shared with the NGC 896 runs. Stop after this field. Do not select another signal level, change cuts, replace observations or tune against the result.

This work makes use of observations from the Las Cumbres Observatory global telescope network. The Gordon and Betty Moore Foundation supported the upgrade of the 0.4 m network. Follow the [observatory terms](https://lco.global/observatory/acknowledgments/). Use original unprocessed frames from the [public archive](https://lco.global/documentation/data/archive/) and check [FITS headers](https://lco.global/documentation/data/fits-headers/). Keep original data, products and temporary download links out of Git.

Freeze [the roster](helix-plan.json) from public metadata before first image access. LCO Haleakalā 0m4-63 camera sq40, observing day 30 August 2026, request 4343335. The 95 entries give ID, filename, UTC start, role, seconds, filter, width, use and provider MD5. All three 300 s SII lights, 34 biases, nine 300 s darks and five SII sky flats share `central30x30`, 2400 × 2400, one read, gain 0.78 and set point 1 °C. Select all 51. The three earliest H-alpha lights and first full-frame 300 s dark are refusal controls. The other H-alpha exposure, nine full-frame darks and 30 full-frame biases are header-only controls.

All selected frames are on **31 August UTC** from 03:07 to 17:04. Five matched darks precede noon and four follow it. Use `--masters=median:median:median:date`. Require `:night` to refuse the group split. This local night does not provide a UTC-midnight test. Preserve the [cross-midnight sessions](ngc896.md) separately. Keep every accepted exposure and its original clock.

Freeze [the executable and script digests](helix-lock.json) before access. Blood Moon `335eb3e734a2252ba9bc5c7cdb1aabfe0ab7bf53` and Siril 1.4.6 arm64, unchanged from H-alpha. Use the same first reference, signed mean of the three lights after subtracting the raw median dark once and dividing by the bias-corrected normalized median flat. Fit similarity with linear sampling, no rejection, no input or output normalization of the mean. Retain both flat conventions. Compare every detector sample to Astropy and every unregistered and registered Blood Moon output to the independent float calculation within one float32 step. No signed losses. Require the exact provider digests and complete embedded checksums. Test the wrong filter, detector, duration, read count, missing bias, invalid flat, split, collision and truncated inputs on disposable copies.

Require the identical [independent measurement](../tests/mono_quality.py) and [limits](verification.md#decision-criteria). At least 12 common positive reference stars, 50 sky apertures, 33 × 33 median fills, separation >15 px from both guide lists. RMS ≤0.5 px in aggregate, each light and corners. Mean aperture bias within 1%, instrumental magnitude RMS ≤0.05 mag. Keep the 2% width comparison and no SNR loss beyond the 95% resampling uncertainty. Record the sky scatter, exclusions, failed measurements and paired intervals. The single band cannot test color. State the dependence of apertures within an exposure.

One warm-up and five alternating pairs on the same Mac, single-thread Siril, same files and geometry, 32-bit outputs, scratch copies prepared before timing. Include startup, export and reopen. Report timing distributions, peak process RSS, generated storage, actions and interventions. Interrupt each arm and require the resumed Blood Moon bytes and fresh Siril pixels to agree with the warm results. Retain the response and session tests as separate steps. No human or physical-device claim.

## Reproduction

Use an empty lab. The [driver](../tests/helix.py) requires the sealed binaries and scripts. Run each stage separately. Require a completed audit before pairs. Keep the recovery run even if a quality limit fails.

```sh
python3 -B tests/helix_controls.py "$cli"
python3 -B tests/helix.py fetch "$cli" "$siril" "$lab"
python3 -B tests/helix.py audit "$cli" "$siril" "$lab"
python3 -B tests/helix.py paired "$cli" "$siril" "$lab"
python3 -B tests/helix.py quality "$cli" "$siril" "$lab"
python3 -B tests/helix.py recovery "$cli" "$siril" "$lab"
```

Jobs 11897 and 11903. A 20 × 20 Rice control with two lights, one bias, one flat and a dark on each side of UTC noon produced exactly 98 ADU in all 400 samples. Losing the later dark would give 100. All eight refusal cases passed including the noon split and output collision. The guards rejected the prior H-alpha SNR upper bound of 0.99844, both width failures and a missing audit. Synthetic evidence only.

## Browser and Mac handoff

The [replay check](../tests/helix_review.py) requires a verified audit, both sets of results and unchanged originals. Supply the CLI and Siril from the lock. Serve only the built local site. Require all 55 rows, exactly 51 matched, undo, repeat, pinned reference, detail zoom, the UTC date setting in the saved session and after reverse relink, signed export and both raw and calibrated reports. Exercise paused, cancelled and retried operations, CLI replay and master reopening. Run the existing 100 ms p95 keyboard and 500 ms cancellation limits. Record host versions and human checks separately.

```sh
python3 -B tests/helix_review.py "$cli" "$siril" "$lab" "$review"
NIGHT_RENDER="$review/chrome" node tests/night_browser.cjs helix "$lab/raw" "$cli" "$review/master.fit" chrome desktop similarity "$review/check.json"
NIGHT_RENDER="$review/webkit" node tests/night_browser.cjs helix "$lab/raw" "$cli" "$review/master.fit" webkit phone similarity "$review/check.json"
python3 -B tests/camera_ui.py "$cli" "$review/chrome.bmoon" "$lab/raw" "$review" "$review/native"
```

## Held-out SII result

Jobs 11905, 12208, 12216, 12231, 12234 and 12241. [Measurements, hashes and individual trials](helix-results.json), SHA-256 `b4bba440f57f6ba93f091cafe89d994f679205bb702a10eec9245ec391224667`. All 55 original files passed the provider and embedded checks. Both readers agreed with Astropy on all 293,760,000 selected integer samples, including 92 saturated samples. All three SII lights, 34 biases, nine darks and five flats were used. All 55 original hashes agreed on replay. The full-frame dark, H-alpha lights, short FITS, changed exposure, readout, detector, date, missing bias, invalid flat, collision and incorrect noon grouping were rejected on the applicable paths.

Blood Moon agreed with the independent signed unregistered mean in all 5,760,000 samples (7,092 negatives). With registration, 5,759,999 were exact and one differed by one float32 rounding step, 0.00000191 ADU. All 6,427 negatives survived. Whole-frame and central flat scales were 17,324.516 and 17,551.821 ADU. Measured to expected normalization ratio 0.999999983. Siril left zero negatives in the mean, including 6,424 positions where its own registered planes predicted negative values. Against those planes 14,603 samples differed by more than one step. The inter-application comparison uses the registered stars and common apertures, keeping the separate resampling and normalization conventions.

One warm-up and five alternating pairs on this Apple silicon Mac, one processing thread in Siril. Two CLI launches versus one scripted Siril invocation. Group, frame roles, first reference and method specified in advance. No intervention during the runs. Public data downloads continued in the background. Elapsed times include startup, export and reopen. Ranges exclude the warm-up. Storage is generated logical and allocated space. Decimal MB.

| Quantity | Blood Moon `335eb3e` | Siril 1.4.6 |
|---|---:|---:|
| Warm-up s | 6.236 | 4.405 |
| Seconds, min / median / max | 6.121 / 6.221 / 6.241 | 4.313 / 4.327 / 4.390 |
| Peak process RSS MB, min / median / max | 102.400 / 106.562 / 106.627 | 720.667 / 721.191 / 721.306 |
| Logical / allocated MB | 23.043 / 23.044 | 345.971 / 346.018 |
| Distinct pixel digests in six runs | 1 | 1 |
| Minimum guide distance px | 26.292 | 26.303 |
| RMS px, light two / three | 0.15280 / 0.11901 | 0.15344 / 0.12104 |
| RMS px, all 89 / 28 corners | 0.13486 / 0.18223 | 0.13619 / 0.18366 |
| Largest single residual px | 0.64162 | 0.65528 |
| Mean flux bias | −0.7953% | −0.7754% |
| Instrumental magnitude RMS | 0.01430 | 0.01362 |
| Median FWHM px | 3.63691 | 3.63292 |
| Median sky / spatial scatter ADU | 29.5963 / 0.38477 | 29.5992 / 0.38829 |
| Blank aperture scatter ADU | 97.575 | 95.206 |
| SNR | 38.938 | 39.830 |

Of 233 peaks in the reference, the fixed procedure held out 69. In the next two lights 39 and 50 matched, with 30 and 18 rejected and one ambiguous in the latter. The paired 95% interval for Blood Moon minus Siril registration RMS was −0.00203 to −0.00064 px. The 0.5 px limit is on RMS. Keep the larger single residuals visible. There were 36 common positive stars and 3,231 blank apertures. These locations share a detector and night. Resampling measures within-field uncertainty. There is no single-band color test.

| Paired Blood Moon / Siril | Estimate | 95% interval |
|---|---:|---:|
| Flux | 0.999948 | 0.999317–1.000151 |
| FWHM | 1.000726 | 1.000521–1.000975 |
| SNR | 0.975670 | 0.959657–1.000859 |

The SNR estimate is lower. The interval narrowly includes one, passing the fixed uncertainty test. Blood Moon used less memory and scratch space but took longer. Preserve both earlier SNR failures and the original OIII guide overlap. Stop here.

### Interrupted reductions

The Blood Moon run stopped at 5.701 s with two durable tiles (329,008 bytes) and no final image. A reordered list, changed source byte and changed tile were refused. Retry took 6.135 s. Replaying a completed checkpoint took 0.257 s. Reopening and collision protection preserved SHA-256 `afeca643211db2c0b4b2f1ec232e20cd4dd3e6c521da50e2eeb9ca969a85deb3`. Siril stopped at 3.962 s with one registered light and 276,753,871 partial bytes across 23 files. A fresh 4.314 s run reproduced pixel SHA-256 `bc4b367d382b546e35c1b47699c92bb35bc224184975bbd93ab53755a77e39db`. Both rejected truncated input and left the originals unchanged.

## Editor replay

Jobs 12242, 12245, 12254 and 12264–12267. Application sources and local site from `fbdef8b`, served Wasm `06988347cdd889c3cccf6330b188e82559c153c1fa8e8db94a2165e7da2cdc31`. The pinned `335eb3e` CLI replayed each session. The calibrated report differed from the raw report as required. All hosts matched the registered FITS `afeca643211db2c0b4b2f1ec232e20cd4dd3e6c521da50e2eeb9ca969a85deb3` after recovery. Keep the 51 of 55 selection, reference, zoom, date grouping, undo and repeat checks in the [browser procedure](../tests/night_browser.cjs). No upload of image content.

| Host | Review times s | Cancel flat / master / registration / combination ms | Retry s |
|---|---:|---:|---:|
| Chrome 158.0.8127.108 desktop | 8.434 / 8.893 | 38.99 / 37.20 / 37.04 / 34.55 | 9.871 |
| WebKit 27.2 phone emulation | 7.954 / 7.908 | 38.53 / 38.51 / 38.38 / 26.88 | 8.350 |
| Mac compact | — | 21.30 / 27.54 / 29.35 / 7.80 | — |
| Mac default | — | 22.00 / 28.51 / 30.17 / 8.52 | — |

Desktop key p95 4.27 ms and maximum 5.49 ms over 20 events. Each browser saved 7,757 bytes, replayed against reverse input order and matched both the 305-byte raw and 304-byte calibrated reports. A byte comparison of the two session files failed. All 55 differences were local file modification timestamps, rounded down to whole seconds in WebKit. Verified every other field identical and replayed the **original** sessions unchanged. The Mac [headless host](../tests/camera_ui.py) used the Chrome session in reverse file order. Compact and default saves were identical. The full runs took 21.299 and 20.632 seconds respectively, including pause, cancellation, retries, export and reopen. Both reconstructed the master, then the CLI repeated the default session. One local run per host. Physical input, VoiceOver and first-time use remain unverified.

## BM-062 decision

The independent Haleakalā SII acquisition passed the registered quality, complete calibration, matched Siril timing and editor checks in its native 2400 × 2400 readout. The separate [full-detector H-alpha acquisition](large-web.md) from Cerro Tololo passed large-camera browser processing on 61,018,176 output samples. Both nights had complete matched narrowband masters. The full detector measurement was unaligned. Do not extrapolate SII registration performance or timings to the larger sensor. The [NGC 896 failures](ngc896.md) remain part of the record. Close BM-062 on those distinct measurements. The three end-to-end gates remain open pending the other workflows and their limitations.
