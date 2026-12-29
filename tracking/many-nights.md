# Many-night calibration memory

## Protocol before measurements · 29 December 2026

[Streamed output](stream-output.md) addresses the final CLI result. Aligned or weighted calibration still retains up to three complete float32 calibration planes per original detector plane per group. A long observation needs both independent calibration and predictable memory. Use the same fixed-size images and exactly ten times as many distinct UTC nights, comparing the local streamed CLI with the next change. No validation pixels are involved in this controlled experiment.

- Generate deterministic 1024 × 1024 exposures spanning midnight, two lights per night with two and five reads, a single-read bias, dark and flat. Give every night its own detector offset, thermal signal and nonuniform illumination. Include negative samples, bright peaks and sub-pixel variation. Keep digests for every input. Evaluate one and ten groups, using five repeat pairs after warm-up. Measure peak resident bytes and elapsed seconds from `/usr/bin/time -l` and a monotonic wall clock. Include the manifest in reported RSS. Require both the median and maximum of the ten-night runs to stay below 110% of the respective one-night readings for each measured path.
- Exercise `weighted` without alignment and `mean --align` with fixed stars. Compare every reopened float to independent NumPy within one float32 rounding step. Require exact FITS bytes across versions and replay. Measure the throughput cost. Verify a nonzero transform and short tails separately. Preserve the reference and the per-plane normalizer. Verify mixed read counts, wrong filters and dates, interruption, a corrupted file, replay and an edge tile. Cancellation and interaction gates remain 500 ms maximum acknowledgement and 100 ms p95.
- Bound the number of retained corrections and work per turn. Prefer computing only the detector region in use. Reuse an existing correction only for identical group, detector coordinates and normalization. Keep the existing plan and estimator order. Run the calibration, report, checkpoint, saved-session and browser tests on the integrated build. State each limit separately for Mac, CLI and browser. Treat synthetic scaling, real observing nights and held-out verification as separate evidence.

## Baseline

With streamed CLI `eebd31dd` and `tests/many_nights.py`, both median and maximum growth failed on both paths. Weighted peaked at a median of 32,473,088 bytes on one group versus 157,548,544 on ten, with maxima 34,684,928 and 162,807,808. Aligned mean was 34,717,696 versus 152,551,424, maxima 34,717,696 and 159,973,376. Both original checkpoint replays passed. The two-light weighted result differed from the independent rearranged formula by at most one float32 rounding step. The three other results were exact. All four digests were recorded before changing the implementation.

## Local 84 · 29 December 2026

### Mechanism and limits

A single group can retain full corrections up to 64 MiB in native code or 96 MiB in the browser's FITS range worker. For larger sets and multiple groups, retain one replaceable correction, keyed by group, absolute sample and count. Limit it to 131,072 samples per correction plane or the tighter master budget. Three planes at that limit occupy 1.5 MiB. Keep the original normalization and complete master pass so an invalid detector edge still fails before integration. Read just the required masters for each new region, splitting at channel boundaries. Discard partial work when the job ends. The same Blood correction and range checks serve the native jobs, calibrated reports and browser. The browser host is unchanged.

This is a bound on retained detector corrections. The current light, registration reference, transform models, source checks, reduction buffers, preview and editable master have separate costs. Disk and browser jobs may read a calibration file again. The packed web fallback and mixed formats retain their existing caps.

### Controlled measurements

[Generator and runner](../tests/many_nights.py), seed 856108. Each 1024 × 1024 detector has 72 synthetic star profiles, signed samples, a two-level flat with a mean of 1 after normalization and varying bias and thermal columns. Source files are read-only float32 FITS. An added `OBSTYPE` card enabled independent role assignment for editor tests. A second run of the prior CLI on those tagged sources reproduced all four hashes and all four memory failures. The table compares five tagged, warm paired measurements per path on the same Mac. Reported RSS includes the command, metadata and open files. These are synthetic inputs.

| Mode | Nights | Before median / maximum bytes | After median / maximum bytes | Wall seconds before → after, medians |
| --- | ---: | ---: | ---: | ---: |
| Noise weighted | 1 | 32,456,704 / 34,668,544 | 32,423,936 / 32,423,936 | 0.04686 → 0.04802 |
| Noise weighted | 10 | 156,516,352 / 156,516,352 | 23,265,280 / 30,244,864 | 0.37282 → 0.44676 |
| Mean with Shift | 1 | 34,701,312 / 34,717,696 | 34,701,312 / 34,701,312 | 0.05285 → 0.05313 |
| Mean with Shift | 10 | 152,551,424 / 152,567,808 | 19,464,192 / 27,803,648 | 0.45682 → 0.55789 |

Both ten-night peak metrics are below their respective one-night readings because the single group fits its complete corrections in memory. Median wall time for ten groups rose 19.8% with weighting and 22.1% with alignment. This is a measurable cost of repeating input reads. No throughput advantage is claimed for this experiment.

- Earlier and current CLI output, checkpoint and replay agree. Weighted one-night SHA-256 `d19f5037db98c07f384b7e970ff19c351c56ba2235e4a645b2ee3b4d907ccadd`, ten-night `4b381398cf5ac9e52a9a0c1a62ebdbcb3e0e9289c8277ee00ec420fabd1a7328`. Aligned mean one-night `f384d6d442fa81d235ffc68fe0922715f5cf228ac82671b86bb2b08bacd793f7`, ten-night `66828b74a7949292c9ca150fbb6821e325d25483cb15ea0aec210d41eeef37e1`.
- A separate 517 × 509, three-night fixture moved the sampled region by one column per light. The right edge loses contributors and the final tile is short. Both CLIs and independent NumPy agreed within one float32 rounding step. SHA-256 `46b021eda0e5e47da99c61c57aea37b902189ad59d79769cd40542c0e390097b`. A wrong filter and a flat on the wrong night failed before publication. A terminated weighted job retained one complete tile. Recovery refused damage, then reused it intact and produced the exact reference.
- Mac headless editor, 1170 × 800 and 760 × 590. Pause, Escape, retry during flat measurement, master preparation, sky survey and combination retained the selection, reference, detail position and prior frame. Slowest cancellation 13.40 ms. Highest phase p95 44.53 ms. Both weighted exports exact.
- The previous range worker rejected all 50 files at the aggregate map limit. With the new range plan the same weighted and aligned masters and 878-byte registration CSV match native results. A changed master after the initial passes failed verification on reread. Retry succeeded. In the actual local editor Chrome 158.0.8127.108 cancelled weighting and alignment in 38.15 and 36.62 ms. WebKit 27.2 with touch emulation cancelled in 37.63 and 37.13 ms. All four retries took 1.82–1.83 s. Portrait cancellation and landscape retry retained settings. Each exported master reopened and the original digests were unchanged. Physical device and VoiceOver evidence remain separate.

### Repeat locally

Use empty output paths. The old CLI writes the fixture and baseline and then fails the four growth gates. The fixture includes the two original reference files and report. Run the new CLI after `make mac-test web-test`. Playwright uses Chrome and WebKit.

```sh
python3 tests/many_nights.py "$cli_eebd31dd" "$before" --fixture "$ten"
python3 tests/many_nights.py "$cli" "$after" --baseline "$before" --prior "$cli_eebd31dd" --mac "$ten"
node tests/many_nights.mjs "$ten" weighted
node tests/many_nights.mjs "$ten" mean
node tests/many_browser.cjs "$ten" chrome
node tests/many_browser.cjs "$ten" webkit
```

## Next action

Complete the [independent observing-night plan](independent-nights.md) on the frozen implementation. Profile large output in the inspector and CLI information command. Investigate the measured throughput cost while keeping the memory and precision limits unchanged.

## BM-120 · Count repeated Rice rows

Protocol at `db4df7e`. Requesting part of a Rice row still decodes every sample from that row. At 2,400 × 2,400 with a 131,072-sample budget, an unregistered two-light mean requests 44 pieces of each file and splits 43 row boundaries per light. Even more boundaries are possible during calibration with smaller budgets. Avoid a second decode at avoidable boundaries without keeping unverified rows. Retain the current file checks, sum order, cancellation and tile caps, including jobs with a budget smaller than a row. Checkpoint tile positions must remain compatible.

Count the actual successful reads in a temporary instrumented build. For an ordinary unregistered mean with enough space for a row require exactly one decode per physical row per compressed input. For median-master calibration and aligned lights require fewer complete row decodes, unchanged result bytes through reopen and no change to the original files. Count any remaining repeats, including sampling support and distinct calibration phases. Use Astropy integer and offset arrays with negative and saturated samples, checkpoint restore, a truncated source and a mixed uncompressed stack. Compare against NumPy and the uninstrumented executable. Repeat on the three development NGC 896 [O III] lights and their 49 calibrators. Keep all instrumented runs out of the Siril times. Do not fetch validation data for this work.

The separate interactive-output and slower-media requirements remain open. No new release criteria.

### Compressed row checks · 29 December 2026

Job 10271 used a plain light followed by a compressed one. An 899-sample turn ended 387 samples into the second 512-sample row. The [native scheduler](../src/disk.blood) now groups direct reads, master preparation, survey and registration reads by whole rows when any input is compressed and a row fits. A crop uses the active width. If a smaller range is necessary it still makes progress. Previously published checkpoint boundaries and transformed output geometry stay fixed. No unverified data cache was added.

The first diagnostic build was refused because a helper cannot grant itself Host. The [counter](../tests/rice_reads.py) now uses the existing file service to append only size and range numbers in private scratch after a successful decode. The application contains no trace output. On 581 × 2,400 synthetic samples the first patch reduced a direct mean from 1,773 to 1,743 decoded rows. A new checkpoint increased from 1,773 to **1,800**. Rounding within a checkpoint split a final partial row a second time. Restored the original substeps as well as tile boundaries.

Job 10297 used CLI `26f0a790590d99121858f3b57bd9f1874bc98b83ca617cc97bdeed96e3dcd046`. The all-compressed case now reads 1,743 rows directly, 1,773 during a new checkpoint and 0 during replay of the original. With an uncompressed reference, direct compressed rows fell from 1,182 to 1,162, fresh checkpoints stayed at 1,182 and replay used 0. Both direct counts are exactly one decode per physical compressed row per file. Every reopened FITS matched the prior bytes and NumPy float64 averaging cast once to float32. Truncation produced no master. Job 10303 passed eight native cases and the Astropy signed, unsigned, scaled, wrapped, dithered, mask and damaged-row controls.

```sh
python3 -B tests/rice_reads.py build "$old_probe" --revision db4df7e3cb34a4ca4a071bfecba2161586e57321
python3 -B tests/rice_reads.py build "$new_probe"
python3 -B tests/rice_reads.py check "$old_probe" "$new_probe" "$cli" "$fresh_controls"
python3 -B tests/rice_reads.py check "$old_probe" "$new_probe" "$cli" "$fresh_field" --development "$ngc896"
```

Run each command with fresh destinations. The last needs the [development folder](ngc896.md) containing `raw` and `development.json`. Only use the ordinary CLI for user work or timing.

## Compressed OIII field counts

Job 10467 used the 56-file development receipt and the same three-light, 49-calibration-input selection in all arms. Probes `c6574adfe61d15a865076722bdc512ad7a21f1c46e141a21d33b09ae55ef445d` and `7997f426f3e94cf597836e04a789f765d2b09410ff21c0c3d03330ac24fed082`, ordinary CLI `26f0a790590d99121858f3b57bd9f1874bc98b83ca617cc97bdeed96e3dcd046`.

| Reduction | Before → after Rice row decodes | Range per row index before → after | Negative values | File SHA-256, all three binaries |
| --- | ---: | ---: | ---: | --- |
| Direct | 231,322 → 218,400 | 91–182 → 91–91 | 15,011 | `7a38b5c536828a20fec1c482e30c9aa94f92dbfb58f4998c6c6c4c76d133a429` |
| Similarity | 237,847 → 226,040 | 94–188 → 94–97 | 11,025 | `033cdfdda9d25ba91445414a4ef397dc7de7c16a6170993e7d814c1161c203e0` |

The ordinary binary does not emit counters. The two measured decreases meet the repeated-decoding part of BM-120. Interactive memory and slower storage remain open.

## Interactive output protocol · BM-120

The older compact [camera trial](../tests/camera_ui.blood.in) exited after restore and render. Its log had no peak RSS (10807), and no compact master existed (10810). Remove that early exit. Measure each complete headless Metal process with `/usr/bin/time -l` under the existing isolated process-group cleanup. Keep wall time, peak resident bytes, phase cancel times, shape, output digest and loaded file count. Require matching saved sessions between both windows, exact master and all existing pause, cancellation, retry and reopen checks. The first run used an obsolete receipt (10814) and then an unmatched session, correctly refused (10816). The corresponding fixture and session passed both layouts (10819). [First real check](ngc896.md#h-alpha-session-and-compact-mac-recovery), job 10822.

Before scaling, retain the original one- and ten-night 1024 × 1024 fixture, weighted off and shift mean, signed NumPy reference within one step and exact CLI bytes. Measure the live Stack host including setup, cancel, retry and export with identical settings per size, one warm-up and five alternating pairs. Use compact and default. Preserve all manifest overhead, require the ten-night median and maximum RSS below 110% of their one-night counterparts, keep the 500 ms cancellation ceiling and check original digests after testing. Record whole-process peak rather than inferring a memory budget from a single allocation. Keep the 61 MP run separate and leave slower physical media open.

## Interactive baseline results

[Driver](../tests/interactive_memory.py), same measurements on one and ten simulated nights using a full Metal render per turn. Jobs 10838 and 10841 found an unrecognized one-night argument and a parser error for the registration phase. Both are fixed in the driver. Job 10845 passed the eight pilot checks for exact output and latency, with compact shift mean peaks of 118.51 versus 104.64 MB. The [full run](interactive-baseline.json) used application code `335eb3e`, the [locked executable](field-lock.json) and fresh output for every process. Job 10882 failed. Do not combine warm-ups with the five measured pairs. This is a shared Mac. Two focused compiler runs overlapped part of the weighted trial.

| Method and window | 1 night median / max MB | 10 nights median / max MB | Ratios | Worst turn ms including warm-up |
| --- | ---: | ---: | ---: | ---: |
| Weighted 760 × 590 | 104.35 / 106.07 | 98.22 / 108.77 | 0.941 / 1.025 | 100.066 |
| Weighted 1170 × 800 | 119.14 / 120.64 | 116.60 / 125.68 | 0.979 / 1.042 | 42.012 |
| Shift mean 760 × 590 | 104.51 / 104.64 | 111.15 / 125.39 | 1.063 / 1.198 | 49.202 |
| Shift mean 1170 × 800 | 120.24 / 121.44 | 125.35 / 142.93 | 1.043 / 1.177 | 50.967 |

All 48 processes matched the CLI. All four CLI files agreed with signed NumPy to one float32 step. Original hashes unchanged. Worst cancel 18.668 ms. Job 10906 localized the one missed 100 ms p95 to a single final turn. Work including source stamps ended at 0.126 ms, refresh at 4.771 ms and presentation at 100.066 ms. Retain the miss. Both aligned peak ratios exceed the 1.10 limit. Investigate retained detector corrections across calibration groups and rerun all arms without concurrent tasks.

```sh
python3 -B tests/interactive_memory.py "$cli" "$fresh"
```

## Ten-night retention limit

`9484190`. With more than eight calibration groups and eight projection slots, a complete pass evicts the old group's interval before the next pass. Retain just the current band in that case, including its lazily loaded pieces. Smaller sets retain the original limit of eight. A ten-group aligned test first produced eight slots instead of one (10958). With the change, the calibrated mean, tails, cancellation, read counts, replay and eight-slot tests all passed (10960, 10963). No change to weights, registration or the accumulation order.

Job 11035 repeated the same [driver](../tests/interactive_memory.py) with new temporary files, no concurrent benchmark or compiler job and the same Mac. Job 11048 compared both sets of receipts. The test scripts, original input hashes and all four reference hashes are identical. The [full sample table](interactive-bands.json) includes the warm-up first in each array. All 48 results agree with the corresponding CLI file, negative masks and one-step signed NumPy limits. CLI SHA-256 `d3083da5c90d4a5a11d3f136dd163440d4b974b41ae8c5d90e9590fcb25e8305`.

| Method and window | 1 night median / max MB | 10 nights median / max MB | Ratios | Worst turn ms including warm-up |
| --- | ---: | ---: | ---: | ---: |
| Weighted 760 × 590 | 103.65 / 103.69 | 99.89 / 110.13 | 0.964 / 1.062 | 57.950 |
| Weighted 1170 × 800 | 119.37 / 119.42 | 114.11 / 125.88 | 0.956 / 1.054 | 52.126 |
| Shift mean 760 × 590 | 104.71 / 104.81 | 98.50 / 98.58 | 0.941 / 0.941 | 55.483 |
| Shift mean 1170 × 800 | 120.49 / 120.52 | 119.95 / 122.24 | 0.996 / 1.014 | 47.630 |

All medians and maxima below 1.10. Worst cancellation 18.54 ms. All per-phase p95 values ≤57.95 ms. Individual process peaks vary with allocation and presentation. Ratios below one do not imply that adding data saves memory. Weighted processing does not take the aligned projection path. Do not attribute the previous final-render miss to that cache. Stop tuning this test. Physical slower media remain open under BM-120.
