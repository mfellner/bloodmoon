# Full detector calibration on the web

BM-062 and the existing BM-120 limits. Base `f564b25`, 29 December 2026. Preserve the [browser limits and responsiveness tests](web-ux.md#large-fits-stacks), [device distinctions](v1-acceptance.md#physical-and-human-checks-still-open) and the [NGC 1365 controls](lco-night.md#before-opening-the-validation-set). Do not count the same night again for independence. The independently selected NGC 896 comparison is [separate](ngc896.md).

## Reproduced

The previously integrated linked module, SHA-256 `7b570c5f637b9bfdd155c0ca82383bc6f51b2e33ff2d1548f9911545cc7b68b8`, rejected development exposure 100512263 in both `inspect` and `bm_ranges` with the 12 MP message. Verified the 42,350,400 source bytes against the original manifest. The second command repeated the same file to test the size guard. No real reduction assumed. A complete 9600 × 6422 mono float32 plane alone needs 246,604,800 bytes. Materializing it alongside a full-size return buffer cannot meet the existing 256 MiB linear-memory limit.

## Work and evidence to collect

- Bound the transfer and the output. Use the existing file-range interface with ≤16 MiB batches. Stage opaque output parts off the UI heap. No partial file on invalid length, changed input, cancellation, processing error or stale worker. Reopen the result and compare every byte with native. Keep the existing mono job ceiling below 256 MiB of Wasm linear memory. Measure browser and worker allocations separately.
- Preserve full grid, time, sensor identities, signed physical samples and calibration precision. Reuse Blood tile integration. Process supported large mono detectors without full-resolution output duplication. Reject unsupported modes explicitly. Review a bounded display while retaining original dimensions and full-resolution metrics. Preserve reference, flags, zoom, session digests and the last usable result. Never infer a camera border or discard bad flat samples silently.
- Exercise the original public camera, including compressed input, the fixed `trimsec=24,0,0,0` grid for this night only, wrong dimensions, untrimmed nonpositive divisor, relink, cancel, retry and unambiguous original-sample FITS export. On all 61,018,176 output pixels compare the independent [NGC 1365 results](lco-night.md). Require exact integer retention and calibrated agreement within one rounding step including the previously stricter zero unequal withheld samples.
- Check keyboard p95 ≤100 ms, cancel ≤500 ms and both browser orientations on desktop and phone emulation. Keep physical checks open. No added 1.0 checklist items. Keep performance claims limited to the configuration tested.

## Initial streamed writer

[Transport checks](../tests/blob_response.mjs) failed with RangeError on a correct multipart response before support. The generic worker now accepts consecutive bounded parts across heap growth and rejects missing, overlapping, short, oversized and failed responses. The [real Wasm checks](../tests/streamed_fits.mjs) initially failed with a tiled-method error. The unlinked module now agrees byte for byte with the existing range implementation for mean, median, calibrated mean, sigma clipping and rejection count. Independently checked the signed mean on 441,119 samples. An altered source after reading began, a zero divisor, insufficient body capacity and a too-small transfer limit all failed. Integration in the editor and full-size memory checks are still pending.
