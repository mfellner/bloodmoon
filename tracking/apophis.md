# Track a moving object through a gap

## Field plan fixed before retrieving pixels

Use the [Las Cumbres Observatory public science archive](https://archive.lco.global/) and its [search filters](https://lco.global/documentation/archive-documentation/). The [fixed inventory](apophis-plan.json) contains the four 15 March 2021 Apophis requests with at least 15 w-band images in the first 100 EXPOSE results for Apophis at reduction level 91. Selection uses only archive metadata. SHA-256 `b0138bed068ae6824a6210814af4e187661b74884d397b7f9a4b165d2f50fc41`. Credit the LCO network, observers and reduction pipeline. Preserve each archive checksum. Do not redistribute exposures, temporary URLs or personal information.

| Split | Request | Site | Camera | Frames | Baseline |
| --- | ---: | --- | --- | ---: | --- |
| Development | 2417311 | Siding Spring | kb88 | 28 | 10:09:04.305–10:24:42.268 UTC |
| Validation | 2417312 | Haleakalā | kb82 | 15 | 10:08:55.661–10:16:52.235 UTC |
| Validation | 2417313 | Haleakalā | kb27 | 15 | 10:08:43.441–10:16:33.256 UTC |
| Validation | 2417314 | Siding Spring | kb24 | 15 | 10:09:01.117–10:17:13.042 UTC |

All four groups follow the same object on one date with overlapping intervals. Keep the 45 validation images unopened during development. These are separate cameras with some common sky and weather. Further dates and targets are required for generalization. Test all primary frames. A failed download, lost calibration support, ambiguous identification or missing frame stays in the denominator. This trial uses pipeline-reduced input. The full raw-to-result comparison remains separate.

## User outcome and tests

A photographer can register a moving target after omitting a bad exposure or pausing acquisition. Preserve the existing pixels-per-included-light setting for regular sequences. Add a separate UTC rate in pixels per minute using exposure midpoints. Never silently reinterpret existing lists. The first included light fixes the origin. Report missing, ambiguous or unusable timing, keep the current edit, and allow correction, cancellation, retry, verified session replay and export. Use the same Blood calculation for CLI, Mac and browser. Mark or type positions on two frames, keep masks and preview stretch separate from scientific measurements, and check the visible prediction.

1. Establish a failure with skipped frames and unequal exposures across midnight. Include month, year and leap-day boundaries, fractional seconds, separate clock cards, bad clocks, non-UTC scales, ambiguous exposure duration, duplicate timestamps, a lost target and a changed restart input. Check ordinal mode byte for byte. Require exact native and Wasm FITS agreement for deterministic tests and ≤10⁻⁶ pixel error against independent time interpolation on the synthetic tracks.
2. On each real camera evaluate the complete track and a fixed gap case omitting the middle third. Keep the first floor(N/3) and last floor(N/3) lights. Do not substitute individual exposures. Compare the same endpoints using ordinal motion and elapsed-time motion, with and without local refinement. Require correct object identity, all included positions accounted for, ≤0.5 pixel held-out positional RMS per camera and no unreported swaps. Exclude both manual endpoints from the accuracy statistic. Use an independent [JPL Horizons topocentric ephemeris](https://ssd-api.jpl.nasa.gov/doc/horizons.html), header WCS when reliable and independent image centroids. Quantify registration, timing and centroid uncertainties. Separate sky motion, tracking by the mount, terrestrial parallax and pointing drift.
3. Exercise the matched [Siril comet workflow](https://siril.org/tutorials/comet/) or record exactly which components are scriptable. Siril 1.4.6 command help here lists register, seqapplyreg and seqpsf. A sequence with externally supplied transforms must be labeled as such. It cannot certify the native GUI workflow. Repeat the matched portions five times per validation sequence with identical crops and inputs, report failures and manual steps, peak RSS, storage, wall time, RMS and p95 motion error, width, flux, sky and SNR. Check unregistered means separately. Preserve the [release criteria](verification.md) and do not infer an end-to-end advantage from a partial comparison.

Next retrieve only the development request, check archive hashes and detector products, identify the object independently and predeclare the exact reference estimator and tolerance before downloading any validation exposure. Record all externally prepared inputs.
