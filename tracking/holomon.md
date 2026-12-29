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

## Reopen the same star in a saved night

The previous Mac build discarded the detail view and locked stretch when reordering the list. The web editor sent Auto to the worker in place of the saved stretch. Session version 2 records the detector-relative center, zoom, display mode and an optional locked black, white and asinh stretch. The session accepts only finite numbers and a valid range. No arbitrary recipe or path is executed. Earlier sessions reopen at Fit with automatic stretch. A pinned row must be an included light. Version 1 Mac sessions with no light could contain a dummy reference to row zero. That case reopens unpinned.

Use the same [Holomon originals](#reproduce-the-build-32-check) for the installed CLI run and both window sizes. The first command checks the CLI samples with NumPy. Supply a new directory for the results.

```sh
python3 tests/holomon.py "$raw" "$out"
export BLOODMOON_CLI="$(command -v bloodmoon)"
python3 tests/observing.py "$raw" "$out/clean.fit" "$BLOODMOON_CLI"
node tests/relink.cjs "$raw"
```

The second command drives the background reader, keyboard event handler and offscreen Metal rendering. It selects all 420 frames and excludes the 52 light frames of other durations with Space. At frame 313 (23:59:20) it pins the light, locks the stretch and zooms to 4×. It checks the same view at 314 (00:00:34), returns to that frame, saves a 20,025-byte session and adds the originals again in reverse order. A malformed manifest must leave the reversed list intact. Restoring the valid manifest must reproduce the saved text exactly. Strict Night must refuse the incomplete metadata. The shared reduction of 353 lights with 15 calibration frames pauses after a tile, cancels and restarts from that checkpoint. The master must survive overwrite rejection and reopen without a single sample difference. The harness verifies all original checksums before and after the run.

One run per window on Apple silicon reported the following timings. Key time includes the selection paint, photo time includes the next completed preview. Stack timings cover the application state machine without the progress window redraw. The cancel column measures the state transition alone. These are engineering measurements on public data. They exclude physical input, save dialogs and spoken feedback.

| Window | Key p95 | Photo p95 | Stack p95 | Cancel | Elapsed | Peak RSS | Different samples of 2,174,144 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 760 × 590 | 2.299 ms | 40.064 ms | 7.814 ms | 0.020 ms | 22.407 s | 111,558,656 B | 0 |
| 1170 × 800 | 3.475 ms | 42.398 ms | 7.868 ms | 0.021 ms | 23.749 s | 135,036,928 B | 0 |

The browser check uses four lights across midnight and one dark, within the editor limits. With Playwright, Chrome and WebKit installed, run the third command after `make web-test` and again with the production origin appended. Check pin, inclusion, group, zoom, stretch, pixel checksum and detector center on a new page after reversing the files. Both trials of all four layouts measured zero center error. A rejected manifest initially shrank the 320 × 568 footer by one CSS pixel. Waiting three animation frames also showed an eight-pixel height change in landscape. The first minimum height fix left one extra border pixel. The portrait layout now retains its minimum and the landscape divider is inset. Two fresh runs per layout verified identical geometry after each error. The Wasm tests also exercise 1:1, rotation, linear and automatic preview modes, and an invalid stretch.

The session checks filename, size, modification time and sequence index. Different content with the same four fields can still match. The [checkpoint](release-plan.md#content-checked-restart) separately verifies the original bytes. Keep independent, read-only copies.

## Verify every exposure when reopening

The earlier session format accepted a modified detector sample when the file name, size and modification time stayed the same. Both the Mac and browser tests reproduced this substitution. New version 3 sessions keep a BLAKE3 digest of each original file, including excluded rows. The Mac reads at most 1 MiB or eight entries per verification step. Repeated positions in one SER use the same file digest. Pause and Cancel work during both Save and Restore. The web engine computes the digest while inspecting an exposure. If decoding fails, it can read the original bytes separately so you can keep a rejected row in the session.

Reproduce the [full-night trial](#reopen-the-same-star-in-a-saved-night) with the Python `blake3` package as an additional independent check. Verify the 420 digests against the files in their original order. Check that the selected row, reference and view survive reverse relinking. With a paused verification, cancel both a save and a restore and require the previous session to survive. Change the destination while a save is in progress. No partial result may appear. Browser tests change a byte 4,096 bytes from the end of one excluded FITS copy, set its modification time inside the original millisecond and assert every saved identity field agrees. Reopening must fail and leave the prior selection alone. Repeat with the original and require an exact display checksum.

The version 3 file was 48,167 bytes. All 420 digests agreed with Python blake3 1.0.12. Each window measured 3,490 verification steps including progress renders, one save and one restore. The original CLI and Python checks still agreed on all 2,174,144 final samples. A one-byte change with identical metadata was rejected in all four browser layouts. Restoring the original recovered the previous view. An additional Wasm test checks a three-byte corrupt exposure and a valid portable pixmap against independent byte digests.

| Window | Save | Restore | Verification p95 | Longest verification turn | Full trial | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 760 × 590 | 1.279 s | 2.161 s | 1.455 ms | 3.833 ms | 26.017 s | 115,064,832 B |
| 1170 × 800 | 1.654 s | 1.511 s | 1.098 ms | 4.094 ms | 27.277 s | 137,461,760 B |

This is one local run per size on read-only originals. The initial stat pass and final validation still scale with list length. A slow external volume or a much longer capture needs separate measurements. Sessions have a 4 MiB limit. Older saved lists can be opened by metadata only. Both interfaces identify these as older sessions. Check the original files before saving again. A session can detect accidental changes to input files. Its own contents remain editable by the person with the file.

## Replay a Mac or web session in the CLI

The baseline CLI rejected `session verify`. Require a zero exit for all 420 originals in reverse order, exact FITS bytes for a shared checkpoint and a clean stack, and a nonzero exit with no output on substitution, malformed input or incomplete strict groups. The same file must fail if it changes after reduction, including a rejected frame. The test for a filename starting with `--` caught an ambiguous list argument. Use `./` to pass a name like that explicitly.

The compact and default offscreen trials in [Reopen the same star](#reopen-the-same-star-in-a-saved-night) saved version 3 lists of 48,167 bytes. All 420 hashes matched Python BLAKE3. With the Mac job’s checkpoint the CLI took 2.928 and 3.110 seconds. Independent clean reductions took 4.554 and 4.566 seconds. The highest CLI resident set in these four trials was 42,909,696 bytes. Both outputs matched the editor byte for byte in each trial and all 2,174,144 samples matched the independent reference. These are warm runs on one Mac. The 353 lights and 15 calibration frames use shared masters with alignment off. They do not establish a matched Night solution.

A Chrome list replayed directly. In the first WebKit trial all five original files failed the timestamp comparison as a set. That engine exposed modification times rounded down to whole seconds. The measured loss was between 22 and 522 ms. Only version 3 can use this fallback. The exact key wins. If missing, one side must have whole-second precision and there must be exactly one candidate for the same second, size, leaf name and frame index. Every digest must match. A unit test rejects a second possible match, changes within the second between two precise timestamps and substitution of a different excluded image. Older formats still require the exact time.

After this correction the four browser layouts verified five files in reverse order, refused Night on missing metadata, rejected the altered excluded file and produced byte-identical 8,700,480-byte masters from the same three lights and dark with shared calibration. This covers desktop Chrome, compact Chrome and WebKit portrait and landscape emulation. The CLI-only fixture also checks indexed SER frames, negative samples, refusal to overwrite, an invalid checkpoint option and clean retry. Do not write to the same files during processing. Verification before and after the operation is not a filesystem snapshot.

## See what the Mac restored

The original completion message was identical after a clean reduction and a partial or complete restore. The Mac now reports the percentage restored. It rounds down, shows `<1%` for a small contribution and reserves `100%` for a complete restore. Returning to Stack shows the exact number of samples read from verified tiles. A fresh stack clears the receipt. The in-memory test restored 131,072 of 160,000 samples (81%), then 160,000 (100%), then ran without a checkpoint.

Repeat `python3 tests/observing.py RAW REFERENCE_FITS CLI` with the [same public frames and reference](#reopen-the-same-star-in-a-saved-night). The updated harness exercises the two workers, Mac keyboard routing and offscreen rendering. On each of two runs it reviewed 420 exposures, saved and relinked them in reverse order, paused after a complete tile, canceled and immediately started again. The retry paused and resumed with the old document and reference still present. An independent BLAKE3 check covered all source digests. Both CLI session runs, fresh and resumed, produced identical FITS bytes to the Mac master. Every one of 2,174,144 samples matched the reference after reopen. Overwrite was refused.

| Mac window | Browse p95 | Photo p95 | Stack repaint p95 / max | Escape / worker idle | Restored samples | Peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 760 × 590 | 2.663 ms | 45.346 ms | 1.529 / 34.680 ms | 2.292 / 7.854 ms | 5,698 | 142,180,352 |
| 1170 × 800 | 4.154 ms | 47.432 ms | 2.997 / 41.860 ms | 3.338 / 8.832 ms | 11,396 | 166,002,688 |

These are single offscreen trials in each size with 419 key presses, 420 photo loads, 230 stack repaints and two pauses each. The calibration frames are from another night. Strict matching refuses this set and the tested arithmetic uses explicit roles. See the [separate same-night audit](tenerife.md) for that distinction. This test has no alignment and does not measure live assistive technology or physical input.

## Filter lights by duration

The first large-browser trial required 52 manual exclusions to keep 353 sixty-second lights. The old header reader also returned 61 s on conflicting 60 s and 61 s cards. Keep every numeric match, including equivalent exponent notation, across UTC midnight. Refuse an incomplete filter when an included light has a missing, invalid, repeated or conflicting duration. Leave existing exclusions, calibration roles, channel assignments, view and saved source hashes intact. Preserve the reference when possible and restore it exactly on Undo. One action, undo and repeat must produce zero mismatches against the earlier manual selection, complete within 100 ms p95 on Mac and leave the master unchanged.

Run `tests/observing.py` with the current CLI as above. The offscreen Mac scene uses the same keyboard handling and background worker as the app. In each size it first compares all frames and manually excludes 52 with Space. It checks ⌘K, ⌘Z and ⌘K again against that complete mask, including all 15 calibration frames, then resumes the session and compares the output. The compact and default trials measured maxima of 2.414 and 3.327 ms across the three actions, 419 arrow events at 3.483 and 5.303 ms p95 and 420 preview loads at 48.933 and 49.475 ms p95. The slowest compact preview took 211.623 ms. Escape took 2.255 and 3.584 ms. Both masters matched every NumPy sample. This leaves live foreground and spoken access checks open.

Run `python3 tests/duration.py CLI --holomon RAW FRESH`. It checks unknown and fractional durations, alternate pins, bands, refused overwrites, changed inputs and precise display settings. The verified 420-file session took 1.607 s to filter and 4.869 s to replay from reversed inputs. It kept the original list and reproduced SHA-256 `22a8a618cd06bfc00457d3cca6765e8d6a43977095431607d0b9c3ea7e7b66bf`.

The [browser trials](web-ux.md#large-fits-stacks) now use Enter in Chrome desktop and a tap in WebKit phone emulation. Both matched all 420 flags, undid the filter and reapplied it, reversed and restored the list, cancelled integration, retried and exported the same bytes. In one concurrent run Chrome arrow p95 was 14.82 ms. Cancellation took 32.23 and 37.38 ms and retry took 15.138 and 9.338 s respectively. This is a selection aid. Exposure time alone cannot establish compatible sensors, pointing, dates, filters or calibration settings.

## Matched registration across a meridian flip

Use the [original files](#hat-p-16b-across-utc-midnight) from this **development** night. The separate [field check](web-ux.md#review-a-failed-light) rejected 275 before comparing applications. Its stars are too ambiguous for a reliable match. Use the same first reference 098, 352 lights, 15 calibration frames, median masters, dark subtraction, bias-corrected flat, similarity, linear interpolation and unweighted mean. No rejection or normalization of individual lights. Run Siril 1.4.6 in 32-bit mode on one thread with a fresh settings file. Both tools read the same read-only copies. The runner checks hashes and retains the commands, transforms, result images, warnings and timings.

From the repository root on Apple silicon, set `BM` and `SIRIL` to the two executables, `RAW` to the verified input folder and `OUT` to a fresh working directory with room for at least 10 GB of intermediates. Use Python 3.11+ with Astropy, NumPy and SciPy. Set `OPENBLAS_NUM_THREADS=1`. Run these commands separately.

```sh
python3 tests/flip.py "$BM" "$RAW" "$OUT/stars" --split all --mask
python3 tests/flip_siril.py "$BM" "$SIRIL" "$RAW" "$OUT/stars/validation.csv" "$OUT/all" --split all --trials 1
python3 tests/flip_siril.py "$BM" "$SIRIL" "$RAW" "$OUT/stars/validation.csv" "$OUT/masked" --split all --trials 1 --mask
python3 tests/flip_siril.py "$BM" "$SIRIL" "$RAW" "$OUT/stars/validation.csv" "$OUT/paired" --split common --trials 5
python3 tests/flip_quality.py "$RAW" "$OUT/paired"
```

An application may exit successfully after skipping lights. The full tests must fail if coverage differs. Siril skipped positions 13, 16, 66 and 116 in both runs. These are one-based positions in the 352-light selection. It reported too few stars twice, failed matching once and insufficient pairs once. Blood Moon accepted all 352. Keep the failed full runs and evaluate quality separately on the fixed 348 common lights. Never compare the full masters as equivalent.

For independent positions, replace a 33 × 33 patch around each withheld star with its median on **disposable copies**. Check both tools' extracted star lists for a 15-pixel clearance. Measure the original stars independently with SciPy on the unmasked calibrated data. Siril stores forward transforms with inverted Y, rounded to six significant digits in `.seq`. Invert and conjugate by `y ↦ 1287 − y` to predict where each reference center lands on its source. A check against three registered Siril images gave 0.34–0.40 ADU RMS on the pilot. Changing the flip origin by one pixel gave 24–41 ADU. This diagnostic includes coefficient rounding and interpolation differences.

On 3,186 common star measurements across 347 non-reference lights, including 893 corner measurements, Blood Moon had 0.18989 px RMS, 0.34565 p95 and 1.75503 worst. Siril had 0.17944, 0.31206 and 1.14386 px respectively. Corner RMS was 0.16553 versus 0.16695, corner p95 was 0.30465 versus 0.28544. These positions come from 14 reference stars measured repeatedly. The larger Blood Moon tail is still a regression. The original, unmasked registrations can include these stars in their solutions and are unsuitable for estimating independent residuals.

The second test alternates the order of the two commands over five repetitions after the full runs. It checks repeatability of each pixel array. Time includes process setup, calibration, registration, integration and writing. Exclude input staging, reporting and separate measurement. Record maximum resident bytes from `/usr/bin/time -l` and generated bytes still present at exit, including the result. The latter is a lower bound on peak disk use. Both workflows need one invocation after preparing an input list or script. Counts exclude operator setup, culling, inspection and reopening. These timings do not establish interactive usability.

For image quality, verify that every fitted transform covers the same rectangle `[480,1632) × [288,1184)`. With no per-method source cuts, fit 18 isolated stars from the corrected reference. Use a robust circular Gaussian with a fitted floor. Measure 12-pixel radius flux above a local median from 16 to 22 pixels. Estimate blank-aperture scatter from 294 positions away from reference detections and sky variation from the MAD of 252 tile medians. Scale MAD by 1.4826. The SNR proxy divides aperture flux by blank-aperture scatter, including resampling correlations but omitting star shot noise. Use paired resampling of stars and blanks, 3,000 draws with seed 20261228. Intervals describe sensitivity to the available positions on one field. They do not model calibration or night-to-night uncertainty.

### Common-light results

Local 0.4.13 candidate on Apple silicon, after the reference cache change. Five one-thread trials per application on the same Mac. All 348 lights registered and the five repeats were pixel-identical within each application.

| Metric | Blood Moon | Siril 1.4.6 |
| --- | ---: | ---: |
| Seconds, median [range] | 15.254 [14.891, 15.510] | 27.865 [27.468, 28.391] |
| Peak RSS in MB, median [range] | 96.797 [96.731, 96.928] | 3125.559 [3125.084, 3125.608] |
| Retained files including output | 1 | 1,060 |
| Retained bytes [allocated] | 8,700,480 [8,704,000] | 6,139,406,980 [6,140,698,624] |
| Median FWHM, pixels | 5.5218 | 5.5245 |
| Median aperture flux, detector units | 10,743.20 | 10,820.24 |
| Blank aperture scatter, detector units | 376.04 | 372.94 |
| Median aperture SNR proxy | 28.57 | 29.01 |
| Sky median [tile scatter] | 13.873 [0.225] | 13.984 [0.228] |

Blood Moon to Siril paired median ratios and 95% resampling intervals were 0.99247 [0.99219, 0.99268] in flux, 0.99920 [0.99854, 0.99989] in width and 0.98429 [0.96540, 1.04125] in the SNR proxy. The ratio of medians can differ from the median ratio. Median separation of fitted centers was 0.069 px. Siril warned about negative values on 221 lights. Numeric comparison converts Siril's normalized float output back to detector units by multiplying by 65,535. Neither result establishes absolute photometry or color. Siril used its default memory budget and materialized calibrated and registered images. Different memory and intermediate-file policies can change both time and space.

The Blood Moon executable had SHA-256 `cdb762172ec8ed5efb7f2158da62be4e5f6e15ef7d4609233884e4d466769fed` and the first master `0afbf7401e9bec9a5f0d8a6944fc9ac8609367254175dc138d61a5f01a11c420`. Siril CLI had SHA-256 `7187d3d2be83fac24528c06591c305b96a6aa0e53b1834f9ba3e27a1bc2666c4` and its first master `6bc9801e563b2f8ea011488c68e8f17dcafb30b617f79714cb5838d41e12e7c0`. Compare arrays across repeats since FITS headers can contain times.

### Why the flux scale differs

Blood Moon normalizes the corrected flat by the whole detector mean. [Siril 1.4.6](https://gitlab.com/free-astro/siril/-/blob/1.4.6/src/core/preprocess.c#L336-352) evaluates the central third in each dimension to reduce the influence of vignetting. Count that selection down from the top of the image. Independent NumPy medians gave 37,679.56565 and 37,974.89834 respectively. On the first calibrated Siril light, the inferred divisor scale was 37,974.90119. Using Siril's saved masters and central region predicted every sample within 0.00228 detector units. Preserve negative samples. The original, unmasked first light had 528,917 of them in both calculations.

Multiplying only the diagnostic flux ratio by the central over whole mean gives 1.00025 [0.99996, 1.00046]. The difference in convention explains nearly all the raw offset. The stored arrays and default normalization are unchanged. This agreement does not establish a correct zero point. The pilot can be repeated with `--split pilot --trials 1`. Inspect `0/flat.json` for the normalization and single-exposure check.

### Reference storage and timing

Streamed lists reuse the first guide search across all following lights. Keep the sparse fallback, sensor dimensions and reference sky cards. Correlation, solved-field and live target centroid matching retain the pixels that they need. The first detector plane of this night holds 8,696,576 bytes.

Run `python3 tests/guide_cache.py RAW OLD_CLI NEW_CLI` to time the calibrated report including all 353 long lights and the 15 calibration frames. After warming both tools once, five alternating pairs went from 8.419 s [8.382, 8.508] to 6.034 s [5.984, 6.065]. Peak RSS fell from 77,987,840 [77,938,688, 78,053,376] to 69,320,704 [69,271,552, 69,353,472] bytes. Every run matched CSV SHA-256 `228d308c95c069699ff2b50afa6c80b74fecb4284c54f024149cc452ae251eeb` including the ambiguous row. This is report latency. The cache saves one detector buffer in the reference search. Other phases can still set the peak for a complete integration.

### Independent fields and the next accuracy gate

Freeze the new centroid method on artificial stars and HAT-P-16b development data before inspecting its errors on two other [public observer datasets](https://www.exoworldsspies.com/en/observers/). Reserve [WASP-11b, Holomon, 2017-10-08](https://www.dropbox.com/sh/mvr5jpmtvlww20e/AAAwPdrRjCrSK3s3B3D_D1J0a?dl=1) and [HAT-P-36b, Nunki, 2018-04-21](https://www.dropbox.com/sh/8kp9mqa5h6gb9jy/AAA9G3lGmzcXIzjyiIXRRt2Ja?dl=1). Check provenance, per-file hashes, clocks, roles, exposure settings and coverage first. Record absent or incompatible calibration instead of inferring it. Label any night with no independent flip accordingly. If these cannot exercise a flip, keep the flip requirement open and seek another source.

For the next local change, aim for ≤0.02 px centroid error on noise-free isolated elliptical sources with a linear sky, σ from 2 to 5 pixels, and ≤0.10 px with a single moderate outlier. Retain the sparse fallback, ambiguous-field rejection, geometry guard and reference order. Require all previous successful HAT-P-16b orientations, no added false accepts, a lower masked RMS and no worse corner p95 than the previous Blood Moon solution. Check both raw and calibrated transforms. Continue to report any gaps against Siril. The independent field gates in [verification](verification.md#decision-criteria) still apply. Neither a favorable development result nor a single successful comparison closes a milestone.

### Profile refinement on the development night

Keep the previous results above for comparison. The raw guide center initially missed an isolated artificial star by 0.051 px under a known linear sky gradient. An unconstrained symmetry fit fixed this but worsened the real masked RMS to 0.21908 px, also incorrectly reporting a rotation on upright light 176. A guard on the odd residuals restored the orientations. Adding a circular fit on noisy profiles helped the tail. Weighting by brightness rank worsened raw corner p95 to 0.30545 px. Discarded that variant. The retained model uses residuals for robust reweighting and keeps the original one-to-one pairs. See [the numerical conventions](NOTES.md).

Use the same commands and fresh output folders. For a fixed comparison, confirm exact equality of both measured centers, the light indices and the corner flags across both `validation.csv` files. The full masked Siril comparison still exits with a coverage failure for the original four omissions. The guide-list exclusion checks passed on all common images. On the exact same measured positions the new results were as follows.

| Input and region | Measurements | RMS px | p95 px | Maximum px |
| --- | ---: | ---: | ---: | ---: |
| Raw, all orientations | 3,224 | 0.185569 | 0.317438 | 1.722343 |
| Raw, corners | 903 | 0.172095 | 0.286768 | 1.175597 |
| Calibrated, shared | 3,186 | 0.176713 | 0.309473 | 1.498556 |
| Siril 1.4.6, shared | 3,186 | 0.179444 | 0.312057 | 1.143860 |
| Calibrated, shared corners | 893 | 0.162157 | 0.280400 | 0.604803 |
| Siril, shared corners | 893 | 0.166949 | 0.285437 | 0.450669 |

The same 176 upright and 175 turned targets were identified and 275 was still rejected. Raw and calibrated RMS and corner p95 improved relative to the preceding implementation. Maximum errors still exceed Siril's. Before the flip, p95 was 0.29651 px versus 0.29113 px in Siril. The small differences on one development field cannot establish superiority. The earlier paired time and flux numbers belong to the previous estimator.

The tested CLI digest was `d0a4e99cb8f735d092c31cb7b86a14cb9a1b99b9a27a93e0590a7992f2da9aa1`. Its master SHA-256 was `d84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e`. Astropy and SciPy predicted the entire 352-light output from the new calibrated report. One of 2,174,144 samples differed, by one float32 rounding step. The changed model requires a fresh registration checkpoint.

### Reserved night inventory

[WASP-11b](https://www.exoworldsspies.com/en/observers/) archive SHA-256 `693361fc2008bf6e88cd8951f5b6b8cc759c44bfe7f079529e248b18c8cedcd0` contains 333 FITS at 1057 × 654. All have distinct UTC starts on observing night 2017-10-08. There are 313 lights of 60 seconds between 20:34:47 and 02:16:30, five 60-second darks, five biases and two sets of five flats at 3.5 and 5 seconds. The target and filter headers do not identify a valid strict group. Preserve this failure and test the two flat sets separately.

[HAT-P-36b](https://www.exoworldsspies.com/en/observers/) archive SHA-256 `53f272b92de6a2bb7fe98cfa567b37de0b2955b95f771ba3d7170f98d41d32ed` contains 193 exposures of 60 seconds at 4008 × 2672 between 20:57:03 and 01:59:46 on observing night 2018-04-21. The lights say Rc. The supplied dark, bias and flat are from 2013, 2014 and 2016, with a different filter label on the flat. Use as mismatch controls. Both inventories are header-only evidence. Keep these out of model tuning.

### Reserved field protocol · locked before pixel inspection

Use the installed `7c294279` (executable SHA-256 `74d45343d132f32dc2e2068e24c477b363248679e17f9b82847f191c279ae69f`) as the frozen product. Rebuild the header inventories in UTC order and verify all per-file digests. Both are raw tests. Archive the full shift and similarity reports, including omissions. Use the first chronological 60 s light, every remaining light, and no light exclusions by quality. Do not select or refit the model on these fields.

1. Independently compare both orientations by high-pass cross-correlation with the full detector reversed **before** trimming any odd trailing pixel and averaging 2 × 2 blocks. Require correlation ≥0.25 and lead ≥0.15 as on HAT-P-16b. Count other frames separately as uncertain. Flag any accepted uncertain frame for independent investigation. Require the correct similarity orientation on every confident frame. Report any missed flip warning in Shift. A night without a turn gives no flip evidence.
2. Use the existing isolated, unsaturated 12σ profile measurements and every third good reference in scan order, at least eight held out. Match only by independent coarse displacement with a candidate within 9 px and the next at least 16 px away. Mask the selected stars on throwaway reference and target copies. Require every remaining guide farther than 15 px from a withheld center. Fit similarity on masked copies, evaluate against the original pixels. Report full counts before and after masking, including failures.
3. For each field require independent measurements on ≥80% of target lights overall, ≥50% in the corners (both coordinates outside the middle half), ≥1,000 pairs overall and RMS ≤0.5 px both overall and in the corners. Record median, p95 and worst error. Missing coverage fails the test. Keep linear-vs-distortion, SNR, Siril and controlled flip comparisons separate.
4. Require the strict night path to refuse both incompatible sets without output. Check WASP-11 with each set of flats separately as an explicit manual assignment only. Compare the unregistered first, middle and last light mean with median masters against Astropy/NumPy to one float32 rounding step on **every** pixel. Never present these as independently matched calibration. Do not combine the Nunki lights with older masters.

### Two reserved nights · 29 December 2026

Protocol `87f96d68` preceded pixel measurements. The installed executable matched the digest above before and after each run. All 529 source hashes were verified again at exit. `tests/flip_checks.py` exposed the old 1688 × 1288 reshape on the 1057-pixel detector. The reference now bins after choosing the orientation. Four synthetic grids passed upright and half-turned shifts, with separate blank, symmetric, edge and saturated controls. All 113 development-night measurements in a masked sample replay exactly matched the corresponding earlier 7-column rows.

| Field | Frame coverage | Measurements | RMS px | Median px | p95 px | Maximum px |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| WASP-11, original | 122/312 | 180 | 0.147466 | 0.085848 | 0.332392 | 0.542917 |
| WASP-11, masked | 122/312 | 180 | 0.150924 | 0.091495 | 0.331433 | 0.556718 |
| WASP-11, masked corners | 70/312 | 70 | 0.160771 | 0.096745 | 0.300913 | 0.556718 |
| HAT-P-36, original | 192/192 | 4,153 | 0.437909 | 0.311689 | 0.851871 | 1.385332 |
| HAT-P-36, masked | 192/192 | 4,153 | 0.435942 | 0.301154 | 0.856774 | 1.427936 |
| HAT-P-36, masked corners | 192/192 | 857 | 0.473976 | 0.228495 | 1.004060 | 1.427936 |

**WASP-11 failed coverage and uncertainty checks.** Three reference stars qualified for masking against a minimum of eight. Both versions matched the independent orientations of 223 upright and 87 inverted frames. The first turn was light 227, counting the reference as 1. Lights 97 and 98 were accepted despite weak correlation peaks 0.1855 and 0.1937. Retain the failed result. Neither low RMS on a minority nor fitted guide residuals validate the missing positions.

**HAT-P-36 passed masked accuracy and coverage.** There were 25 withheld reference stars. All 192 targets were upright. The test still exits unsuccessfully because Shift warned of rotation on 178. Its assumption that an upright frame admits translation alone was too strong. A separate diagnostic used only the independent star coordinates. The median best translation RMS on those 178 was 2.220492 px, versus 0.251922 px for a similarity fit predicting each star left out in turn. Rotation ranged from −0.156406° to −0.040831°. Translation RMS exceeded 1 px on 177. The remaining warning had 0.993859 px on this independent sample. The 14 accepted shifts had translation RMS 0.228555–0.973946 px. Keep the original result, distinguish a small rotation from a flip and retain the protection. No inverted HAT-P-36 exposure was observed.

**Independent programs.** Siril 1.4.6 ran one thread, similarity and linear interpolation on read-only copies of the raw inputs in batches of 24 plus the same reference. Inspect the selection in every sequence even on exit 0. Siril omitted 38 WASP-11 targets including both uncertain cases. On the other 274 the median of the nine-position grid median distances between the two transforms was 0.038405 px. The worst grid distance was 0.213256 px. All 192 HAT-P-36 transforms were present, with corresponding differences of 0.183960 and 0.377354 px. Differences between programs are not errors against a known sky. Astroalign 2.6.2 defaults also returned no solution for lights 97, 98 and 99 in all five trials. It solved 96 and 227 five times each, with 22 and 33 matched stars respectively. This diagnostic cannot rescue an uncertain measurement.

**Calibration.** The installed CLI refused both WASP-11 groups and the Nunki group with no output. It reported a general geometry mismatch in all three cases. With explicit manual assignments the three-light WASP-11 mean matched NumPy exactly on all 691,278 pixels separately for the 3.5 s and 5 s flats. No Nunki correction was applied. A manual assignment does not establish a match.

#### Reproduce the independent checks

Use Python 3.12 with Astropy 8.0.3, NumPy 2.5.5 and SciPy 1.18.1. In a separate environment add Astroalign 2.6.2 for the last command. Check the two archive digests above and place each night’s FITS in its own flat read-only directory using original basenames. Give each run a fresh destination outside the checkout. The inventory digests include every file's SHA-256, observation time, role, exposure and noon bucket. Set `cli` and `siril` to the absolute paths of the executables. The two registration gates and the WASP-11 Siril coverage check deliberately return failure for the unresolved cases above. Keep their CSV files and run each check separately.

```sh
python3 tests/flip_checks.py
python3 tests/reserved.py "$cli" wasp11 "$wasp" "$out/wasp"
python3 tests/reserved.py "$cli" nunki36 "$nunki" "$out/nunki"
python3 tests/reserved_siril.py "$siril" wasp11 "$wasp" "$out/wasp" "$out/wasp-siril"
python3 tests/reserved_siril.py "$siril" nunki36 "$nunki" "$out/nunki" "$out/nunki-siril"
python3 tests/shift_audit.py "$out/nunki"
python3 tests/uncertain.py "$wasp" "$out/wasp" "$out/diagnostic.csv"
```

Keep the held-out results frozen. Seek independent references for the uncertain cases and another densely populated acquisition with a turn. Require at least the same coverage, confidence and accuracy gates before a flip claim. Continue the separate real-distortion, matched SNR, photometric and resource checks.

### Full-night foreground protocol

Before measuring local `7eebccd6` use every file in manifest order on this Mac, including lights spanning midnight, all calibration roles and the failed exposure. Exercise the asynchronous reader with actual offscreen Metal submission, then the background stacking worker in the same process. Isolate a temporary home. Verify all hashes before and after. Keep OS event delivery, display refresh and spoken review as separate measurements.

Report the first import and first ready image separately. For both 760 × 590 and 1170 × 800 pt require 419 correct Down transitions. Time the key through the first submitted state, and separately through submission of the selected image. Preserve the reference and the last result, inspect at a fixed detector position, toggle Space twice every twentieth row, cut to 60 s lights, undo and repeat. Require exact flags and counts, including all 15 calibration frames. For ordinary interactions and repaints require nearest-rank p95 ≤100 ms. Apply the same target to useful preview arrival and record any miss explicitly. Report the first import separately even if it is slow.

Pause, resume and cancel during calibrated registration. Retry while the previous reply is pending, verify the one failed light by original row, exclude it explicitly and finish a 352-light similarity mean. Use the same signed samples and exact digest as the earlier CLI. Require no late adoption, pause and cancel acknowledgement and stale-worker drain within 500 ms. Include any overrun in the evidence. Keep the separate high-resolution checks and the remaining physical work open.

### Foreground results · 29 December 2026

`python3 tests/full_night.py RAW OUT --trials 2` uses a fresh directory, a copy of the tested Blood source and the stock UI and worker implementations. The two pairs alternate compact-first and default-first on the same Apple silicon Mac. All four passed. The first pair used a compact window first. The table gives the worse of each size’s two nearest-rank p95 measurements in ms. Peak RSS and single actions are maxima across the two trials.

| Size in pt | Select | New photo | Space | Stack paint | Registration interval | Pause | Cancel | Old job idle | Peak RSS bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 760 × 590 | 2.962 | 48.426 | 3.000 | 1.502 | 21.552 | 1.776 | 2.863 | 12.988 | 160,432,128 |
| 1170 × 800 | 4.976 | 51.489 | 5.129 | 2.455 | 22.181 | 2.182 | 5.603 | 13.819 | 174,538,752 |

The import took 15.659–22.405 ms and the first image 39.342–43.042 ms after import. There were 419 transitions, 42 inclusion changes and three duration actions per run. Longest single navigation 25.790 ms, preview 89.055 ms and stack repaint 46.301 ms. Registration intervals are between changing progress labels, including scheduling, input and rendering. There were 536 or 537 intervals per run. The review took 18.897–19.263 s. Stacking including pause, cancellation, retry, the bad frame and the corrected run took 22.526–23.131 s. The first error after retry was frame 230. Final FITS SHA-256 `d84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e` in every run.

The local editor built over the same grouping change passed desktop Chrome and phone WebKit emulation with all 420 inputs, the same explicitly excluded row, both exact reports and a fresh reopen matching the same digest. Calibrated-report cancellation was 69.07 and 40.73 ms. Integration cancellation was 64.22 and 39.80 ms. Retry took 33.734 and 27.934 s. These are one run each. No physical input or measurement of monitor presentation is implied.

## BM-031 · HAT-P-32b candidate inventory

On 29 December 2026 select **both** [ExoWorlds Spies](https://www.exoworldsspies.com/en/observers/) entries for 5 October 2017 at Holomon. Public links for the [Atik 4000](https://www.dropbox.com/sh/xycpfdxqw0e4kur/AABfhIRmbUMZD8qZITT1esVNa?dl=1) and [Atik 11000](https://www.dropbox.com/sh/j6wmxpypds43dcw/AACucqMTmXIBjLbhVGuJ1y6oa?dl=1) describe separate instruments. This is one observing night, separate from the HAT-P-16 development data. They are simultaneous views of the same sky. Record both. No selection using measured accuracy, taking subsets of a failed run or combining the sensors.

First inspect headers only using `python3 tests/flip_archive.py ARCHIVE.zip NEW_RECEIPT.json`. Require independent digests for every exposure, chronological UTC from the original clock cards and preserved header omissions. Require a frozen inventory digest before extracting to new private storage, using `python3 tests/flip_archive.py ARCHIVE.zip NEW_DIRECTORY --extract-with-digest SHA256`. The [archive tests](../tests/flip_archive_controls.py) cover midnight, colliding names, traversal, duplicate timestamps, a wrong digest and an existing destination. The WASP-11 archive reproduces the previous 333-file receipt byte for byte.

Use the [reserved field protocol](#reserved-field-protocol--locked-before-pixel-inspection) for the next screen. Retain all chronological lights and both successful and unsuccessful reports. A target with no verified reversal cannot prove flip geometry. Use independent high-pass orientation confidence and masked reference and target measurements. Do not treat sky coordinates, filenames or a published filter label as substitute for missing detector headers. Carry any duration or calibration mismatches into a separate strict-group rejection control. Stop if both cameras miss the existing coverage requirements. Preserve all earlier evidence.

### BM-031 · Inventory and measurement lock

Both ZIPs contained FITS files only. No target, filter, gain or pier-side confirmation from the headers. Every light is 60 s. Each camera also has five biases, five 60 s darks and five flats.

| Camera | ZIP SHA-256 | Inventory SHA-256 | Detector and UTC on 5–6 October |
| --- | --- | --- | --- |
| 4000 | `974bc9ab7a2baf05690ee5f7cf5c956ae9d59f5612d5139bc50f9706cdb090fa` | `5972d639081e22f220570baac1a59895b2d74ddfebae3701d4a6791c3cbac405` | 368 lights, 1024 × 890, 19:42:18 to 02:23:51, 14 s flats |
| 11000 | `9079675507e5c35baf2dedcced28a8fe7437d83156cdac6af134a3c06f871237` | `2e8e6d85e7f4243eac112aecd2a2fcbed922709ef373da80fd4c01f1e9297079` | 311 lights, 1532 × 648, 19:49:45 to 02:23:45, 17 s flats |

**Before reading pixels.** Freeze CLI `ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c`. Use `python3 tests/hat32.py hat4000 ZIP RECEIPT` and repeat with `hat11000`. Measure the first light, both sides of the largest gap and the last light only in this initial diagnostic. Use [the same orientation and isolated-star tests](../tests/reserved.py) in the full report on every raw light. The diagnostic cannot establish a pass or a speed comparison. For each camera run `python3 tests/reserved.py CLI CAMERA RAW NEW_GATE` and `python3 tests/reserved_siril.py SIRIL CAMERA RAW NEW_GATE NEW_COMPARISON`.

- The 4000 origin is (482, 528) in all 383 headers. Require strict rejection, then an explicitly assigned arithmetic check of the first, middle and last light to one rounding step. For quality use manual median masters, no change of signal scale, similarity with linear interpolation and the first reference. Require complete frames and common-support checks before measuring. Use [the original quality method](#matched-registration-across-a-meridian-flip), ≥12 isolated stars and ≥200 empty apertures. Keep the 64-pixel tile size, using the largest rectangle of complete tiles inside all registered supports on this smaller sensor. Retain the 1% flux, 2% width and paired SNR limits.
- On the 11000 the first 183 lights start at (1176, 320), the final 128 lights and calibration frames at (1308, 696). Both strict and explicit calibration of the mixed windows must refuse without writing. Retain the full raw comparison. No extrapolation across different detector regions and no fabricated full-night calibration.

### BM-031 · Both preliminary checks fail star coverage

`92ea8c1`, job 10144. The four-frame check used the original raw images. Coefficients below are direct / reversed correlations. Both archives contain a reversal across the gap. This does not establish accuracy on either sequence.

| Archive | Last before gap | First after gap | Last frame | Withheld reference stars / corners |
| --- | --- | --- | --- | --- |
| 4000 | 229, 0.73250 / 0.10367 | 230, 0.11346 / 0.49135 | 368, 0.10219 / 0.51325 | 0 / 0 |
| 11000 | 183, 0.76915 / 0.24257 | 184, 0.22044 / 0.62263 | 311, 0.22556 / 0.61548 | 5 / 1 |

The first light fixes the reference on each camera. Neither reaches eight independent reference stars, regardless of how the remaining lights register. The 11000 had 2, 2 and 1 independent associations at these three times, none at corners. Keep both failed controls. Per the inventory stopping rule, no stars were added by changing thresholds and no full quality or timing claim is possible. The full raw scripts remain available for reproducing the remaining diagnostics.

On the first, middle and last 11000 lights plus all 15 calibration frames the CLI returned status 1 for both Night and explicit median masters (job 10150). It correctly indicated a detector mismatch and left no FITS or partial output in either case. The four-frame check does not verify calibration on the 4000. Keep BM-031 open for a denser independent turn. Keep the WASP-11 failures on record.

## BM-031 · TrES-1b archive lock

One separate field for the unresolved independent flip, [TrES-1b, 10 July 2016, Holomon](https://www.exoworldsspies.com/en/observers/). Select the complete [R-band archive](https://www.dropbox.com/sh/w5km66qxxpr9una/AACnwVPrm-Ob1gof7HBM9cGka?dl=1) before access. The label is from the provider. Determine the instrument, clock, duration, calibration groups and any missing metadata directly from the original FITS. Preserve the WASP-11 and HAT-P-32b issues.

Use [the same bounded reader](../tests/flip_archive.py) to hash the ZIP, enumerate and verify every exposure, with no numerical image analysis. Freeze the inventory before extracting or measuring pixels. Require one detector window in all lights for a whole-night comparison. Keep incompatible masters in refusal tests. Require strict matching to refuse missing group information. For explicitly compatible assignments, compare the first, middle and last mean to one float32 rounding step. Keep uncorrected reports separate.

Use Blood Moon CLI `ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c` and Siril 1.4.6 `7187d3d2be83fac24528c06591c305b96a6aa0e53b1834f9ba3e27a1bc2666c4`. First run the [four-exposure diagnostic](../tests/hat32.py) using the first, each side of the largest gap and the last light. Keep the existing every-third isolated reference and require eight withheld stars. Stop if that count fails. Retain the independent high-pass orientation confidence and verify an actual reversal. Do not select frames by measured accuracy or remove uncertain frames.

If viable, use every chronological light and the [reserved field protocol](#reserved-field-protocol--locked-before-pixel-inspection) with the actual light exposure time. Require the same 80% target and 50% corner coverage, ≥1,000 pairs, guide separation, orientation decisions, ≤0.5 px RMS and all original error reporting. Complete the [Siril comparison](#matched-registration-across-a-meridian-flip) and check 12 isolated stars, 200 blank apertures, 1% flux, 2% width and paired SNR on the common support as above. If the inventory or measurements fail, preserve the gap and stop on this field.

### TrES-1b header inventory

Jobs 11974, 11976, 11998, 11999 and 12002. ZIP `aad4566b7289543f7c5cb82460e6a5dc90228503e3a6055b9ffbae7f98d3cda1`, canonical inventory `f65afd3f8eab5793f99cff580d8c80733d39da0a9f8af9f7194b3bd90de14df8`. All 139 FITS verified against the ZIP and original UTC order. Header-only reads first reported a length warning on a 17,280-byte prefix. Rechecked each entire member. Original detector ArtemisHSC, 1023 × 1023, 2 × 2, (0,0) origin, −20 °C setting. No embedded digests. Empty object and flip status. No filter, gain or pier side. Keep the 112 lights of 120 s, ten biases, six 120 s darks and eleven 6 s flats. Lights span 19:38:45 to 23:35:15 UTC. Largest gap 130 s before light 65.

Before measuring pixels use `python3 -B tests/hat32.py tres1 ARCHIVE.zip INVENTORY.json`. Inspect 1, 64, 65 and 112 on the original integer detector grid. A successful screen requires at least eight independent reference stars. Require a verified turn in the full orientation series. The [same evaluation](../tests/reserved.py) keeps all light indices and every matched manual master. No change to star selection or fit thresholds.

### TrES-1b decision

Jobs 12004 and 12189 at `cb8e5f7`. The first light had 25 withheld stars, nine in corners. Across the longest gap, 64 and 65 had seven and eight independent positions with two and three corner pairs. Both and the last exposure were upright. [All 111 later lights](tres1-orientation.json) compared to the first were upright, none reversed or uncertain. The minimum direct correlation was 0.652525, maximum reversed 0.104792 and smallest direct lead 0.560222. The required reversal assertion failed. Although the observation spanned the predicted meridian, the detector retained the same orientation. Stop at this failed eligibility check. There is no matched flip, calibrated quality claim or comparison from this field.

## BM-031 · WASP-21b archive lock

One final bounded orientation check in the [ExoWorlds public observations](https://www.exoworldsspies.com/en/observers/). Select [Holomon WASP-21b, 29 August 2016, R](https://www.dropbox.com/sh/es5p0cb6em4xjiu/AAAllipbeTH-fzUNGo8R6s6wa?dl=1) before opening the archive. Jobs 12091 and 12093 compared public date labels to transit centers from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) `pscomppars` using the published period and transit epoch. This candidate puts the predicted center near the meridian (roughly 23:03 and 23:02 UTC assuming 23.5° E). No barycentric time correction or mount inference. Use only a measured reversal.

Apply the same [TrES-1b procedure](#bm-031--tres-1b-archive-lock), executables and limits. First inventory every member and commit that inventory hash. Inspect the first light, the two adjacent to the largest gap and the last using the same raw independent screen. Stop for an inconsistent window, fewer than eight reference controls, no reversal or any other eligibility failure. If eligible, use the whole chronological sequence, keep all refusals and require the complete calibrated checks, coverage and Siril comparison above. Preserve all earlier failures. No further search in this archive after this check.
