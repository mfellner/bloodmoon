# Many-night calibration memory

## Protocol before measurements · 29 December 2026

[Streamed output](stream-output.md) addresses the final CLI result. Aligned or weighted calibration still retains up to three complete float32 calibration planes per original detector plane per group. A long observation needs both independent calibration and predictable memory. Use the same fixed-size images and exactly ten times as many distinct UTC nights, comparing the local streamed CLI with the next change. No validation pixels are involved in this controlled experiment.

- Generate deterministic 1024 × 1024 exposures spanning midnight, two lights per night with two and five reads, a single-read bias, dark and flat. Give every night its own detector offset, thermal signal and nonuniform illumination. Include negative samples, bright peaks and sub-pixel variation. Keep digests for every input. Evaluate one and ten groups, using five repeat pairs after warm-up. Measure peak resident bytes and elapsed seconds from `/usr/bin/time -l` and a monotonic wall clock. Include the manifest in reported RSS. Require both the median and maximum of the ten-night runs to stay below 110% of the respective one-night readings for each measured path.
- Exercise `weighted` without alignment and `mean --align` with fixed stars. Compare every reopened float to independent NumPy within one float32 rounding step. Require exact FITS bytes across versions and replay. Measure the throughput cost. Verify a nonzero transform and short tails separately. Preserve the reference and the per-plane normalizer. Verify mixed read counts, wrong filters and dates, interruption, a corrupted file, replay and an edge tile. Cancellation and interaction gates remain 500 ms maximum acknowledgement and 100 ms p95.
- Bound the number of retained corrections and work per turn. Prefer computing only the detector region in use. Reuse an existing correction only for identical group, detector coordinates and normalization. Keep the existing plan and estimator order. Run the calibration, report, checkpoint, saved-session and browser tests on the integrated build. State each limit separately for Mac, CLI and browser. Treat synthetic scaling, real observing nights and held-out verification as separate evidence.

## Next action

Record the current CLI output checksums and peak memory, including any baseline failures, before changing the implementation. Preserve the earlier [independent observing-night plan](independent-nights.md).
