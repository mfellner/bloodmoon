# Native and GPU arithmetic · BM-121

## Scope and predeclared test

29 December 2026. Start at `b02da89`. The production mean uses `accumulate_tile` and `finish_weighted` with input-order double sums and one conversion to float32. The GPU already presents images through Blood UI. Those renders alone cannot establish scientific agreement.

Measure a bounded full-support, unweighted mean in a separate Blood verification executable on the same Apple silicon Mac. Retain the actual production CPU routines unchanged. Use the platform [Metal matrix primitive](https://developer.apple.com/documentation/metalperformanceshaders/mpsmatrixmultiplication) to multiply one row of unit weights by the light-by-pixel matrix. The Blood driver owns the weighting, scale, admissible inputs, bounds, fallback and FITS checks. No change to a released binary, images, controls, dependencies or browser bindings for this investigation.

- Require a real Metal command buffer to complete and report GPU start and end times. Include allocation, transfer and readback in end-to-end tile time. Compare one warm-up and five alternating pairs on identical samples. Include separate process peak RSS and retained bytes. No observed speed advantage from kernel time alone.
- Use at most 1,048,576 input samples for a submission. Test distinct negative, zero, saturated, high-dynamic-range, fractional and cancellation cases, short and full tiles and eight separate physical detector exposures from the [Holomon 4000 archive](holomon.md#bm-031--inventory-and-measurement-lock). Use the first eight lights in UTC order, all detector sites for the real check. Arithmetic inputs are raw ADU. This excludes scientific calibration, interpolation and alignment.
- First measure the unguarded float32 path on a signed cancellation control. Make no output available to the editor. Never accept a nonfinite result. The original maximum absolute difference is `1e−5 × max(1, abs(reference))` per sample. Keep the CPU reference and use an independent float64 calculation as well. Preserve all failed measurements.
- For the guarded trial, use only a power-of-two number of lights from two through 128 and complete rows with a supported stride. Require finite integers whose largest possible partial sum by magnitude is ≤2²⁴. All integers and partial sums in that range are representable in binary32. The power-of-two reciprocal is exact. Require matching results. Non-integral, irregular, out-of-bounds, high-amplitude or unsupported cases must use the existing CPU path. Check an explicitly disabled device as well as a mismatched input and a protected existing file. Never publish an intermediate GPU result on failure.
- Keep production on CPU if agreement, reproducibility, resource bounds or end-to-end measurements do not support enabling the candidate. Keep compiler, data provenance, results and exclusions with the decision. No extrapolation to other scientific operations or other hardware.

## Hardware control and independent calculation

Run with Blood 0.0.25 on arm64 macOS and the scientific Python environment. The [builder](../tests/metal_mean.py) copies `src` and the unchanged dependency lock into fresh scratch, replacing only the root function in that copy. The [Blood driver template](../tests/metal_mean.blood.in) is materialized as a Blood source only in that copy. The native declarations and second entry point stay outside the application. Early builds correctly refused calls from a helper lacking root host authority and a read of a borrowed length during mutation. The standalone entry now provides host capabilities and sizes all buffers before use. A profile failure leaves the shipping package untouched.

```sh
python3 -B tests/metal_mean.py build "$probe"
python3 -B tests/metal_mean.py controls "$probe" "$new_controls"
python3 -B tests/metal_mean.py profile "$probe" "$new_profile" --archive "$atik4000_zip" --receipt "$inventory"
```

`diagnostic` is a deliberately unguarded comparison in this test executable only. The first run failed on 403/512 planted cancellations (seed 4332). Peak absolute error 0.625 ADU, threshold 0.00001 there. A second driver with a reusable queue reproduced the failure. No unstable average reaches an editor.

[Two checks of the guard](metal-controls.json) using executable `ef5d5b18bca89385060b1b4d369edf75754a0897a35515f7c093d34bd8fbb410` matched the input-order NumPy float64 reference exactly in all 18,983 output values per run. Of these, 8,724 were computed by Metal, including a 128-light tile with 1,048,576 input samples. For those cases the harness requires completed command buffers and positive [device time](https://developer.apple.com/documentation/metal/mtlcommandbuffer/gpuendtime) after readback. The other 10,259 used native fallback. Native-only and disabled-device runs matched the same reference. The guarded entry refused a color cube, invalid samples and replacement of a source. The disabled case bypasses submission on a real Mac and does not simulate a hardware outage.

This is synthetic evidence. Field timings are pending. Read `total_ns` from entry through final FITS publication including device setup, `tile_ns` for computation including allocations and transfers, `device_ns` for the sum of device intervals and `launcher_ns` for the outer timer including process supervision. A fresh process is used for each arm. These intervals overlap.
