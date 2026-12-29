# An H-alpha night on NGC 1365

This work makes use of observations from the Las Cumbres Observatory global telescope network. The data came from the [Las Cumbres Observatory archive](https://lco.global/documentation/data/archive/) for scientific verification. See the [use conditions and acknowledgments](https://lco.global/observatory/acknowledgments/). The 0.4 m network upgrade was supported by the Gordon and Betty Moore Foundation. The instrument was the [QHY600 on the DeltaRho system](https://lco.global/observatory/instruments/qhy600-delta-rho-350/) at Cerro Tololo, Chile, telescope 0m4-76 and camera sq34. This repository distributes the test procedure and [public metadata and checksums](lco-night.json). Obtain the exposures from the observatory. Check the observatory's terms before any other use.

## Before opening the validation set

Use the UTC noon boundary to match frames on 5–6 December 2026. Verify all 111 original SHA-256 digests before and after each run. Keep the 2400 × 2400 readouts separate. Require all 49 of them to fail against two 9600 × 6422 lights with a dimension error and no output. Use the same geometry for every full-size input. Require exact agreement on integer samples, at most one float32 rounding step on the calibrated mean, identical checkpoint replay and an independently readable FITS file. The validation script additionally requires zero unequal output samples.

The 17 lights are 300-second H-alpha exposures from 01:01:19 to 06:37:00 UTC. Keep ranks 5 through 13 by start time out of tuning. The other eight lights form the development set. The two sets share 30 bias frames, ten 300-second darks and five H-alpha sky flats. The first and last flat start times were 23:32:44 and 23:33:46 the previous evening. The dark and bias series span midnight. The files specify 1 × 1 binning, gain 0.77 and a 5 °C detector set point. The measured detector temperature can differ. The validation set holds out lights from the same night. A separate night remains necessary for generalization.

The initial program refused the compressed input. After decoding it failed to recognize the role and camera headers. Once grouping worked, an untrimmed calibration correctly failed on a nonpositive flat divisor. With flat 100496399 and bias 100519640 there were 220,709 nonpositive differences. Applying only `TRIMSEC` still left 57,995. The first 24 stored columns were at the bias level. Before measuring the withheld lights, fix the crop at `trimsec=24,0,0,0` for this set. This applies `[1:9576,35:6422]` followed by 24 extra columns on the left. The result is a 9552 × 6388 grid, equivalent to NumPy `[34:,24:9576]`. Do not copy this crop to another camera without inspecting its border.

## Reproduce

Use the local Mac CLI, Python with Astropy and NumPy, and new directories outside the source tree. The first trial used Python 3.12.8, Astropy 8.0.3 and NumPy 2.5.5. The public manifest SHA-256 is `fc8c1b381755d2fed365eb9113dc0af1048c4a5252e10c5cddaa09bccb96b00f`. Downloads are opt-in. The test fetches anonymous, original archive files and checks them against that manifest. Allow at least 80 GiB of free space if retaining both trials and the Siril workspace. Do not pass an existing image collection as an output directory.

```sh
make mac-test web-test
cli="$PWD/build/BloodMoon.app/Contents/MacOS/bloodmoon"
lab=$(mktemp -d)
python3 tests/rice.py "$cli"
python3 tests/lco.py "$cli" "$lab/raw" "$lab/development" --fetch --checkpoint
python3 tests/lco.py "$cli" "$lab/raw" "$lab/validation" --split validation --checkpoint
python3 tests/lco_siril.py "$SIRIL_CLI" "$lab/raw" "$lab/siril" --blood-output "$lab/development"
```

Set `SIRIL_CLI` to the absolute path of the Siril command-line executable. Use `--verify-only` with existing results to repeat the independent checks. The scripts use macOS `/usr/bin/time -l` for peak resident bytes and a monotonic wall clock. Timings exclude download and independent comparison. The first development run passed its checkpoint option before the master option and stopped. The harness now puts `--masters=median:median:median:night` first. The trimmed inputs were reused after this correction.

## Detector-grid results

Astropy independently decoded each original. Compare every retained sample against the crop. Compute per-pixel medians of raw bias, dark and flat separately, subtract the bias from the median flat and divide by its field mean. Subtract the raw dark from each light without removing bias again, divide by the normalized flat, then average the corrected lights in float64 and store as float32. Every corrected median flat value was positive. The minimum was 10,339 ADU and the field mean was 14,761.229688 ADU.

| Measurement | Eight development lights | Nine withheld lights |
| --- | ---: | ---: |
| Retained input samples, all exact | 3,233,963,328 | 3,294,981,504 |
| Master samples, all exact | 61,018,176 | 61,018,176 |
| Negative master samples retained | 1,099,152 | 1,300,012 |
| Light samples ≥60,000 ADU | 3,497 | 3,827 |
| Trim time / peak bytes | 43.704 s / 1,143,472,128 | 45.139 s / 1,143,455,744 |
| Trim storage, bytes | 12,936,087,360 | 13,180,164,480 |
| Calibration with checkpoint / peak bytes | 127.914 s / 524,304,384 | 140.122 s / 532,840,448 |
| Replay / peak bytes | 62.734 s / 515,473,408 | 71.229 s / 526,155,776 |
| CLI reopen | 0.263 s | 0.259 s |

Each output matched its replay byte for byte. The development SHA-256 was `4a578c04cd3492f63b246efa96ea6b62f3f81bfc128864a0ca072d3f346d1118`. The withheld result was `8b9fd9b8c6970d87a6806f9d183d4050542e1c3b5cdec6b4cb05bd183b1334cb`. All 111 input digests matched after each trial. The controls failed as required. There were 4,040 high dark samples and five high flat samples at the same 60,000 ADU threshold. That threshold flags bright sites for inspection. It does not characterize sensor linearity.

## Siril 1.4.6 comparison

Run the [script](../tests/lco_siril.py) on the same Apple silicon Mac. It prepares isolated copies, requests 32-bit processing on one CPU thread, runs `convert`, `seqcrop`, median masters, calibration and an unnormalized mean with no rejection. See [Siril commands](https://siril.readthedocs.io/en/stable/Commands.html). A preliminary `seqcrop` with Y equal to 34 picked the wrong rows. Y equal to zero selects exactly the common stored region on these inputs. All 3,233,963,328 retained integer samples agreed independently. Siril used 52.747 s, 5,918,982,144 peak bytes and 10,618,683,423 work bytes excluding input links. Blood Moon used two processing commands, 43.704 s for trim plus 128.881 s for calibration without a checkpoint. Calibration alone used 522,960,896 peak bytes. The two paths have different temporary formats. Other tasks were active. These are exploratory single runs.

Siril's final image contained no negative values and 1,109,026 exact zeros. The arithmetic mean of its own eight calibrated exposures had 1,106,231 negative values. Omitting zeros from the denominator and clipping a negative mean to zero reproduced its final image to within 0.000488 ADU. This observation describes these files. It does not establish a general implementation rule.

Converting Siril samples to ADU by multiplying by 65,535, the absolute final difference from Blood Moon had median 0.568459, p95 1.669038 and maximum 17,688.143 ADU. To isolate scale, sample every eighteenth row and column, require a Blood Moon result above 50 ADU and eight nonzero calibrated Siril inputs. The 242 qualifying positions gave a median ratio of 1.08869294. After dividing by this ratio, final p95 was 0.990374 ADU. With the signed per-light mean, rescaled p95 was 0.0000191 ADU. All 492 signed-mean discrepancies above 0.01 ADU had at least one Siril input exactly at unity. The maximum was 1,679.331 ADU. Retain the unadjusted comparison. Do not use this fitted scale to calibrate another field.

These are unregistered detector means. They are unsuitable for comparing stellar profiles or inferring calibrated flux, color or sky uniformity. Mask hot and saturated sites and register the sky before an end-to-end comparison. Repeat on another night with independent standards, at least five matched trials, measured actions, memory, storage and responsiveness.

## All 17 lights

Use the same procedure with a fresh destination and `--split combined` on both commands. This is a follow-up after the two trials above. The comparison includes the same calibration exposures and has no additional holdout.

```sh
python3 tests/lco.py "$cli" "$lab/raw" "$lab/all" --split combined --checkpoint
python3 tests/lco_siril.py "$SIRIL_CLI" "$lab/raw" "$lab/siril-all" --split combined --blood-output "$lab/all"
```

Both programs preserved all 3,783,126,912 input samples in the matched crop. All 111 original digests were unchanged. Blood Moon rejected the 49 smaller frames. The 61,018,176 output values agreed exactly with NumPy, including 726,434 negative values. The hash of both the initial result and checkpoint replay was `25f4f6fcfa353d238076ff06458a3cecbfd3667893354609c59c3405f6ce2ff2`. Before calibration, 7,324 light, 4,040 dark and five flat samples reached 60,000 ADU. This threshold flags bright sites for inspection. It does not imply a known detector full well.

| Single pass | Elapsed | Peak resident bytes | Storage measured |
| --- | ---: | ---: | ---: |
| Blood Moon batch trim | 52.162 s | 1,143,455,744 | 15,132,781,440 bytes of crops |
| Blood Moon strict calibration with checkpoint | 134.301 s | 522,371,072 | Additional checkpoint and master |
| Blood Moon replay | 66.665 s | 520,454,144 | Separate replay output |
| Siril 1.4.6 script | 59.328 s | 10,068,279,296 | 13,914,075,519 work bytes excluding symlinks |

Replaying a finished job still builds the calibration masters. Improve that latency without skipping source verification. Siril finished the complete script sooner in this run. Blood Moon's largest process used less memory. Background work, differing temporary formats and checkpoint overhead prevent a general comparison from these single runs.

Siril stored 728,421 zeros and no negative samples. Its calibrated exposures gave a signed mean with 727,940 negative samples. The raw absolute difference from Blood Moon had median 0.571616 ADU, p95 1.344721 ADU and maximum 24,926.315 ADU. The same scale diagnostic as above on 261 sites gave 1.08869293. After removing that scale the final p95 was 0.708782 ADU. The signed per-light mean then gave a p95 of 0.0000179 ADU, with 987 errors over 0.01 ADU. All 987 included a Siril input at unity. The zero-omitting, clipped model matched the Siril result within 0.000403 ADU.

## Browser controls

Run `node tests/compressed.cjs "$lab/raw"` with Playwright, Chrome and WebKit installed. Append `https://bloodmoonastro.com` for the deployed editor. The script verifies the two 2400 × 2400 bias hashes, relies on the default preview stretch and exports the first input as float32 FITS. An incomplete file and full-size light 100512263 must fail with the original preview intact. Reopen, select the two biases and verify their inferred roles. For the arithmetic test only, set each as an integration input, turn alignment off and export their mean. The native CLI and NumPy agreed on every sample for both outputs. Chrome 1440 × 900 and WebKit 390 × 844 phone emulation matched the CLI file digests. The 61.65 MP originals exceed the 12 MP per-frame web limit.

## Background reading on the Mac

A 9,600 × 6,422 frame used to hold the event loop for almost a second. If Down and Space arrived together, Space could exclude the previous row. The Mac now resolves those keys against the latest selection. One background reader handles the selected preview, visible thumbnails and quality scan in that order. Additional key events replace the desired position. The window owns every texture and checks the requested path, sequence index, selection or scan position, and outstanding changes before accepting a reply.

Run `python3 tests/reader.py /path/to/inputs --baseline /path/to/build-43-checkout --trials 2` on Apple silicon. The paths in the input directory are LCO frame IDs followed by `.fits.fz`. The runner verifies the eight development checksums before and after each series. It builds both probes with the pinned compiler and uses the real window host in headless mode, with Metal rendering. No foreground events or physical keyboard timing are measured.

In the compact window the earlier code reached 784.628 ms per selected preview, 714.363 ms per thumbnail and 706.492 ms per scan step in one run. The first asynchronous implementation took 1.535–1.590 seconds to display a selected image after four quick Down presses. Pause acknowledged within 4 ms in a separate trial but the background scan continued for 726.203 ms. The current reader checks for cancellation between batches of 64 compressed rows in a single buffer. It validates all descriptors before decoding. A regression also exercises removing and readding a path before the next redraw.

Two trials per size on the same Mac yielded the following observations. Each run checked 22 paint turns, four rapid navigation turns with two Space toggles each, one pause, a resumed scan, a missing frame and removal of that frame. Time includes rendering. Values in the first two columns are the larger of the two per-run p95 readings. For four navigation turns this is the maximum.

| Window | Paint | Navigation | Pause acknowledgement | Reader idle after pause | Selected photo after rapid keys | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 760 × 590 | 4.864 ms | 3.370 ms | ≤3.532 ms | ≤8.495 ms | 867–911 ms | 401,063,936 B |
| 1170 × 800 | 5.188 ms | 3.670 ms | ≤4.625 ms | ≤9.648 ms | 848–861 ms | 425,082,880 B |

Require p95 interaction within 100 ms and both pause acknowledgement and reader idle within 500 ms in this exercise. All four quality measurements on all eight exposures must agree exactly with the synchronous build. The serialized rows had SHA-256 `bd6c85bd56a79488338c51e89570422068f0efc7fb4c89352260fa34b53e3a2b` across the five runs. The selected frame, reference and last good image survived navigation and errors.

File system reads, other codecs, statistics and vector fitting can still take time to finish. A large file may take longer than a second to appear. Test full-night culling, registration, memory pressure and physical input separately. The fixed-frame headless CLI renders use the synchronous delivery path. The probe explicitly runs the asynchronous path.

## Cancel during registration

The first two development lights each have 61,651,200 samples. In the compact offscreen scene a synchronous first registration turn took 531.551 ms and Escape after the second turn took 872.679 ms including that turn. A repeat with 0504a2d reached 576.242 and 950.683 ms. The probe schedules the key immediately after an occupied turn to measure delay for input arriving at its start. It uses the Mac scene and keyboard handlers. It does not measure physical key or display latency.

The interactive app now hands one stack at a time to a Blood worker. A paused result stays private until resumed. Escape withdraws the pending result, and a retry waits for the canceled reply before reusing a checkpoint. Registration reads check for cancellation every 64 Rice rows or 262,144 ordinary FITS samples. The main thread rechecks paths, sequence indices, lengths and timestamps before adoption. The CLI remains synchronous. An initial worker-only trial acknowledged Escape within 9.814 ms yet took 849.148 ms to stop. Require both within 500 ms and p95 repaint time within 100 ms. The separate background preview reader was active but idle.

Use `python3 tests/stack_latency.py RAW --cli CLI --trials 3 --baseline PREVIOUS_TREE`. Supply a pre-worker checkout for comparison. The new probe presses P after at least 16 ms of the second registration and Escape after 32 ms, then immediately retries. Across three alternating runs per size, maximums of the per-run measurements were as follows.

| Window | Repaint p95 | Slowest turn | Pause | Escape | Worker idle | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 760 × 590 | 2.020 ms | 51.106 ms | 3.014 ms | 9.021 ms | 13.982 ms | 707,608,576 B |
| 1170 × 800 | 3.106 ms | 54.381 ms | 2.496 ms | 9.928 ms | 14.888 ms | 712,474,624 B |

All six retries kept the prior pixels, pin and detail position through cancellation and matched `bloodmoon stack mean OUTPUT --align FIRST SECOND` byte for byte, SHA-256 `da6c119cf46bb6f0ad52fa496aa691bb2ab5ce561965caea42af5d0c4b0e3a57`. Total time through the second result ranged from 4.014 to 4.154 s. The runs shared the Mac with other local tests. These interruptions fall in decompression. Whole-file system calls, centroid searches, debayering and other registration modes need separate interruption trials.

## Interrupt a superseded frame · 29 December 2026

On the Apple silicon development Mac, local changes over `6361765a`. Start from the eight verified development lights, keep the originals read-only and use separate checkouts. Build each CLI with Blood 0.0.25. The previous CLI was built at `7eebccd6`, with the same application sources as `6361765a`. The benchmark scripts require Astropy and NumPy.

```sh
python3 tests/reader_interrupt.py "$lco" --baseline "$previous"
python3 tests/quality_budget.py "$lco" "$holomon" "$old_cli" "$new_cli"
python3 tests/reader.py "$lco" --baseline "$synchronous" --trials 2
python3 tests/rice.py "$new_cli"
```

The last two commands repeat the earlier offscreen exercise and the independent Rice interchange test. Use the same synchronous baseline as above. The first command makes a float FITS from the first development light with Astropy, warms a native worker and interrupts both preview and quality work 40, 125 and 190 ms after enqueue, five times each. Require 30 empty cancelled replies, p95 from stop to idle within 100 ms, worst within 500 ms and lower p95. Each retry must return exactly the same metrics, image, thumbnail, flat checks and observation fields. Both binaries must produce identical metrics. These intervals exclude file selection and screen updates.

| Worker | Nonempty replies after stop | p95 ms | Maximum ms |
| --- | ---: | ---: | ---: |
| Previous | 10 of 30 | 101.352 | 109.922 |
| Updated | 0 of 30 | 0.389 | 0.396 |

The previous UI discarded late replies. The cost was waiting for obsolete work to finish. A compressed image named `.fits` also used to finish even after the caller requested interruption. It now stops just like `.fits.fz`. Reject an overlapping descriptor at row 64, missing final padding, a short header and a nonfinite sample. The SER regression selects the second frame of a file with an uppercase suffix. Cursor changes and rapid pause and resume between paints must leave the restarted scan in charge.

The original eight compressed lights retained the exact quality digest `bd6c85bd56a79488338c51e89570422068f0efc7fb4c89352260fa34b53e3a2b` across both window sizes. Over two runs per size, maximum p95 paint was 5.221 ms, maximum navigation 5.236 ms, pause acknowledgement 4.709 ms and reader idle 9.541 ms. A selected photo took 817.759–836.061 ms after rapid keys. File I/O, other codecs, fine registration and final preview construction may still delay a new photo.

### Count all peaks with bounded ranking memory

A first attempt slowed one entire [Holomon night](holomon.md) from 3.511 to 4.007 s and the 61 MP sample from 0.262 to 0.299 s. Timing header decode and statistics separately isolated per-sample histogram work. Inline the bin calculation and retain both passes in the original order. Require byte-identical quality reports, exact candidate counts including 750,000 tied impulses, preservation of earlier ties across replacements and lower peak RSS on the dense pair.

Five alternating pairs per case after one warm-up per executable. Each sample starts a new process. Wall times are median and range in seconds. RSS is median peak bytes from `/usr/bin/time -l`.

| Inputs | Previous wall s | Updated wall s | Previous RSS | Updated RSS |
| --- | ---: | ---: | ---: | ---: |
| Two synthetic 12 MP fields, tied and varied | 0.157 (0.155–0.158) | 0.103 (0.102–0.106) | 125,648,896 | 102,481,920 |
| Plain 61 MP field | 0.268 (0.263–0.278) | 0.262 (0.260–0.269) | 501,137,408 | 499,679,232 |
| 420 original Holomon files | 3.545 (3.474–3.632) | 3.555 (3.461–3.690) | 19,791,872 | 20,299,776 |

All CSV bytes agreed. On the full night the median rose 10 ms and peak RSS rose about 0.5 MB. Timing ranges overlap. The repeatable gains here are reduced cancellation delay and bounded memory for dense candidate lists. A whole FITS snapshot and decoded image are still resident for review.

## Public bias pair after camera-mode preservation

On the frozen local `3b87909c` web build the old whole-file digest for the mean of 100492869 and 100492871 failed. Separate Astropy decoding and NumPy float64 averaging followed by a single cast to big-endian float32 reproduced every one of the 5,760,000 samples, SHA-256 `cdc7844558ae5e3f714a2a0a439a6cf0bbcc01618af38b6925a780e9ae6ca36b`.

A prior CLI reproduced `2d2b4e47c3a332fc30ab8b86a708a7f535e39c7f1ef8c9d5b95d3004ce8ff6ca`. Both a pre-solver CLI and the frozen CLI produced `4690ea26501b347941b3ade8c66cd6698d6b1c479757a24312ca43de27b8fb96`. The only difference is the shared `CONFMODE` card at byte 400. [Both browser tests](../tests/compressed.cjs) now require that exact 80-byte card in each source and the output, the original pixel digest, the earlier digest after removing only the one card and restoring header padding, and the complete current digest. Both engines passed uncompressed export, rejection, reopen and mean.
