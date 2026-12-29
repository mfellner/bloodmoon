# Registered DSLR sampling · BM-129

## Outcome and bounds

The [M31 measurements](m31.md#rotated-field-result) failed the 1% blue aperture bias and 2% green FWHM limits. Do not change the 44 lights, dark, flat or bias selection, original geometry decision, reference, detector orientation, measured sky and aperture locations, Siril settings, signed units, uncertainty or exclusions. BM-037 is closed. No more M17 tests. The immediate user outcome is narrower registered stellar cores without losing integrated light or mixing red, green and blue flux.

Check the two interpolation steps separately before changing Blood. Use an isolated planted detector test. Preserve the existing same-color bilinear recovery followed by linear image registration as the control. Use **only** the existing [constrained eight-tap interpolation](tucanae.md#eight-sample-interpolation), unchanged. Try it first for the fractional registration step on full-color pixels. If that fails, try it only when recovering missing color sites. For that second case red and blue occupy rectangular grids with two-pixel pitch. The green samples form a square grid on the two sensor diagonals. At a missing green point both transformed coordinates are at half phase. Known sites must remain exact. Use valid same-color averages close to an edge. No cross-channel detail transfer, coefficients fitted to the field, changes to actual stored samples or post-stack sharpening.

## Synthetic comparison before field access

Use 16 translations on a 4 × 4 phase grid, including a zero reference. Use the same GBRG origin as the active M31 rectangle, 768 × 768 pixels, independent red and blue factors, 144 stars on a jittered 12 × 12 grid. Alternate widths 2.0, 2.4 and 2.8 px, integrated over each sensor pixel. Independent shot noise plus read noise about a uniform sky. Use seed 129151 and fixed blank apertures halfway between stars. Include a separate fixed-channel impulse, constant, ramp and negative control. Use Siril 1.4.6 arm64 `set32bits` and `set debayer.interpolation=8` as in the paired reduction. For this isolated comparison apply identical known coordinates with independent linear interpolation to the Siril color planes. These measurements do not measure registration or timing.

Retain the [fixed detector apertures and errors](m31.md#locked-before-opening-m31-images) and all stars. Require absolute mean bias at most 1% per channel, ≤0.05 mag RMS per color and band, green width within 2% of Siril and no measured green SNR loss beyond uncertainty (paired upper 95% endpoint ≥1). Report sky scatter, paired flux and width intervals and missing measurements. Use the first method that passes. If both fail, record both and stop this screen. If a method passes, test it once on the same known M31 positions with unchanged transforms before deciding whether to implement it in Blood. Preserve old checkpoints and manual processing behavior. Full native, Wasm, checkpoint, all-sample, timing, recovery and independent data checks remain prerequisites to a field claim. A planted or known-data screen cannot close the gate.

## Planted result

Job 11635, protocol `5d3166c`. [The sampler check](../tests/registered_color.py) used 4,000–24,000 integrated green counts per star, separate red and blue multipliers drawn from 0.65–1.35, 180 sky counts and 5 counts of read noise. Siril subtracted the 500-count pedestal using a zero-noise matching dark. Its log confirmed GBRG, top-down. All 144 stars and 121 sky apertures retained. The channel impulse, negative count, constant and gradient controls passed. Use [the complete measurements](registered-color-planted.json), including the other application's aperture bias and the sky distributions.

| Method | Paired green FWHM ratio (95%) | Paired green SNR ratio (95%) | Outcome |
| --- | --- | --- | --- |
| Bilinear control | 1.09092 (1.08747–1.09361) | 0.93641 (0.79534–1.11758) | Width failed |
| Eight taps during geometric interpolation | 1.04477 (1.04355–1.04654) | 0.98245 (0.80729–1.13972) | Width failed |
| Eight taps during same-color interpolation | 1.01484 (1.01418–1.01628) | 0.99576 (0.83529–1.18551) | Passed this screen |

Only the last method proceeds to the [known-image test](../tests/registered_color_field.py). Reproduce on a new private directory with the original [M31 inputs](m31.md#reproduce) and original warm results. Before computing a new mean, verify all source hashes, compare the detector crops against LibRaw, reproduce both original means' aperture tables and the paired intervals and require an identical registration CSV. Keep the existing 120 stars and 2,937 blanks. Compare the second method's failure as recorded. No further variant or change to the threshold.

```sh
python3 -B tests/registered_color.py "$siril" "$synthetic"
python3 -B tests/registered_color_field.py prepare "$cli128" "$siril" "$raw" "$biases" "$lab" "$case"
python3 -B tests/registered_color_field.py compare "$cli128" "$siril" "$raw" "$biases" "$lab" "$case"
```

## Known M31 calculation

Jobs 11640 and 11660, `f267a71`. [All fixed measurements](registered-color-m31.json) use the LibRaw-checked 82 active rectangles from the 85 original exposures. The original transforms, 120 aperture positions, 2,937 blanks and metrics for both applications reproduced exactly. The second calculation uses SciPy correlation on the rectangular and diagonal color grids followed by the original bilinear geometric transform. Of 63,078,912 float32 samples, 13,558 are negative. Keep the negative lobes in the comparison.

| Quantity | Independent calculation |
| --- | --- |
| Red, green, blue flux bias | +0.499%, −0.183%, −0.360% |
| Red, green, blue magnitude RMS | 0.0163, 0.0155, 0.0190 mag |
| Red−green, blue−green RMS | 0.0127, 0.0126 mag |
| Green width, ratio vs Siril (95%) | 2.34164 px, 0.98516 (0.98099–0.98784) |
| Green SNR, ratio vs Siril (95%) | 54.677, 1.00953 (0.99575–1.04918) |

All five criteria passed on these known data. The SNR interval includes equality. Do not select any further filter. Implement the same half-phase calculation only for Bayer inputs to Rotation + scale. Keep registration on the original bilinear green image. Compare the executable to the independent mean at every sample (at most one float32 step), verify the registration CSV, exercise both directions of checkpoint mismatch, and test full frames and tiled native and Wasm paths before new paired runs. The [original failures](m31.md#rotated-field-result) stand.

## Mac and browser controls

Job 11710 reproduced the old half-peak interpolation on a signed isolated site. Job 11712 passed that memory test and failed the still unchanged tiled path. Jobs 11715 and 11726 passed the three reducers, calibration before conversion, all four sensor patterns, both height parities, bottom-up rows, quadratic signals, one-row strips, exact original sites, overflow fallback, narrow field, changed rotation, empty guides and previous transform. The bounded review in 11717 prompted the explicit row-parity check. Flipping an odd height changes the row index by an even number. No phase change is needed.

Job 11730 passed native tests but omitted the new unit from the web build list. Job 11738 at `18af3bb3aef1d728ce594a8a53f0d118b1efbdb5` passed `make mac-test web-test`, 396/396 native checks, zero lint findings, relocated bundle, CLI and both Wasm modules. The CLI SHA-256 is `96cc06c8366a9848c08d25d642179de5e06a8310701b94f16dcee821173b3942` and site engine `134a4deb1bf42f3b5ccd890708c867e9fbebefb8448f693d2341e10cd82bcb07`.

Use the same planted field, now with one signed detector value on each of four distinct lights. Jobs 11742 and 11753 exposed two test errors. The manifest contains a digest and the browser returns an ArrayBuffer. Compare manifests as opaque records and hash the returned bytes. Jobs 11746, 11749, 11756 and 11760 passed the following controls.

- [Native receipts](registered-color-replay.json) for `6171965` and `18af3bb`. Identical registration CSV, manual Debayer, raw and preconverted RGB checkpoints. Each version agrees exactly with its own SciPy reference on 1,769,472 samples. Remove one of 15 private tiles. Both incompatible replays refused, preserved all other files and wrote no output. Both original producers recovered exactly.
- The linked and unlinked engines matched the new CLI on both packed and ranged inputs. Local Chrome at 1440 × 900 and WebKit phone emulation at 390 × 844 cancelled at compact 760 × 590 and landscape 844 × 390 in 29.11 and 39.81 ms. Selection, pinned reference, CSV, retry, FITS export, reopen and original export matched. No off-site request.
- Mac headless Metal with the live editor code and scripted input. Reordered sessions restored the selected light, reference, locked stretch, zoom and center. Compact and default registration cancellation took 18.29 and 17.55 ms. Combining cancellation took 5.40 and 6.05 ms. Highest per-stage p95 39.51 and 54.15 ms. The two results reopened exactly and both matched the CLI. This leaves human and device checks open.

```sh
python3 -B tests/registered_color_replay.py "$cli150" "$cli151" "$replay"
node tests/registered_color.cjs "$replay"
python3 -B tests/registered_color_ui.py "$replay" "$renders"
```

## One signed rounding failure · BM-129

Job 11722 ran pilot `5e7cf5bc042ea6801473dfc91bb1a6e2ef96d8b57adcf8473a4ac5d93dbde435` from the native changes in `38bba8a`. All 44 registration rows matched exactly, all five photometric and image criteria passed, and all 85 originals were unchanged. [The sample test failed](registered-color-rounding.json). In 63,078,912 samples, 29 values differed. One exceeded the one-step limit. Blue at zero-based (3912,207) was 0.7995098233 instead of 0.7995096445, a three-step difference. Preserve the threshold and this failure.

Jobs 11790, 11795 and 11798 reconstructed the 29 positions. Only light 36 caused the outlier. The four neighboring color samples agreed even with an independent 80-decimal-digit constrained filter. The x coordinate rounded up by 2.80 × 10⁻¹³ px. Bilinear interpolation rounded to −70.6316146850586. The independent value −70.63161849984656 was below the midpoint −70.63161849975586. The rounded contribution should be −70.63162231445312. Cancellation in the final signed stack magnified this single difference. Job 11803 reproduced the original value before the fix. Job 11804 passed both full and tiled projection and rechecked calibration, guides and failure handling. Keep the measured coefficients, interpolation kernel, coverage and comparison unchanged. Retain the lost product and addition terms when projecting rotating mosaics. Distinguish the changed checkpoint arithmetic.

## Corrected executable

Jobs 11806, 11812 and 11821 at `def85fc37c0b9d9cc360a2dac9bd93e36ee23dde`. `make mac-test web-test` passed 397/397, zero lint, relocation and both web suites. Mac CLI `28872c532bca6cf1e2991717377d563dc9e2de3da48e98ec3dbe47eca4abadb4` and site engine `44f76e4b71bc43faf885d8f39293d4933c0625cb990861b1ff206f0a7ef971ac`. [Four-light controls](registered-color-compensated.json) passed again. Desktop and emulated phone cancel 31.29 and 38.81 ms. Compact and default Mac cancel ≤18.80 ms and highest stage p95 ≤43.42 ms. Every FITS matched on retry and reopen.

[All-sample and aperture receipt](registered-color-native.json). All 44 registration rows unchanged. Fourteen values differ by one float32 step, 63,078,898 exact, zero over limit. All 13,558 negatives retained. The field width, SNR, flux, color and magnitude checks pass. This remains a new reduction on a known field. The independent camera and other final comparisons remain necessary. No further filter changes.

Jobs 11825 and 11871. The [paired verifier](../tests/registered_color_receipt.py) must reject the first correction, reproduce both historical timing records, preserve exact prior Siril pixels and require the new warm and timed Blood Moon means to match the verified executable's FITS file. Run a fresh end-to-end warm-up and five alternating pairs with the unchanged [M31 reduction and interruption protocol](m31.md#interruption-protocol--bm-130). Keep failures, distinct original hashes and the exact older timing records. No other benchmark during timed reductions. Ongoing public downloads are separate from timing.

```sh
python3 -B tests/registered_color_native.py predict "$cli151" "$case" "$lab" "$run"
python3 -B tests/registered_color_native.py build "$cli151" "$case" "$lab" "$run"
python3 -B tests/registered_color_native.py check "$cli151" "$case" "$lab" "$run"
python3 -B tests/dslr_night.py inventory "$cli151" "$siril" "$raw" "$biases" "$new"
python3 -B tests/registered_color_receipt.py "$cli151" "$siril" "$run" "$new"
python3 -B tests/dslr_night.py paired "$cli151" "$siril" "$raw" "$biases" "$new"
python3 -B tests/registered_color_receipt.py "$cli151" "$siril" "$run" "$new" --report "$report"
```
