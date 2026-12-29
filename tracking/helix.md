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
