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

## First development exposure and extension versions

The original kb88 frame 38847798, SHA-256 `b21b1143caa21361e62dd66bbe87982cc0d056f07061f99e5cc43fb477671123`, failed explicit SCI selection on `46611055`. The image extensions in this product have EXTVER 1. The 2024 standards omit that keyword. Under the [FITS standard](https://fits.gsfc.nasa.gov/standard40/fits_standard40aa-le.pdf#page=21) both describe version 1. Only a single version-1 instance of each named extension is supported, in the original order. Text values, duplicate version cards and alternative versions are refused, including on an unselected extension. Ordinary conversion continues to reject multiple images.

The independent test checked all 6,236,268 samples of each image against Astropy. All were exact, including SCI −6976.201 to 77703.48 and BPM 0 to 3. Geometry, WCS, date, limits and exposure survived. The archived bytes matched the inventory MD5. **The observation still fails internal integrity checks.** Astropy and Blood Moon agreed on failed CHECKSUM and DATASUM in SCI and missing checks in BPM and ERR. Keep this failure visible when using this observation for diagnostics.

| Output | SHA-256 |
| --- | --- |
| SCI | `d0c1239ec3a2d9c27aefe993ac48928f385f3051ffdeb45f97ac172b37c6bdde` |
| BPM | `ab92c45833e2ee3fcb6e0afe88e2099ae8e2e47bf9024735601bc2292fa6259d` |
| ERR | `b284f73ee7888db29a00d7c999529c6db0ab447101611854f2c86e5ad04e5d5e` |

The offscreen Mac tests at 760 × 590 and 1170 × 800 matched those outputs after cancellation, changed input, retry and reopen. Paint p95 12.68 and 13.51 ms, maximum 42.98 and 37.68 ms. Cancel took 1.86 and 2.56 ms. The two desktop Chrome and four phone WebKit layouts passed with the same original, a bad file, retry, checksum messages, no cancelled download and no change to the open image. The ordinary and explicitly versioned generated observations returned identical FITS bytes. All four earlier standard reports still matched their frozen CSVs.

For the first frame run these commands from the checkout with Python 3.11+, NumPy, SciPy, Astropy, Playwright and a built site. Set `bin` to the absolute path of the CLI. Keep generated files in a new scratch directory outside the repository. The last line should return nonzero with the two recorded embedded failures after all three exact comparisons.

```sh
work=$(mktemp -d)
python3 tests/apophis.py "$work/raw" "$work/first" --first --fetch
file=coj0m405-kb88-20210315-0103-e91.fits.fz
python3 tests/planes.py "$bin" --keep "$work/generated"
for key in SCI BPM ERR
do
  "$bin" plane "$work/raw/$file" "$key" "$work/generated/real-$key.fit"
done
python3 tests/planes_ui.py "$bin" "$work/native" --source "$work/raw/$file"
node tests/planes.cjs "$work/generated" "$work/web" "$work/raw" "$file"
python3 tests/apophis_images.py "$bin" "$work/raw" "$work/first/receipts.json" "$work/audit" --first
```

Omit `--first` on both Python archive steps and use fresh output directories for the full development group. Never count an exact decoding test as a tracking accuracy result.

### Full development decode

The first full run on `88433e0` stopped on exposure 38847870 at zero-based (148,1344) and (1672,1754). The separately rounded scale and offset gave float32 bit patterns `371e47ba` and `bdb331a0`. Independent decimal multiply-add, rounded first to binary64 and then binary32, gave `371e47b9` and `bdb3319f` as did Astropy on Apple silicon. The difference reached 7.45 × 10⁻⁹. Recover the dithered sample with `std.f64.fma`. Preserve the integer detector path. The original implementation also failed a generated cancellation case, returning zero for −1.752509 × 10⁻¹⁶.

On [all 28 frames](apophis-development.json), 523,846,512 decoded samples matched Astropy exactly with the corrected build. All 84 native [FITS hashes and check states](apophis-development-audit.json) matched the browser engine. **56 embedded checks failed** on the 28 science images. All 56 mask and error images lack complete checks. No failed check was repaired. All headers report WCSERR 0. This needs an independent positional check. All 36 planes of the 12 B/V observations still matched their reference reader and the 12 reports matched their prior hashes. Preserve the failures in both sets.

The corrected build passed 342 Blood tests, checking, lint, `make mac-test` and `make web-test`. Repeat the generated tests above, selecting exposure 38847870 in place of the first frame for the native and browser tests. The generated case checks 52 scaled samples with 120-digit decimal arithmetic. The full-frame browser test ran both Chrome and WebKit. Offscreen Mac at 760 and 1170 points matched all three exports, including after cancellation and retry. Highest paint p95 was 13.53 ms and cancel took at most 2.58 ms. These timings measure image extraction only.

```sh
python3 tests/apophis.py "$work/raw" "$work/development" --fetch
python3 tests/apophis_images.py "$bin" "$work/raw" "$work/development/receipts.json" "$work/all"
# The image audit above records 56 failed checks and returns nonzero.
node tests/apophis_wasm.mjs "$work/raw"
```

Next verify the elapsed-time model on a generated sequence spanning midnight. Establish an independent positional reference on kb88. Keep all other cameras unopened.
