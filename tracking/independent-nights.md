# Two independent camera nights

## Before downloading images

We acknowledge observations from the Las Cumbres Observatory global telescope network and the Gordon and Betty Moore Foundation's support for the 0.4 m upgrade. Obtain the public raw files directly from the [science archive](https://lco.global/documentation/data/archive/). Follow the [observatory terms](https://lco.global/observatory/acknowledgments/) and use the [FITS definitions](https://lco.global/documentation/data/fits-headers/). This repository carries acquisition metadata and checksums only.

The two manifests were frozen after searching public metadata, before opening their pixels. Both use RLEVEL 0, UTC times and the archive's observing day. Include all EXPOSE, SKYFLAT, BIAS and DARK records for that camera and day. Each row gives archive ID, DATE_OBS, OBSTYPE, EXPTIME, FILTER, use and the archive version checksum. Alternate target lights in time order within each filter, starting with development. Use only the development set while implementing. Reserve even-numbered exposures for a single frozen evaluation. Hash each original with SHA-256 and verify the provider's checksum. Record missing exposures and failed checks as such.

| Site and public plan | Target | Lights | Split | Calibration candidates and controls |
| --- | --- | ---: | --- | --- |
| [Sutherland](sutherland-plan.json), sq39, 11 March 2026 | WISE J151344.9-591600, zs | 46 × 300 s | 23 + 23, each 6 before and 17 after midnight | 89 candidates, 75 controls |
| [Cerro Tololo](m83-plan.json), sq43, 23 May 2026 | M83 | 18 each in B, V and rp at 300 s, 17 H-alpha at 600 s | 36 + 35, each filter brackets midnight | 114 candidates, 41 controls |

Plan SHA-256 in table order is `93731c79c1ae112c9a73f7f8a0c1b7d35519b25149723135cd53335011789175` and `a8413d1d17283085f1bd335accd9275455242f3877cc6d7f49e74f975ae92eaf`.

## Failure cases and acceptance

- Match by actual UTC timestamp, including the noon boundary. Some M83 morning calibrations start after 12 UTC. Count them separately even when DAY_OBS agrees. Match dimensions, origin, detector, gain, binning, set temperature, actual duration, target and filter according to role. Labels come from independent header inspection. Require zero false inclusions and exclusions. Reject subframes on the wrong grid, other bands, a missing group and the 300 s darks for 600 s lights. Do not repair original headers.
- Require a complete target sequence with matched bias, dark and flat masters on an independent camera. Use medians, bias-correct the flat and divide by its float64 mean. Subtract the matched dark and divide by the normalized flat. Preserve negatives. If overscan prevents a valid flat, establish the common science region independently on development data, document it and use exactly that region throughout validation. No trimming based on the held-out results.
- Independently check the integer samples, header cards and calibrated pixels with Astropy and NumPy. Require exact integer values, at most one float32 rounding step after calibration and identical completed, interrupted and replayed masters. Fail safely on changed input and on invalid flats. Verify restored selection, pin, quality flags, result, export and reopen on the CLI and both Mac sizes. Measure p95 interaction ≤100 ms and maximum cancel acknowledgement ≤500 ms. Record actual browser admission limits.
- Keep registration and calibrated color separate. Require the [field, photometry, uncertainty and comparison gates](verification.md) on independent positions and data. A successful detector-space reduction alone cannot satisfy them.

## Sutherland development protocol · 29 December 2026

Header survey of all 187 non-validation originals on `d78d95ab`. The [observatory camera page](https://lco.global/observatory/instruments/qhy600-delta-rho-350/) documents full-frame and central 30 arcminute modes. The observed `CONFMODE` distinguishes `central30x30` from `full_frame`. Both carry `CCDSEC=[1:9600,1:6422]` with unknown `DETSEC` and `ROI`. The central 2400 × 2400 frames have matching DATASEC and TRIMSEC over the entire input. Use that grid without clipping or resampling. Do not infer the physical offset of an arbitrary crop from a header that reports the entire detector. Never substitute a full-frame master. Use actual timestamps and the noon UTC split. All 187 are in the 11 March group.

| Selection | Include | Exclude |
| --- | --- | --- |
| Science | 23 development lights of 300 s in zs spanning midnight. Hold 23 other lights sealed. | 8 autofocus, 1 ET Ori and 1 Orion Nebula exposure |
| Matched central masters | 34 biases, 10 darks of 300 s and 5 zs flats | 30 other-band central flats |
| Full detector | None | 30 biases, 10 darks and 35 flats |

Before evaluating the held-out lights, record the exact input hashes and independently classify the development set. Test a synthetic same-size mode conflict, missing and duplicate mode cards, wrong master time and damaged flat. Pass only with zero wrong selections, no publication on failure and the same result after correcting the selection. Compare the 72-input development run, 72-input reserved run and 95-input combined run separately. Use the arithmetic mean of calibrated lights in detector space. Confirm every decoded integer sample against CFITSIO through Astropy, compare the normalized results to a float64 accumulator with the stated float32 gate, and count negative and saturated samples. Record physical versus emulated interactions separately.

The 49 calibration files make this a second test of turn time, restart storage and per-group memory. Keep the existing 100 ms p95 and 500 ms maximum response limits. Do not carry timing claims from the smaller Holomon frames. First test the original compressed layout. If a reader limit prevents this, record it before changing the implementation. Keep the [full release criteria](verification.md) open.

## Additional readout check before evaluating any held-out image

The initial development run failed before opening its first light. All 23 development science frames in the 2400 × 2400 window use lossless integer Rice compression with ZBITPIX 32, BYTEPIX 4 and BZERO 32768. The other 89 central-window files use 16-bit Rice. The shared reader must handle signed, offset, scaled and wrapped rows, partial range reads and both supported block sizes. Verify exact physical detector integers on the original camera files. Reject unsupported layouts, corrupt or reserved Rice codes and any physical integer on the new 32-bit path that cannot be represented in the float32 workspace. Preserve original headers, including the read count.

The first development light reached 327,670 ADU. Its `NSUBREAD=5`, `SUBREAD=T` and 300,000 ADU saturation threshold are consistent with a sum of five integrations. The 300 s darks are single reads. The [observatory data model](https://github.com/LCOGT/banzai/blob/main/banzai/data.py) uses NSUBREAD. The [bias stage](https://github.com/LCOGT/banzai/blob/main/banzai/bias.py) accounts for each read. [Dark signal](https://github.com/LCOGT/banzai/blob/main/banzai/dark.py) scales with total exposure after bias removal. The [observatory calibration settings](https://github.com/LCOGT/banzai/blob/main/banzai/settings.py) also distinguish configuration modes.

Retain the original direct matched-dark run as a negative control. It removes one read pedestal from a five-read observation. Independently predict its excess as four bias levels divided by the normalized flat. Require the corrected stack to match `((light − 5 × bias) − (dark − bias)) / flat` with the same median masters, original grouping, float64 accumulation and one float32 rounding step limit. No scaling of dark current by five. Do not silently assume one read on contradictory headers or omit the required bias. A synthetic five-read dark must work without any additional bias subtraction. Test these cases on both resident and tiled stacks, checkpoint replay, review and browser ranges. Invalidate previous checkpoint settings when changed arithmetic could reuse an old tile. Confirm against the full public camera data only once these independent checks pass.

## First development comparison · 29 December 2026

The original 16-bit decoder on `d78d95ab` refused every one of the 23 development science frames. The 89 smaller-range central calibration and control files already opened. The first 32-bit decoding run opened 112 of 112 but subtracted a single pedestal. Its SHA-256 was `41d08f16f5708dad747b00e498a07ef0b1269777a16aaaa1853f2c599c7686e2`. Every one of the 5,760,000 output samples differed from the five-read reference. The measured median excess was 1,953.83 ADU. This failure stays in the record.

The 72 selected originals occupy 313,957,440 bytes. Astropy and NumPy matched all 414,720,000 detector counts after a separate CLI decode and FITS save for each input. Median bias and dark were 488.5 and 490 ADU. The bias-corrected median flat had minimum 30,693 ADU and mean 32,079.719439496526 ADU. Peak light was 327,670 ADU. Preserve all 163 saturated samples in this arithmetic comparison. They are unsuitable for photometric standards.

| Development test | Result before opening any reserved exposure |
| --- | --- |
| Corrected CLI mean, Night, no alignment | 7.056 s, peak 78,348,288 bytes in one run. All 5,760,000 pixels equal to the independent reference, including 1,475 negative pixels. |
| Header and output failures | Rejected a missing required bias, midnight date split, 299 s dark, incompatible configuration mode, contradictory read count, post-noon dark and flat hole. Kept the prior result. |
| Restart | Terminated after one and five tiles. Blocked changed order, changed estimator, changed bytes with size and timestamp restored, and a damaged tile. Resume 7.333 s, replay 0.380 s, checkpoint 23,044,835 bytes. |
| Output collision | The earlier CLI took 7.108 s before refusing the existing file. The same refusal took 0.013 s after preflight, with unchanged hash. The final exclusive publication check remains in place. |
| Chrome 158 desktop and WebKit 27.2 phone emulation | 112 central rows with 40 controls. Exact match, undo, repeat, save, reverse relink, cancel during flat and light work, retry, download, CLI and browser reopen. Chrome arrow selection p95 5.71 ms for 20 keys. Worst cancellation 40.85 and 38.01 ms. Retries 11.397 and 9.856 s. |
| Mac headless host, 760 × 590 and 1170 × 800 | Same central roster, pinned light 8, selected light 9, locked stretch, 4× detail, wrong flat recovery and reverse relink. Mean retry 7.857 and 7.982 s. Weighted retry 8.894 and 9.169 s. Weighted noise p95 56.92 and 56.93 ms. Worst phase cancellation 31.27 ms. |

The uninterrupted, resumed, replayed, Mac and both web means match SHA-256 `bc125638805baab383774292f99307b8c1f504d525499fc4babaf7cc852af27e`. The pinned weighted Mac and CLI result is `2b5d36d814215f582f1b3b872d2d1b7593d5ede4f24a6eb558765bbbf2467475`. The 75 full-frame exclusions still require an end-to-end native pass. They exceed the 12 MP per-image web limit. No physical phone, live VoiceOver or complete held-out claim follows from these runs.

### Compare the input scale before timing

Siril 1.4.6 CLI and Blood Moon `c37eb210` on the same Apple silicon Mac. Same 23 development lights, 34 biases, ten darks and five flats. Siril used a private configuration, `setcpu 1` and `set32bits`. No alignment, rejection, input normalization or output normalization requested. Both scripts built median masters, added four bias levels to the matched dark and calibrated each light. Siril applied the four additions with `iadd`. Blood Moon read the count from the camera.

- **Direct Rice input.** One warm-up style run on each application. Blood Moon 7.024 s, 78,364,672 peak bytes. Siril 6.080 s, 1,167,622,144 peak bytes. Siril linked the originals during conversion. Loading the first linked image and saving float FITS mapped 2,211–327,670 ADU to 0–1. Using the source extrema to invert that map and rounding recovered all counts. The saved header omitted those extrema. Direct Siril calibration yielded 0.49948–1.0, with no negative samples. These outputs do not have a common physical scale.
- **Matched scale.** Prepare one identical float32 FITS copy per original divided by 524,288, an exact power of two greater than five times 65,535. Independently re-read and invert all copies before starting either timer. Preparation took 7.560 s and 1,660,331,520 bytes on this run. Exclude preparation from both timers. Exclude the first full run of each program. Alternate order for five further pairs with fresh work folders and command logs. Use wall time and maximum resident bytes from `/usr/bin/time -l`.

| Scaled input | Seconds, median [range] | Peak bytes, median [range] | Result and work files, bytes |
| --- | --- | --- | --- |
| Blood Moon | 1.949 [1.903–1.981] | 78,528,512 [74,186,752–78,626,816] | 23,042,880 |
| Siril | 4.244 [4.189–4.969] | 1,140,883,456 [1,140,850,688–1,140,932,608] | 761,008,976 |

Work bytes exclude input links, copies, command logs and configuration. This is the size remaining at completion, not a peak disk trace. Both applications repeated their own pixels exactly. Multiplying the Blood Moon result by the common scale reproduced the raw ADU result exactly in all five pairs.

Independent inspection of Siril's scaled intermediates found identical median masters and identical `D + 4B`. Inferred first-light flat normalization from nonzero numerator pixels was 32,488.6582 ADU versus the specified whole-frame mean of 32,079.7194 ADU, a ratio of 1.01274758. With the common scale undone the Siril final median absolute difference was 1.10307 ADU, p99 3.31433, maximum 4,224.08740. Taking a signed mean of Siril’s calibrated frames restored all 1,475 negative pixels. Ignoring exact zeros and clipping negative means to zero reproduced its final pixels exactly. The final stack differed from the signed mean at 3,129 pixels. These observations describe this script and dataset. Do not extrapolate to other settings or treat this as the full DSLR, narrowband and moving-object comparison.

## Development freeze · 29 December 2026

Use `f1f362a380ba77be71a9d2d54c751c1ca03e7f4a` for the first reserved run. This includes the [multi-night memory limit](many-nights.md) and [streamed output](stream-output.md). Before any reserved download the [187-file inventory](sutherland.json) had SHA-256 `870a85b2ce14705938ed2327bc80b3e195c0ed2bfcd4894ee061f0ce5196b56e`. Its 4,917,404,160 bytes passed archive MD5, SHA-256 and independent header checks. The frozen local CLI SHA-256 is `3d1cda0c1ae6e0855b63e0e8c173780daae11fa22fcc84b298c6d9084ba216db` and the browser engine is `97b1910d2c3dd6f4d238c939164693c8364fbf8cfe0ab1eb99708e72991492f0`.

- [Native test](../tests/sutherland.py) repeated the 72-input development selection and all 414,720,000 detector integers. The result matched the original mean digest and independent reference at every pixel. Single-run time 7.412 s, peak 32,342,016 bytes. All failure cases held. Resume 7.685 s and complete replay 0.361 s, both exact. Restart data 23,044,835 bytes.
- [Mac test](../tests/sutherland_ui.py) now includes all 187 files. Each size and mode accepted exactly 72 and excluded 115, including every full detector. Highest measured phase p95 52.81 ms, slowest cancellation 26.89 ms. Both mean and pinned weighted masters matched the development digests after retries, exports and reopening.
- [Browser test](../tests/night_browser.cjs) included all 112 eligible windows. All 40 controls were excluded. The 75 larger grids are beyond the published 12 MP per-file limit. Chrome keyboard p95 6.29 ms. Maximum cancel 35.77 ms in Chrome and 39.12 ms in emulated touch WebKit. Retries 11.898 and 10.366 s. The mean remained byte-identical across both browsers and native code.

### Reserved run plan

Keep the first results, including any failure. Freeze the same tests and numerical criteria before retrieving the 23 additional originals. Append their SHA-256 values after checking archive MD5 and verify that the previous 187 entries are unchanged. Score `validation` independently before `combined`. Keep the 49 common masters and all 115 controls. The holdout separates light exposures within the same night. It shares a camera and calibration frames with development. No fitted corrections, threshold changes or crop adjustments are permitted.

Use a separate empty directory for each run. Python needs Astropy and NumPy. Build both editors first with `make mac-test web-test`. Playwright needs Chrome and WebKit. Set `split` to `development`, `validation` or `combined`. The optional `--fetch` obtains missing archive objects by public identifier. Use `--scaled --pairs 5` for the separate development comparison with [Siril](../tests/sutherland_siril.py).

```sh
python3 tests/sutherland.py "$cli" "$raw" "$out" --split "$split" --fetch
python3 tests/sutherland_ui.py "$cli" "$raw" "$out" "$mac" --split "$split" --weighted
node tests/night_browser.cjs sutherland "$raw" "$cli" "$out/master.fit" chrome desktop off "$out/review.json"
node tests/night_browser.cjs sutherland "$raw" "$cli" "$out/master.fit" webkit phone off "$out/review.json"
```

## Sutherland reserved lights · 29 December 2026

Frozen tests `8787d627`, engine `f1f362a`. After the development freeze the 23 additional originals matched every archive MD5 value. All 187 original entries were preserved. The final [SHA-256 inventory](sutherland.json) covers 210 files and 5,034,407,040 bytes, SHA-256 `0e0cae9a5f4636e5ea2e392d034b83f19af037f8aa1d1c2f1da1e818bade9080`.

- Six independent lights before midnight and seventeen after, plus 49 common masters. The 72 selected inputs total 313,882,560 bytes. Every one of 414,720,000 detector integers agreed with Astropy. All 5,760,000 output samples equalled the independent reduction exactly, preserving 1,448 negatives. Peak 327,670 ADU, 158 saturated detector samples. No pixels were trimmed.
- Single-run CLI 7.569 s and 32,374,784 peak bytes. Both interruptions, changed order, changed settings, equal-size input modification, damaged checkpoint, output collision and calibration refusals passed. Resume 7.577 s, full replay 0.366 s and 23,044,835 restart bytes. Uninterrupted, resumed and replayed FITS SHA-256 `26ed359be6d2df0f681d3e400f25e192374ca384af5c36f68574a61d06821b80`.
- Mac headless host selected 72 of 187 exactly. Compact and default mean retries took 8.432 and 8.966 s. Noise weighted took 10.178 and 10.122 s. The largest phase p95 was 63.12 ms on the single add-files event. Worst cancellation 30.93 ms. The reopened mean agreed with the CLI and the pinned weighted result matched the independent native CLI run at `9c5cfdffbc712ec9f89cc2adade363a89426c841f60a21029e4fa25a473a2b56`. Weighted comparisons here check cross-host reproducibility. Only the arithmetic mean has the independent per-pixel reference.
- Browser selected 72 of the 112 eligible windows. Chrome desktop arrow-key p95 5.90 ms. Worst cancellation 36.41 ms in Chrome and 37.75 ms in phone-sized WebKit. Retry 12.400 and 10.889 s. Both fresh downloads and reopened files matched the native mean.

## Sutherland complete night · 29 December 2026

After scoring the reserved lights, the same engine combined all 46 target exposures and 49 calibration files. The 210-file review accepted the 12 lights on 11 March, the 34 on 12 March, 34 biases, ten 300 s darks and five zs flats. It excluded all 115 controls. The 95 inputs occupied 430,960,320 bytes.

| Check | First combined result |
| --- | --- |
| Independent decoder | Exact on all 547,200,000 selected samples |
| Independent detector-space mean | Zero changed pixels among 5,760,000. Preserved 1,456 negatives. Peak 327,670 ADU, 321 saturated detector samples. |
| CLI | 9.878 s, peak 32,899,072 bytes. Both interruptions, corruption, input and calibration refusals passed. Resume 10.250 s, complete replay 0.482 s and 23,046,347 restart bytes. |
| Native host | Mean retry 10.706 s at 760 × 590 and 11.217 s at 1170 × 800. Pinned weighted 13.564 and 13.500 s. Highest phase p95 65.86 ms. Worst cancellation 29.82 ms. |
| Chrome desktop and WebKit phone emulation | 95 of 135 admitted windows. Forty controls excluded. Chrome keys p95 6.03 ms. Worst cancellation 37.59 and 38.89 ms. Retry 15.413 and 13.375 s. |

Uninterrupted, resumed, replayed and reopened native and browser means shared SHA-256 `884b1029dda12160856fb3c3b92ab7f3800877fb5894a49a9c273560fb7a3326`. The pinned weighted Mac and CLI result was `9ee91e16467b3788f6600c3ff7c129e8123678649a715f6c91cc6cee92dabf73`. Original digests were checked again at completion. Local runs used shared development hardware. Timing is descriptive and includes normal concurrent activity.

The result establishes cross-midnight acquisition, grouping, rejection, numerical and recovery behavior on this camera. It is an unaligned detector mean, so field registration, photometry, motion and color must pass their own independent tests. Physical interaction, spoken accessibility, remote deployment and signed installation are also open. Next survey the unreserved M83 headers for grid and noon-boundary exclusions before downloading their pixels.

## M83 development headers · 29 December 2026

Before downloading full images the [frozen plan](m83-plan.json) yielded 191 non-reserved headers. All share gain 0.77, detector set point 5 °C and 1 × 1 binning. The additional 35 lights remain reserved. Group by `DATE-OBS` from 23 May 12:00 UTC inclusive to 24 May 12:00 exclusive. All development target lights use `full_frame`, 9600 × 6422 at 16 bits with one read. Full-frame `TRIMSEC=[1:9576,35:6422]` identifies the common science area independently of the results. Require that card on all full-frame members before using it. First try the original grid, report any failure from the overscan and use the exact camera rectangle on every frame for the science test. Never alter the original.

| Role | Within the night | Exclude or diagnose |
| --- | --- | --- |
| Lights | 9 each of B, V, rp at 300 s, 9 H-Alpha at 600 s | The 10 s central-window rp control |
| Bias | 15 full-frame | 15 after noon and 34 central windows |
| Dark | Five 300 s full-frame for B, V and rp | Five after noon and 10 central windows. No 600 s dark for H-Alpha. |
| Flat | Five per target filter | Twenty other-band full frames and 30 central windows |

Start with the 76 development lights and candidate masters in the admitted grid and time range. Check all remaining exclusions by headers. Distinguish files actually opened by the application from the independent header survey. Keep enough free space for the host. Include a wrong grid, wrong filter, wrong time, wrong dark duration and missing group as negative controls. H-Alpha cannot qualify as a complete matched-dark workflow on this acquisition. Do not double the 300 s dark, silently omit it or count this as an independent narrowband success.

For each eligible filter use the same median and float64 mean protocol as Sutherland, with one read. Freeze the software and tests before retrieving any reserved lights. Require exact decoded integers, no false inclusions or exclusions, at most one float32 rounding step on all calibrated samples, exact resumed output and an unchanged input roster. Measure timing and memory independently of the 2400 × 2400 camera. The browser's 12 MP limit precludes these originals. Keep the platform gap visible.

## M83 common rectangle on development data

The B pilot had nine 300 s lights across midnight, 15 bias frames, five darks and five B flats. The untrimmed detector mean was correctly refused for a non-positive divisor. All 2,096,140,800 original integers matched Astropy. A `trimsec` round trip on `c7474c3` lost `SATURATE`. The camera also supplied `MAXLIN`, `RDNOISE` and `DARKCURR`. The new geometry test uses distinct limits, values above saturation and a second FITS read. All four cards must survive and obsolete sections must disappear. The corrected B pilot preserved all of them and matched 2,079,830,592 camera-trimmed integers. That grid still **failed** calibration.

Use `tests/m83.py --band grid` to read just the 15 biases and twenty flats. The following counts are independent medians measured in storage order with Astropy and NumPy on the original camera rectangle. No science light contributes. All four invalid footprints span rows 0 through 6387 inclusive.

| Filter | Divisors ≤0 | First and last affected columns, zero-based | Range of median flat minus median bias, ADU |
| --- | ---: | --- | ---: |
| B | 47,088 | 0–23 | −85 to 48,448 |
| V | 49,493 | 0–23 | −80 to 65,045 |
| rp | 49,968 | 0–23 | −72 to 65,046 |
| H-Alpha | 48,826 | 0–23 | −53 to 65,047 |

Freeze `trimsec=24,0,0,0` for this acquisition, including every validation and combined run. The intersection with the published section is FITS `[25:9576,35:6422]`, or `raw[34:6422,24:9576]` in NumPy. It retains 61,018,176 pixels, 9552 × 6388, with 153,312 removed from the camera section. Retain the original and header-only failures as controls. Never edit a section card, replace a zero with an epsilon or trim in response to a validation result. This rectangle applies only to this camera and acquisition. Count saturated lights and flats separately. Pixel agreement with a detector calculation cannot establish photometric validity of saturated samples.

Six negative controls on the local candidate stopped with no output. These used a 2400 × 2400 center window, the following night's dark, a different filter, a light without its flat group, a 300 s dark for 600 s H-Alpha and calendar-date grouping across midnight. The first two controls decoded 5,760,000 and 61,651,200 samples exactly. There is still no matched 600 s dark, so H-Alpha is a negative control for calibration.

### M83 blue development pilot

Run `python3 tests/m83.py CLI CACHE NEW_DIR --band B --mac` on the public data. Use `--fetch` to retrieve only the pinned receipts in [the input inventory](m83-files.json) and `--band all` to include V, rp, the six negative controls and all four master-flat inspections. [Window exclusions](m83-windows.json) come from the development header survey. Keep at least 22 GiB free after download and use a local scratch volume. The CLI and the offscreen Mac harness should be built from identical sources. No frame or archive access token belongs in the repository.

Development CLI `72a9f7907a018fdafa66be27400bd983c26c33791da071e7cd9a37c4d3df2e9f` decoded all 2,074,617,984 integers within the fixed rectangle exactly. The NumPy comparison found zero differences in 61,018,176 output pixels, including 11,676 negative results. There were 19,966 input light samples at or above 60,000 ADU. Calibration took 11.314 s with 32,489,472 peak bytes during other local work. This was an exploratory run. The two Mac sizes both stopped and retried, retained the earlier image on a wrong flat and preserved the selection, lock and view across two session opens. The slowest verification turn was 57.68 ms. Cancellation during combination took 8.53 and 8.27 ms. Each Mac export, CLI restart and subsequent replay matched `f30eb7a019cf16131a28106da56851e10eaafba283e94d795ae4e7d3a32af301`. A collision, reordered files, new settings, a changed input and a corrupt tile were refused.

Next run all eligible development groups on the integrated revision and retain their results before freezing validation. Do not mix the 35 reserved lights into this pilot.

### M83 development result and validation freeze

Freeze the source, test harness and geometry from `858cf7d52e21ccea81ae87ae90ea320d834a4f96`. CLI SHA-256 `01e99aa33ebf12cf2d56e5486981a3502dd90b43472a90388f6746610e61a96f`. The 78 [development and control receipts](m83-files.json) cover 4,337,000,640 bytes. Their SHA-256 values matched after use. The [preselected plan](m83-plan.json) and the [rectangle](#m83-common-rectangle-on-development-data) remain unchanged. No reserved exposures opened at this point.

Each of B, V and rp passed all three integer comparisons on 34 frames. The original and camera grids were both refused on non-positive divisors. No pixel differed across the three corrected 61,018,176-pixel masters. The six other rejection controls also passed. Peak light value was 65,534 ADU in each band. Counting median flat values ≥60,000 ADU on the common rectangle gave 0 B, 2 V, 3 rp and 17 H-Alpha. These values require scrutiny in any later photometry. Use this experiment for detector arithmetic only.

| Band | Saturated light samples | Negative results | CLI seconds | CLI peak bytes | Mac seconds compact / default | Max cancel, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 19,966 | 11,676 | 10.699 | 33,046,528 | 12.451 / 12.800 | 8.00 |
| V | 38,602 | 6,973 | 10.639 | 31,932,416 | 12.558 / 12.856 | 8.36 |
| rp | 43,633 | 5,958 | 10.629 | 31,948,800 | 12.513 / 13.011 | 8.42 |

Timing covers one detector run per band, excluding conversion, sessions, exports and recovery. Other local work overlapped. Each .bmresume interruption after one and five tiles retained exact pixels. Changed input, changed settings, reordering and a changed tile were refused before retry. The slowest offscreen Mac turn was 55.94 ms. All six Mac exports and reopen checks, restarts and replays matched these SHA-256 values.

- B `f30eb7a019cf16131a28106da56851e10eaafba283e94d795ae4e7d3a32af301`
- V `3580c1e3772b0c46275362dd46b146ddc9facf7b942eba209d9e756e07e7ff5d`
- rp `48ab6954800e6510d04ac777f2acda4ce6b8949131561b6dc829727cf94ccef2`

Next retrieve the 35 reserved lights and record their hashes against the original plan. Use a separate clean checkout of the frozen source, `--split validation --band all --mac` followed by `--split combined --band all --mac`. Do not select another region or new thresholds. H-Alpha remains a control only. Keep the 1 ULP limit, exact restart, zero role errors, p95 ≤100 ms, cancellation ≤500 ms and unmodified input requirement.

### M83 validation on reserved lights

On 29 December 2026 the full set of 35 [reserved light receipts](m83-reserved.json) matched the [planned IDs and MD5s](m83-plan.json). Total 1,902,533,760 bytes, receipt SHA-256 `866043e58796636bd5ba7deb07669186fd5aa6681316362f1aab8db0e2ab1ef5`. The two disjoint receipt lists cover 113 files and 6,239,534,400 bytes. The local downloader now requires both pinned lists and verifies every SHA-256, including when using the cache.

A clean checkout of `858cf7d52e21ccea81ae87ae90ea320d834a4f96` ran the original harness and frozen CLI with `--split validation --band all --mac`. The 77 files used included the 35 reserved lights, the same full-frame calibration groups and two negative controls. Original hashes matched before and after the run. Each eligible band used nine previously unseen lights (one before and eight after UTC midnight), 15 biases, five darks and five flats. The eight 600 s H-Alpha lights remain ineligible without a corresponding dark. This tests unseen exposures at the **same site, camera and night** with shared masters.

| Band | Saturated light samples | Negative results | CLI seconds | CLI peak bytes | Mac seconds compact / default | Max phase p95, ms | Max turn, ms | Max cancel, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 19,724 | 13,754 | 10.884 | 33,046,528 | 12.812 / 13.342 | 53.07 | 53.07 | 8.58 |
| V | 36,765 | 7,094 | 11.151 | 32,260,096 | 12.450 / 15.090 | 57.35 | 57.35 | 9.76 |
| rp | 42,531 | 7,738 | 10.958 | 32,210,944 | 12.546 / 14.704 | 52.14 | 96.49 | 8.23 |

Single-run timings with other local work in progress, same boundaries as development. Per band every integer matched over the original, camera and science grids (2,096,140,800, 2,079,830,592 and 2,074,617,984 samples). The two larger grids refused the invalid border. All 183,054,528 output samples across the three science masters matched exactly with no role or rejection-control failures. Six Mac exports and reopen checks, interrupted and repeated CLI recovery matched. All changed-file, changed-setting, changed-tile, changed-order and collision tests refused the invalid requests.

- B `f09ebd0063f6fa6b916507723409c08f11afa40d1435c7b327c198e9b5f01efb`
- V `1ab73333ee3519337e914d63283c1511a7dbd5419f9254c49d23fa166850b4eb`
- rp `9aca1da2cd30880e30a3fb32654b4262c83f73eda3c18b6d295fcd8009afd42e`

Next use the same frozen revision and `--split combined --band all --mac`. Continue to treat this as a detector arithmetic and recovery test. Registration, final image quality, Siril comparison and live native interaction have separate evidence requirements.

### M83 full cross-midnight run

The same clean revision `858cf7d52e21ccea81ae87ae90ea320d834a4f96` and CLI ran `--split combined --band all --mac` on all 113 receipts, 6,239,534,400 bytes. Each eligible band used three lights before and 15 after midnight UTC, 15 bias frames, five darks and five flats. The 17 H-Alpha lights lack a matched dark and remain a refusal case. This combined test includes development frames. Only the [reserved run](#m83-validation-on-reserved-lights) measures performance on unseen lights.

| Band | Saturated light samples | Negative results | CLI seconds | CLI peak bytes | Mac seconds compact / default | Max phase p95, ms | Max turn, ms | Max cancel, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 39,690 | 12,614 | 13.810 | 33,374,208 | 17.518 / 16.896 | 52.50 | 52.50 | 9.17 |
| V | 75,367 | 7,024 | 13.268 | 33,193,984 | 15.691 / 15.892 | 63.58 | 63.58 | 8.51 |
| rp | 86,164 | 6,787 | 13.271 | 32,948,224 | 15.304 / 16.884 | 63.73 | 63.73 | 9.84 |

Each band matched all 2,651,001,600 raw, 2,630,373,984 camera and 2,623,781,568 science integers. The two wider grids refused invalid divisors. The fixed rectangle produced zero differences in 183,054,528 output samples across three bands. Each band used 244,102,835 bytes for the restart file. The 27 expected refusals, six offscreen Mac cancel/retry and export/reopen runs, abrupt CLI interruptions, restart, replay and input hashes passed. Reproduced master SHA-256 values follow.

- B `5c31ddd1d0b68516021b394e9608827bc3b2844a40df8e11682f44fcd2630426`
- V `eef6396b55292869cca3cbe53246fc07df6b91b520a0bad7c8eeb5009cc331a6`
- rp `801e995df30fcd918d226d92e0d55361d685d8b2bf7a00aca4881c5a250784fc`

As in development, these single detector timings exclude conversion, session work, exports and recovery and overlap other local jobs. Large-camera browser processing, registered quality, independent night transfer, live Mac interaction and matched Siril timing remain open. The saturated samples limit any photometric interpretation.

## BM-052 · Reopen the mixed detector list

The complete Sutherland session covered all 210 files on Mac. The browser test included 135 under its earlier 12 MP limit. With [large detector review](large-web.md), recheck this specific gap on the combined acquisition. Preserve the earlier receipt and use [the same SHA-256 list](sutherland.json). Keep all 46 target lights across UTC midnight, 34 biases, ten darks and five flats. The added 75 full-frame inputs are controls and must stay excluded along with the 40 central controls. Require 95/210, exactly the prior 95 in the original order. Keep the unaligned mean `884b1029dda12160856fb3c3b92ab7f3800877fb5894a49a9c273560fb7a3326`. Do not mix this case with the separate Helix comparison.

Run the original combined CLI audit, then `python3 -B tests/sutherland_review.py "$raw" "$out" "$out/all.json"`. Run the existing Sutherland browser command with `"$out/all.json"` in place of `"$out/review.json"` on desktop Chrome and phone WebKit. Include both orientations, keyboard p95 ≤100 ms, cancel ≤500 ms, matching, undo, resume after relinking in reverse, exact pin and zoom, retry, linear master export and CLI and browser reopen. Repeat the two Mac sizes. Device and human tests remain open after automated checks.

### BM-052 · combined check before candidate handoff

At `fbdef8b` jobs 12271 and 12282. All 210 original files checked. Exactly 95 included (12 and 34 lights on the two UTC dates), 115 excluded, 547,200,000 detector samples exact. The strict run took 9.084 s, 27,328,512 bytes peak RSS. The original signed mean was exact, 1,456 negatives and 321 saturated input samples. Safe refusal on incompatible inputs, bad flat, collision, reordering, settings change, corrupted input or tile. Interruption after one and five tiles and clean recovery, 9.665 s resume, 0.475 s completed checkpoint replay. Unchanged master SHA-256 `884b1029dda12160856fb3c3b92ab7f3800877fb5894a49a9c273560fb7a3326`.

The Chrome 158 first review took 235.901 s, keyboard p95 7.35 ms (7.58 ms max, 20 events). Exact match, undo and repeat, 24,600-byte session and reverse CLI replay passed. After reload, reviewing the inputs in reverse file order **timed out at 240 s**, with a visible cancel action during star measurement. Concurrent compilation and smoke checks overlapped that second review. No browser relink or final output claim on this run. Preserve this failure and test the staged build with the same limit.

### BM-052 · Mixed-night repeat at the original deadline

Job 12355 used the separate build 61 site and executable (`c46bb1ea`). Chrome 158.0.8127.108 on desktop reviewed 210 files in 232.359 s and 233.948 s in reverse order under the same 240 s timeout. The earlier timeout above remains a failure. The 20 keyboard events reached p95 7.46 ms and max 7.54 ms. Match, undo and repeat, the 24,600-byte session, reverse CLI replay and fresh relink passed. Cancellation while measuring flats took 38.04 ms and during stacking 37.89 ms. Retry took 15.383 s and the reopened FITS matched `884b1029dda12160856fb3c3b92ab7f3800877fb5894a49a9c273560fb7a3326`. The limited time margin matters under concurrent load. See the [separate check interruption fix](web-ux.md#bm-052--resume-frame-checks) for build 62. Physical observation remains open.

### Build 62 release repeat

BM-052 and BM-120, jobs 12550 and 12571. Chrome 158.0.8127.108 on desktop, generated local site and installed CLI from `57da952398fbdc988a51b81667ad2e71bfd0461f`. The 210-file review took 237.765 s. Twenty arrow keys p95 9.03 ms, maximum 9.10 ms. Match, undo and repeat passed. All 210 identities, 95 inclusions and 115 exclusions matched build 61, including the complete 24,600-byte session. Reverse-order CLI replay passed. After reload the separate browser review in reverse order **timed out at 240 s** while checking file 177. Cancel was visible and the incompatible detector dimensions were flagged. The browser never reached session relink, so no successful browser master claim on this run. Recorded in the [public limitations](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.13).

Keep the deadline, files, order, inclusion choices and numerical oracle fixed. Measure one bounded change on this same input. Require both orders under 240 s, correct negative and unsigned samples, no acceptance of excess compressed bytes, exact session and master, cancellation in both phases and retry. Stop when the existing test passes. Physical and human gates remain open.
