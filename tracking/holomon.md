# HAT-P-16b across UTC midnight

[ExoWorlds Spies observer data](https://www.exoworldsspies.com/en/observers/) · [Holomon Astronomical Station, 12 October 2017, R](https://www.dropbox.com/sh/2x9ox8eeo9t81c0/AACiLWDAAlSbOjsqy9-eOdmPa?dl=1). Observations remain with the provider. Keep all images outside the repository. Dropbox can regenerate ZIP containers. Use [the ordered manifest](holomon.json) to check individual files. Each row gives filename, SHA-256, camera type of exposure, UT start, noon-based observing date and exposure seconds.

The original download had SHA-256 `600549b11252bd61199692e84b9dfe212318f147478b52273d2f5a7cc9646cad`. Astropy read 405 ArtemisHSC lights at 1688 × 1288 from 18:29:21 through 02:49:21 UT, including 313 at 23:59:20 and 314 at 00:00:34. DATE-OBS holds a date and TIME-OBS holds the clock. The lights include 51 × 50 s, 353 × 60 s and one 70 s exposure. Only the 60 s lights match the dark duration. Five biases, five darks and five flats were recorded the following observing night. OBJECT is empty and GAIN and FILTER are absent. Do not infer sensor settings or add invented metadata. Night mode must reject this strict calibration. Shared masters permit an explicit arithmetic test. The result is unsuitable for transit photometry without further validation.

## Reproduce the build 32 check

Use Python with Astropy and NumPy. Unpack only the listed files into a fresh directory. Run `python3 tests/holomon.py /path/to/inputs /path/to/new-output` with the installed CLI on PATH. The test refuses changed inputs and existing output folders. It terminates only its own child process. It produces an unregistered detector-coordinate mean with shared median masters. Independently subtract the bias median from the flat median, normalize by its float64 mean, round to float32, subtract the raw dark median from each light and divide by the normalized flat. Average in float64, then round to float32.

On Apple M4 Pro, macOS 27.3, the local 0.4.2 candidate took 4.307 s with 39,141,376 bytes maximum RSS, one run. All 2,174,144 pixels matched NumPy exactly. Termination after one completed tile left no final output. Swapping the last two inputs was rejected. Restoring order and resuming took 4.310 s with 39,436,288 bytes maximum RSS. Both FITS files had SHA-256 `e3093756c31d99904f0226d4c811212bd23cad31b946625c167441fa4eccc437`. The checkpoint used 8,731,284 bytes including paths. Timings include process startup and write. These are single trials, with no speed comparison. Interactive culling, registration and calibrated astrophysical accuracy are separate gates.

## Whole-night quality and review

Run from the root of a clean build 35 checkout on Apple silicon. Keep the two executables separate. Use the same 420 verified, unmodified FITS files in one directory with no other exposures.

```sh
python3 tests/review.py /path/to/inputs /path/to/build34/bloodmoon /path/to/build35/bloodmoon
sh tests/steps.sh /path/to/inputs
sh tests/steps.sh /path/to/inputs --default
sh tests/steps.sh /path/to/inputs --compact
```

[Review comparison](../tests/review.py) checks each input SHA-256, warms both builds once and alternates the order over five measured pairs. Include launch, reads, computation and CSV capture. On the same Apple M4 Pro with macOS 27.3 the two executables produced the same 420 rows every time. The CSV SHA-256 was `c2fee725f6a9a8c230c6908112ecd086e3502136d7a4b9abe586cdda5a89ed39`. The builds used identical input order and metric definitions. These are local trials with a warm filesystem cache and concurrent desktop use.

| Quality CLI | Median elapsed | Range in seconds | Median peak RSS |
| --- | ---: | ---: | ---: |
| 0.4.4 build 34 | 5.240 s | 5.091–5.543 | 20,332,544 B |
| 0.4.5 build 35 candidate | 3.262 s | 3.210–3.491 | 20,234,240 B |

[Step measurements](../tests/steps.sh) compile a temporary entry point using the same application code. Times are in nanoseconds. Take the nearest-rank 95th percentile of each group. The default run times import, 421 scan calls, selection, cancellation and another reduction at detector coordinates. An initial build 32 trial measured 11.366 ms p95 per scan step. The build 35 candidate measured 7.450 ms and a repeat measured 8.255 ms. In that repeat the combine step took 11.339 ms p95. One direct cancel took 0.020 ms after the first tile. Direct calls omit queuing and drawing.

The two size options dispatch Down through the real scene and regenerate the preview through offscreen Metal submission. The first draw is separate. Check a pinned reference, detail zoom on frames 31–90, double Space on every twentieth row starting with frame 11, and all 405 light flags in aggregate. The temporary renderer uses a disposable home. It does not activate or close any existing windows.

| Window | Frame changes | Median | p95 | Maximum |
| --- | ---: | ---: | ---: | ---: |
| 1170 × 800 | 419 | 42.453 ms | 44.309 ms | 46.789 ms |
| 760 × 590 | 419 | 41.114 ms | 45.165 ms | 95.512 ms |

These are synthetic key events on physical Apple silicon with real files. Time ends at submission. OS input queues, display refresh, simultaneous jobs, filmstrip prefetch and spoken feedback still require live checks. Use the 100 ms p95 and 500 ms maximum cancel criteria in the [ledger](verification.md) for the full interactions.

## Pause during calibration and noise estimation

Select 16 public 60-second exposures centered on midnight, eight on each side, plus the 15 calibration frames in [manifest order](holomon.json). These are a display and arithmetic test with the default shared masters. Keep strict Night matching disabled for this trial because these headers cannot prove the required match. Use Weighted, alignment Off. The registration label includes preparation of identity transforms. It gives no evidence about fitting real star movements.

On a Mac with Blood 0.0.25, set `raw` to the downloaded folder above. Keep the comparison checkout separate and run from the new checkout. The driver stages temporary copies of source code and verifies input hashes before and after each series.

```sh
git worktree add --detach build/previous v0.4.10
python3 -u tests/turns.py "$raw" --baseline build/previous --pairs 5 --compact
python3 -u tests/turns.py "$raw" --baseline build/previous --pairs 5
git worktree remove build/previous
```

Warm up both sources, then alternate which runs first in five pairs per window. Each trial starts a fresh process. Times below span starting integration to submitting the result frame to offscreen Metal. They include reading, state changes and redraws. Disk caches are warm and other work ran on the machine. The separate retry trial pauses during each of three phases, checks a further step cannot advance, sends Escape via the scene, verifies selection, pin, detail center and previous image and then restarts. Cancellation timing includes the preceding work and repaint. Require every measured step to stay within 500 ms, nearest-rank p95 within 100 ms per phase per run and every output digest to agree. Times omit OS input dispatch, physical display refresh, import into the list and the final file write.

| Window | Prior total ms, median (range) | Updated total ms, median (range) | Worst sky step before → after, ms | Worst cancel in retries, ms |
| --- | ---: | ---: | ---: | ---: |
| 760 × 590 | 642.799 (613.353–726.186) | 551.506 (539.728–583.082) | 167.784 → 11.362 | 9.732 |
| 1170 × 800 | 683.933 (674.691–802.695) | 574.466 (569.217–594.589) | 170.626 → 11.916 | 11.267 |

Across both sets of measured pairs the longest flat step was 12.001 ms, light correction 12.376 ms and identity registration 2.166 ms. The longest final timestamp check with repaint was 51.397 ms and 56.540 ms with retries included. Each trial produced `994717fddbc0934baee2acebc7d7425d88b31e95de02fdfcff2106d19b889c9e`. This checks equivalence to the prior CLI engine and UI integration, separate from the independent mean reference above.

The first version redrew after every chunk and increased one compact trial from 699 to 1,487 ms. Batching helped, but under concurrent load the last combination and redraw still took 115.82 ms in one run. A simplified mono display path reduced typical time yet left outliers of 167.04 and 100.61 ms. Moving result statistics, preview preparation and final checks into successive stages fixed those failures on this set. A first staged trial still took 639 ms median against 576 ms in compact mode. Applying corrections in place and selecting the middle noise difference without sorting every sample gave the table above. Larger frames, real registration and live device interaction still require separate evidence.

A later test swapped the selected input rows while the finished image was paused. A timestamp check on the original list alone allowed this artificial substitution. The release candidate now compares row paths, sequence indices and file sizes as well. A second five-pair run at each size used this guard. Compact elapsed time was 498.298 ms median (486.328–506.686) against 549.169 ms (545.435–563.714). Default was 514.046 ms (504.726–523.245) against 593.217 ms (590.366–601.687). The maximum cancellation was 10.287 ms. The output digest stayed identical.
