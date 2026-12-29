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
