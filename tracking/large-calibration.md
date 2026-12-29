# Large calibration and sky measurement

## Protocol locked before stress tests · 29 December 2026

Use `c37eb210` as the baseline. The [Sutherland development result](independent-nights.md) tested a 34-file bias group and 5.76 MP lights. It does not bound a single much larger group or detector. Do not open the 23 reserved target frames for this work.

| User outcome | Implementation target | Failure trial | Gate |
| --- | --- | --- | --- |
| Pause at the start of a large light, before all its pixels have been decoded | Yield between contiguous verified pieces. Keep global sky, per-plane order and neighbor differences. | Use the first two available full-frame Sutherland bias controls as 9600 × 6422 monochrome stress images in an unaligned weighted stack. They are never masters for the central field. Cancel while reading, then retry. | Per-phase p95 at most 100 ms and maximum cancel acknowledgement 500 ms. Include preparation and first read. Identical float samples, metadata and reopened bytes. |
| Keep a large median or clipped group responsive | Limit work per turn for a single large group without changing the estimator, order or tile identity. | Use deterministic signed 512 × 512 synthetic detector images, 129 bias inputs, two lights and median, mean and MAD. Include ties and outliers. Compare against NumPy. Kill a run before tile publication and retry. | Same timing limits. No partially published tile. Unchanged digest versus baseline, reference within one float32 rounding step. |
| Interrupt long combinations independently of file count | Keep a bounded partial numerator and weight vector. Preserve checkpoints, reference order and coverage. | Exercise unaligned and aligned weighted FITS. Scale from 10 to 100 and more lights. Include partial edges and stale inputs. | No stale reuse, deterministic output. Less than 10% peak growth for 10× at fixed shape, excluding manifest. Same time limits. |

Measure the time from entry through return of the actual job turn and group by operation, including the first detector read. Report event handling separately from worker throughput. Record the longest turn and a nearest-rank p95 for each phase. Record output hashes and exact failing cases before editing. Include both Mac window sizes for review and recovery. Confirm browser progress and cancellation on the integrated build. Keep the 0.8 disk-output and multi-group memory goals open.

## Current task

Build and time a read-only external driver for the baseline. Freeze each result before implementation. Continue independent checks while the remaining non-validation full-frame downloads complete.
