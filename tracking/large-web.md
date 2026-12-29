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

## Detector review · 29 December 2026

On `4f77c2e` plus the review changes, the [native comparison](../src/review_scan.blood) used five strip heights including four rows, over 100 tied peaks, signed values, partial edge bins and a 14-row halo. Only central rows count. All full-plane statistics, quality and flat measurements matched. Skipped and short strips failed. Both existing peak-order tests passed. [Worker controls](../tests/review_strips.mjs) failed before support, then matched the ordinary reader's metadata and physical FITS bytes. A new Bayer refusal test initially failed because the large single-plane path labelled the mosaic as mono. It now refuses that case. Small Bayer and multi-amplifier files return to the original decoder. Reject a changed source, invalid preview, short buffer or truncated file before exposing a result.

Run `node tests/large_review.mjs "$originals" build/web/engine.wasm` on [public exposure 100512263](lco-night.json). Unlinked Wasm SHA-256 `b237e5619612a3f97c2cdaa05633c43e09bf59c8e89602392672d78cb812c1ab`, Node 26.8.2, 9600 × 6422 light, 61,694 peaks, 1920 × 1285 overview, 261 ranges, 181,484,800 total bytes, 917,504 maximum per read, 79,233,024 bytes linear memory. Process maximum resident set 303,054,848 bytes including Node and host, not a browser measurement. One 3.218 s diagnostic run during another job. No speed claim. Full editor, browser memory, original grid trim and calibration remain open.

## Editor review and export · 29 December 2026

On `62866fe` plus the editor changes, the initial 4001 × 3001 regression selected the packed reader and the first overview left Measure enabled. [Compiled editor control](../tests/large_editor.mjs) now passes. All 12,007,001 float32 means are 18 from a 16-bit image of 12 and an 8-bit image of 24. Verified the retained master, re-export, cancellation, stale reply, smaller detector above the probe size, compressed-size fallback, alignment guard and return to ordinary editing. [Changed bytes](../tests/review_strips.mjs) on preview or export prevent replacement. This is a linear FITS view. The overview lacks per-pixel inspection, tone edits and photometry. No alignment or weighting is inferred.

Run `node tests/compressed.cjs "$originals"` from the built site checkout with Playwright, Chrome and WebKit. Generated editor `1b9ff3cc26b60bb1baa8a014ee4b743c96a4c02baf8a68f3a1ee0a4ef6209022` and linked engine `3547846492948f2988e4bef8aa31ad71022f99cfa6d4b2a1ad992d82c798308b`. Chrome 1440 × 900 and WebKit touch emulation 390 × 844 plus 844 × 390 displayed the same field. On both engines, cancellation, a truncated compressed file and 64,008,000-pixel header left the preceding 2400 × 2400 image. Retried exposure 100512263 and reopened its 246,625,920-byte download. SHA-256 `ffdead1f85dc346f8d47d2bdfe6f88357772ec1b27743c70174331e34e94a895` matched `bloodmoon process 100512263.fits.fz linear.fits` with CLI `26740c0`. The original small bias-pair mean and metadata checks still passed. No physical input or full-night result claimed.

## Cross-midnight control

BM-062, BM-052 and BM-120, 29 December 2026. On `4bf1e02` plus this change, [the detector reader](../src/detector_trim.blood) keeps the acquired file geometry and digests for every read. A separate grid applies the same `TRIMSEC` and explicit inward margins as `batch` before computing calibration. All included files must agree. No interpolation. Off by default. Review metrics describe the entire frame. Enabling the section writes a version 4 session with the original digests plus the four margins. Disabling restores full-detector behavior and saves a version 3 list, with no pending crop. Old readers must reject version 4. A changed crop requires a new checkpoint.

Failures retained. The first large crop returned a changed-input error (9802). The version 4 fixture did not compile against the old session type (9811). Browser controls were missing (9818) and native restoration failed (9841). The first browser runs (9874, 9877) left the previous failure in the footer even after a valid margin. The regression initially failed (9892). The Mac control sent Escape without drawing the progress screen (9912). Drawing it first made the real key binding available. Appending a frame cleared the crop in the original implementation (9918). Both front ends now retain the setting for the current list and clear it with the final row.

The [six-file synthetic sequence](../tests/camera_inputs.py) includes two 4177 × 3001 lights, a bias, a matching dark and a flat across UTC midnight plus one mismatched bias. The first 24 columns have a bad divisor. The predicted mean after the section and 24 further columns is `(x mod 17) − 6`. The independently cropped inputs match their source slices. All 12,456,000 output samples match, including 4,404,000 negatives. The common output is 4152 × 3000 with SHA-256 `7b57d1058bf5d8c66714b59615c34c77fe0b549876ed34efaa5c5f6d0c194ba7`.

Jobs 9929, 9931, 9943. Generated editor `c8663ae0c04b4b7c6e5d240e8bb8bd342679f36088a9a0b27d73ed5fa6c836d5`, linked engine `bb8f495236776ec2e2bbaebf102ef02a07e843d36df3b93b12b0cf45b9574aaa`, local CLI `bb870691f8604f34e153955cadb0b6739563a63c0affc14fbbf5a3e1422a67aa` then `ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c` after correcting version help. The [linked Node run](../tests/night_ranges.mjs) used 22,740,992 Wasm bytes, 255,184 KiB peak process RSS and at most 16,733,824 bytes per read batch. These are control measurements during development alongside the ongoing DSLR run.

| Local host | Restore and signed export | Cancel during flats | Cancel during stacking |
| --- | --- | ---: | ---: |
| Chrome 158.0.8127.108 desktop | Exact | 38.95 ms | 38.51 ms |
| WebKit 27.2 emulated phone | Exact | 39.99 ms | 37.63 ms |
| Mac headless host, job 9943 | Exact | 5.63 ms | 4.72 ms |

[Browser test](../tests/night_browser.cjs) used a loopback site. Twenty desktop arrows measured p95 3.15 ms. Verified the phone layout at 390 × 844 and 844 × 390. Match, undo, repeat, invalid flat and margin, pin, zoom, full content verification in reverse order, both cancellations, retry, export and reopen passed. [Mac check](../tests/camera_ui.py) used the browser list on a Metal headless host at 760 × 590 and 1170 × 800. The default run toggled back to the full sensor and failed safely, restored the crop and paused and cancelled during both phases. Saved selection, view, roles and digests survived CLI replay. The CLI refused a collision, shifted equal-size checkpoint and same-time changed excluded file. Verified duration copying and clean replay with the intact originals. Browser requests stayed on loopback or local blobs. No installed, physical or field result inferred.

Reproduce with Node 22+, Playwright, Chrome, WebKit and Python with NumPy and Astropy. Start from the built site, set `cli` to the absolute binary path and `out` to a fresh absolute scratch directory.

```sh
python3 tests/camera_inputs.py "$cli" "$out/control"
case_dir="$out/control"
raw="$case_dir/raw"
node tests/night_ranges.mjs detector "$raw" "$case_dir/reference.fit" build/site/engine.wasm off "$case_dir/check.json"
NIGHT_RENDER="$out/chrome" node tests/night_browser.cjs detector "$raw" "$cli" "$case_dir/reference.fit" chrome desktop off "$case_dir/check.json"
NIGHT_RENDER="$out/webkit" node tests/night_browser.cjs detector "$raw" "$cli" "$case_dir/reference.fit" webkit phone off "$case_dir/check.json"
python3 tests/camera_ui.py "$cli" "$out/chrome.bmoon" "$raw" "$case_dir" "$out/mac"
```

For the real night prepare the fixture with `python3 tests/camera_inputs.py --field "$originals" "$historical/master.fit" "$out/field"`, using the [pinned 17-light plane](lco-night.md#all-17-lights). Set `raw` to the 111 originals, `case_dir` to `"$out/field"` and use fresh output names. The expected master includes only the original common CONFMODE and CCDSUM cards plus the independently specified detector transform and source CCDSEC. Before running, SHA-256 predicted from those cards and the prior exact NumPy plane was `a220c14e3c7f1613d15d84c14c0e9b3baa8d49e173af8522f2b138cef7ca4957` (9903). Keep the previous digest, the negative count and all unequal-pixel limits.

## NGC 1365 · full detector from disk to a reopened FITS

BM-052, BM-062 and BM-120, source `335eb3e`, [acquisition and calibration](lco-night.md#all-17-lights). This is an unaligned mean crossing UTC midnight. It covers the large-camera browser check separately from the [registered, independently calibrated night](ngc896.md). It uses the public archive sample and requires no image upload.

Jobs 9903, 10663 and 10680. [Generate the reference](../tests/camera_inputs.py) with `--field`, the 111-file directory, original NumPy-verified master and new reference directory. The only change to the original master is four geometry cards in the first header block. TRIMSEC followed by removal of the left 24 columns retains a 9552 × 6388 detector. All 61,018,176 float32 values, including 726,434 negatives, are preserved. Require SHA-256 `a220c14e3c7f1613d15d84c14c0e9b3baa8d49e173af8522f2b138cef7ca4957`.

With the [locked application](field-lock.json) and linked Wasm `d26cc1b92540b86cc07752c2e3013408d563517f7e3040b28f46b2f919ae404f`, [Node](../tests/night_ranges.mjs) checked 111 originals and included 17 lights, 30 biases, ten darks and five flats. The streamed result matched the reference in 90.303 s. The linear heap ended at 40,632,320 bytes (38.75 MiB). Host maximum resident size was 477,328 KiB including Node. 93,793 reads transferred 7,455,969,600 bytes in 1,987 batches with maximum read 524,288 bytes and maximum batch 16,777,216 bytes. The heap and batch limits apply to these separate measurements. Retain the host cost.

[Editor](../tests/night_browser.cjs) on local desktop Chrome 158.0.8127.108, 1440 × 910. Two reviews took 187.176 s and 187.805 s. Reversed relink, exact control flags, match, undo, repeat, invalid margin, bad flat and shape recovery succeeded. Twenty arrow keys p95 7.02 ms and max 7.34 ms. The 13,213-byte session replayed through the CLI against files in reverse order. Cancel took 37.50 ms during flats and 37.41 ms in stacking. Retry took 106.459 s. Export, CLI inspection, fresh browser reopen, source hashes and local request checks passed. The visible setup showed the 24-pixel margin and 62/111 inputs with a 17-light action. One local run during a public download. No inference about physical phones, accessibility or performance on slower media.

```sh
node tests/night_ranges.mjs detector "$raw" "$reference/reference.fit" build/site/engine.wasm off "$reference/check.json"
NIGHT_RENDER="$lab/desktop" node tests/night_browser.cjs detector "$raw" "$cli" "$reference/reference.fit" chrome desktop off "$reference/check.json"
```

### 61 MP phone emulation

Job 10831, WebKit 27.2 at 390 × 844 and 844 × 390. Same [detector check](../tests/night_browser.cjs), executable, Wasm, source list, geometry and reference as the desktop trial, with `webkit phone`. Both roster passes (165.716 s, 171.585 s), match, undo, repeat, invalid flat, margin and mismatched shape recovery, 13,213-byte saved session, reversed CLI replay and fresh reopen passed. Both orientations showed 62 selected inputs and 9552 × 6388 output (10875). Cancellation took 40.09 ms during flat measurement and 39.15 ms while stacking. The successful retry took 92.262 s. Export SHA-256 `a220c14e3c7f1613d15d84c14c0e9b3baa8d49e173af8522f2b138cef7ca4957`. One local run. Physical devices and manual accessibility checks remain open.

### 61 MP Mac handoff

Jobs 10936 and 10983. [Metal replay](../tests/camera_ui.py) built from `4e3ac85` with application code `335eb3e`, harness SHA-256 `acdcf45ea2c05b4cf954d5ddd33c48c7d9d0730c7fbacf80b11133a11446ca29`. Restore the Chrome document against all 111 files in reverse order. Verify refusal of a bad flat, pause and cancel, retry and save. Both Mac sessions SHA-256 `f8bfba5f837f32854c9a1095340c5b93c7ef2bfa5cc6fe0c39744c0d7c03b4af`. Both reopened masters and a separate CLI replay with the locked binary exactly match the desktop and phone reference above. Original hashes unchanged.

| Window | Full process s | Peak RSS bytes | Measuring flats cancel ms | Combining pixels cancel ms |
| --- | ---: | ---: | ---: | ---: |
| 760 × 590 | 99.950 | 910,311,424 | 16.75 | 25.49 |
| 1170 × 800 | 103.549 | 923,697,152 | 18.29 | 26.81 |

One observation each on shared hardware. Low-priority controls and compiler checks overlapped some of this work. The CLI replay overlapped an independent astrometric check. No head-to-head timing or physical input inference. Run `python3 -B tests/camera_ui.py "$cli" "$browser_session" "$raw" "$reference" "$fresh"`.
