# Large calibration and sky measurement

## Protocol locked before stress tests · 29 December 2026

Use `c37eb210` as the baseline. The [Sutherland development result](independent-nights.md) tested a 34-file bias group and 5.76 MP lights. It does not bound a single much larger group or detector. Do not open the 23 reserved target frames for this work.

| User outcome | Implementation target | Failure trial | Gate |
| --- | --- | --- | --- |
| Pause at the start of a large light, before all its pixels have been decoded | Yield between contiguous verified pieces. Keep global sky, per-plane order and neighbor differences. | Use the first two available full-frame Sutherland bias controls as 9600 × 6422 monochrome stress images in an unaligned weighted stack. They are never masters for the central field. Cancel while reading, then retry. | Per-phase p95 at most 100 ms and maximum cancel acknowledgement 500 ms. Include preparation and first read. Identical float samples, metadata and reopened bytes. |
| Keep a large median or clipped group responsive | Limit work per turn for a single large group without changing the estimator, order or tile identity. | Use deterministic signed 512 × 512 synthetic detector images, 129 bias inputs, two lights and median, mean and MAD. Include ties and outliers. Compare against NumPy. Kill a run before tile publication and retry. | Same timing limits. No partially published tile. Unchanged digest versus baseline, reference within one float32 rounding step. |
| Interrupt long combinations independently of file count | Keep a bounded partial numerator and weight vector. Preserve checkpoints, reference order and coverage. | Exercise unaligned and aligned weighted FITS. Scale from 10 to 100 and more lights. Include partial edges and stale inputs. | No stale reuse, deterministic output. Less than 10% peak growth for 10× at fixed shape, excluding manifest. Same time limits. |

Measure the time from entry through return of the actual job turn and group by operation, including the first detector read. Report event handling separately from worker throughput. Record the longest turn and a nearest-rank p95 for each phase. Record output hashes and exact failing cases before editing. Include both Mac window sizes for review and recovery. Confirm browser progress and cancellation on the integrated build. Keep the 0.8 disk-output and multi-group memory goals open.

## Local 82 · 29 December 2026

The original 9600 × 6422 controls are LCO archive IDs 92418509 and 92418510. Their SHA-256 values are pinned in [the driver](../tests/large_calibration.py). Both are full-frame biases outside the science selection. The synthetic set uses seed 744921, signed eighths, tied rows, ramps and regular 30,000-count outliers. Baseline `c37eb210` and candidate used the same Apple silicon Mac, release build and [native step timer](../tests/large_calibration.blood.in). Each column reports one complete driver's run. Timings are nearest-rank p95 per turn and maximum, in milliseconds. One initial turn can include both preparation and the first tile.

| Phase | Before | After | After turns |
| --- | ---: | ---: | ---: |
| Full frame preparation | 614.86 | 0.06 | 1 |
| Full frame read | 567.27 | 11.00 / 22.01 | 118 |
| Full frame sky scan | 0.47 / 0.99 | 0.46 / 0.97 | 944 |
| Full frame integration | 3.07 / 3.34 | 3.18 / 3.63 | 471 |
| Mean bias integration | 7.09 | 6.78 | 16 |
| Median bias integration | 79.95 | 20.07 / 20.91 | 65 |
| MAD bias integration | 111.13 | 15.33 / 15.73 | 130 |
| 131-light weighted integration | 20.22 | 2.93 | 18 |

MAD preparation also fell from 111.29 to 14.91 ms. The full-frame run used 506,609,664 peak resident bytes, down from 606,306,304. This improves the longest worker step, with a throughput cost in this trial. Full-frame elapsed time before save rose from 2.766 to 2.929 s and MAD from 1.773 to 1.916 s. An earlier split run took 2.755 s for the full frame. Final save took 318.55 ms here versus 54.15 ms for the baseline and 58.32 ms on the previous trial. Save is a separate, blocking operation in the driver. Output staging, more than one group of detector maps and star matching on a full-size light remain open.

All five result files, including headers and padding, matched the baseline byte for byte. NumPy independently reproduced every pixel of all three master estimators. For weighted data it located the upper histogram bin from the ordered raw median, measured sampled differences and applied the ordered sky shifts in float64. All 61,651,200 full-frame and 262,144 synthetic weighted float32 results were exact.

| Result | SHA-256 |
| --- | --- |
| Full frame | `cdbaa0644eb1b67e7b9c9b279e8ffb220399321bc6333f7e2082f0ac76e11f95` |
| Mean | `803da91766f47efd34a829a5d4a16244340c54aae74b64bade1fba4a272a659b` |
| Median | `8bff784637fd241d47afe2c92f3056ac2b647f4f22a10ef95fa27d0931a59b6e` |
| MAD | `556b167a7122e30f9369dda6b360ad27488c4124517c1f3e7b8d24538e91a2d7` |
| 131 weighted | `24ff86adb8e2e7edc4f58b91181d0d4f491aa4dcdf15ecf7689a6afeb8fbe6cd` |

### Interrupt, resume and retry

A forced termination 20 ms after the manifest left zero completed tiles. A second termination after `d78d95ab` wrote the first tile left exactly one. Neither published the destination. Recovery and complete replay reproduced the MAD checksum. Native tests reproduced two additional failures while developing this change. A different light could enter a partially read buffer. A late missing input could leave the cursor one source behind the accumulated sum. Reads now check the active index, and the sum and cursor advance together. An arriving checkpoint never replaces partial work. Tests include a stale order, modified bytes with preserved timestamps, damaged tiles and an output collision.

On the [Holomon sequence](weighted-nights.md) with 15 fixed masters, five alternating pairs at 10 and 100 lights gave median peak resident sizes of 65,978,368 and 66,207,744 bytes (+0.35%). Maxima were 74,317,824 and 68,648,960 bytes. A repeated earlier run gave 65,961,984 and 66,207,744 bytes. Median CLI elapsed times were 0.248 and 1.433 s in the final series. The pre-weighted-tiling control `7c294279` required 238,878,720 and 1,016,119,296 bytes. The 100-light restart used 8,697,067 checkpoint bytes and reproduced `04d0d727a1a9b5fc5b2980bf4a53db52b969d29ad9597d085ac5aead3e914b10`. This measures a fixed set of masters across more lights.

### Mac and browser response

Four headless trials through the native Mac worker and editor, twice at each size, gave a worst per-trial repaint p95 of 2.952 ms and a longest single paint of 54.981 ms. Maximum pause was 2.352 ms and cancellation 11.146 ms. Immediate retry matched the CLI full-frame result all four times. The independent small-detector run also matched the CLI. This measures the Mac interaction loop, without a live accessibility audit.

Desktop Chrome and phone-sized WebKit both reviewed all 115 Holomon inputs, pinned a source, saved, relinked in reverse order, cancelled flat measurement, sky measurement and integration, then reproduced the pinned master. Slowest cancellation was 42.64 ms on Chrome 158.0.8127.108 and 40.32 ms on WebKit 27.2. Arrow key p95 across 20 steps on Chrome was 48.47 ms. Retry took 4.339 s and 3.820 s respectively. Both reopened exports matched SHA-256 `f4d8a52d0cb8d994220eaba30a182b029eae8f23e6df1bfef3f83078847e3289`. Group-error recovery passed six layouts from 320 × 568 to 1280 × 800 including 568 × 272 and 844 × 390. A 65-bias WebAssembly fixture checks intermediate progress, clipping, refusal of a changed original on a later read and successful retry. The full Sutherland detector exceeds the current browser per-file limit. These runs used local builds, with emulated mobile viewports.

### Repeat locally

Use an empty output path each time. The baseline invocation must finish its reference outputs and fail the timing gates. Use detached read-only source copies with the pinned Blood toolchain. The CLI arguments below denote built executables.

```sh
python3 tests/large_calibration.py "$controls" "$before" --source "$source_c37eb210"
python3 tests/large_calibration.py "$controls" "$after" --baseline "$before" --cli "$cli" --prior "$cli_d78d95ab"
python3 tests/stack_latency.py "$controls" --detector --cli "$cli" --trials 2
python3 tests/weighted_night.py "$holomon" "$cli_7c294279" "$cli"
make mac-test web-test
```
