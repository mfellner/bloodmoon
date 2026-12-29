# Siril comparison for the frozen 1.0 requirements

29 December 2026 · [BM-128, BM-129 and BM-130](v1-acceptance.md) remain open. No overall competitive claim. These are local results with different Blood Moon revisions as documented below. Report every failed attempt. Retain the [fixed limits](verification.md#decision-criteria) throughout.

All measurements here used one Apple silicon Mac, Siril 1.4.6 arm64, matched inputs per pair, linear floating-point masters and alternating order. Time includes the specified steps through reopening. The linked protocols identify common preparation and any assisted stages. Stored task receipts carry source and executable digests, individual measurements and repetitions. Seconds and decimal MB below are medians, with **Blood Moon / Siril** in each cell. Memory is process RSS, not an estimate of GPU or system memory. The products, original photos and temporary archive links remain private.

| Selection | Time s | Peak RSS MB | Logical generated MB | Registration RMS px | FWHM px | SNR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [M31 DSLR](m31.md#locked-before-opening-m31-images), 44 retained lights | 1975.250 / 122.628 | 411.697 / 4580.246 | 7149 / 22472 | 0.151 / 0.129 | 2.606 / 2.376 | 55.96 / 54.12 |
| [M31 bounded projection](m31.md#bounded-projection-on-the-same-inputs), same files | 326.338 / 112.048 | 415.990 / 4579.967 | 7149 / 22472 | 0.151 / 0.129 | 2.606 / 2.376 | 55.96 / 54.12 |
| [NGC 896 Hα](ngc896.md#h-alpha-held-out-result), 3 lights | 6.325 / 4.554 | 104.038 / 619.233 | 23.043 / 346.040 | 0.108 / 0.108 | 4.350 / 4.353 | 57.47 / 58.71 |
| [Apophis kb82](apophis.md#matched-held-out-reductions), full signed series, diagnostic only | 0.682 / 0.995 | 40.7 / 1085.2 | 24.9 / 399.5 | 0.036 / 0.047 | 3.392 / 3.398 | 52.56 / 52.14 |
| [2024 MK](2024-mk.md#supplemental-mk-result--bm-102-and-bm-128-through-bm-130), full tracked series, failed | refused / 2.203 | unavailable / 469.271 | unavailable / 888.997 | unavailable / 2.202 | unavailable / 3.103 | unavailable / 6.14 |

## DSLR color · BM-037

The [initial run](m31-pairs.json) used `26740c0`. One warm-up, five pairs. Three program launches for conversion, calibrated stacking and inspection versus two Siril launches and an automated transfer. Three advance exclusions, one shared reference and the same detector section. No intervention during the pairs. The [first independent association](m31-first.json) covered only 19/43 target lights. The one [rotated-field follow-up](m31.md#rotated-field-result) on known data used positions masked out of both matches. It supplied all 43 targets and 39 with corners. No new blind validation inferred.

Retain [all 63,078,912 signed comparisons](m31-reconstruction.json). Fifteen samples differ by one float32 step. Blood Moon preserved six negative values where Siril reported zeros. Instrumental magnitude RMS ≤0.02255 mag and color RMS ≤0.01527 mag. Blue bias −1.150% exceeds 1%. Ratios of green SNR 1.036 [1.012, 1.068] and FWHM 1.092 [1.091, 1.095]. The width mismatch prevents an SNR advantage claim. Green sky spatial scatter 21.355 / 21.345 ADU. Siril restart verified. The [paired repeat](m31-projection.json) on `335eb3e` preserved all prior pixels including negative samples in Blood Moon. Positional metrics refer to the original masked audit. Blood Moon took 2.908 times as long as Siril [2.819, 2.922], with 9.08% of its peak RSS and 31.81% of its logical scratch. [Recovery](m31.md#bm-037-decision) passed for a resumed Blood Moon reduction and a clean Siril retry. BM-037 complete. No more M17 or M31 positional tuning.

## Narrowband · BM-062

One warm-up and five pairs each for [OIII development](ngc896.md#development-oiii-comparison) and [Hα validation](ngc896.md#h-alpha-validation-lock) from matched calibrations. Hα at `335eb3e` preserved 7,066 negatives, with two registered samples differing from the reference by one step. 268 independent pairs but only two non-reference lights. Magnitude RMS 0.00932 / 0.00943 mag and bias −0.395% / −0.376%. Sky scatter 5.213 / 5.189 ADU. Paired SNR ratio 0.978 [0.960, 0.998] fails. Retain the OIII separation failure. Both are closed to further tuning. The Hα interrupted retries matched and [both Mac windows and both browser classes](ngc896.md#h-alpha-session-and-compact-mac-recovery) reproduced the CLI result. [61 MP](large-web.md#61-mp-mac-handoff) is a separate unaligned test.

## Moving target · BM-102

The [Apophis comparison](apophis-validation-comparison.json) includes all three reserved cameras, full and gapped, signed and preconditioned, unaligned and tracked. All 240 trials produced repeatable images. Keep 36 failed checks and the 45 SCI checksum failures. The table shows one full signed camera to illustrate the workflow. Results for all other cases, including kb27 where Siril placed the target more accurately, remain in [the complete table](apophis.md#matched-held-out-reductions). Native Siril comet registration was not observed. Its assisted comparison used Siril PSF fits and an external sequence transformation.

[2024 ON](2024-on.md) lacked independently verified endpoints on both nights. MK passed all archive checks and moved 90.75 px. [Original](2024-mk-validation.json) and [supplemental](2024-mk-rotation.json) receipts retain all attempted associations. Common active-section decoding and five paired unaligned means per selection verified the calibrated workflow and interruption. With two fixed marks, Blood Moon refused ambiguous light 28 on every UTC-refined attempt. Siril's error reached 12.85 px. There is no accurate paired track or successful tracked Blood Moon recovery to report from that request. Stop on these exposures. A complete independent moving-object comparison remains blocked on a clean track. A single time or memory advantage cannot close it.

## Interaction and human evidence

The numerical comparisons use scripts. Script execution time, number of launches and steps during setup do not measure first-time human effort. Keep [keyboard, cancellation and device results](web-ux.md), [Mac timings](many-nights.md) and [outstanding physical and accessibility checks](v1-acceptance.md#physical-and-human-checks-still-open) separate. See the [compatibility matrix](../docs/compatibility.md) for what each editor accepts.
