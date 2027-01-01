# Release evidence and restart log

Read with the [roadmap](roadmap.md), [acceptance rows](release-plan.md), [web scenarios](web-ux.md), [release procedure](../docs/releasing.md) and [distribution setup](../docs/stable-setup.md). Preview numbers identify artifacts. Milestone numbers identify acceptance tests. Append evidence without erasing failures.

[Latest published preview · 0.4.18 build 67](#published-0418-build-67) · [Frozen acceptance register](v1-acceptance.md) · [Full-night repeat](independent-nights.md#build-62-release-repeat) · [Siril comparisons](siril-v1.md)

## Decision criteria

These are prospective engineering gates in addition to the existing criteria. Keep raw inputs read-only. Report timing distributions on the same hardware, data, precision, output and warm-up policy. Separate synthetic, public field, emulated and physical results. Keep withheld validation data out of tuning. Do not claim superiority without a matched comparison.

| Outcome | Implementation and failure case | Required evidence before closing |
| --- | --- | --- |
| 0.4.1 cull and recover | Preserve reference, flags and view across browsing, matching, interrupted saves, reverse relinking and restart. Inject missing, changed and ambiguous inputs. | Exact manifest and output agreement, zero lost edits or replaced originals. Complete a night by keyboard, VoiceOver and touch, default and 760 × 590, portrait and landscape. No clipped controls or unannounced blockers. |
| 0.4.2 calibrate | Read combined and split clocks. Review each role, sensor, group and estimator. Test wrong dark, missing metadata, Bayer phases, bad flat, saturated pixel and star near defect. | No false matches on labeled inputs. All reference pixels within one float32 rounding step. Unaffected pixels identical. Require independent complete acquisition with matched masters. |
| 0.4.3 stay responsive | Split master, registration and noise work. Measure longest step. Cancel each phase, kill at different tiles, change input order or bytes and retry. | No stale reuse, resumed bytes identical, p95 interaction ≤100 ms, worst cancel acknowledgement ≤500 ms. Include selection, reference, zoom and last good master. |
| Native interaction | Implement remaining [host gestures](0.2-workspace.md), audit name, role, focus and keyboard paths. Test accidental pan versus measurement, undo and export. | All [editor tasks](../plans/blood-moon-ux.md) completed without pointer and on real touch devices. Record VoiceOver announcements and first-time user results separately. |
| 0.5 register | Fit joint distortion on real rotations and dithers with independent center and corner stars. Reject folds, sparse fields and divergent inverses. | Held-out RMS below linear fit and ≤0.5 pixel, no worse corner p95, no SNR loss beyond measurement uncertainty. Record coverage and drizzle flux. |
| 0.6 identify and measure | Version an opt-in offline index, test disjoint fields, parity, ambiguous matches and wrap. Validate color, magnitude and moving-target tracks on withheld standards. | Zero accepted false fields, ≥95% solved on declared corpus, ≤0.5 pixel held-out RMS and track error, ≤0.05 mag RMS per calibrated band. No network after catalog import. |
| 0.7 preserve detail | Fit spatial PSF and noise, test masks, separation and recombination with real nebulosity and injected stars. Reject unstable deconvolution. | Linear flux bias ≤1%, recombination within two float32 rounding steps, lower sky RMS at matched FWHM within 2%, report residuals by field region. |
| 0.8 scale safely | Stream temporary output, bound retained maps, profile CPU and accelerated paths. Test disk full, cancellation, negative and saturated samples. | Fixed tile budget, <10% peak RSS growth for 10× nights at fixed dimensions after accounting for manifest. No partial replacement. CPU fallback on unsupported inputs. Maximum error ≤1e−5 × max(1, absolute reference) for acceleration. |
| 0.9 interchange | Extend RAW, SER, sequence and script coverage. Compare sensor planes and metadata against independent readers. Refuse unsupported operations before writes. | Exact decoded integer samples and channel order, every supported command tested in both engines, all unsupported fixtures fail explicitly. Publish versions and gaps in [matrix](../docs/compatibility.md). |
| 1.0 compete and distribute | Run DSLR, mono narrowband and moving-object reductions side by side with Siril. Include broken inputs and an interrupted run. Verify download and offline launch. | Each workflow requires ≥5 matched repetitions, report median and range, peak memory, storage, actions, latency, SNR, FWHM, sky, color, photometric and registration error. Demonstrate a repeatable advantage without accuracy or usability regression. All earlier rows, two green CI runs, signed notarized archive, SHA-256, clean one-Mac installation checks, physical devices, published source, binary and matching production revision. |

## Baseline and active work

- **0.4.1 build 31** · [a9edaee7](https://github.com/mfellner/bloodmoon/commit/a9edaee77e734700d1393f5539de951910d0d976). Clean main matched peeled tag, installed CLI, bundle and three HTTPS links. [Mac CI](https://github.com/mfellner/bloodmoon/actions/runs/52295704764) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52295704891) succeeded.
- **0.4.2 build 32** · Candidate based on a9edaee7. Missing target cleared selection and separate TIME-OBS returned an empty night before fixes. Both regressions reproduced. Undo restores checks, quality exclusions and pin until another culling change. [Field evidence](holomon.md). Local gate passed 147 tests, check, lint, relocated app, headless renders, Wasm, editor and worker. Browser keyboard and touch emulation exercised a five-file leap-night fixture, missing target, undo, reverse relink and named master matching CLI at 1440 × 900, 760 × 590, 390 × 844, 844 × 390 and 320 × 568. Median corpus times over three measured runs after warm-up were 7.96, 22.18 and 208.95 ms for Orion, asteroid and M13. Median peak RSS was 16,351,232, 21,626,880 and 49,594,368 bytes respectively.
- **[0.4.2 publication](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.2)** · [605ea61f](https://github.com/mfellner/bloodmoon/commit/605ea61f5be83986d1cc18d8232c391247d23123). [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52298600270) and [Mac](https://github.com/mfellner/bloodmoon/actions/runs/52298600365) passed. Attempt one acquired no Mac runner and attempt two ran the full job. The installed ad-hoc bundle, external CLI, launched AppKit window, production pages, annotated tag and source agreed. Production desktop Chrome and phone WebKit emulation verified the real midnight master byte for byte with the CLI. All 145 downloaded source files matched, the archive rebuilt and the synthetic night master matched. Observed ZIP SHA-256 `b282620550a8b02ac7037ef4b9af599feff8d676b5f662422b714c273738cd48`. Live About and VoiceOver remain unverified.
- **0.4.3 build 33 candidate** · Reproduced a missed Stack click during the automatic sample load on production build 32. Held the first worker load in Chrome at 1440 × 900 and WebKit phone emulation at 390 × 844. Open and Stack both took priority and retained local input after releasing the worker. The five viewports above passed the same link, selection and synthetic FITS checks. For the real midnight pair, cancel through browser automation took 33 and 35 ms in one desktop and one emulated phone trial. Insufficient trials for a latency percentile. Local suites passed 147 Blood tests and the browser regressions. Orion, asteroid and M13 took 7.75, 21.51 and 206.17 ms median on the same corpus. Peak RSS medians were 16,367,616, 21,643,264 and 49,594,368 bytes.

## Newly reproduced failures and next work

1. **Resume can accept stale pixels.** A replacement that changed a single float byte while preserving file size and modification time produced a different fresh master, yet the build 32 checkpoint was accepted. Use a fresh checkpoint if the originals might have changed. Bind a new manifest to the ordered bytes and options. Reject old manifests, substitutions and partial corruption before publishing. Retain the prior image, confirm unchanged retry is byte-identical and test cancellation in both scans.
2. **Full-night review.** Repeated statistics passes delay loading the 420 public frames. Require identical metrics and selection, profile individual interactions and compare five alternating warm runs with the prior build. Continue registration, master and noise cancellation checks.
3. **Camera color.** A two-light unaligned blend of the public M51 sample lost BAYERPAT. Alignment mixed raw color sites. Normalize offsets, test all supported patterns, compare every stored color value against an independent interpolation within one float32 rounding step and reject ambiguous input before saving. Keep the web capacity gap in the [matrix](../docs/compatibility.md).
4. **Access and field coverage.** Test an independent fully labeled acquisition before closing strict calibration. Use the available Mac, retain separate-Mac and physical phone checks as outstanding. No signing identity. Terminal Accessibility access unavailable. No spoken VoiceOver claim. See [setup](../docs/stable-setup.md).

## Recovery trial for build 34

The [restart test](release-plan.md#content-checked-restart) caught a stale result even with the original timestamp restored. The first implementation rejected the changed file but left mixed tiles available on rollback after a change during integration. The second test now requires a fresh checkpoint in that case. An intermediate implementation allocated the output while the reference and registration frames were live. M13 median peak RSS rose from 49,594,368 to 55,394,304 bytes. Registering uncalibrated lights before output allocation returned that peak to 49,561,600 bytes. The intermediate candidate passed 149 tests, the relocated application including same-time replacement, CLI and web tests. The full-night CCD run interrupted after two tiles and resumed in 5.583 s with 41,418,752 bytes peak RSS. Clean and resumed output agree exactly with the [independent reference](holomon.md).

The check is specific to opt-in FITS restart. Continue the separate review, session relinking, registration and noise work. Remaining milestones and access requirements above are unchanged.

## Release receipt for build 33

[0.4.3](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.3) · [4225e6c5](https://github.com/mfellner/bloodmoon/commit/4225e6c5f9c99d02f25f4417e6124194be9a46fb). [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52303750951) passed. The first [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52303751036) attempt could not acquire a runner. The same SHA passed on retry. The installed build, CLI, production version and three commit links, annotated tag and 145 downloaded source files agreed. The source archive rebuilt, passed local signature verification and reproduced the synthetic night master. Observed ZIP SHA-256 `c237169ee1712e822ba3bd1cdbc1766652ca41195d142b5ed2028cb6d7843b8d`. Delayed sample tests, five emulated and desktop layouts and real midnight export passed on production. Live About, physical phones and spoken VoiceOver still need verification.

## Third interruption case for build 34

A job can disappear before the final scan. In a new failing case a source changed after tile one and was restored only after the process stopped. The new job now uses only tile one. A header swap of equal size before validation also fails. With a 4 KiB checksum table the 353-light restart took 5.669 s with peak RSS of 45,563,904 bytes. Reserving the exact table length and using 8 KiB blocks reduced that peak to 43,073,536 bytes in a 5.805 s trial. The corresponding ordinary mean took 4.263 s and 39,272,448 bytes. Both outputs matched all 2,174,144 reference pixels exactly. The final candidate passed 150 tests, lint, CLI, renderer and web gates. The three corpus medians were 7.63, 23.28 and 210.00 ms for Orion, asteroid and M13. These measurements do not establish UI latency.

## Build 35 review trial

The [420-frame comparison](holomon.md#whole-night-quality-and-review) found a 37.7% reduction in median elapsed time relative to build 34, with identical CSV. The two offscreen review runs completed 838 frame changes and retained the reference, detail center and final selection count. A first benchmark entry point collided with the normal CLI during test discovery. The script now stages a template in a private package for each run. After resolving a browser fixture name collision, 151 Blood tests, CLI, renderer, Wasm, editor and worker checks passed. Corpus medians were 7.53, 22.43 and 213.50 ms for Orion, asteroid and M13. Repeat the field and interaction checks after integration. These tests do not close the live desktop or accessibility gates.

## Safari and field follow-up

The [simulator trial](web-ux.md#simulated-iphone-safari--build-34) caught a worker startup failure and a landscape size problem. These remain open. On the [LCO archive](https://lco.global/documentation/data/archive/), one public NGC 1365 H-alpha acquisition has pre-midnight calibration frames and post-midnight science images under a common detector setup. Preserve the original compressed FITS. Require a strict sensor match and a negative test with the same instrument's smaller readout. Reject malformed descriptors between tiles and duplicated or invalid camera settings. Compare all retained pixels with an independent reference. Keep the camera and Bayer cases open in parallel.

## Release receipt for build 34

[0.4.4](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.4) · [8bc1bb0e](https://github.com/mfellner/bloodmoon/commit/8bc1bb0efb45dd87a39c068a1d7845e9f2e95939). [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52308559731) was green. [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52308559740) passed attempt three after two jobs could not acquire a runner. The installed ad-hoc app and external CLI, production version and links, peeled tag and all 146 archived source files agreed. The archive rebuilt and reproduced the synthetic master. Observed ZIP SHA-256 `3bc9a3c9b7d6dff5529d127f524ab90e8465eb3d5ce2d2c3b065e68b72782331`. The installed CLI completed the real 353-light interrupted stack in 5.753 seconds at 43,057,152 bytes peak RSS with zero differing samples. Production passed desktop Chrome, emulated WebKit and the real CCD export check. The separate iOS simulator failure above is unresolved. AppKit created a window. Live About and VoiceOver await verification.

## Worker startup · build 36

The [startup and recovery checks](web-ux.md#worker-startup-and-recovery) take priority after the simulator reproduced a hidden reload. Worker fetch failed the initial compiled-module test. With the new contract, a real Node worker renders all 24 output bytes from a cloned module, reuses it with fresh memory and handles a new URL. Chrome and WebKit passed the slow engine, failed engine and failed worker cases, then opened and updated the selected local image. The compatibility page heading had remained on build 34 when the build 35 quality row landed. Its revision is now checked alongside the other version references.

The local editor built from 2861def6 with the revised host reached Ready, accepted one Screen stretch tap and confirmed the changed preview in 30 consecutive cold iOS 26.3.1 Safari launches. Each requested the document and engine once. The time from opening the URL to accessibility observation ranged from 1.962 to 4.086 seconds, median 2.024. Earlier failed trials included an old preview state during navigation, a control that did not respond and a repeated load. Require a settled control before tapping. Keep the 30-trial criterion. Repeat from the final source revision and on production. This measures a simulator and includes launching Safari.

## Public field acquisition follow-up

The 111-file NGC 1365 archive selection includes 17 H-alpha lights and 45 full-size calibration frames across UTC midnight. The 49 smaller readouts must fail. Development first exposed a nonpositive flat after applying the header crop. Lock the extra 24-column exclusion before opening the middle nine lights. Retain the control failures, the saturation and signed-sample analysis and a matched Siril crop test. Further previews will carry the decoder, manifest and reproduction steps. No camera compatibility claim for this build.

## Release receipt for build 35

[0.4.5](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.5) · [2861def6](https://github.com/mfellner/bloodmoon/commit/2861def69817b98e1a439fcb9086a192c67747f8). [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52315453391) passed. [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52315453445) passed on attempt four after three capacity failures before checkout. The installed ad-hoc app and external CLI, production version links, peeled tag and all 149 downloaded source files agreed. ZIP SHA-256 `892e6f9b864970b71973cf9d3b2375678cbb5ecf1e0907144f39b791af6a4ab2`. The archive rebuilt and reproduced the calibrated synthetic master.

The installed CLI reproduced the 353-light interrupted stack in 5.754 s with 42,942,464 peak bytes and zero sample error. Five alternating warm scans of 420 files took a median 3.419 s on build 35 versus 5.408 s on build 34. Quality CSV was byte identical. The concurrent offscreen run measured p95 70.371 ms for the default window and 51.162 ms for compact, with a maximum of 219.383 ms. Production desktop Chrome and phone WebKit emulation covered delayed startup, review, undo, relinking and export. Safari showed the release and retained the selected tool through rotation. Hidden reloads in later simulator stress tests led to the next iteration.

A later trial on the first simulator failed at the preview control and a retry exposed another function table crash. The final candidate now uses [checked direct calls](web-ux.md#fixed-worker-table) for the immutable worker slots. An early build-tool test let an unsupported slot type through. The corrected test rejects it along with duplicate signatures, multiple or mutable tables and exported tables. All image fixtures run on both modules. The development engine went from 1,609,307 to 1,562,764 bytes. The two 30-launch simulator trials passed with maxima of 3.390 and 3.377 seconds. Check the release commit and production again before tagging.

## Bayer FITS and registration · build 37

The [Bayer check](bayer.md) exposed two rounding steps of drift, loss of WCS metadata and an incorrect RGGB browser default. A three-channel drizzle case originally returned one channel. Duplicate pattern tags were accepted. Regression tests for both now pass. Short first and last sensor windows and odd-height phase survived one-sample tiles and reopen with finite output. A clean local test run on the 2861def6 base plus these changes passed 160 tests, check, lint, relocation, rendering, recovery, CLI and Wasm. The three corpus medians were 8.10, 23.85 and 221.36 ms. Chrome desktop and emulated phone WebKit reproduced a CLI two-frame M51 master, automatic file pattern and Undo.

A crop and turn initially dropped the resolved color pattern. The new 24-case regression failed on reopen. Shared geometry now transforms the repeating cell using the same index map as the samples. All 161 tests passed, including odd and even dimensions, both row directions, explicit offsets and duplicate header rejection. The real cropped and turned M51 field matched all 9,636 reference values. The [browser test](../tests/whirlpool.cjs) verified the raw, processed color and undone downloads byte for byte in Chrome and WebKit. Track software precision separately from absolute physical color.

An odd-origin TRIMSEC case also failed. Reusing the geometry transform means a valid odd origin can now be represented. Malformed offsets and mismatched light and dark phases still fail. The rerun passed 162 tests and the browser and field workflows. Match the region in addition to the phase. Identical Bayer phases cannot rule out an offset by two columns.

## Production check for build 36

[Pages](https://github.com/mfellner/bloodmoon/actions/runs/52327360711) published [a8e22343](https://github.com/mfellner/bloodmoon/commit/a8e22343d071ddcdba3f0dffab103a5098674e60). All 20 files, including the versioned module URLs, matched the workflow archive. The Linux engine SHA-256 was `5041eea4b3c0891c62cf74e54aa8178a2a5e6122311f638c96dac5660b7a8fb8`. The Mac build differed. Both passed the image and editor fixtures. The [deployment check](../docs/releasing.md#compare-the-deployment-with-pages) now compares production with CI directly.

Local Safari completed 30 launches with a median 2.033 seconds. In production the first guide check timed out before content appeared. A rerun verified the release link on each route and Measure through rotation. The first production editor series stopped on launch 27 because the Ready label did not appear during the observation window. No matching diagnostic was found. With the same checks, one diagnostic run and one unmodified run on separate simulators each passed 30 consecutive launches. Median times were 1.907 and 1.973 seconds and maxima 5.293 and 4.393 seconds including browser startup. These are iPhone 17 Pro simulators using iOS 26.3.1 on one Mac. The two timeouts remain unexplained. No inference about physical phone reliability follows.

Installed CLI restart on 353 Holomon lights took 5.936 seconds and 44,105,728 bytes peak RSS with zero sample error. Production Chrome and phone WebKit emulation verified the real CCD stack, cancellation, retry, undo and named download. A separate instance of the installed Mac application created one onscreen window. The workspace launch status still reported false after four seconds. Live About and spoken feedback remain open.

## Release receipt for build 36

[0.4.6](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.6) · [a8e22343](https://github.com/mfellner/bloodmoon/commit/a8e22343d071ddcdba3f0dffab103a5098674e60). [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52327360711) and [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52327360959) passed. The first Mac attempt lacked capacity before checkout. The installed app, external CLI, production links and peeled annotated tag agreed. The downloaded ZIP SHA-256 was `1983c00c2ee48039424dce8fb7316e8b1276ff5700275e50eed6d51db01aecf4`. All 157 files matched. The source rebuilt and reproduced the calibration result.

Next verify the Bayer preview on the installed app, CLI and production browsers, then continue the short-screen and calibration work. Keep launch reliability, keyboard use and physical accessibility in the verification queue.

## Landscape interaction · build 38

[Rotation, pinch and hit tests](web-ux.md#landscape-review-and-pinch-zoom) caught the 71-pixel fitted image, scale and pan loss, displaced pinch, short targets and obscured first file. Both browsers passed the updated checks at six sizes. Four short landscape layouts also passed the cross-midnight match, undo, pin, reverse relinking and master download. In the iPhone 17 Pro simulator a 0.4.8 development build retained Measure and the release link across rotation. Repeat on the release revision. Keep physical checks open.

### More room for touch controls

Adding portrait and compact checks to the landscape scenario found short targets, clipped status actions and a frame list less than 18 pixels tall at 320 × 568. [The expanded trial](web-ux.md#portrait-and-compact-controls) includes both tool layouts, a pinned frame and exclusion, the three workspace heights, the result and a two-contact zoom. Both browser engines passed. Keep the hardware and accessibility checks open.

## Release receipt for build 37

[0.4.7](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.7) · [19a63c7b](https://github.com/mfellner/bloodmoon/commit/19a63c7b3a72a5852af198daf202044f8aea0479). [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52332537960) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52332537902) passed. The annotated tag, installed app and CLI, three deployed version links and published source agreed. The 161 tracked files matched the downloaded ZIP, SHA-256 `8683be5addc1281a060ff5da7e1fb43a303d966537664587ee978bb42b0affa8`. It rebuilt with the pinned compiler, passed the local signature check and reproduced the calibration fixture. This is a source preview. Distribution signing, live About and spoken VoiceOver still need verification.

All 20 published files matched the deployment artifact and the deployed modules passed the smoke and worker suite. The installed [Bayer comparison](bayer.md) matched the nine charts, the raw master, transformed crop and both 18,776,064-value RGB outputs exactly. The Holomon restart again matched all 2,174,144 samples. Production passed relinking, rejection, cancellation, retry, undo and FITS reopen. Safari in simulation missed Ready at launch 25 on the first live run, without a corresponding WebContent report. A diagnostic repeat and another complete production run on a second simulator passed 30 consecutive launches each. Keep this intermittent timeout under investigation. Next check the viewport changes in build 38 on the installed and published revision.

## A compressed H-alpha night · build 39

The original 9600 × 6422 acquisition failed to load. After decoding it, the first strict match missed the camera aliases and the first flat still had nonpositive border pixels. Follow [the frozen crop, withheld lights and Siril comparison](lco-night.md). The combined 17-light trial used the original Rice implementation. Recheck after the extended decoder, which adds 16-sample blocks and implicit row tiles. A 16-sample CFITSIO fixture first failed the native reader. Reordered parameter cards and missing tile defaults now pass, malformed layouts fail. The [web check](../tests/compressed.cjs) covers automatic preview, role inference, truncation, size rejection, recovery, compound filename handling and two numerically verified downloads. Improve complete replay time. Keep stellar registration, saturation, signed photometry and cross-instrument checks open.

## Release receipt for build 38

[0.4.8](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.8) · [fda83b84](https://github.com/mfellner/bloodmoon/commit/fda83b844546618faed8c0edd26e51a64449640f). [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52335665768) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52335665821) passed. The annotated tag, installed app and CLI, three deployed version links and published source agreed. The 162 tracked files matched the downloaded ZIP, SHA-256 `dcad4eaec086745b83f4c945a3bff026444ebeab067d192e5c1d322113e3a21a`. It rebuilt with the pinned compiler, passed the local signature check and reproduced the calibration fixture. This is a source preview. Distribution signing, live About and spoken VoiceOver still need verification.

Production Chrome and WebKit passed the nine layouts including the 320 × 568 frame list, result controls, zoom and rotation. Thirty editable launches each passed locally and in production in Safari simulation. Live median through observation was 1.970 seconds, range 1.892–5.523. All 20 production files matched Pages. The installed Holomon run matched the independent reference after interruption and the complete Bayer comparison passed. Keep the prior simulator timeout in the test plan. Next verify the installed Rice reader and recalibrate the combined night from its compressed originals.

## Median masters · build 40

Sorting per pixel dominated the [NGC 1365 test](lco-night.md). A 128-row development crop took about 2.46 seconds before the change and 0.26 seconds after. The [full timed comparison](median-masters.md) used the same public inputs and SHA-256 reference for five warm pairs. All 12 outputs matched, including both warm-ups. Recheck the installed candidate, including complete compressed import and checkpoint recovery. Measure interactive waits separately.

## Release receipt for build 39

[0.4.9](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.9) · [3e81ad40](https://github.com/mfellner/bloodmoon/commit/3e81ad40d234d13ab8be352b47304cff10baf847). [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52338398017) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52338398288) passed. The annotated tag, installed app and CLI, three deployed version links and published source agreed. The 169 tracked files matched the downloaded ZIP, SHA-256 `a93b68afd17c9426ab1e23d9f8605ec20a1b5645cc0bd30f4e62a1ba3b0fb6ae`. It rebuilt with the pinned compiler, passed the local signature check and reproduced the calibration fixture. This is a source preview. Distribution signing, live About and spoken VoiceOver still need verification.

The installed CLI verified all 111 original digests, rejected 49 subframes and reproduced 3,783,126,912 detector samples. It took 49.088 s to prepare inputs, 147.310 s for calibration under concurrent load, 78.716 s for replay and 0.322 s to reopen. The output SHA-256 was `25f4f6fcfa353d238076ff06458a3cecbfd3667893354609c59c3405f6ce2ff2`. All 61,018,176 samples matched NumPy, including 726,434 negative values. The installed Holomon retry took 6.057 seconds with zero error. Chrome and WebKit exported both compressed controls exactly. All 20 production files matched Pages, Safari showed all three links and retained the measurement tool on rotation. Thirty cold Safari starts passed locally and in production, live median 1.970 s and maximum 4.389 s. Next recheck the complete night with the faster median and keep the interactive review thresholds in place.

## Pause during calibration · build 41

[Reproduce the two window sizes](holomon.md#pause-during-calibration-and-noise-estimation). Splitting work into small pieces first doubled end-to-end time. Batching alone failed to keep final redraw under 100 ms. Separate result preparation and in-place light correction followed. A compact timing regression prompted bounded median selection. The final five pairs per window gave identical output, maximum measured cancellation of 11.267 ms including the preceding turn and worst measured final step of 56.540 ms including retries. The first large-result cancellation test failed because the prior implementation had already replaced the document. The corrected test covers cancellation during measurement and preview, an original changing before commit and successful restart.

The first 61.65 MP culling trial stalled for 788–870 ms per selected frame, up to 1,044 ms per thumbnail and 730–740 ms per quality step. A separate rapid Down then Space sequence toggled the previous row. Retain the same timing limits for keyboard and stop while a read is active. Require no lost key events, obsolete frame uploads or changed quality results. Also record time to the actual selected photo. A background reader trial is in progress. Native magnification, additional camera workflows, full-session restart, actual registration time and field validation remain open.

A second test substituted different rows before publication while paused. UI changes are blocked while a job is active, so this test changed the private list directly to exercise the final guard. It failed before checking the actual path and sequence index. After that change all 176 cases passed and a fresh five-pair trial per size gave the same hash and a 10.287 ms worst cancellation. File sizes and timestamps are also checked. Same-size same-time replacement of an ordinary in-memory input remains a risk. Verify a fresh checkpoint on disk for recovery.

The short mobile job also exposed a moving [Cancel control](web-ux.md#keep-cancel-in-one-place). A ten-file test failed with a 23.03 CSS pixel shift before the footer change. Two trials in four layouts kept the button fixed and reproduced the CLI master on retry.

## Release receipt for build 40

[0.4.10](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.10) · [1c4e6663](https://github.com/mfellner/bloodmoon/commit/1c4e666311c05f5b4e1dd5d04163708b8e2f5cc8). [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52340669327) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52340669111) passed. The annotated tag, installed app and CLI, three deployed version links and published source agreed. The 172 tracked files matched the downloaded ZIP, SHA-256 `619e86434bcc3546fd4b678fd41fe1067ab6a58a01552bab27f70e781036fd77`. It rebuilt with the pinned compiler, passed the local signature check and reproduced the calibration fixture. This is a source preview. Distribution signing, live About and spoken VoiceOver still need verification.

Mac runner allocation failed four times before the fifth attempt started. The installed 62-frame H-alpha run took 56.854 seconds for trim, 29.861 for checkpointed calibration, 20.595 for replay and 0.253 to reopen. All 61,018,176 output samples agreed with the independent calculation, including 726,434 negatives. All 111 original digests matched. The first local Safari run missed the exact Ready label with a single engine and document marker and no matching crash report. A diagnostic run and the unchanged repeat each passed 30 launches. Production passed 30 more with 1.978 seconds median and 8.251 maximum through the accessibility observation. All 20 deployed files matched the Pages artifact. These are simulator measurements on one Mac.

## Canon detector samples · build 42

[Camera RAW and M17](m17.md) records the acquisition, frozen split, reference versions and full comparison. An earlier reader refused a 12-bit 400D file whose directory lacks the newer full-size tag. Require exact raw planes, correct active rectangle and pattern, no output for reduced or damaged inputs and a byte-preserving reopen on both browser engines. All 58 M17-directory files and the five independent supported daytime controls matched LibRaw. The 40D sRAW control was refused.

The 48-image combined calibrated mean retained 15 negative samples and all 21,026,304 samples matched NumPy. Siril and Blood Moon differed in flat normalization and treatment of zeros. The held-out split had a p95 difference of 0.00010453 ADU for the signed mean of Siril lights after the stated fitted scale. This is separate from the final clipped reduction. Keep geometric registration, held-out color and photometric accuracy and five matched timing trials open. Next verify cursor anchoring and interruptible magnification at compact and default sizes.

## Distribution environment decision

The owner specified one physical Mac and phone emulation for now. Use the [clean installation procedure](../docs/stable-setup.md#clean-tests-on-one-mac) on that Mac. Record fresh-account, clean OS, virtual and physical evidence separately. The previous separate-hardware criterion cannot be measured here. No alternate Mac result or physical phone pass is claimed. Identity, notarization, spoken VoiceOver, clean installation and physical phone evidence remain open.

The [M101 three-filter protocol](tenerife.md) fixes the UTC split and checks for a second public acquisition before validation. The split was frozen from metadata. The first light is reserved for development. Validation pixels remain unopened.

Tenerife development headers rule out every candidate V flat for full-frame M101. Keep that failure test, freeze the measured 9576 × 6388 M101 crop and use the separate [LS Her acquisition](tenerife.md#separate-v-acquisition) to exercise V. Record controls, missing files and numerical failures in each lane independently.

## Release receipt for build 41

[0.4.11](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.11) · [39eb3126](https://github.com/mfellner/bloodmoon/commit/39eb3126b5f102f24fce7bcfb7c32ee9a946dabc). [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52354563208) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52354563271) passed. The annotated tag, installed app and CLI, three deployed version links and published source agreed. The 175 tracked files matched the downloaded ZIP, SHA-256 `074e712f2b53018961262a3f3364ef3498e19d6fc54bb95a593c09bde1779194`. It rebuilt with the pinned compiler, passed the local signature check and reproduced the calibration fixture. This is a source preview. Distribution signing, live About and spoken VoiceOver still need verification.

On the clean revision 176 Blood tests passed with both host suites. Measured CLI medians for Orion, Asteroid and M13 were 8.12, 26.19 and 222.48 ms. For five paired Holomon runs with each turn redrawn, median compact time changed from 577.697 to 516.672 ms and default from 620.904 to 525.772 ms. No tested cancellation took over 10.274 ms. All completed FITS matched. Public LCO calibration took 29.309 s after 57.049 s of trimming. Replay took 19.215 s and reopen 0.270 s. All 61,018,176 samples matched, including 726,434 negatives. All 111 original hashes were unchanged.

All 20 deployed files matched the Pages artifact. Four browser layouts showed zero Cancel movement during the task and cancellation times of 35, 35, 34 and 50 ms. Thirty consecutive simulator Safari opens passed both locally and in production. The latter had median 1.987 s and maximum 3.761 s. This is emulation. The hosted Apple silicon runner did not acquire the job on attempts one to five. Attempt six completed successfully on the same revision. Next verify native CR2 decoding, real detector crops and means against independent readers.

## Native zoom at the cursor · build 43

A wheel zoom moved the chosen star by 263 pixels. The first adjustment still moved it by 33 pixels because the viewport origin was counted twice. Require no more than one pixel of displacement away from clamped edges, zero movement on cancellation and no photo changes when a gesture begins outside it. Check the default and compact layouts and a small image at 100%. [Measurements and instructions](0.2-workspace.md#zoom-in-develop) include the hidden AppKit attachment test. A queued cancel failed before the event queue fix. Physical trackpad delivery remains open. Next isolate slow file reads from review interaction.

## Local development phase

On 28 December 2026 the release owner switched to local integration and focused checks with remote verification at meaningful release checkpoints. The 0.4.12 Mac watcher stopped. No tag or release was created for that deployment. Build 42 reached main, the installed bundle and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52372073825) at [b282911d](https://github.com/mfellner/bloodmoon/commit/b282911d4514ade3ee2bfb46086f94c9a0714df2). The last verified tagged preview remains 0.4.11.

On the clean revision 177 Blood tests, type checking, lint, Mac, web, local browsers and the scientific gates passed. Median Orion, Asteroid and M13 trial times were 9.31, 29.21 and 233.80 ms. All 20 production files matched Pages and both downloaded Wasm modules passed. Local and live Safari each completed 30 consecutive simulator launches with 2.080 and 1.939 s medians and 4.735 and 4.871 s maxima. The four live Cancel checks took 37, 34, 33 and 50 ms with zero drift. The live editor opened the supported camera, refused two controls, reopened the linear FITS, applied color and recovered the original after Undo.

The installed CLI agreed with all 1,277,900,544 sensor samples of the 58-file M17 selection. Using 48 frames, every one of 1,009,262,592 crop samples agreed with the independent readers and all 21,026,304 mean samples matched NumPy. Blood Moon kept 15 negative values and Siril 1.4.6 kept zero in the final image. In one run with concurrent verification the time through calibration was 26.452 s vs 27.935 s. These results do not establish a speed advantage. NGC 1365 trimming took 48.253 s, calibration 30.139 s, replay 19.450 s and reopen 0.245 s. All 61,018,176 output values matched and all 111 original hashes were unchanged. These local and live checks do not certify a tagged release.

Builds 43–59 identify local trials. Temporary version strings in individual experiments identify their binaries. The first combined local candidate used 0.4.13 build 59.

## Background review · build 44

[Large-frame review](lco-night.md#background-reading-on-the-mac) reproduced 788–870 ms per preview, 1,044 ms per thumbnail and an immediate Down then Space toggling the previous exposure. Test all eight 61.65 MP development lights, stale selection, an unreadable file and cancellation during decode. Require the latest selection and p95 under 100 ms. Four offscreen trials gave p95 paint ≤5.188 ms and max key and cancel ≤4.625 ms. Keep registration timing separate.

## Reopen the same star · build 45

[Recover the viewport](holomon.md#reopen-the-same-star-in-a-saved-night) after reverse relinking, a rotated browser and a failed session load. The first implementation shifted by eight pixels in landscape. Require a saved pin, 4× zoom and locked stretch with identical outputs. Both native layouts and all four browser cases passed. Require all 2,174,144 samples to match the clean reduction after a pause and restart.

## Source identity · build 46

[Check every original](holomon.md#verify-every-exposure-when-reopening), even a rejected frame. A one-byte replacement keeping length and modification time passed the old check. Verify BLAKE3 against the independent library for all 420 files. Require zero false accepts and no partial session on cancel. Include unreadable excluded files and legacy session warnings. Concurrent changes during scanning and very long sequences remain risks.

## Headless session replay · build 47

[Verify and replay Mac and web lists](holomon.md#replay-a-mac-or-web-session-in-the-cli). WebKit rounded file times to whole seconds. Reject ambiguous identities, changed content and unsupported options. Require the CLI to reproduce a 420-file session byte for byte both clean and from a checkpoint. Pass all four browser layouts, with exact content hashes even at coarse timestamp precision.

## Exclusive image export · build 48

[Concurrent image exports](release-plan.md#concurrent-image-exports) reproduced two successful writers to a single name. A second failing test let a save dialog replace an alias of a source file. Each group of four exporters must produce a single successful process and exactly the winner’s bytes. Test cancellation, rejected names and links, occupied staging files and an explicit retry. Continue with removable-volume and power-loss tests and separate coverage of non-image sidecars.

## Native file import · build 49

The original window lacked the drop callback. [Files from Finder](0.2-workspace.md#files-from-finder) records the first failed second-window registration and the repeat after the fix. Require exact URL decoding, no double delivery, no change on cancellation or rejection, no cross-window delivery and no loss of current edits. Synthetic delivery in a hidden window does not verify Finder interaction. Continue with keyboard and accessibility semantics at both sizes.

## Keyboard and native controls · build 50

The original keyboard could browse and toggle a row, but could not inspect the same detail, lock or set a reference. A field-selection regression test keeps Shift-Left in the numeric editor. A separate pause test first failed on P. An initial fix prevented internal reference changes with alignment off. Preserve that existing behavior and scope the new shortcut to registration. The first AppKit probe found a generic group for a radio choice. Require the exact control name, selected state, checkbox value and AXPress delivery at both window sizes. See [native evidence](0.2-workspace.md#keyboard-review-and-native-controls). Continue with spoken announcements, touch targets and remaining long operations.

## Reach the release link · build 51

The editor test had an exemption for a 28 px link. Remove it, check the exact title and full commit on all three pages, sample nine hit locations and focus with the keyboard. Require 44 × 44 CSS pixels, no clipped captions and at least 176 and 152 px at Fit in the short landscape cases. [Revision link checks](web-ux.md#revision-links-at-phone-sizes) include the failed Safari render on the external GitHub page. Repeat on the production SHA and later on physical phones.

## Sky coordinates after geometry · build 52

Reading the same point on the NGC 1365 development light worked before trim and failed afterward. Require exact retained pixels, sky agreement within 10⁻¹⁰ degree per axis, inverse within 10⁻⁶ pixel, no stale coefficients and exact CLI and browser FITS equality. A separate export test initially read the original master and compared it with processed coordinates. The corrected test asserts both sources, including bypass, Undo, redo, failed updates and reopen. [Results and procedure](sky-geometry.md). Next distinguish equal-size detector windows before calibration.

## Equal-size detector windows · build 53

Two columns of dark displacement changed 5,737 samples of a 96 × 64 NGC 1365 crop. Three regressions failed before the grid checks. An additional malformed binning test then failed because removing quotes hid a missing closing quote. Require exact arithmetic and bytes for equivalent nested crops, six refusals with no output or restart files, correct Bayer phase and four valid corners through every orientation. [Procedure and limits](detector-window.md). Next follow separately saved master frames through reuse and check missing detector positions.

## Separately saved detector masters · build 54

A correct separate median dark lost its origin and failed calibration. Mixed windows appeared to be fresh full frames. Both regressions failed in the native test suite. Require byte-identical inline and separate corrections, exact signed samples against a two-dark median, rejection of displaced darks and mixed stacks, no invented acquisition time, identical raw and color samples through the header change, plus both in-memory and tiled browser paths. [Evidence](detector-window.md#reuse-a-saved-dark). Next test incomplete night groups and preserve exclusions.

## Missing calibration roles · build 55

The importer selected every correct M101 row but gave the same generic notice with and without suitable flats. Require zero false inclusions or exclusions in 20,280 comparisons, correct role counts and warnings on 120 matches, pin and view retention, exact Undo and visible status at both vertical edges in four layouts. Native and editor tests failed before the change. The first implementation passed text checks while the fixed panel hid both warnings on WebKit. Reveal now keeps keyboard focus and the photograph unchanged. [Protocol and evidence](night-selection.md). Next check matching across nights and incomplete UTC times.

## Choosing calibration frames across nights · build 56

Night matching admitted a dark when the only light from that night belonged to a different target. A matching light with no UTC clock also slipped into a timed stack. Compute eligible dates from valid, compatible lights before selecting calibration frames. Require every flag, report and compatible pin to match on Mac and all four browser layouts. Undo must recover the full original selection. Reject invalid anchors without disturbing the current review. Both hosts failed before the change. [Controls and results](night-selection.md#matching-more-than-one-night). Next interrupt and resume a real M101 stack.

## Faster verified recovery · build 57

Restore a calibrated tile after verifying its record and before preparing flats, masters or registration. A complete replay must perform zero preparation and stay below 600 MB with a lower median over five pairs. With gaps, rebuild maps and restore every remaining valid tile. Require unchanged files and byte identity on successful restart after forced termination. The old code advanced preparation even when every tile was available. [Interruption and replay measurements](night-selection.md#recovery-after-interruption) and [full M101 audit](night-selection.md#detector-means-for-m101) separate synthetic controls, real detector calibration and recorded timings. Next fit rotated natural fields and check independent corner stars.

## Reference sky on registered light stacks · build 58

The Whirlpool light had a valid celestial solution and the CLI matched 31 stars, but the RGB master lost both axes. Preserve the supported solution from the first light for fixed-star alignment, adapting CD, CRPIX and SIP for drizzle. Require unchanged sample values and agreement within 10⁻¹⁰ degrees and 10⁻⁶ pixel on 961 positions per case. Controls cover leading calibration rows, replay, unsolved or malformed headers, moving objects, no alignment and six stored orientations. [Reference grid and independent checks](sky-geometry.md#registered-masters) include identical CLI and browser exports. Next estimate real differential distortion on rotated and dithered fields.

## Full precision in field tables · build 59

All six full-precision development tables were refused. Preserve 256 floating-point coordinates through CSV processing, Undo, bypass, Redo and history import. Keep limits for other operations. Compare identical pixels and residuals using 48 fit stars, 16 checks and at least 500 additional stars, with ≤0.5 pixel RMS and no worse corner p95 on every held-out exposure. [Twelve Omega Centauri trials](omega-centauri.md) passed. Browser exports after a failed nine-pixel perturbation and restored history were identical to the CLI. This is a per-image fit with known correspondences. Next estimate differential field distortion using disjoint exposures.

## Relative field registration · local 60

Similarity failed all five development pairs. Add WCS-guided star matching in Blood, reject sparse fields, degenerate fits, bad guides and folds, then measure independent detector positions. [The frozen test](omega-centauri.md#relative-field-registration) met the 0.5 pixel RMS limit and improved RMS and all populated corner p95 values across six held-out pairs. All 223 Blood tests passed. Next use the same maps for sampling and test coverage, linear samples, flux and SNR independently.

## Integrated recovery and browser checks

At 2445c89b911d49b04eb303f3739d282c0246924a, 219 tests and both local suites passed. Scientific medians for Orion, Asteroid and M13 were 7.58, 23.09 and 210.61 ms. The extended compressed FITS check caught a stale mean digest. Independent Astropy and NumPy comparisons against both builds found all 5,760,000 samples identical. Only the matching CCDSEC, CCDSUM and DETSEC source fields had been added. Check those exact cards, the independent pixel digest and the complete file separately. Chrome and mobile WebKit passed the updated test. The four live interactions with the local Cancel control took 34, 34, 34 and 49 ms with zero drift. Safari in the iPhone simulator completed 30 of 30 cold launches, median 2.138 s and maximum 4.969 s. No production or physical device result is implied.

Both offscreen layouts and both CLI paths replayed the 420-file session. The compact and default key p95 were 2.598 and 8.123 ms. Photo p95 was 43.744 and 66.929 ms with a 129.415 ms maximum during concurrent large-file testing. Cancel took 3.178 and 4.059 ms. Recovery was byte-identical across 2,174,144 samples. The slowest full save and restore took 3.576 s and 3.455 s in total. Individual verification turns peaked at 6.312 ms. Continue measuring input-to-photo and foreground latency under load.

## Sample solved fields · local 61

The CLI refused the option, and the original row bounds missed interior extrema on a curved row. Check a maximum inside the output strip, both axes of rotation, a wrong checkpoint and missing or stale headers. The [first registered development means](omega-centauri.md#sampling-a-registered-pair) agreed with SciPy on every pixel. The small-aperture flux check failed. Improve sampling before the held-out stack trial. The browser, local suites and all 225 Blood tests passed. A separate direct SER test failed after consolidating alignment parsing. Keep `--ser` available without an alignment switch. Both CLI session and exclusive export suites then passed.

## Preserve stellar aperture flux · local 62

The bilinear development means missed the 1% median flux bound. Replace only solved-field sampling with two-axis cubic convolution, change the checkpoint key, test signed lobes, all tile neighbors, extreme values and gradients. The extra rows initially exceeded the strip test. A sign-aware bound passed the original limit. The [six held-out stacks](omega-centauri.md#held-out-mean-stacks) met the prospective thresholds, with zero sample differences and worst median aperture error 0.8283%. Fitted core widths increased on five rotated pairs. Investigate against independently aligned images before claiming a resolution advantage.

## Independent registration comparison · local 63

At 0504a2d45a92274685272b60b2bf504d4046304a the local Mac, CLI, web, geometry, registration browser and 420-file recovery checks passed, including 227 Blood tests. Both CLI recovery results were byte-identical. The [Siril comparison](omega-centauri.md#comparison-with-siril-and-an-independently-resampled-reference) recorded failed registration attempts and insufficient pairs of fitted widths. Keep the 50-star minimum. The independent cubic B-spline registration produced narrower cores across all six pairs. Compare additional samplers and independent fields. The next immediate blocker is an 873 ms queued Escape during a real 61.65 MP registration.

## Pause during high-resolution registration · local 64

The second 61 MP registration held input beyond 500 ms. Move stack ownership off the Mac event loop and stop inside compressed and uncompressed FITS decoding. Reject a late result on cancel, recheck a changed sequence index after pause, handle a missing worker and require exact output on immediate retry. [Timing protocol and six retries](lco-night.md#cancel-during-registration). On a second [cross-midnight observation](tenerife.md#ls-her-v-results), all 1,632 roster decisions and every dark-corrected mean sample matched independent calculations. Keep the missing V flat, spoken access and physical input gates open. Next exercise the real background path with a 420-file session, interrupted tiles, restored selection and CLI replay.

## Explain a resumed stack · local 65

At ac0d5648c25708125b702a4c366999d78ae83d74 the integrated local suites passed with 228 tests, Mac bundle, CLI, web, geometry, M51, HST, registration, frame reader and full session checks. The old receipt did not distinguish restored samples. Require exact replay counts, a clean reset and full-night keyboard p95 within 100 ms. Require both Escape and worker idle within 500 ms and exact CLI replay. [Two 420-file trials using the interactive worker](holomon.md#see-what-the-mac-restored) passed. Next remove the synchronous alignment report and protect sidecars on late collisions.

## Protect reports, sessions and low-space exports · local 66

At d00216275beb3536406e68851e4b7e21e701609f a two-frame report blocked the Mac thread for 2.210 s. The first replacement attempt allowed four winners on a shared target. exFAT then refused even an uncontested new name. [Failure cases and measurements](release-plan.md#alignment-reports-and-storage) cover cancel and retry, CSV and session conflicts, full disk images, interrupted staging and exclusive publication. Evidence distinguishes image-backed volumes from physical media. A forced exit can leave a hidden stage or an empty exFAT reservation. Locks require cooperation. The integrated suites passed with 231 Blood tests, CLI, web, geometry, M51 and Hubble registration, 420-file relink and resumed master. Orion, asteroid and M13 took 8.80, 26.37 and 227.73 ms median with peak RSS medians 16,613,376, 22,003,712 and 49,971,200 bytes. Other local verification ran concurrently. Repeat before a comparative speed claim. Next stop stale checkpoint envelopes and tile writers during a live job.

## Protect a running checkpoint · local 67

A [verified public exposure pair and three disk images](night-selection.md#checkpoint-changes-during-a-run) exposed and then verified the fix for late checkpoint changes. Do not show or save a result when another job marks its checkpoint unsafe. Require one winner for competing reductions, zero leaked outputs on failure and exact recovery. After staging and manifest changes the local Mac and web suites passed, including 234 Blood tests, CLI, geometry, M51, HST and 420-file recovery. With bounded record reads, the Mac suite and complete 420-file trials passed again. Keyboard p95 was 2.484 and 4.060 ms. Escape took at most 3.454 ms and workers stopped within 9.042 ms. Both restored masters matched all 2,174,144 samples and each CLI replay was byte-identical. Paired M101 replay stayed below the earlier 600 MB bound. Keep physical storage tests open.

Next let the browser reduce the same nights without buffering every exposure. The existing limit skips 388 of 420 files and the host requires whole-file reads. Test large selections, bad rows, failed reads, cancellation, retry, relinking and exact CLI agreement. Bound each worker transfer to 16 MiB and require peak linear memory under 256 MiB for the two mono trials. Keep the 100 ms p95 keyboard and 500 ms cancel thresholds. Verify the 52-file LS Her subset and 420-file Holomon observation independently, including emulated mobile layouts.

## Read large FITS stacks in the browser · local 68

At `2448f1964c1f37217d9559fc94445a29f84a36b9` the old adapter required the entire input set, and selecting 420 files skipped 388. Range-only input, a 512-file session with long names and an oversized reply all failed before their respective changes. Request only the bytes the shared FITS and calibration code needs. Preserve selected frames and the reference through cancellation, then reopen verified output. [Measurements, methods and reproduction](web-ux.md#large-fits-stacks) cover LS Her and Holomon on desktop and phone emulation, both engine builds and separate peak memory observations. Grouped calibration and all eight tiled engine reducers match the resident path. For this expanded limit, select **No alignment**. Exercise interrupted reads and altered files during reduction next. Reducing the 52 manual exclusions to one reversible exposure filter is the next user workflow.

## Cull lights by exposure time · local 69

The [local browser integration](web-ux.md#local-browser-integration-after-the-larger-session-limit) at `bf64c199463c594e209d57fdfc7731cc29d74109` passed 234 Blood tests, CLI, web, geometry, access probes, Bayer, DSLR, M51, HST, registration, grouping, relinking and browser tests. The first Safari batch failed on trial 13 and a separate diagnostic batch passed 30 of 30. Keep that risk open. Local median time and peak RSS for Orion, asteroid and M13 were 8.47, 25.92 and 226.31 ms and 16,695,296, 22,020,096 and 50,020,352 bytes, respectively.

Use [a single duration cut](holomon.md#filter-lights-by-duration) instead of 52 manual exclusions. Require no changes on missing times, exact masks and restored pins on undo, and no loss of view precision in a separate CLI list. Earlier code accepted conflicting cards and lacked the operation on all hosts. Both local suites passed with 237 Blood tests. The same 420 files passed compact and default offscreen scenes, headless replay and desktop and emulated phone workflows, with a second accessibility probe at both Mac sizes. Next determine whether re-reading an original during a browser reduction can mix different contents. Require refusal without losing the previous result, exact retry, no increase in the memory limits and preserved cancellation. Keep physical devices, VoiceOver and signing gates open.

## Protect the reviewed stack · local 70

At `e099ef70162c699a330e5fb6ce00db1ea518b6ab` both browser engines integrated a different file from the one reviewed in four of four trials. [File checks, retry and the next alignment gates](web-ux.md#check-the-reviewed-files-again) include retained masters and changed blocks. Local Mac and web suites passed with 238 Blood tests. Across both offscreen 420-file runs the highest p95 for keys, source verification and stack turns was 5.112 ms, 3.522 ms and 3.666 ms respectively. The longest wait for quiescence was 9.219 ms. All 2,174,144 samples and each CLI replay matched the reference. The five concurrent checkpoint changes still failed safely. Verify the integrated commit separately. Next remove the browser size restriction on registration while keeping integrity checks and testing the same public nights. Physical input, spoken feedback, power loss, signing and the production checkpoint remain open.

## Stream aligned FITS nights · local 71

At `a2388ce9c625e21b3a4469abe557a923d8ef222a` the clean Mac, CLI and web suites passed 238 tests, lint, geometry, access probes, Bayer, DSLR, M51, HST, grouping, relinking and browser tests. Local iOS Safari simulator cold starts met the original gate on all 30 attempts, median 2.204 s, maximum 3.838 s. Local median time and peak RSS for Orion, asteroid and M13 were 8.24, 25.70 and 224.73 ms and 16,613,376, 22,069,248 and 49,954,816 bytes.

That revision refused a range-based aligned stack. The [aligned browser tests](web-ux.md#large-aligned-nights) now cover the three public rosters within the memory and interaction gates. The local Mac and web suites passed, including 238 Blood tests. Checkpoint integrity, changed-file rejection and previous-master recovery remain required. Independent correlation exposed a [false match across a field rotation](web-ux.md#the-holomon-flip). Keep the scientific gate open. Fix the correspondence and refusal behavior first, then report actual calibrated transforms and repeat both live and offscreen workflows. This commit is local and unsuitable for release.

### Stop and inspect a bad registration

From `7980dd75526d7c557287de9fd31ac2b359a8b452`, [Holomon](web-ux.md#review-a-failed-light) now stops at an ambiguous image and can recover a half turn on the remaining inputs. Failure controls include wrong frame number with a non-first reference, geometric ambiguity, clustered defects and a short touch target. Local Mac and web suites passed with 246 Blood tests. All three registered Node runs reproduced their CLI master and raw report. The masked holdout passed, the untouched independent star set missed the coverage gate. Do not close the field milestone. Next use actual calibration and reference order in reports and compare every integrated pixel to SciPy. Require the exact CSV across hosts, no stale output after cancel or source change, and calibrated samples within one float32 ULP of the specified sampling and reduction. Retain the separate external accuracy gates. No release or CI action.

### Report the calibrated registration and exclude missing coverage

The clean `917d855cfacf749cc5597e2ac2bfb65e297ba8bd` checkout passed the local combined build, installed-layout probes, scientific and browser exercises and 30/30 local iOS simulator Safari launches. Median was 2.166 s, maximum 7.723 s including Safari and accessibility observation. No physical phone or spoken VoiceOver result.

[Calibrated geometry](web-ux.md#calibrated-geometry) addressed the raw-only CLI, Mac and browser failure. Corrected the one detector-boundary sample outside the original one-ULP gate and a stale Mac report overwrite after the pin changed. Local Mac and web suites passed with 249 Blood tests. All six registered browser workflows matched calibrated and raw CSVs and complete CLI output. Recheck in a clean local tree. The earlier alignment holdout is a single discovery field.

Next compare Holomon with Siril 1.4.6 at the same input order, first reference, median masters, similarity, linear interpolation, no rejection, no normalization, one processing thread. Record failures and subsets, runtime, peak resident memory, scratch use, residuals, background, FWHM, SNR and flux. Require every selected light in the comparison. Separate positions used in registration from deliberately hidden ones. Keep the existing acceptance criteria and retain adverse comparisons. Continue to require separate DSLR, mono narrowband and moving-object trials before release.

The clean `1afa5e3535cd3eec6803dfed957bc70b85be99dc` integrated checkout passed the two local suites, UI probes and 30/30 Safari simulator starts through a stretch (median 2.216 s, maximum 4.056). The web check used local generated assets.

[Reference storage](holomon.md#reference-storage-and-timing) removes a repeated guide search and one retained detector image for streamed shift, subpixel and rotation + scale integration and reporting. The previous build failed the new retained-pixel assertion. The revised code keeps sparse votes, sensor dimensions, error ordinals and WCS cards. A rejected input leaves the next light usable. Local app, 251 Blood tests, checking, lint and web suite passed. LS Her, Holomon and Whirlpool reports and masters matched the preceding build exactly. Independent resampling of 26,710,208 pixels agreed within one float32 rounding step. Node Wasm reproduced all three masters, raw reports and calibrated reports. On 368 real inputs the Mac report worker recorded maxima of 15.509 ms for paint, 9.341 ms to acknowledge cancel and 14.955 ms to stop.

The [full comparison](holomon.md#matched-registration-across-a-meridian-flip) on Holomon detected four dropped Siril frames despite a zero exit code. Keep this failure visible. Five fixed common-light trials reproduced the pixels, with median 15.254 s vs 27.865 s and median peak RSS 96.797 vs 3,125.559 MB. Registration p95 on masked stars was worse here, 0.34565 vs 0.31206 px. The [flat check](holomon.md#why-the-flux-scale-differs) reconciles the 0.75% difference in aperture flux without changing either master. The masters were acquired the next night. This limits conclusions about calibrated photometry.

Chrome desktop and WebKit phone emulation completed the public 420-item review, duration undo and retry, failed-light review and recovery, reversed relinking, exact raw and corrected reports, cancellation and fresh FITS reopen. Arrow p95 was 12.91 ms on Chrome. Report cancellation took 36.26 and 35.97 ms. Integration cancellation took 36.17 and 41.37 ms, retry took 32.684 and 26.418 s. Browser timings include concurrent local activity. Physical input, VoiceOver and stable distribution are still open.

Next address the measured centroid tail under the [prospective tests](holomon.md#independent-fields-and-the-next-accuracy-gate). Keep the two reserved observing nights separate. Compare the next integrated revision locally and leave remote actions batched.

The clean `4f67773c7dfcbfe5f71ae78cc2556c88e2128d15` local checkout passed the integrated build and 30/30 local Safari simulator starts with a stretch tap. Median 2.202 s, slowest 7.248 s including launch and accessibility observation. Retain the slow start.

[Profile refinement](holomon.md#profile-refinement-on-the-development-night) reduced the raw and calibrated RMS and corner p95 without changing the half-turn count or accepting 275. The first proposed model and a brightness-weighted variant missed the stated criteria and were discarded. 255 tests and both local suites passed. Direct comparisons caught changed residual text on LS Her and signed zero on Whirlpool. Both integer transforms agreed numerically, the counts were unchanged and both FITS outputs were byte-identical. Holomon changed as expected. SciPy independently reproduced all samples within one rounding step before updating the browser digest. All three Wasm integrations reproduced the new reference masters and both reports exactly. Offscreen Mac measured maximum paint 13.236 ms, cancel 10.364 ms and stop 15.935 ms for the full calibrated report. Local Chrome desktop and WebKit phone emulation including review, reversed relinking, exact reports and fresh FITS reopen passed. Arrow p95 was 13.76 ms on Chrome. Report cancel was 37.70 and 38.68 ms, integration cancel 35.80 and 36.00 ms, retry 34.384 and 27.929 s respectively with concurrent work.

Next follow Max's editor priority on Mac and web in three passes. Develop, Stack, then inspector, export and recovery. Keep the independent fields reserved for after those passes, along with precision of calibration failure messages, profile cost and worst-error review. No change to release gates or remote batching.

## Editor controls and wording · local development

[Develop verification](editor-controls.md#develop--local-checkpoint-1) compares the original Orion view at `4f67773` with the first UI changes over `8d93611`. The photo retained its size and pixels on both Mac widths and seven browser sizes. History state, accessibility selection, keyboard focus, reversible preview and image controls passed their focused checks. The local suites passed. The wider landscape workflow caught an overlap between Help and the short Stack header. Resolve this in the Stack pass before merging locally. Inspector, export and recovery follow.

[Stack verification](editor-controls.md#stack--local-checkpoint-2) over `f31dde4` resolved the compact header and result overlap. Both engines passed the nine layout sizes. The Mac bridge checked the disabled arrow, workspace and history changes. Desktop and phone emulation each completed a 420-file cancellation, retry, reversed restore and byte-identical fresh master reopen. Native tests passed 259 cases. Continue with the inspector, export and recovery pass.

[Inspector, export and recovery](editor-controls.md#inspector-export-and-recovery--local-checkpoint-3) over Stack `05541528` passed 264 native tests, zero lint findings, both web builds, native bridge activation and the seven-layout browser exercise. The new tests decode signed RGB and headers, match bypass, edited and automatic outputs, and repeat export after a failed replacement. Mac retains its edited fallback when stretch is off. Browser Preview stretch still applies auto explicitly. Matched Develop images had zero differing interior pixels at nine sizes. The 420-file rerun reproduced both reports and the master. Repeat clean checkout and installed checks before resuming the reserved science inputs. No push, Actions query, tag or release.

Fresh `7c294279` [integrated editor evidence](editor-controls.md#integrated-verification--29-december-2026) covers 264 tests, the installed bundle and CLI, paired renders, simulator and browser recovery. Local CLI medians for Orion, Asteroid and M13 were 12.63, 29.29 and 237.56 ms, with median maximum RSS 16,629,760, 22,085,632 and 51,118,080 bytes. Scientific checks included the M17 sensor samples, Omega paired positions and the registered WCS. Keep these timing samples separate from matched field comparisons. Resume the reserved WASP-11 and HAT-P-36 fields with this executable before further fit changes.

The [reserved field protocol](holomon.md#reserved-field-protocol--locked-before-pixel-inspection) fixes the executable, inputs, rejection policy, minimum coverage and calibration tolerance before independent tests. Retain all misses. Additional model development needs new disjoint validation data.

## Reserved registration checks · local 76

[Measured on two new nights](holomon.md#two-reserved-nights--29-december-2026) using the installed `7c294279` with no fit changes. Both full gates returned failure. Preserve the WASP-11 coverage deficit and two uncertain acceptances. The HAT-P-36 masked RMS of 0.435942 px covers all 192 target exposures. Its 178 Shift warnings warrant the independent small-angle analysis there. Original hashes verified. Recheck missing calibration metadata diagnostics on both fields next, keeping strict refusal and the two exact manual reference results.

## Diagnose a strict group and keep the last result · local 77

Over `1b46323d`, [group recovery](night-selection.md#diagnose-a-strict-group--29-december-2026) passed all 269 native tests, checking, zero lint, relocated app and CLI, both web builds and workers. Six browser sizes reached the exact source row with keyboard or touch and recovered the signed master. The Teide B/V and pinned registration exercises, Stack controls and nine-size gesture and layout run passed. Both reserved nights still refused uncertain calibration with no output. No change to numerical acceptance. The installed build is still `7c294279` pending the next local integration checkpoint. Next measure foreground input throughout a complete real night and through calibration and registration. Retain the single-step and interruption gates and collect all misses.

## Full-night asynchronous review · local 78

Measured [all 420 exposures and the registration failure](holomon.md#foreground-results--29-december-2026) on `7eebccd6`. The two alternating pairs passed in both window sizes. Desktop Chrome and WebKit phone emulation matched the CLI. This covers the interactive queues with simulated events. Investigate obsolete plain FITS reads and busy detector quality scans next. Retain all measured exposure positions and exact flag, quality and result comparisons.

## Cancel a superseded preview · local 79

Base `6361765a`. The regression test for cancelling a plain FITS decode failed on the previous reader. The first implementation slowed the real night, and a native SER test in a shared module broke the web build. [Reader and peak measurements](lco-night.md#interrupt-a-superseded-frame--29-december-2026) include the failed timing and five-pair rerun. Keep the native index test in the native reader. The rebuilt candidate passed `make mac-test web-test` with 274 tests, checking, zero lint, relocated app, CLI, headless renders, Wasm, editor and worker plus the separate Astropy Rice check.

Repeated [the 420-input trials](holomon.md#foreground-results--29-december-2026) once per size. In compact and default order, p95 navigation was 2.570 / 4.449 ms, p95 replacement photo 47.123 / 47.685 ms, cancellation 2.437 / 3.409 ms and idle 12.602 / 13.500 ms. Chrome desktop and WebKit phone emulation recovered from the failed light, reversed the source order for relinking, matched both reports and reopened the same master. Stack cancellation took 35.69 / 41.78 ms. All four masters matched `d84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e`. These are local results. No install or remote activity for this change.

Next reproduce the [noise-weighted memory and restart limits](weighted-nights.md) on the same inputs. Keep the second strict camera acquisition, physical interaction, accessibility, independent registration checks and distribution gates open.

## Weight a night in tiles · local 80

Base `c70b476e` with binaries compared to `e0a4af26`. [Weighted measurements, failures, recovery and commands](weighted-nights.md) include all three local paths. On the repeat run the median peak increased 1.80% and worst peak 2.92% for 10× as many lights in a single group. [The pin now sets the sky level](editor-controls.md#sky-reference-without-alignment) even when registration is off. Matched renders led to an additional 60 px minimum for normal short-screen lists as well as errors. Local `make mac-test web-test` passed 277 tests, checking, zero lint findings, native relocation and round trip, and both forms of the browser engine. The first coordinate rerun used an incorrect data folder. Repeated with the original Tenerife file. NumPy, wcslib, compressed rows and tiled recovery passed. Previous obsolete reader p95 107.746 ms and current 0.367 ms on 61 MP. The 420-file quality CSV stayed exact.

Repeat of [the failed-registration night](holomon.md#foreground-results--29-december-2026), one run at each Mac size. Compact and default browse p95 2.917 / 4.338 ms, preview 45.950 / 47.537 ms, cancellation 2.625 / 3.802 ms, reader idle 12.780 / 8.961 ms. Stack 20.066 / 19.749 s. Peak RSS 167,378,944 / 186,859,520 bytes. Local Chrome and emulated WebKit phone recovered after frame 230 and reproduced the 36,541-byte raw and 36,583-byte calibrated reports. Maximum cancellation 42.10 ms. Final retries 30.227 / 24.406 s. Both fresh reopens matched the full reference hash `d84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e`.

Next exercise [the reserved independent camera](independent-nights.md) in strict Night mode. Check actual readout compatibility, test the larger master group and measure responsiveness before advancing beyond the development split. The output buffer, many-night maps, native hardware interaction, physical phones, signing and distribution remain open. No new installation, CI query or public release for local 80.

## Summed detector reads · local 81

The clean integration of `d78d95ab` passed 277 native tests, check, lint, relocated bundle, outside-checkout CLI, offscreen renders and the web suite. The 115-file Noise weighted retries took 3.331 s in Chrome and 3.316 s in WebKit touch emulation with maximum cancel acknowledgement 44.05 and 43.14 ms. No publication or CI polling.

Base `54cdac9c`. [Frozen Sutherland protocol and development evidence](independent-nights.md). Reproduced 23 read failures and a 1,953.83 ADU calibration excess. Shared lossless 32-bit Rice decoding, checked read counts, matched detector modes and per-read bias correction now cover resident, disk and both web paths. Changed arithmetic invalidates stale checkpoints. Saved raw darks retain a common summed count. A mixture without one meaningful count cannot masquerade as one read. Added CLI collision preflight for stack and calibration. The calendar boundary remains explicit.

- Development inputs only. Native, CLI and browser mean matched independent NumPy exactly. Refused malformed metadata, invalid inputs, stale restart tiles and publication collisions. Initial compact captures cut off the night and read count. The inspector now wraps complete fields and separates the fixed action from the scrolling pane. Checked text and bounds on both Mac sizes.
- Local check, lint, 280 native tests, Mac bundle and web checks passed together. Astropy Rice regression covers rows of 16 and 32 samples, 16- and 32-bit words, offset, signed, wrapped and unsigned data, fractional scaling, unrepresentable physical counts and malformed heap descriptors.
- Next finish hashing the full-frame non-validation controls. Reconfirm the complete role manifest and preserve the original split. Freeze the tested code and protocol before the one-shot reserved evaluation. Keep larger group latency, physical accessibility and distribution gates open.

Integrated `c37eb2107f67dbaee2cb616b01bf36e9d0eeeab9` locally, preserving the three files on main. Four matched Mac pairs verified locally. On the same 72 inputs the [Siril comparison](independent-nights.md#compare-the-input-scale-before-timing) separated a direct compressed round trip from five pairs on a common scale. Next measure [large group and full detector turns](large-calibration.md). Keep the held-out lights sealed and complete the role and timing checks with the remaining full-size negative controls.

## Local 82 · Interrupt large calibrated stacks

Base `c37eb210`. [Timing, references and recovery](large-calibration.md). A 61.65 MP detector initially blocked two turns for 615 and 567 ms and a 129-bias MAD group reached 111 ms. After splitting work, the longest read was 22.01 ms and the longest MAD integration turn 15.73 ms. Five cases matched their earlier FITS bytes and independent NumPy samples. Two additional red tests caught a skipped cursor update and an invalid source switch. Both now pass.

`make mac-test web-test` passed, 283 native tests including the new failures. The relocated bundle, outside-checkout command, Rice corruption controls, median comparisons, native worker cancel and retry, desktop Chrome and phone WebKit, reversed session relink, landscape and group recovery passed locally. No CI, deployment or installation change in this batch. The user's toolbar brief and iOS files stay separate. Next bound the CLI output allocation and finish the Sutherland development inventory before opening any held-out images.

## Local 83 · Bounded CLI FITS output

Base `e8a937a`. [Measurements and failure tests](stream-output.md). Verified the streamed tiled CLI against 35 before/after files. Full-frame median peak fell from 503,021,568 to 10,371,072 bytes with 11.4% more elapsed time. The first implementation published a deliberately altered open stage. The corrected build rejected it. Three real low-space disk images, live checkpoint races, interrupted Tenerife B resume, calibrated Bayer, the 115-file browser session and outside-checkout command passed. Final `make mac-test web-test` passed 285 native tests, checking, lint and Mac and browser-host checks. The relocated app still emits a macOS sandbox-extension warning while rendering both requested images. No new installation or remote activity.

Next address [multiple calibrated nights](many-nights.md). The initial timed synthetic cases at this revision reproduced >4× RSS growth on both paths. Separately, `info` on the Tenerife master used 495,501,312 bytes. Complete the remaining public Sutherland inventory before reserving a held-out run.

## Local 84 · Multiple nights · 29 December 2026

Base `eebd31dd`. [Protocol, paired data and hashes](many-nights.md). Prior code failed all four growth limits and the browser rejected 50 files. Five timed pairs for each mode and night count now pass the median and maximum 10% growth gates. Ten-night peak RSS was at most 30,244,864 bytes. Both outputs matched the prior CLI, independent NumPy within one float32 rounding step and exact browser replay. The 19.8% and 22.1% median wall time penalties remain open. Verified 31-input and 50-input Mac workers at both sizes, Chrome desktop and WebKit phone emulation including changed input, pause, cancellation, retry and exact export. Local `make mac-test web-test` passed 287 native tests, checks, lint, CLI and rendering checks and browser regressions. Real nights, cold device responsiveness, signing and delivery remain separate gates.

## Sutherland development freeze · 29 December 2026

[Complete controls and frozen code](independent-nights.md#development-freeze--29-december-2026). Local `f1f362a` reproduced the original and intermediate results before accessing any reserved light. Native 72 of 187, eligible browser 72 of 112. Zero selection errors, exact mean and recovery. Next retrieve the 23 held-out lights by frozen archive identifier. Preserve the first validation and combined results independently.

## Sutherland validation and complete night · 29 December 2026

[First validation and combined results](independent-nights.md#sutherland-reserved-lights--29-december-2026). Unchanged `f1f362a` engine with `8787d627` evaluation code. All 23 reserved lights passed separately, then all 46 lights together with 49 common calibration exposures. Exact independent mean at every pixel, no selection errors, exact recovered and reopened output. All 210 files checked before and after the full native run. Browser tested all 135 within its published limit. Maximum observed cancel 38.89 ms across the two runs and three editor configurations. Physical devices, accessibility and astronomical registration remain separate. Use the [one-Mac setup](../docs/stable-setup.md) for clean packaging.

## Local 85 · Inspect large results · 29 December 2026

[Protocol, checksums and five-run measurements](inspection.md). Base `e953fd5` with the `f1f362a` engine. The prior CLI exceeded 32 MiB on all ten large inspection cases. All pass after switching to regional reads. The restored 9576 × 6388 FITS result peaked at 9,568,256 bytes for `info` and 7,471,104 for `header` on the final candidate. All output bytes identical including SER and JPEG fallbacks. Verified long headers, equal-length changes, damaged last rows and nonfinite final samples. A 16-bit Rice bias took 1.37043 s for statistics versus 0.71872 s before. Keep this throughput cost visible. Local `make mac-test web-test` passed 290 native tests, checks, lint, relocated app, renders and web regressions. Built CLI SHA-256 `844129d3d98ff9cc3b21975e5f27072021237dae850407dca3e487bb7d8b3941` reproduced both Sutherland results and the restored Tenerife report outside the checkout. The installed preview remains the earlier editor checkpoint.

## Local 86 · Relative maps without sky coordinates · 29 December 2026

[Protocol and development freeze](unsolved-fields.md). Local base `d0acb11`. CLI `star-field` and `star-pairs` recovered all five development pairs without sky metadata. External RMS 0.057602–0.090301 pixels after excluding all possible seed peaks. Fixed two false acceptances before freezing. Added both new Blood units to the web build after the first integrated check failed to resolve the shared seed. Repeated `make mac-test web-test` passed 294 native tests, checks, lint, Mac and web suites. Next score the frozen reports on the six validation pairs, then integrate applications of the map in the editors.

[First evaluation](unsolved-fields.md#first-evaluation-of-the-frozen-star-only-model) on `2c63a02` passed all six prior WCS test pairs with the sky metadata removed. External RMS 0.052160–0.115829 pixels and no worse populated corner p95. Next expose the choice to the Mac, CLI stack operations and browser. Keep the existing Solved field command strict.

## Local 87 · 29 December 2026

[Star patterns](unsolved-fields.md#local-87--apply-the-map) covers raw and calibrated map application, mismatch rejection, [editor checks](editor-controls.md#star-patterns--local-87) and failure recovery. The next step is the six reused image-quality cases and five matched Siril trials per pair. Keep every failure visible. Global registration is still open.

A second issue surfaced when replaying the old solved controls. The metadata reader and tiled stack disagree on a symbolic link to an intact FITS file. A regular APFS clone of the same bytes worked. Reproduce with relative, absolute, missing, cyclic and retargeted inputs. Require safe regular input reads or an explicit refusal, no stale checkpoint acceptance, no destination traversal and no changes to originals. Record this separately before proceeding to joint distortion.

**Frozen `5cfb7c92`.** All six reused pairwise means matched the independent samples. [Five alternating trials per pair](unsolved-fields.md#matched-runs-without-sky-coordinates) completed 30/30 here and 15/30 in Siril. The dither failed the paired SNR comparison. All six fell short of the WCSLIB reference. Keep 0.5 open. Next isolate input link handling, then compare registration geometry and resampling separately before joint fitting.

## Local 88 · Linked images

[Read paths, file identity, editor replay and checkpoint controls](inspection.md#local-88--explicit-links-to-images) passed locally on Apple silicon. No deployment or installed-app claim. Next isolate field geometry and sampling on development images. Use the same coordinates for each kernel and the same kernel for both geometries. Require common-star comparisons, no additional loss of sky SNR beyond uncertainty, ≤1% aperture bias and preserved stellar width. Keep the failed [external comparison](unsolved-fields.md#matched-runs-without-sky-coordinates) and test joint registration separately.

## Local 89 · Star patterns resampling

[Fixed-coordinate controls, sampler, thresholds and rerun](field-sampling.md). The four-sample method failed even with independent coordinates. The six-sample implementation passed five development pairs and preserved all 11 Solved field means byte for byte. Continue with the reused validation images at the frozen revision and a separate acquisition before generalizing. Preserve the earlier failures. No change to deployment, public versions or the installed build.

**Frozen `81081153`.** The [six reused pairs](field-sampling.md#frozen-81081153--6-reused-omega-centauri-pairs) met all numerical gates, including the previous dither failure. Five repeats each completed 30/30 here and 15/30 in Siril. The comparison exited 1 because three Siril registrations were missing. Next predeclare independent WFC3/IR data and disjoint external checks. Keep the SNR row open through that test.

## Local 90 · Independent WFC3/IR fields

[47 Tucanae selections and failure criteria](tucanae.md) locked from metadata before downloading the selected exposures. First collect seven development files, test the controls and freeze the measurement code. The other 11 stay reserved.

**Selection `2ea305e5`.** [Four development comparisons](tucanae.md#development-evidence) caught a generalization failure. Both WCSLIB and Siril had higher sky-only SNR in all four. The geometry gate failed in two. All 4,112,784 pixels matched the corresponding independent means. A new tile check also covered partial rows, both field kernels and missing overlap. Review suggested that a rotation outside the field map could clip tiles. The explicit test passed because both projection and bounds use only the field when present. Continue sampling checks across both development fields, then joint geometry. Preserve all 11 reserved exposures.

A second clean output directory reproduced all four statistical summaries byte for byte and the same ten failed checks. The integrated Mac and web suites passed with 299 Blood tests. These suites do not replace the field checks.

## Local 91 · Constrained interpolation

[Development controls and selection](tucanae.md#eight-sample-interpolation) after `13cc1911`. The 300-test local gate passed, as did all nine image-quality comparisons. More computation and a small aperture bias remain costs. Two geometry failures are unchanged. Freeze and measure reserved and reused inputs separately. The next engineering task is bounded registration across overlapping lights, with explicit ambiguity and disconnected-field rejection.

**Frozen `c4390788`.** All [reused Omega Centauri controls](tucanae.md#frozen-c4390788--reused-omega-centauri-controls) met the quality thresholds, with three incomplete Siril matches. Preserve the digest of each new 47 Tucanae original. Test under the frozen measurement code independently of local speed work.

**Independent `c4390788`.** [Six reserved 47 Tucanae pairs](tucanae.md#reserved-47-tucanae-results) passed sampling, including independent sky coordinates and all Siril 1.4.6 comparisons. The two affine ties failed strict geometry improvement. Neither those nor the earlier development corner regression is closed. Keep these cases frozen. A joint model needs its own independent sequences.

## Local 92 · Bound the matcher

[Matched timings, storage bounds, exact replay and remaining cost](tucanae.md#local-92--registration-memory-and-interpolation-time). Preserved all 21 means and 42 reports against `c4390788`. The optimized candidate completed the integrated 301-test gate. Next build a sequence graph and prove that an intermediate frame connects two images without direct reference correspondence. Keep the pairwise methods and all original field measurements available.

## Local 93 · Joint registration

[Active sequence queue and failure tests](joint-sequences.md). Begin with the CLI geometry diagnostics, then integrate the same fit on all paths and test independent scenes. Retain every direct mode and earlier result. This is local work.

The [joint CLI diagnostic and development audit](joint-sequences.md#development-audit--local-93g) passed the bridge, conflict, negative, eight-light RGB, two disconnected HST fields and independent dense comparisons. Local 93g passed `make mac-test web-test` with 304 tests and zero lint findings. Seven of nine passed the external gate. Two dithers regressed at the corners. No publication. Next integrate sampling and recovery in all clients and resolve those external failures before acceptance.

## Local 94 · Overlapping stacks

[Sampling, corrected reports, restart, failure recovery and matched editor captures](joint-sequences.md#local-94--sampling-and-editor-integration) passed the integrated pilot. One rounding-step difference over 2,338,916 samples. Mac and web preserved all 16 photo regions. The focused AppKit probe checks real accessibility roles and actions. VoiceOver and device checks remain distinct and open. Keep both dither regressions open. Rebuild the lint-clean candidate and compare with the pilot before continuing the accuracy work. No push or CI.

Local 94 clean `a42751fd` passed the [integrated rerun](joint-sequences.md#local-94--clean-integrated-rerun). All four masters matched the pilot byte for byte. Continue the [dither investigation](joint-sequences.md#local-95--dither-investigation) on development data only. Keep the two 0.5 failures open.

## Local 95 · Shared camera

[All nine development lights](joint-sequences.md#local-95--measured-development-result) passed the external checks. One RMS was 0.000067 px higher than the previous joint solution. 309 tests, no lint findings, matched reports and masters, no CI. The [60-light replay](joint-sequences.md#local-96--long-sequence-regression-before-repair) produced identical Mac and CLI output but missed interaction and memory targets. Next bound pixel combination and repeat both sizes, then freeze for independent verification.

## Local 96 · Long registered jobs

[Reusing the star index and limiting work between turns](joint-sequences.md#local-96--reusing-a-star-index) reduced the slowest p95 to 9.60 ms on 60 repeated lights. All four offscreen cancellation, session and reopen checks passed. Five alternating pairs gave 7.59% and 6.97% raw peak growth from six to sixty for Mean and Weighted. Cross-version replay and two missing tiles reproduced both files exactly. 315 tests, zero lint, all 16 photo regions matched, nine of nine development lights passed. Earlier failures and measured ranges remain in the ledger. Next freeze independent acquisition checks and measure the remaining methods. No remote release or CI.

## Local 97 · Independent comparison

Freeze [the seven-product comparison](joint-sequences.md#local-97--independent-visits-frozen-before-retrieval) at `c7474c3`. The development script and Siril controls pass. Retrieve the held-out products only after committing this plan and record their hashes. Separately, [three compact failures](joint-sequences.md#local-98--combination-failures-before-repair) require gathering and yielding within an output tile. Synthetic or repeated tests cannot replace validation on new observations.

[Reserved visit result](joint-sequences.md#local-97--reserved-visit-outcome) for `c7474c3` using `06a11a6`. The sample oracle was exact but three of five lights regressed in at least one populated corner. Only 93 common independent stars qualified. Retain the 100-star and original corner requirements. Five paired timed trials completed for both engines. Report the scope in the [compatibility matrix](../docs/compatibility.md). Resume development on separate observations and require a new freeze.

## Local 98 · Deep registered combinations

Reproduce the failed Median, Sigma clipping and Trimmed mean latency gates, plus Maximum and Rejection. [Deep combination and interruption](joint-sequences.md#local-98--deep-combination-and-interruption) records the failed pilots and the integrated CLI digest. Require exact old/new files, reports, old checkpoints and rebuilt gaps. Test both Mac sizes and local desktop and phone browsers. Keep p95 ≤100 ms, cancel ≤500 ms and unadjusted median RSS growth <10% from six to sixty lights. The independent field gates remain open.

**Local result.** Five paired comparisons of each reducer preserved every FITS byte and both reports. Unadjusted median growth was 0.096–0.67%. Across ten 60-light offscreen trials, p95 ≤10.05 ms and cancellation ≤9.43 ms. [Older checkpoints, the first browser failure and the successful second run](joint-sequences.md#checkpoint-recovery-and-browser-cancellation) include the 160-frame regression. A separately failing endpoint rounding test now passes. After both fixes the local CLI SHA-256 was `01e99aa33ebf12cf2d56e5486981a3502dd90b43472a90388f6746610e61a96f`, including the detector metadata change below. All 320 tests, lint, `make mac-test web-test` and both Wasm targets passed. The independent comparison matched all 2,338,916 samples. Sixteen photo crops were identical. Six-light browser cancellation took 32.69 and 34.85 ms. Six and sixty lights reproduced every recorded master and both reports for each reducer. All five 60-light retries on both desktop Chrome and emulated phone WebKit matched CLI export and reopen. No remote or physical device result.

## Local 99 · Detector limits and a second full-frame acquisition

A real trim lost its saturation threshold. Preserve `SATURATE`, `MAXLIN`, `RDNOISE` and `DARKCURR` through exact geometry changes. Check their removal on a combined master. The new failing round trip now passes, included in the Local 98 integrated run. [The M83 blue pilot](independent-nights.md#m83-blue-development-pilot) produced 61,018,176 exact detector results with two successful offscreen Mac exports. Require the same controls for all eligible development and reserved bands, ≤1 float32 step on every pixel, exact resumed files, unchanged originals, p95 ≤100 ms and cancellation ≤500 ms. A 600 s dark, browser support at 61 MP, other cameras and direct accessibility evidence remain separate gaps.

[Freeze on the three development groups](independent-nights.md#m83-development-result-and-validation-freeze) at `858cf7d`. All 183,054,528 output samples agreed exactly with NumPy. Six Mac exports were identical to CLI, including resume. The slowest measured UI turn was 55.94 ms. Proceed with the declared 35 reserved lights on that revision.

## Local 100 · Unknown wide fields and reversible coordinates

[Solver, development failures, editor evidence and evaluation protocol](sky-index.md#editor-integration-and-additional-field-selection). Base `e82c9f8`. Local Apple silicon `make mac-test web-test` passed 330 Blood tests, checking, lint, both Wasm builds and editor integration. AppKit adapter checks passed at both sizes. All nine additional registration geometry gates passed. Mac and browser photo regions matched the pre-feature renders. The 16 unknown fields preserved all pixels and the two engines produced byte-identical FITS. The reference suite still fails on one detector and six overlapping pairs. No release or stable accuracy claim.

Freeze the source, reference, ordered selections, thresholds and assessment at the commit containing this entry. Next verify a clean build, run the 20-field additional challenge and the original 24-field reservation without tuning, record every result, compare the installed build and continue with outstanding tests. Keep M83 reserved and combined reductions on their independent freeze. Remote workflows remain paused for local integration.

## Local 101 · Short-screen exclusion and independent export checks

Clean `3b87909ccedab837009b3058b27836545c1f82a8` rebuilt the identical Mac binary, passed both local suites and the three corpus smoke benchmarks. The wider browser run then failed on the [first frame](web-ux.md#frame-inclusion-on-a-short-phone) and the [whole file](lco-night.md#public-bias-pair-after-camera-mode-preservation). Both reproduced independently. The correction changes CSS and tests. The integrated rerun passed 330 Blood cases, checking and lint, `make mac-test web-test`, both touch paths and both Rice exports, the 48-star and blind cases, pinch, drop and accessibility adapters. The drop probe printed sandbox-extension warnings for synthetic events. Physical Finder drag, VoiceOver and trackpad remain unverified.

The remaining clean-run checks included DSLR, sensor, WCS, session replay and 30/30 cold Safari launches on a disposable iOS simulator. Elapsed time through the accessibility observation was 2.078/2.176/3.956 seconds minimum/median/maximum. That simulator run preceded the checkbox change. Rerun after integration. The installed local 0.4.13 build 59 now uses the frozen Mac binary above. Checked no running instance and the previous bundle, preserved it through an atomic exchange and verified the ad hoc signature and CLI link. Fresh isolated Develop and Stack windows each reached observed readiness in 0.51 s. From outside the checkout, tested help, version, bad input, export collision, rotation, calibration and exact sky-index plus solved FITS repeat. No new public tag, CI, upload or deployment.

Continue [TESS acquisition and verification](sky-index.md#frozen-start) and M83 on their own pinned revisions. Independently collect public standard-star fields and define disjoint photometric checks before tuning.

### Clean integration after the touch fix

Clean `cfc48e6f98d8094713026899c9aa8e33fc5145d7` passed `make mac-test web-test`, 330 Blood cases and zero lint findings. Mac and installed CLI binaries matched the `3b87909c` build. Orion, Asteroid and M13 smoke medians were 9.95 / 34.80 / 256.52 ms with median peak RSS of 16,793,600 / 19,087,360 / 49,332,224 bytes. These samples do not establish comparative advantages. The wider run passed cold worker and cancellation checks, compact landscape touch, relink with replacement refusal, sensor phase and DSLR checks, Rice, WCS, group filtering, detector, app adapters, revision and export comparisons. Repeated simulator Safari 30/30 on the integrated revision, one document and engine request per launch and stretch confirmed each time. Seconds through the accessibility observation were 2.073 minimum, 2.174 median and 7.310 maximum on attempt four. Preserve this outlier. This does not measure phone hardware or VoiceOver usability.

All 16 stripped development fields exported identical bytes from Wasm and CLI. Chrome and WebKit matched 269 stars with 60 checks at 0.103 px RMS on the first field. Cancel acknowledgements were 2.40–12.50 ms and all four exports agreed. Matched native and browser renders preserved image pixels. Agreement between engines does not clear the separate [reference failures](sky-index.md). No remote checks requested.

## Local 102 · Independent standards

The [six field plan](standards.md) fixes public image identifiers and checksum records, standards, unknowns, goals, disjoint validation and failure reporting before image transfer. Two VizieR queries returned all 237,459 rows in different orders. Every record agreed after sorting by ID. Start with the four development files and the frozen `3b87909c` binary. Keep TESS on its own frozen index and M83 on `858cf7d` while collecting these results.

### Blind challenge

The [separated TESS fields](sky-index.md#five-separated-sectors--frozen-run) failed the 19/20 gate with 18 correct and two refusals. Disjoint against development and within the challenge, 510/510 pairs. All 18 accepted products matched between CLI and Wasm. Keep the original reservation independent and leave 0.6 open.

## Local 103 · Quantized science rows and unsigned masks

The first dithered float fixture failed at the generic CLI reader. [The extended reader](standards.md#local-103--individual-compressed-images) uses each tile's original phase, per-row scale and zero, checks full descriptors before use and preserves integer precision refusal. The initial float, byte and mixed-depth controls passed. Additional regressions cover partial reads, seed rollover at 10,000, nonfinite scales, overlap, unused GZIP offsets, altered headers, unsupported blank sentinels, truncated tables, stacked means, resume and restart. Native and Wasm produced identical bytes on five synthetic images and both in-memory and range-read stacks. Chrome desktop and WebKit phone emulation retained the previous image on failure, exported linear FITS exactly and reopened the file. The public LCO bias-pair checks passed again.

The integrated `make mac-test web-test` run passed 332 cases, checking and lint. CLI SHA-256 `33c330e2182be0e34d8a9f02a54e98be647aad079d6b6931c9dd77a1833373c9`. In matched native 760 × 590 and 1170 × 800 renders of the synthetic 1024 × 768 field, the only changed pixels were in the filename at the bottom. [The independent photometric baseline](standards.md#development-baseline-and-row-decoding) still fails on RU149, multiple extensions and internal archive checksums. No validation pixels read.

### Original blind reservation

The [frozen reservation](sky-index.md#original-reservation--frozen-run) failed with 16 accurate of 24, two inaccurate acceptances, two refusals and four fields with no eligible exposure. Four camera edges failed separation. Preserve denominators, investigate on independent data, and keep the status experimental.

### Local 104 · Extracting a FITS image

[Development observations, failure tests and reproduction](standards.md#local-104--explicit-extraction). On the integrated working tree based on `75df268b` the CLI SHA-256 was `c2123cb670d10ed9395c728a0970fa70a0663def1be6665809b7d02f41938f54`. `make mac-test web-test`, integer and dithered Rice tests, five-image Wasm comparison, stack/restart, three AppKit probes, touch layouts, worker extraction, original and generated Mac runs passed. The two matched Measure renders against an uncompressed reference differed only in filename text at both window sizes (2× captures, bounding boxes 116,1038–161,1059 and 116,1458–161,1479). The added mid-write cleanup test brought the focused rerun to 335 passing cases with zero lint findings. Web tests and all six layouts passed again after clearer download wording and hit testing the visible control edges. The original science checksum audit reported exactly the same eight failed checks as before. No deployment.

### Reserved M83 calibration

[Frozen validation](independent-nights.md#m83-validation-on-reserved-lights) passed three eligible groups on `858cf7d5` with zero differing samples, 57.35 ms maximum phase p95, 96.49 ms maximum turn and 9.76 ms maximum cancellation across six offscreen Mac runs. H-Alpha was a negative control. The original CLI digest and all 113 local input receipts were verified. Combined run pending. Local extraction code integrated at `b661e25e764eb808aa37af78d1bb149002784af4`.

### Clean local installation and full M83 run

The clean `b661e25e764eb808aa37af78d1bb149002784af4` checkout repeated `make mac-test web-test` with 335 passing cases, zero lint findings and the same CLI digest as Local 104. Simulator Safari on iOS 26.3.1 reached controls on 30/30 cold starts. Minimum / median / maximum including the accessibility probe were 1.952 / 2.153 / 4.113 s. Orion, Asteroid and M13 local benchmarks took 10.39, 37.37 and 264.93 ms with 16,859,136, 19,185,664 and 49,414,144 peak bytes. Both installed Mac panels launched without activation in 0.51 s in an isolated home. The installed 0.4.13 build 59 CLI outside the checkout matched all three reference planes, displayed the checksum warnings and refused corrupt input and a collision. Local development installation only. Physical devices, production and distribution checks remain separate.

The [combined M83 run](independent-nights.md#m83-full-cross-midnight-run) on the frozen `858cf7d5` passed three cross-midnight groups with zero differing output samples. Worst phase p95 63.73 ms and cancellation 9.84 ms. The unmatched 600 s group stayed blocked.

### Local 105 · Separate observation reports

[Protocol, metrics and build digests](standards.md#development-measurements-and-reproduction). The first tests exposed acceptance of duplicate positions, sub-microcount rounding, nonlinear samples below saturation and contradictory headers. The final candidate preserves the small values, rejects the other three cases and distinguishes a variance plane from input standard deviations. Matched 2× Mac comparison on compressed and uncompressed copies placed all changed pixels in the new command and hint. The bounds were 924,960–1366,1067 at 760 × 590 and 1744,960–2186,1067 at 1170 × 800. The Mac, browser and terminal reports agree on development originals. All three 8 px RU149 failures and all four SCI checksum failures remain in the record. The expanded first suite passed with a large-copy advisory, removed by moving a completed measurement. The repeat `make mac-test web-test` on the working tree based on `03f7eb52` passed 340 tests, checking and lint with zero findings. Mac extraction, drop, pinch, accessibility and existing browser field-fit, unknown-sky and compressed-file tests were also exercised during integration.

Next build the clean candidate with the same package and signature settings. Check the packaged CLI digest and four report digests first. Only then retrieve the [reserved observations](standards.md#candidate-build-and-controls). Keep the 0.6 independent accuracy gate open.

### Clean local 105 and first Apophis image

The [frozen candidate](standards.md#frozen-validation-build) at `466110553083b429fafaf18ac6914da699d5643b` is installed locally. Both separate background windows reached readiness in 0.50 s with independent temporary homes. The installed CLI outside the checkout matched the 54-star RU149 B report, the three input planes and the archive warnings. It refused a masked star, a variance plane, two conflicting headers and a nonlinear core. The first and retried reports were identical. The direct plane audit still reported the eight expected embedded failures after 12 exact matches. No deployment.

Local 106 fixes the [explicit default extension version](apophis.md#first-development-exposure-and-extension-versions) on a 2021 acquisition. The generated case reproduced the initial refusal. Integrated `make mac-test web-test` passed 340 cases before adding the header-only test. The additional test brought `make test` to 341, zero lint findings. Local app CLI SHA-256 `fecfd4410c6e9e3082799dcb396343876e09f492f63be5536c04677eca6adcdc`, same three extracted files as direct CLI `3df24a830a7a5a40740e204103ea377c3b1fc3c8dd4f8af4ce042d7b9dea6e02`. No change to the reserved standard-field executable. Next complete that independent audit and test moving-target timing on the [declared camera groups](apophis.md).

The [frozen standard-field test](standards.md#held-out-b-and-v-observations) measured 15 of 15 held-out stars, with worst field RMS 0.040552 B, 0.030270 V and 0.048979 B−V. The eight public observations matched across Mac, CLI and web. Independent image comparison matched 24 planes, but 16 embedded SCI checks failed and BPM and ERR lacked complete checks. Retain the integrity failure. This answers the B/V field question for the declared sample only. DSLR color, full workflow comparisons and real-device interaction remain open.

The full [kb88 development decode](apophis.md#full-development-decode) found and fixed two float32 discrepancies in a third exposure. All 84 planes now match the independent reader and WebAssembly. Retain the 56 embedded checksum failures. The 12 standard-field reports did not change. Next test an omitted light, unequal exposures and UTC rollover before running a moving-object comparison.

Local 107 added [UTC motion through gaps](apophis.md#utc-motion-through-gaps). With original order, a synthetic target recovered peak 123.5 from 65.9607086. Tested calibrated, paused, cancelled, resumed, relinked and exported results. Native and Wasm FITS match, including the original ordinal mode. 346 tests, checking, lint and both local suites covered the implementation. All 28 kb88 SCI exposures and the 18-light gapped set completed with constant drift. Both refined paths failed. Next isolate single-peak rejection on light 9, establish independent positions and keep validation closed. No push or deployment.

Local 108 locked the [independent moving-target reference](apophis.md#independent-positions-before-opening-the-other-cameras) after `39fba83`. All 28 development objects and 672 stellar controls passed twice offline. Maximum control leave-one-out RMS 0.262 px. Next expose the transforms used by the stack, then fix broad single-source refusal before reading any validation pixel. Keep release and field gates open.

Local 109 added [motion reports](apophis.md#check-the-offsets-used-for-each-light) for raw and calibrated input. Eight synthetic reports agree across the CLI and both Wasm paths. Chrome and WebKit exported the same measured CSV. Integrated suites passed 347 tests. Real kb88 failed all four modes. Preserve the measured baseline and keep validation closed. Next check raw input identity through publication, then address the light 9 refusal.

Local 110 fixed [raw report source checks](release-plan.md#raw-report-source-checks). A real in-place clock edit had replaced the previous CSV. Persistent and transient changes now keep it. Retry, three worker scenarios and concurrent save tests passed. Native suite passed 348 tests. Next reproduce the broad-source and ambiguous-source cases with fixed synthetic truth before field validation.

Local 111 added [windowed UTC measurements](apophis.md#windowed-utc-measurements-on-the-development-camera). Dev kb88 completed with 0.155090 pixel RMS full and 0.175231 through the gap. A Y bias remains. All 35 synthetic negatives rejected. Native and range Wasm agree including the three failing alternatives. 349 tests, lint clean and local integrated suites green. Next exercise the real stack and matched measurements, then freeze before validation. No remote verification in this iteration.

Local 112 [field review, cancel and retry](apophis.md#field-review-cancel-and-retry) after `b3735df`. Chrome and touch WebKit matched both CLI masters, enabled the same CSV after cancelling, and kept the full rate. Raw and calibrated report recovery no longer starts a stack. Matched Mac renders and browser checks are recorded in [editor controls](editor-controls.md#moving-target-rates--local-112). Next benchmark matched Siril stages and freeze the comparison before opening any validation pixels. No remote verification in this iteration.

Local 113 after `cc6db27` fixed [reconstruction from the motion report](apophis.md#recreate-every-science-sample-from-the-report). Previously 38 real samples exceeded one rounding step across two means. Now 12,472,536 of 12,472,536 are exact, with the original FITS digests. Native and browser comparisons, 351 tests and lint passed. The Mac Save master action introduced an export-only history card. Next require the same master bytes across Mac, CLI and web, keeping ordinary export history. No push or CI.

Local 114 after `19db045` [made Save master match CLI bytes](apophis.md#save-and-reopen-the-same-master) in four real-field Mac runs with offscreen keyboard input and simulated panels. Both Chrome and touch WebKit repeated the exercise on 28 and 18 lights. Worst measured Mac cancellation 13.447 ms. 352 tests and local suites passed with zero lint. Retain the relocation warning and device checks. Next validate the [Siril development protocol](apophis.md#matching-siril--development-protocol). No remote actions.

Local 115 at `3b95dfd` recorded [80 timed field reductions](apophis.md#matched-development-results--local-115), two input representations, direct signed-mean discrepancies and every failed criterion. On the development camera Blood Moon used less peak memory, with larger position errors than assisted Siril. Unregistered means ran faster in Siril. Next require the new 64-exposure elliptical and Moffat-wing series to achieve centroid RMS ≤0.09 px, maximum ≤0.24, bias magnitude ≤0.025 and first-relative displacement RMS ≤0.15. Preserve prior checks. Reach ≤0.10 / 0.11 px RMS on kb88 full / gap with absolute axis biases ≤0.05 and the existing per-camera gate on validation. Do not open validation files until the reference and method are frozen. No remote verification in this iteration.

Local 116 after `ab316e5` [refines compact elliptical sources](apophis.md#compact-elliptical-sources--local-116) in marked UTC tracking. The old simulated wing case missed the displacement bound. Two new 64-light cases and all 35 prior refusals now pass. Development RMS 0.045989 and 0.048616 pixel, all 12,472,536 master pixels exact, zero lint, 354 tests, four Mac runs and four browser runs. [80 timed reductions and fixed protocol](apophis.md#repeated-comparison-and-validation-lock). Next clean-build this revision, repeat controls and freeze the binary, then open the three previously unused cameras. Preserve failed checksums, alternative tracking failures and limitations of the assisted Siril workflow. No CI or deployment.

Local 117 launched and exercised installed `81292a4` and froze [the comparison artifact](apophis.md#clean-local-build-and-freeze) before opening validation. A separate [M17 development pilot](m17.md#registered-development-baseline--29-december-2026) reproduced a missing match on light 16. The [M83 detector run](independent-nights.md#m83-full-cross-midnight-run) already covered wrong night, wrong filter and the 600 s dark refusal, now reconciled in the roadmap. Keep the full registered workflow open. Next finish the 45 validation images on the frozen revision. In parallel use a separate worktree for the generated registration regression and keep the new M31 night closed. Local only.

Local 118 after `bd00b82` recovered [the final M17 exposure](m17.md#when-different-stars-stand-out) with a second, spatially constrained search. Added the repeated-grid refusal and corrected a weak fit that missed the 0.10 px corner limit. All 359 tests, lint, Mac and web suites passed. Both worker paths, both offscreen Mac sizes, four browser layouts, the 16-light color stack and five pairs of Holomon runs agreed with their controls. No remote run. Next reject [incompatible additive ISOs](m17.md#iso-safety-baseline-and-decision) before any checkpoint or output. Keep Apophis validation on the frozen installed revision. Preserve unresolved independent position, ISO, registration, clean-distribution and physical access checks.

Local 119 after `a4780f2` checked [ISO in each additive correction](m17.md#checking-the-actual-additive-pairs) on the shared Blood path. Failed preflight leaves the old master, checkpoint, reference and exclusion choices untouched. Mac memory review, two worker paths, four browser sizes, 363 tests and lint passed. A [separate master](m17.md#separate-master-and-recipe-baseline) still drops ISO, and direct dark or bias edits can bypass the guard. Next require the saved-file and recipe cases to fail safely. Continue the separate frozen moving-target check at `81292a4`. Remote release verification remains batched.

Local 120 after `6fe2b94` preserved [detector ISO through master export and reuse](m17.md#reopening-separate-masters). The 366-test suites passed with zero lint findings. M17 master pixels and all 21,026,304 unaligned samples agreed exactly. Two workers, four browser sizes, native Develop recovery and CLI negative controls passed. Next reproduce a possible input change during direct streamed FITS output, before optimizing overlapping master reads. Modify only generated scratch files, keeping size, timestamp and file identity. Require no publication, no stage leakage, byte-identical prior output and successful retry, including when a previously consumed part changes. Keep checkpoint and session protections. No remote verification in this iteration.

Local 121 after `8639685` [rejected five source changes during direct CLI reduction](stream-output.md#direct-input-verification-results), including a same-size, same-time dark edit. All 35 historical outputs, five retries and staging faults passed. Mac and web suites passed with 367 tests and zero lint. Median cost +4.2% on the compressed control. Next [reuse bounded overlapping calibration ranges](m17.md#bounded-detector-reuse-protocol) without removing verification. Continue the frozen Apophis validation independently. No CI or release.

Local 122 after `9c2d6bb` reduced median time from 140.908 to 55.213 seconds for [M17 calibrated projection](m17.md#calibrated-projection-results) with 4.2% higher median peak memory. Both reports and all six masters matched exactly. Repeated the 24-source worker with interruption in two layouts. Mac and web suites passed with 370 tests and no lint findings, four ISO recovery viewports, direct source changes and export faults. Larger nights and device input remain open. Next verify uncheckpointed Mac stacks and transient changes during saved CLI sessions. Keep held-out moving-target trials on `81292a4`.

Local 123 after `5d52f78` [guarded Mac stacks through adoption](stream-output.md#mac-checks-and-recovery). Verified eight same-stamp changes in the native loop and worker, including a completed preview queued across pause. All eight refused and recovered with exact FITS. Three clean controls, 24-source calibration, weighted full-size controls and compressed lights passed. 372 tests green, zero lint findings, Mac and web suites passed on the local candidate (CLI SHA-256 `692001d12f971a934711f3012fff30eb1a920a036e092cd8303fcd334f207468`). No physical device or release checks implied. Next close the saved-session gap.

Held-out local 116 [camera and matched Siril results](apophis.md#held-out-cameras--29-december-2026), frozen `81292a4`. All 45 downloads matched their archive digests. Audit exit 1 for 45 SCI checksum failures. Diagnostic results cover 135 planes with 841,896,180 exact samples, six full or gapped trials, 24 native and web reports, 37,417,608 exact master samples, 12 Mac and 12 browser recovery checks, and 240 matched reductions. All six refined UTC errors below 0.12 px RMS. Keep 36 individual comparison failures, the signed kb27 disadvantage, the mean timing disadvantage, overlapping SNR intervals and the unresolved source issue. No retuning. Next use a distinct date and a faster target with independent integrity evidence.

Local 124 after `eb15117` [stopped transient substitutions in a verified CLI session](stream-output.md#saved-session-substitutions). All 373 tests, lint, Mac and web suites, two substitution challenges, forced termination, linked inputs and the 420-file night passed. The first cost comparison failed the elapsed-time budget by 13.3 percentage points. Keep it as a local checkpoint. Next remove the duplicate read and repeat the same five pairs against `245a38a` before integration.

Local 125 after `08fe0cd`. [A shared session scan](stream-output.md#sharing-the-first-session-read) reduced the median increase to 1.1% time and 6.8% peak memory against `245a38a`. Preserved the failed trial and both budgets. Integrated Mac and web suites passed with 374 tests and zero lint findings. All 12 master digests matched. The changed-source, excluded row, checkpoint interruption and retry controls passed. Next integrate the local Mac, CLI and web candidate from a clean checkout. Recheck the installed app, UI latency, historical master and local web revision, then compare DSLR registration against withheld stars before opening the new M31 night.

### Local candidate · 0.4.13 build 60

Combines the previous local changes through verified tile reuse. This is a new local Mac build with the same development version. Keep downloads pointed at the last verified public preview. Verify the clean revision, isolated bundle and installed CLI separately. No tag, published artifact, CI or production rollout for this build.

**Local installation and integrated checks, 29 December 2026.** A clean checkout of `372d115d084fb2d9f83700df07fdab27fdeca0c5` passed `make mac-test web-test`, 374 tests and zero lint findings. Orion, Asteroid and M13 smoke medians were 9.78 / 41.76 / 255.97 ms and median peak RSS was 16,908,288 / 19,349,504 / 49,610,752 bytes. The local revision links passed on all three routes at desktop and touch sizes. The suite also exercised bad camera input, 1,277,900,544 CR2 samples, 420-row relinking, interrupted saves, exclusion and retry, detector changes, Rice compression, WCS, calibrated B and V, versioned FITS planes and AppKit input and accessibility adapters. [Whirlpool](bayer.md#iso-conflicts-and-the-complete-field) and [Tenerife](night-selection.md#rechecking-the-review-clock) needed corrected tests. The [first Safari run](web-ux.md#cold-safari-at-local-build-60) failed on attempt 21. A fresh diagnostic run passed all 30. Blind identification returned 269 matches, 60 checks at 0.103 px RMS and two exact exports per browser. The photo matched before and after identification at both Mac sizes and six browser layouts.

The clean executable SHA-256 is `0b22eca5b74aed2486b7b5e8575483481c8740b2e4255229fc2abdcc58e01b3e`. The worktree build `42a9790a0f00e2cc3b7b8e4c5bc244468db3844f7eebf35b60b4efe4befa5798` differs. All 28 file-backed sections outside the two linker stub sections were identical. One regular and 434 Objective-C stubs selected the other of two entries for the same `objc_msgSend` binding. The installed bundle and linked CLI matched the clean file. Verified the previous app and no running instances before exchange. Kept the previous bundle. Ad hoc verification passed. Isolated Develop and Stack windows each reached observed readiness in 0.51 s. The external CLI passed version, help, rotation, calibration, overwrite and damaged input controls. All three original observation plane exports and the 54-star catalog matched, including retry and failure paths. Reproduced both kb88 UTC masters, 28 and 18 frames, after incorrect-order refusal, with collision protection and reopen. No request to CI, remote tag, upload or deployment.

At the installed revision, the 420-file duration selection, both transient source changes and the interruption after eight tiles passed. The 353-light mean retained digest `22a8a618cd06bfc00457d3cca6765e8d6a43977095431607d0b9c3ea7e7b66bf`. Six offscreen native worker trials in compact and default layouts, covering calibrated DSLR, the large detector and compressed data, had paint p95 up to 3.206 ms, maximum 55.011 ms and worst observed cancellation 12.110 ms. The worker tests built instrumented harnesses at the installed revision and compared against the installed CLI. These timings exclude hardware input delivery.

[Installed verification cost](session-installed-60.json) for the same 420-source session. One warm-up and five alternating pairs against local 123 gave medians 5.660 → 5.743 s (+1.47%) and 26,853,376 → 28,852,224 bytes (+7.44%). All twelve outputs matched and both increases stayed within the original 10% limit. Next address the [clipped ISO warning and small Stack controls](editor-controls.md#calibration-controls-and-conflict-recovery), then validate DSLR registration against masked stars before any M31 acquisition. Build 60 remains installed locally. Do not equate simulator results with a physical phone.

Local 126 after `52e363e`. [ISO warnings and Stack menus](editor-controls.md#iso-and-picker-results--local-126) now show both conflicting settings and preserve the photo at each tested size. Verified all 376 tests, zero lint findings, native AppKit adapters, both workers, version links, bad input, grouping, keyboard, phone emulation, saved session relink, cancel, retry and exact reopened output. The compact WebKit case included a regression in the scroll area's hit testing before the final layout. Local only. Next withhold independent DSLR stars on M17 and compare both unmasked and masked transforms with Siril. Keep M31 sealed until the numerical and workflow protocols are fixed.

## Scope freeze · 29 December 2026

Max fixed the [1.0 register](v1-acceptance.md) at `950860e6a84cddf34a588b7a9875f1834f7d6b3e`. **110/131 complete, 21 open**, including BM-128, BM-129, BM-130 and BM-131. Prior thresholds and failed evidence stand. Work only on existing gates, reporting correctness or safety findings against the affected IDs. [1.1](backlog-1.1.md) is separate. Continue fast local verification and group remote work at release checkpoints.

Current task BM-037 feeds the three comparison gates BM-128 to BM-130. Verify independent DSLR positions, preserve the M17 development failure on light 15, and lock the separate night reduction before acquiring its pixels. Then complete BM-062 and the moving-object workflow of BM-102. Keep physical and human evidence [separate](v1-acceptance.md#physical-and-human-checks-still-open).

## BM-037 · local 127

`950860e` application sources. [M17 development control](m17.md#bm-037--withheld-dslr-positions) reached 1,059 withheld pairs on 15/15 targets, including 322 corner pairs. RMS 0.19217 px and corner RMS 0.21204. Siril reached 0.11965 and 0.14357. Retain the nominal saturation and blended-pair failures. Stop M17 work here. No qualification on a new night yet. **110/131** remain complete. Next lock the M31 recipes and measurements for BM-037 and BM-128 through BM-130, then retrieve the previously reserved 3 September night. No new release or CI.

## BM-037 and BM-126 · local 128

A two-light Canon rehearsal for the paired DSLR reduction exposed missing `ROWORDER` after RGB integration at `4384d86`. A marked 96 × 64 frame confirmed the header loss. Siril 1.4.6 `savepng` rendered the bottom rows first for all three variants (top, bottom, absent metadata), so this card alone cannot control that export. The acquisition clock and exposure of a single frame correctly do not describe the combined master.

The [shared output path](../src/sky_geometry.blood) now retains a unique valid row order from the reference light when registered, including a master before the light and a moving target without fixed-star WCS. Regression failed before the change at the missing card. All 18,432 RGB samples were identical before and after the repair. Native memory, incremental mean, tiled output, saved checkpoint, drizzle and moving controls passed. Invalid and conflicting orders on RGB did not create an order. Both Wasm paths matched the CLI. The marked PNG stayed identical. The two programs reopened 5616 × 3744 RGB from the eight-input rehearsal. Compare on a common detector grid by reversing the Siril bottom-up rows. This addresses the metadata defect only.

`make mac-test web-test` passed 377 tests and lint with zero findings. Repeated web and both worker checks after editing the guide. Local arm64 CLI SHA-256 `f4dc86bf6373483a1c87da4a79f59b6d842928dfd5113354a0b8616808d1e204`. No change to 110/131 or to the last installed and public builds. Next freeze BM-037's M31 comparison scripts and then retrieve the reserved pixels. No remote verification in this iteration.

## BM-037 · validation lock

[Independent M31 protocol and script hashes](m31.md). Use application `26740c0` and `f4dc86bf` CLI. No reserved images opened at the lock. The 75 file identifiers are present in the two public lists. Existing ten biases are shared and must match the earlier manifest. The failure test refused all 75 missing originals. The independent flip, signed CFA apertures, both green sites, RGB order and FWHM control passed. Next retrieve the exact reserved data, run inventory and geometry, then matched end-to-end trials. Keep BM-128 to BM-131 open.

## BM-062 · independent narrowband selection

[NGC 896](ngc896.md) has two complete mono calibration sets, determined from 113 public headers before retrieval. Use OIII for development. Keep H-alpha lights and flats closed until the code is fixed. SII readout mismatch remains a rejection test. Check the separate large-frame browser limitation. This advances preparation for BM-128 through BM-130 while the independent M31 night downloads. No changes to the count.

## BM-037 · independent night intake

Preserve the [short exposure rejection](m31.md#intake--bm-037). The two interrupted controls were already marked bad. Only their expected exposure checks changed, before geometry or reduction. Same `26740c0` application, same 85 source hashes on both attempts. Next verify all decoded sites, quality report and withheld-star measurements, then carry out the paired reduction and restart. BM-128 through BM-131 remain open.

## BM-037, BM-129 and BM-130 · geometry and recovery

At `f4511f8` the [first M31 run](m31.md#m31-geometry--first-measurement) verified detector values and registration completeness, but failed independent coverage (19/43, required ≥35). No full-night astrometry or camera-color pass. Preserve the original test. Run the fixed end-to-end trials with the separate [recovery harness](m31.md#interruption-protocol--bm-130). The planted interruption and collision checks passed. To measure missing independent anchors use one bounded detector-only follow-up with the same acceptance limits. 110/131 unchanged. Continue BM-062 and the moving comparison in parallel preparation. No remote verification in this iteration.

## BM-102 and the moving comparison · selection lock

[2024 ON](2024-on.md) includes two more dates and a different moving target. Locked 103 development and 81 held-out originals by archive metadata and independent predicted displacement. No target pixels at lock. Check the first fa03 raw and embedded sums before the full development request. Leave the fa20 data closed until the protocol is frozen. Keep the prior Apophis and standard-star integrity failures visible. BM-128 through BM-131 still open, 110/131 unchanged. M31 timing and OIII acquisition in progress.

## BM-102 and BM-126 · four-amplifier input

The [2024 ON detector check](2024-on.md#read-the-detector--bm-102-and-bm-126) went from an unreadable primary to exact active detector counts on the first exposure. Retain the virtual-header, initial inspection and web build failures. See the linked checks for scope, binaries and independent sums. Next verify the complete development request and its reference. The [frozen register](v1-acceptance.md) remains 110/131 with all four validation rows open. Local work only.

## BM-120 and BM-130 · repeated calibration reads

[M31 warm-up](m31.md#warm-up-and-detector-reuse--bm-037-bm-120-and-bm-130) exposed 1,944.435 s in the stack step. The new treatment of neighboring reads passed seven focused native tests. Five alternating pairs on the frozen binary are in progress. Only count direct performance on measured runs. Next original `check`, one detector supplement, recovery and a separate integrated run. Retain the failed original coverage. The large-image browser, interactive memory, Rice and slower-storage checks are still open.

## BM-102 · 2024 ON reference integrity

[103 development lights and 27 calibration files](2024-on.md#development-integrity-and-sky-references--29-december-2026) have complete receipts. Fixed sky data cover all 184 exposure times. Rerunning the offline queries reproduced both receipts. Stellar and asteroid accuracy remain unmeasured. Keep the unassisted Siril GUI and human checks open separately.

## BM-130 · timeout cleanup before interrupted comparisons

Safety issue at `05bf127` in the measurement harness. A controlled timeout stopped `/usr/bin/time` and left its child alive. The reproducer cleaned up its own isolated process group and verified exit. No observing data or application process was involved. The [recovery timing helper](../tests/lco.py) now starts a new process group per timed command and stops that group on timeout or abort. Keep the 2,400 s recovery and 3,600 s comparison limits. The [focused check](../tests/measurement_cleanup.py) stopped the child and left another disposable job uninterrupted. Exit statuses 0 and 1 still reported elapsed time and RSS. The comparison wrapper also retained a failed status 2 in JSON.

The running M31 comparison uses the [immutable original script](m31.md#locked-before-opening-m31-images). No deadline or data change. Keep that invocation under observation. After its last pair, ensure subsequent comparison runs and the fresh Siril retry use the same cleanup guard. The original timing script cannot change mid-series. The real damaged, interrupted and repeated reductions remain open.

## BM-062 and BM-128 through BM-130 · OIII intake

The [NGC 896 controls](ngc896.md#development-intake--bm-062) passed on the locked 56 development inputs. Preserve the incorrect one-read refusal expectation and its corrected control. The synthetic and integrity checks do not establish registered quality or timing. Use the same one-thread settings on real data after the M31 run. No validation pixels opened. No new completed item.

## BM-102 and BM-129 · reference ambiguity

At `4d3d9aa` a new off-line [reference test](2024-on.md#detector-orientation--bm-102-and-bm-129) accepted an ambiguous planted field with a second solution eight pixels away. A follow-up also rejected one real field before refinement. Retain both results. Comparing fitted maps now rejects all planted ties and gives a single orientation on the first development exposure. No application or blind solver pass. Next measure the entire development request with the existing independent controls. No change to 110/131.

## BM-102 · independent astrometry before the real position test

The [2024 ON synthetic checks](2024-on.md#independent-calibration-and-position-protocol) on `fd3578e` plus the reference scripts passed after recording a missed read-noise floor in the expected variance. Apply them to all 103 development lights after the separate M31 timings. Keep all failed fields and identities. Leave the 81 held-out originals sealed until the workflow and applications are fixed. The frozen denominator remains 131.

## BM-128 through BM-130 · controlled signed and interrupted motion

The [2024 ON detector driver](2024-on.md#matched-detector-workflow--bm-128-through-bm-130) passed its planted timing, detector, signed and failed-recovery controls on Blood Moon. Retain the eleven-minute fixture discrepancy, the unsupported batch extension and the Siril final signed-sample failures. No field or human pass. M31 first measured pair complete, second underway. Do not mix the later application build into these results. Next complete the prepared field runs and address [large-camera web processing](independent-nights.md) in BM-062. 110/131 unchanged.

## BM-062 and BM-120 · full-camera browser baseline

A [verified public 61.65 MP detector](large-web.md) fails both review and range integration at the 12 MP limit. Keep the existing 256 MiB mono and 16 MiB read bounds. Next exercise incomplete output rejection, then the tiled engine and rendered controls. No validation gate changed.

## BM-062 and BM-120 · full-resolution review in strips

[Review results](large-web.md#detector-review--29-december-2026) on `4f77c2e` plus these changes. Kept the failed Bayer classification check (job 9752). The explicit mono-only guard now passes (9753), as do native ordering and strip controls (9728, 9755) and the original exposure (9758). Next verify the generated editor on large exposures, including the cancelled and rejected branches, original linear export and reopen. Keep BM-062 and BM-120 open. 110/131 unchanged.

## BM-062 and BM-120 · editor review and linear export

[Large mono control and original public detector](large-web.md#editor-review-and-export--29-december-2026) on `62866fe` with the editor changes. Retained the original dispatch and active-measurement failures (9765, 9770). Generated modules passed (9780). Two browser engines matched the CLI digest and recovered (9777, 9783). Next verify explicit shared sensor borders, the untrimmed failure and full camera calibration. The DSLR timing run still uses its fixed earlier executable. Count 110/131.

## BM-062, BM-052 and BM-120 · portable detector crop

On `4bf1e02` plus the [explicit detector section changes](large-web.md#cross-midnight-control), Mac, web and CLI agreed on all 12,456,000 signed control values. Local jobs 9931 and 9943 checked reverse order, cancellation, failures, retry, checkpoints and reopens. The failed native restore and append regressions are retained. The next check is the 111-file public NGC 1365 case against the pinned NumPy plane. Keep this separate from NGC 896 and wait for the matched M31 timings before another heavy reduction. No gate changed. Local work remains on the 110/131 baseline.

## BM-052 and BM-062 · Mac progress on a selected section

At `87cb101` the [trimmed detector test](../src/review_tests.blood) measured seven active flat samples out of 21. Job 9969 displayed 11%, seven of the 63 original detector samples. The label and bar now use the same sample count as the calibration pass. Job 9972 passed the exact 33% label and 7/21 fraction plus checkpoint, relink, interrupted publication and replay regressions. Uncropped work continues to use the acquired planes. This corrects feedback only. Keep the 111-file and physical checks open.

## BM-052 and BM-062 · registered cross-host control

On `0e3888a` the [NGC 896 synthetic sequence](ngc896.md#registered-session-controls) matched the declared roles and exclusions and exported exactly matching reports and linear data (9981, 9986). Retain the emulation and synthetic labels. Next run the development field stages on locked originals when the matched DSLR run is clear. No held-out images or scientific thresholds changed.

## BM-037 and BM-129 · M31 signed edge

The [six nonpositive sites](m31.md#signed-samples-at-the-lower-edge--bm-037-and-bm-129) agree in location after applying ROWORDER. Job 10004 checked the warm hashes, location, channel and coverage on `26740c0`. Keep the original N = 19/43 coverage failure. Next finish five matched pairs on the unchanged executable, run the full RGB reconstruction and the single declared rotation follow-up.

## BM-081 · geometry baseline

[All four known 47 Tucanae failures](tucanae.md#bm-081--check-the-four-existing-failures) reproduced using CLI from job 9943 and the original catalogs (10018 and 10021). Test the two fixed detector-profile controls on development. No change to external coverage, the affine comparison, model selection or corner limits. This is independent of the continuing DSLR comparison.

### BM-081 · Stop after failed development screen

At `1c6955a` the [two development candidates](tucanae.md#bm-081--development-decision) both failed (job 10048). Kept source, inputs, verdict and raw metrics. The incumbent is unchanged. Current count stays 110/131. While the fourth and fifth matched M31 pairs run, check BM-087 against the [failed six-visit holdout](joint-sequences.md#local-97--reserved-visit-outcome). No further M17 or pair-profile exploration.

### BM-087 · Lock the rotated field

Jobs 10075–10080 on `ac9e979` added the [rotated-field receipt and geometry checks](joint-sequences.md#bm-087--separate-rotated-field). Preserved the failed six-image case. The four development lights still pass. Next verify native FLT downloads for the disjoint field, then geometry. Keep timed comparisons separate from the M31 jobs.

### BM-031 · Inventory control

[Two simultaneous HAT-P-32 cameras](holomon.md#bm-031--hat-p-32b-candidate-inventory) identified. Jobs 10100 and 10103 reproduced the old WASP-11 inventory hash and rejected unsafe inputs. No registration evidence from headers alone. Next record the complete role and duration inventories, freeze the field measurements and keep the original coverage tests.

### BM-062 and BM-130 · Reject incomplete benchmarks

[Failure and fix](ngc896.md#bm-062-and-bm-130--require-the-completed-audit). Job 10126 demonstrated acceptance of an interrupted setup in a synthetic control. Jobs 10130 and 10133 rejected that case, changed reports, changed selections and changed pixels. No real measurement discarded or counted. Use a fresh lab from the integrated candidate after the uninterrupted DSLR pairs.

### BM-031 · Freeze both cameras

The [complete inventories](holomon.md#bm-031--inventory-and-measurement-lock) cover 709 exposures (10114, 10131 and 10132). Require rejection of the 11000 detector offset in explicitly assigned calibration. The original artificial orientation checks passed (10142). Next run the fixed four-frame orientation diagnostic and keep both full raw tests queued behind the uninterrupted Siril comparisons.

### BM-031 · Insufficient independent stars

Jobs 10144 and 10150. [Both HAT-P-32 exposure sets](holomon.md#bm-031--both-preliminary-checks-fail-star-coverage) confirm a turn. The first images supply 0 and 5 withheld stars against the required 8. This precludes full accuracy on either set. Both strict and manual wrong-window controls refused without output. Leave the gate open. Return to the comparison queue after the frozen DSLR pairs. Independent work meanwhile covers BM-121 and the locked Hubble transfer.

### BM-121 · Hardware measurement plan

[Profile the native mean and Metal](acceleration.md#scope-and-predeclared-test) with the existing error budget. The UI package simulator cannot provide this evidence. Keep the probe separate, build it with the pinned Blood toolchain and require actual GPU timing. Run the measurements outside the continuing M31 comparison.

### BM-121 · Measured unsafe cancellation

[GPU control ledger](acceleration.md#hardware-control-and-independent-calculation). Jobs 10190 and 10196 reproduced 403 out-of-limit samples with unguarded float32. Jobs 10197 and 10200 matched all 18,983 signed, exact-bound, saturation and fallback controls with the guard. No shipping change. Next run the fixed five pairs on the first eight Atik 4000 lights outside other timed work. BM-121 stays open.

### BM-102 and BM-130 · Preserve interrupted motion evidence

Job 10211 hit a fixture setup error, 10212 reached the timing callback after a planted interruption, 10214 and 10216 rejected interrupted and changed evidence. See [the motion receipt protocol](2024-on.md#bm-102-and-bm-130--require-the-complete-motion-audit). Actual full and gapped Cerro Tololo trials remain pending behind the frozen M31 comparison. The Teide split is still sealed.

### BM-128 and BM-130 · DSLR receipt controls

[Original timing checks](m31.md#check-five-pairs--bm-128-and-bm-130) on the frozen trial. Fault injections failed correctly (10223). Nine warm and measured arms had complete stage records as of 10224. After job 9283 finishes, verify the entire lab, preserve its original recipe digest, then test the integrated application with a separate lab.

### BM-087 · Rotated holdout incomplete

[Measured positions and coverage](joint-sequences.md#rotated-holdout-result--corner-coverage-failed). Protocol `7c60205`, jobs 10082 and 10239. Identical solved and unsolved reports. Five positional passes, one of four corners absent throughout. No tuning on this field. Retain the planned quality controls separately. Continue the three primary comparisons and the BM-120 compressed-row check. No change to 110/131.

### BM-121 and BM-131 · Keep the isolated Metal driver out of the application

Job 10266 on `db4df7e` found two entry points because the Blood package reads `*.blood` under tests as well as src. The [GPU control source](../tests/metal_mean.blood.in) now has a template extension. Only the scratch [builder](../tests/metal_mean.py) gives it a source extension. The template's SHA-256 stayed `b6fd3a8d55d5602affafd1eb1137ed403a589d2e5a8896646c559356fac80405`. Job 10273 produced the byte-identical isolated executable and passed the CPU and hardware controls. Job 10275 passed the native partial-row test. Check both full suites on the integrated revision before counting the build as ready.

### BM-120 · Native compressed-row scheduling

[Reproduction, failed checkpoint regression and corrected counts](many-nights.md#compressed-row-checks--29-december-2026). Jobs 10271, 10286, 10294, 10297 and 10303 on the revision over `2f673f0`. Compressed and mixed synthetic means use one decode per row per file. Old checkpoint reopen, independent values and damage controls passed. Measure development NGC 896 direct and registered rows after the DSLR timing. Keep real interactive memory and slower storage open.

### BM-126 · Expand script coverage

Over `0948014`. [Siril evidence and limitations](release-plan.md#bm-126--siril-recipe-interchange). Jobs 10313–10322 established the command behavior. Job 10328 had a fixture syntax error. Job 10330 reproduced both unsupported cases. Job 10332 exposed a duplicate Open in the test history. Job 10335 passed the corrected four tests. Job 10341 rejected stale generated revision text as intended, 10342 rebuilt and passed the editor test. Jobs 10339, 10351 and 10355 passed signed arrays, explicit refusals, both browsers and exact exports. Broader RAW and sequence interoperability remain open. No change to 110/131.

### BM-126 · Preserve the mosaic and validate the entire declared SER extent

[Failure, fix and format controls](ser.md#native-failure-and-correction). Jobs 10365 and 10378 reproduced phase loss, a damaged signature, an incomplete final frame or a changed header. Job 10380 had a compiler error handling UTF-8. Jobs 10382, 10386 and 10397 verified the fix on `d6228a1` with the reader changes, before a help-text update. Identical sample arrays for 126 independent frames. Siril 1.4.6 rejected the conversion of a standalone SER (10391). Its stack command worked (10394) with [one difference per clip at a measured zero](ser.md#controlled-comparison). Jobs 10404 and 10413 verified both external objects. Compare every frame after the M31 run. Broader RAW remains open. Count stays 110/131.

### BM-121 · Hardware profile completed

Job 10437 at `39c5dbc`. [Six pairs including warm-up](acceleration.md#field-profile-on-apple-silicon) and [raw observations](metal-profile.json). Confirmed device execution, exact outputs for 911,360 physical detector sites, no numerical breach under the guard, fallback and signed controls verified. Keep the 403/512 diagnostic failures. The measured median through FITS was 116.433 ms versus native 18.755 ms. Retain the native path. Mark only BM-121 complete. **111/131 · 20 open · 0/4 final.**

### BM-037, BM-128, BM-129 and BM-130 · Paired M31 measurements

Jobs 9283 and 10436. [All 12 process chains](m31.md#first-five-paired-reductions) passed the receipt audit. Median paired time ratio 16.3180, RSS 0.0899, stage storage 0.3181. Keep the 19/43 coverage failure. Reconstruct the signed RGB master against the fixed independent detector reference and check restart in isolation. Then test the bounded projection against the locked byte digests. Job 10449 covered process-group cleanup for future paired and recovery runs after the original series completed.

### BM-126 · Field clips and integrated build

[Two public captures](ser.md#two-public-captures). Job 10439 failed at the reference application's file-open step. Jobs 10445 and 10446 verified isolated copies, read-only decoding and 58,880,000 exact words from 225 frames. `make mac-test web-test` at `39c5dbc` (10450) passed all 390 native tests and both hosts, with a large-copy advisory. Removed the unnecessary Copy derivation on the 104-byte sequence descriptor. Job 10465 passed the changed-input test and zero lint findings. Repeat the batch suites and verify the actual built executable before the next lock.

### BM-087 and BM-120 · Real sequence checks

Job 10441 [completed five pairs](joint-sequences.md#rotated-sequence-quality-and-repeatability) and failed four-corner coverage. Preserve that verdict. Job 10467 [reduced actual decoded rows](many-nights.md#compressed-oiii-field-counts) for both OIII paths with identical files. No further tuning on either field. Job 10474 at `ebe7afb` passed `make mac-test web-test`, 390/390 native, zero lint findings, installed-layout checks, CLI round trip, headless renders and web suites. CLI `1e4e4eb7b6398f557e9b5a198ab82a233dc9a049f8ba57c4ae74b361d03e4637` and linked Wasm `e1bd9d762eda097658a05b91453d45a2e2fa627c458dfc619a9442b8d1215239` match job 10450. Neither a system installation nor remote verification was done here.

### BM-102, BM-128 and BM-129 · Invalid 2024 ON flat

[Full section failure](2024-on.md#full-section-failure-and-common-section-check), jobs 10452, 10458, 10480. First position attempt stopped at calibration. Preserve 2,048 invalid detector sites. Implement the predeclared two-row supplementary check using the existing explicit trim with unchanged full-frame controls. No validation pixels opened. OIII development audit 10485 passed, 56/56 input checks and 299,520,000 exact samples in each conversion. Paired development trials precede holdout access.

### BM-102 and BM-126 · Preserve physical gain mapping

Jobs 10503, 10510, 10514 and 10518 over `096d562`. [Amplifier metadata](2024-on.md#amplifier-metadata-and-position-controls) survived the corrected crop with a verified origin. Jobs 10504, 10521, 10523 establish the additional common-section reference tests. Local review raised coordinate and receipt concerns. Keep original IDs and MD5 tied to original files, and check full and cropped data separately. Holdout access remains closed pending development results.

### BM-037 and BM-129 · Signed M31 reconstruction

Job 10517. [All 63,078,912 registered detector samples](m31.md#independent-rgb-reconstruction) within one step. The later aperture test failed at the three-anchor minimum. Continue only the previously scheduled rotated-field measurement and retain the original failure.

### BM-102, BM-126 and BM-128 through BM-130 · Cerro Tololo

[Scope, exact costs and failures](2024-on.md#cerro-tololo-result-and-blocked-motion). Jobs 10527, 10538 (receipt controls passed, first trial call lacked a destination), 10541 (corrected controls), 10544, 10548, 10552, 10556, 10558, 10561, 10566, 10576, 10579 and 10587. Preserve every failed identity, the full-section failure and the original primary-section incompatibility. Timed unregistered reductions and crash tests succeeded. No timed target tracking or valid endpoints. Freeze source, workflow and independent references for the Teide check. No tuning on this track. Status 111/131.

### BM-062, BM-128 through BM-130 · OIII measurements

[Five OIII pairs, independent checks and interruption](ngc896.md#development-oiii-comparison). Jobs 10485, 10491, 10502, 10508, 10562, 10593. Failed reference-guide separation and SNR interval. Preserve original guide lists and all signed values. Host preparation 10530 used the verified warm master and 52/56 inputs. Job 10533 repeated SER controls, recipe comparison and editor checks. Freeze unchanged scientific criteria for H-alpha.

### BM-062, BM-102 and BM-128 through BM-130 · Freeze the two independent checks

Integrated job 10591 at `335eb3e` passed `make mac-test web-test`, 390/390 native tests and zero lint findings. Linked Wasm `d26cc1b92540b86cc07752c2e3013408d563517f7e3040b28f46b2f919ae404f`. Job 10600 repeated both empty primary extents, 15 refusals, active gains, motion and recovery controls, signed means and mono calibration plus receipt checks on this bundle. This is a fresh build. Use the actual [locked executable digests](field-lock.json) for validation. Job 10605 verified all 111 reserved files absent. Lock SHA-256 `a3db76fa698ab7a721aa78d81ecc67c8d682007696c5ffdc22322010d53fd53f`. Next ingest [Teide](2024-on.md#teide-validation-lock) and [H-alpha](ngc896.md#h-alpha-validation-lock) separately. No CI or publication.

### BM-037 and BM-129 · One detector-only follow-up

Job 10583. [Fixed rotated-field procedure](m31.md#rotated-field-result) passed the positional limits with 43/43 coverage and 39/43 corner coverage. This is supplementary evidence after the failed initial 19/43 blind check. Keep that failure, the blue flux deficit and the unmatched widths. No further orientation or M17 tuning. BM-129 remains open. Next complete interruption checks and compare the bounded projection with identical pixels.

### BM-052, BM-062 and BM-130 · Sessions and recovery

Jobs 10612, 10624 and 10654. [OIII export, reopen and reverse relink](ngc896.md#oiii-session-through-the-three-hosts) matched the locked CLI on two browser engines and the Mac headless host. Job 10634. [M31 Siril interruption](m31.md#siril-interruption-result) reproduced the warm pixels. Next run the H-alpha comparison from the fixed manifests and verify the full-resolution NGC 1365 browser path. Measure the bounded M31 candidate and its interrupted checkpoint. Counts unchanged.

### BM-052, BM-062, BM-102 and BM-120 · Large night and withheld endpoints

Jobs 10663 and 10680 reproduced [all 61,018,176 signed pixels on desktop](large-web.md#ngc-1365--full-detector-from-disk-to-a-reopened-fits). Jobs 10608, 10755 and 10764 confirmed [both Teide marks failed](2024-on.md#teide-detector-and-positions). Keep BM-102 and BM-128 through BM-130 open. Check the original unregistered mean, retry and timing. Job 10697 passed H-alpha intake and controls. Next complete the locked H-alpha and Teide stages separately, then repeat the browser checks in phone emulation and through the Mac Metal host.

### BM-062, BM-128 through BM-130 · H-alpha validation

[H-alpha verification and failed SNR test](ngc896.md#h-alpha-held-out-result). All required paired trials, masks, independent samples and interruption runs completed. Job 10773 exited zero on the checks implemented in the quality stage. The separate interval check in 10786 explicitly failed. No claim of parity. Keep the two filter trials and their different failures. Next finish cross-host handoff, the Teide unaligned controls and a distinct moving object under the separate public input lock.

### BM-102 and BM-128 through BM-130 · Teide reductions

Jobs 10785, 10789, 10795, 10798 and 10803 checked [both Teide selections](2024-on.md#teide-comparison-and-recovery), including original digests after replay. Both unaligned means were exact in Blood Moon. No verified endpoints. No substitute marks or registered claim.

### BM-052, BM-062 and BM-120 · Both Mac sizes

Jobs 10802, 10807, 10810, 10812, 10814, 10816, 10819 and 10822. [H-alpha through both browsers and Metal](ngc896.md#h-alpha-session-and-compact-mac-recovery), including [early return found in the prior compact test](many-nights.md#interactive-output-protocol--bm-120). Next run the ten-night and full-resolution controls without changing the existing limits. No physical interaction inferred.

### BM-102 and BM-126 · Independent inputs

Jobs 10699, 10706, 10712, 10713, 10715, 10724, 10725, 10730, 10734–10738, 10744, 10747–10749 and 10834. [Independent MK request](2024-mk.md) fixed in `933bca4` before acquisition. Controls repeated both ON catalogues exactly after restoring the checked-in final newline on the temporary receipts. Original ON and H-alpha protocols frozen at `b285005`. Retrieve only the exact 124 files for MK. [Sony transfer failure and independent gallery](arw.md#supplemental-sony-sample-access) remain separate. Do not credit missing RAW PIXLS cameras.

### BM-052 and BM-120 · Phone replay and interactive baseline

Jobs 10831 and 10875 reproduced the [full 61 MP reference on WebKit](large-web.md#61-mp-phone-emulation) after cancellation and retry. Jobs 10838, 10841, 10845, 10882, 10906 and 10913 recorded the [one-night and ten-night results](many-nights.md#interactive-baseline-results). Compact and default peak ratios failed for shift mean. One final render missed p95 for weighted compact. Preserve those results. Next check both full-size Metal sessions, then bound retained corrections and repeat all arms. No change to 111/131.

### BM-052 and BM-120 · Local Metal and CLI on 61 MP

Jobs 10936 and 10983 verified [both complete windows and independent CLI replay](large-web.md#61-mp-mac-handoff) before the projection change. Job 10958 kept eight bands for ten groups, expected one. Job 10960 corrected the eviction policy for more groups than slots. Job 10963 passed all eight native correction-window cases, including exact aligned samples, interrupted checkpoint replay and both one- and two-group controls. Retain the interactive measurements pending a complete repeat with `9484190`.

### BM-102 and BM-128 through BM-130 · MK result and three-way evidence

Jobs 10752, 10886, 10911, 10915, 10919, 10922, 10929 and 10937 recorded [the original weak plate failure](2024-mk.md#first-result--reference-blocked) under `933bca4`. Jobs 10947, 10949, 10954, 10970, 10985, 10986, 10994, 11012, 11017, 11018, 11021, 11025, 11029, 11030 and 11033 recorded [the sole supplemental check](2024-mk.md#supplemental-mk-result--bm-102-and-bm-128-through-bm-130) frozen in `f11a9d2`. The 102 plates do not erase 23 failed position checks. Verified both endpoint marks, retained twelve refusals of light 28 including the two warm-ups. No timing advantage for failures. Stop on this field. [Matched comparisons](siril-v1.md) list dependencies, failed measurements and outstanding manual evidence together. Next finish BM-120 peak measurements and the BM-130 DSLR interruption.

### BM-120 · Repeated interactive memory

Job 11035 completed 48 fresh runs on `9484190`. Job 11048 checked all baseline hashes, inputs and script identity. [All four memory and latency checks passed](many-nights.md#ten-night-retention-limit). Physical slower storage remains open. Jobs 11022, 11023, 11026, 11027, 11031 and 11032 checked space before the DSLR run. The first attribute helper was unavailable, the next excluded all files with provenance. The native attribute check identified 725 identical, separately derived task outputs suitable for APFS clones. Rechecked content, mode, modification time and attribute identity, kept separate paths and matching SHA-256. No capture files included. Job 11049 verified the [original DSLR manifest](m31-inputs.json), the CLI from `335eb3e` and original Siril with a new lab before repeating the timed protocol (11052).

### BM-037 · Independent transform audit

Job 11157 recomputed all [five recorded position sets](m31.md#independent-check-of-both-dslr-transform-formats) from the retained coordinates and both native map formats. Six altered records were refused. Confirmed the historical headroom and coverage failures as well as both final positional results. Keep 111/131 while measuring the bounded projection and testing interrupted recovery. No new positional fit or change to the quality criteria.

### BM-102 and BM-128 through BM-130 · Didymos metadata

[Inputs fixed at `8f9401a`](didymos.md). Job 11251 found a [time and site discrepancy](didymos.md#bm-102--conflicting-clocks-and-site). On all 66 raw metadata records the shutter, DATE-OBS and PDS times agree to recorded precision but MJD-OBS is 11.603 to 13.301 seconds earlier. The resulting 0.48–0.57 px shift matters for identity. Retain the alternative prediction and no absolute clock claim. Jobs 11263, 11274, 11277, 11280 and 11284. Online and offline receipts identical. Next verify stored checksums, signed data and CLI reopen on the first w observation. Reserve rp images until development and reference lock. No gate change.

### BM-037, BM-120, BM-128 through BM-130 · projection repeat

Jobs 11049, 11052, 11120, 11342 and 11344. [New receipts](m31-projection.json) on `335eb3e`, CLI `3d3d19b91a0eaa33a0fde36064df734314d31d391b6b87094009b038d1af9435`. [All 12 warm and measured runs](m31.md#bounded-projection-on-the-same-inputs) retained earlier output pixels. Median 326.338 / 112.048 s, peak memory 415.990 / 4579.967 MB, logical scratch 7.149 / 22.472 GB. Width and blue bias still fail. Job 11343 interrupted Blood Moon after two verified tiles at 142.668 s and refused reordering, changed bytes and corrupt tile. Await actual retry and replay before updating the acceptance register.

### BM-126 · uncompressed Sony subset

[Camera and comparison code](arw.md#detector-and-host-checks-fixed-before-the-second-image) fixed at `ef90524`, merged in `94551e0`. Retain the crop pointer failure 11210 and exposure pointer failure 11397. The latter could interpret preview bytes as an exposure time. After validating both directory boundaries, 19 invalid cases failed, and [the reserved exposure](arw.md#reserved-exposure) matched 24,337,152 detector words with native and Wasm replay (11414, 11422). Jobs 11390 and 11391 checked candidate failure cases. Raw preview tags and the Bayer pattern are already checked explicitly. Acquisition and FITS history were checked separately. Public comparison limited to one camera model. RAW PIXLS selections remain unavailable.

Job 11430. Integrated native and linked/unlinked browser checks reached [the strip test](../tests/review_strips.mjs) and failed its original rejection of a single valid Bayer preview. The editor now supports this exact operation. Job 11448 checked both engines for the existing packed route, correct Bayer labeling, matching identity, every signed sensor word and phase after linear export, rejection of stale data and ambiguous or invalid phase. The mono-only streaming stack must still refuse this mosaic. Rerun the integrated suites and compare existing Canon, SER and Siril recipe fixtures before deciding the gate.

### BM-037 · separate DSLR comparison complete

Jobs 11343 and 11456. [Original and resumed results](m31.md#bm-037-decision) byte identical on `335eb3e`. Full checkpoint replay 6.641 s. All original hashes unchanged. The separate Siril restart matched its original pixel digest. The accepted detector-only measurements passed the frozen position limits for M17 and M31 including corners and each target. Preserve all prior failures and leave the separate quality and human gates open. **112/131 complete, 19 open, 0/4 final validation gates complete.** Next verify BM-126 fixtures on the integrated revision and complete the development reference for BM-102.

### BM-126 · integrated replay

Jobs 11450, 11451, 11458 and 11464 on `f65a334`. `make mac-test web-test` passed 392/392, zero lint findings, native relocation and round trip, linked and unlinked checks, large mono and Bayer controls. [Canon](../tests/dslr.py) 65,478,560 sensor values exact and reduced format refused. Browser replay at 1440 and 390 px included two refusals, reopened the sensor, interpolated color and undid the edit. [Both Sony files](arw.md#integrated-replay-and-compressed-control) passed the same original detector, all 19 refusal cases, both Mac sizes, Wasm, Chrome and WebKit checks. Public [SER](ser.md#two-public-captures) 58,880,000 exact words and 225 timestamps, identical means and the same Siril differences. The 126 generated SER frames contained 40,392 words, with ten invalid files and one phase mismatch refused. [All eleven supported commands](release-plan.md#bm-126--siril-recipe-interchange) matched Wasm. Largest difference against Siril 1.4.6 was 5.960464477539063 × 10⁻⁸ on `binxy`. Both browser paths restored the earlier image after a rejected script and re-exported the 20,160-byte reference. Session restore, exclusions, restart and signed FITS succeeded. Next verify unsupported Sony packing separately across both engines.

### BM-090 · Solved field repeat

Jobs 11475–11538 at `6171965`. [Protocol, paired widths and exact repeat instructions](field-sampling.md#bm-090-decision). All six widths narrower on the common sample, maximum absolute aperture bias 0.5453%, no measured sky-only SNR failure. One output pixel differed by one float32 step from the independent solution. The integrated bundle reproduced all six files exactly. Both Siril comparison commands exited 1 for the recorded missing registrations and insufficient sky-projected widths. Keep those comparisons incomplete. Offscreen Mac, Chrome, WebKit and old-checkpoint protection passed. **113/131, 18 open, 0/4 final checks.** Stop sampling work. Next verify the real compressed Sony refusal for BM-126 and finish the BM-102 pre-impact protocol.

### BM-126 · interchange decision

Jobs 11517, 11540, 11543, 11545–11546, 11549, 11559, 11566. [All 39 compressed and damaged cases](arw.md#real-compressed-negative-and-decision) refused on `f65a334` and `6171965`. The two oversized-file diagnostic assumptions failed and were corrected. The [integrated replay](#bm-126--integrated-replay) covers exact detector counts and channels, sequence metadata and all eleven supported commands. The [matrix](../docs/compatibility.md) records the real subset, absent cases and differences. All five RAW PIXLS Sony files remain unverified. No claims beyond the tested layouts. **114/131, 17 open, 0/4 final checks.** Next finish the development workflow and failure controls for the [pre-impact Didymos comparison](didymos.md) before validation on the reserved filter.

### BM-102 · signed motion driver

Jobs 11304, 11586–11598, 11602, 11607 and 11612 at `06759b1`. [Full and gapped comparison](didymos.md#paired-development-protocol) on nine and six planted lights, spanning UTC midnight. Preserved the failed sequence-matrix test. Both 48-attempt repeats finished with identical pixels within each arm and unchanged source files. Blood Moon met signed sampling and negative preservation. Siril met synthetic position, width and flux limits, lost negative samples and failed signed sampling. Timing summaries require a warm result and five identical measured pixel digests. Both programs recovered after interruption. One public PDS transfer stalled. Job 11590 resumes after checking seven complete downloads. Next finish the 33 development detector and position checks and both paired trials. Reserve rp through the code freeze. BM-102 and all final gates remain open.

### BM-129 · Bayer sampling

[Planted, previously measured M31 and executable controls](registered-color.md). The constrained half-phase reconstruction passed five fixed checks on known M31 positions. The CLI, native editor and both Wasm builds agree on the planted field, including signed output and independent recovery. Keep the failed geometric filter, original field comparison and incomplete validation visible. Next check the 44-light CLI mean at every sample and rerun the matched trials without changing any input or threshold. BM-129 stays open.

### BM-129 · Signed projection

[One three-step error and corrected 44-light rerun](registered-color.md#one-signed-rounding-failure--bm-129). Jobs 11722, 11790, 11795, 11798, 11803, 11804, 11806 and 11812. At `def85fc` every sample passed the one-step limit. Keep the M31 performance and interruption work open pending all five pairs. BM-128 through BM-131 remain open.

### BM-062 and BM-128 through BM-130 · Helix lock

Jobs 11893, 11897, 11902 and 11903. [One SII night](helix.md), 95 public records, 51 eligible, four detector or filter controls. Lock SHA-256 `a9f7f62bf1a2be625f14f017f48dcd8178e5ca0c6aa2f2d8c101b6c5b35c07f1`, CLI `335eb3e`, Siril 1.4.6 and 28 scripts. All 400 synthetic samples and eight refusal checks passed. No image access before this lock. Next verify all 55 original files, audit both arms, then run paired, quality and recovery separately. Keep both NGC 896 failures and the large-camera results. Fixed count remains 114/131, 17 open.

### BM-087 · Independent rotated sequence

Jobs 11937–11961. [SWEEPS plan](joint-sequences.md#bm-087--sweeps-coverage-lock) frozen with CLI `ae3b848e`, Siril 1.4.6 and 19 scripts. Public metadata only. The previous missing corner is still a failure. The [new geometry](sweeps-plan.json) overlaps all 100 corner probes in the archive. Next compare the two independent downloads, test positions and the signed stack, then five paired trials. No scoring from overlap alone.

### BM-100 · Reserved input limit

Job 12041 at `6a3670b` reproduced all 40 file digests from the freeze and independently compared all 20 excluded headers with the [public mirror](sky-index.md#bm-100--frozen-eligibility-check). Every permitted sector 15 camera 1 cadence still has `DQUALITY=2048`. The 23/24 requirement exceeds the 20 eligible fields. No exclusions changed, no flagged fit, no tuning. Leave BM-100 open pending a change to the underlying archive. Continue the matched comparisons and the predeclared detail check.

### BM-012 and BM-120 · Hardware availability

Jobs 12114–12115 at `23ac21e`. The first disk listing had the options in the wrong order. The corrected physical-device query found no external physical device. No SMB, NFS, WebDAV or AFP filesystem was mounted. No disk was attached, filled, disconnected or modified. Keep both hardware rows open. [Setup and repetition steps](../docs/stable-setup.md#storage-and-interruption-checks) now specify the data, target volume and independent evidence. Existing disk-image, live-process and internal storage results remain separate.

### BM-109 · field decision

Jobs 11674–11687, 11787–11791, 11810–11836, 11895, 12187, 12195, 12200–12202 and 12210. [Both first failures, repairs and frozen measurements](tarantula.md#bm-109-decision). Mac and web suites passed on `44a52ab`. All 128 reserved injection pairs measured. Worst whole-field mean flux bias 0.002244% absolute, width within 0.16%, lower low-structure RMS, every recombined sample within one step. The small sky changes and very low stellar aperture fraction limit interpretation. **115/131, 16 open, 0/4 final checks.** Next check the [Helix calibration and matched reductions](helix.md) and retain the independent SWEEPS reference failure under BM-087.

### BM-102 · recent RU149 products

Jobs 12069, 12075 and 12084. No corrected archive version found for the original twelve files. The [sealed recent pair](standards.md#bm-102--check-for-a-corrected-archive-product) at `23ac21e` matched both provider digests, but all ten HDUs lacked both required checks. Keep the missing evidence separate from the magnitude and color results. No refit or replacement. Continue the separate Didymos workflow.

### Integrated local Mac and web check

Job 12205 at `fbdef8be96dadbdc7486d3ef3d3a8a7930e6dad4`. `make mac-test web-test` passed, 401 of 401 tests and zero lint findings. Mac executable SHA-256 `bf758d12c6276347b52d7df372a9368a13cf76aa8a49e69ddc7fa5957ee68d46`. Wasm SHA-256 `06988347cdd889c3cccf6330b188e82559c153c1fa8e8db94a2165e7da2cdc31`. Integrated the reserved detail decision after that suite, with no executable changes. Local main `56867c9`. Next repeat full Sutherland selection, calibration and export from the complete input list with those binaries. No remote verification in this iteration.

### BM-081 · development stop

Jobs 12057–12062, 12190, 12192. [Symmetric empirical template](tucanae.md#bm-081--template-result) at `ff849d5` passed the synthetic phase checks, then failed on three of four development pairs. No held-out retest or production change. Preserve both ties and the earlier regression. Move to the complete comparison workflows.

### BM-087 · registered reference limit

Jobs 11963, 12169, 12194, 12199 and 12249. The [SWEEPS geometry](joint-sequences.md#bm-087--sweeps-decision) passed on all five rotated exposures with and without coordinates. All five pairs completed. The reference export exceeded the original absolute tolerance even at the nearest representable scaled float32 value. No matched SNR, width or aperture result on that field. BM-087 stays open. Do not retry on these samples or alter the limit.

### BM-102 and BM-128–130 · Didymos receipt controls

Jobs 12010–12018, 12193. [Full and gap measurement checks](didymos.md#matched-receipt-checks) now bind every quality and recovery report to the protocol, selections and trials before review. Refused, blocked and produced paths tested on planted inputs. Preserve unknown scales and signed losses. The next step is to finish the 33 development integrity checks, run the signed CLI and independent positions, and evaluate all four stages before the reserved split.

### BM-031 · no TrES-1b reversal

Jobs 11974–12004 and 12189. The [complete raw orientation series](holomon.md#tres-1b-decision) at `cb8e5f7` failed the turn requirement, 111 of 111 upright. No calibration or stack comparison on this ineligible field. Preserve the WASP-11 fits and both HAT-P-32b coverage failures. Next apply the [unchanged predeclared screen](holomon.md#bm-031--wasp-21b-archive-lock) to one remaining candidate.

### BM-062 · held-out mono comparison and replay

Jobs 11905, 12208, 12216, 12231, 12234, 12241, 12242, 12245, 12254 and 12264–12267. [Helix results](helix.md#held-out-sii-result) at `335eb3e`. All embedded checks, 293,760,000 detector samples, 89 independent positions and 36 matched stars. SNR interval narrowly includes one, with a lower point estimate. Median peak RSS 106.562 versus 721.191 MB. Slower by 1.894 s including reopen. Interrupted and retried results matched. [Both web engines and both Mac sizes](helix.md#editor-replay) at `fbdef8b` reconstructed the same registered master. Preserve the timestamp precision difference, the NGC 896 failures and [the separate large-camera result](large-web.md). No tuning or replacement inputs.

### BM-062 · decision

[Helix and the large camera](helix.md#bm-062-decision) cover the registered mono workflow and separate full-frame H-alpha browser check. Registered measurements apply to the SII camera window only. **116/131, 15 open, 0/4 final checks.** Next finish interrupted DSLR replay on the matched-width build and the complete 210-file Sutherland checks. Keep the Didymos reserve closed until its development receipt is frozen.

### Hands-on candidate · 0.4.13 build 61

Max's 22:20 UTC priority on 29 December 2026 supersedes further dataset searches and tuning. [Local candidate, kit paths, digests and complete smoke results](local-candidate.md#ready-for-local-use) at `c46bb1ea8058de1880a900bd3e95959b80717c0d`. Jobs 12313–12351. Verified both real background workspaces, compact and default host replay, staged CLI and browser workflow on the served kit. No installation, push, publication or CI. The earlier untoned range assumption was wrong and the new check uses an independent signed input. Installer and physical approval remain outstanding. **116/131, 15 open, 0/4 final checks.** Preserve this exact kit for Max. Next bound the BM-052 reverse-order mixed detector delay. No change to 240 s test timeout, keyboard p95, cancellation or exact output requirements.

### 0.4.13 build 62 · Source prerelease checkpoint

At 22:38 UTC on 29 December Max authorized publishing the candidate after the [BM-052 safety correction](web-ux.md#bm-052--resume-frame-checks). Use the [checklist](../docs/releasing.md) for this checkpoint. Jobs 12425–12426 found remote main `b282911`, newest tagged prerelease v0.4.11, v0.4.13 unused locally and remotely, local maximum build 61 and installed build 60. Preserve the [build 61 kit](local-candidate.md), previous installation and unrelated changes. [Job 12355](independent-nights.md#bm-052--mixed-night-repeat-at-the-original-deadline) completed the mixed-night replay. Retain its earlier timeout. Jobs 12398, 12441 and 12444 cover interruption and review after a failed alignment. The next steps are the clean build, local verification, push to main, both workflows, installed app and production checks, immutable annotated tag, public prerelease and source verification. No Mac binary upload. Open scientific, physical, accessibility and distribution requirements remain unchanged at 116/131.

Jobs 12453, 12459 and 12465 before the clean build. All 401 Blood tests, type checking, lint, package lock, relocated bundle, CLI and web suites passed on Apple silicon. Both six-layout checks for interrupted validation and mismatched calibration groups passed. The seven-layout export run covered FITS, metadata, PNG, TIFF, bypass, recipe, undo, redo, failed replacement and retry. Checked 2,119 new text blobs against accidental private paths, credentials and binary inclusions. The two initial path alerts were public STScI documentation links.

### Published 0.4.13 build 62

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.13) published 29 December 2026 at 23:06:12 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/57da952398fbdc988a51b81667ad2e71bfd0461f) `57da952398fbdc988a51b81667ad2e71bfd0461f`, annotated tag object `d96a228c5dd4df599a2a7e2571eb269ddcd00145`. Jobs 12576–12582. A malformed local refspec prevented the first tag push. Confirmed no remote tag, then pushed the existing object with the explicit single ref. No moved tags. Jobs 12600–12603. The public API, HTML and GitHub CLI agreed on the notes, tag and prerelease status. No binary upload. All 17 project links worked.

- Jobs 12471, 12482–12486. Clean local `make mac-test web-test` passed 401 tests and zero lint findings. An additional byte comparison against a second build differed. Same code section, layouts and dyld bindings. All 435 differing stub loads resolve to the same `objc_msgSend` symbol via two entries. Remaining differences were the UUID and ad-hoc signature. The installed executable matched the clean build exactly, SHA-256 `4995196b7f67b3a2245c74b2e00af6175b93c9633fccd0143268f02fe75ee4ea`. Twelve Mac renders matched build 61. Jobs 12487–12498 and 12571. Kept both local kits intact.
- Jobs 12504–12508 and 12603. Preserved installed build 60 using same-volume exchange. Verified the new CLI link, bundle signature and metadata, help, clean launch, edit, mirror reversal, named output, overwrite refusal, corruption, retry and reopen. Both fresh background windows reported ready at 0.50 s on the post-publication run and exited normally. The standard About panel uses bundle metadata. Manual About, dialogs and VoiceOver remain open. No accessibility permission for cross-process inspection.
- Both [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52630822867) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52630822826) passed on the first attempt for the same SHA. Jobs 12524, 12568 and 12603. All 20 production files matched Pages artifact `ad6e2839699d9f1117ee97a8b9d5901aad38df94e7a3e156eddee249167051fc` before and after publication. Published modules passed their own tests. The Linux engine (`62443a48c7f23f000b590cb2c78fc97e14352d1e8168adcc8890a6c86704525b`) and editor (`7135b1d2725b31e6c50f3ed2219b950028a424f11f4cd2a8208b9a24812b415c`) have different digests from the Mac-built modules.
- Jobs 12525–12528 and 12603. Chrome and WebKit passed 48 focus, size, link and identity checks across [home](https://bloodmoonastro.com/), [editor](https://bloodmoonastro.com/app/) and [guide](https://bloodmoonastro.com/docs/). Six layouts passed the interruption and group repair checks. Seven passed export, history and Stack checks. Desktop Chrome and phone-sized WebKit saved, relinked and reopened with FITS samples identical to the CLI. Simulated Safari completed 30 of 30 production starts and preview changes in 1.987 / 2.101 / 4.833 s minimum / median / maximum through accessibility observation. No physical phone claim.
- Jobs 12581, 12587 and 12599. Every file in both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.13.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.13.tar.gz) matched all 661 tracked files. Observed SHA-256 `79a00c81d573ade6f070cb03c1fbe8eaa1790b81a0e23fdceba49f06a6a5eb91` and `971e91937e6d444f12992415acf9777e0a8e731edd16957fba0c11235a315633` respectively. From the ZIP, dependency lock, 401 tests, both web builds, isolated installation and two FITS comparisons passed.
- Job 12495. The compact and default Metal harnesses restored the [Helix](helix.md#editor-replay) 55-frame session, cancelled during four phases in 8.12–31.66 ms and retried. Reopened and CLI master SHA-256 `afeca643211db2c0b4b2f1ec232e20cd4dd3e6c521da50e2eeb9ca969a85deb3`. Keep the separate [mixed-night timeout](independent-nights.md#build-62-release-repeat). No change to 116/131 or any validation gate. Resume BM-052 and BM-120 locally.

### Published 0.4.14 build 63

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.14) published 30 December 2026 at 01:03:20 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/e5e4b313c0d107eb88dce8aaef5428199cce63b7) `e5e4b313c0d107eb88dce8aaef5428199cce63b7`, annotated tag object `1805af2defd0301f905d98789cf8ca5df086e401`. The release notes, tag and prerelease status agree through the public API, HTML and GitHub CLI. No binary upload. The five deferred design-study items are recorded in [the research plan](../plans/bleed-ui-research.md#implementation-status--0414-build-63) and [the design system](../docs/design-system.md#implementation-status).

- Clean local `make mac-test web-test` passed 402 Blood tests, type checking, zero lint findings, the token guardrail, relocated bundle, CLI and both web builds. Offscreen Mac renders passed at 1170 × 800 and 760 × 590.
- Installed 0.4.14 build 63 after checking the previous 0.4.13 build 62. Verified the CLI link, bundle signature and metadata, `--version`, help, FITS process and info, overwrite refusal, mirror reversal with identical pixel data, and reopen. `tests/launch-installed.sh` opened fresh Develop and Stack windows in 0.40 s each and observed them ready. Installed executable SHA-256 `be2ea1ec9283ef7210310f6ba7232c14058b9a64ba53309d95849c2577527102`. Manual About, dialogs and VoiceOver remain open.
- Both [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52648837072) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52648837229) passed on the first attempt for the same SHA. All 21 production files matched Pages artifact `32c52b81fafa49265c8e8748a59086eb12ce4549baeee1969666b4b0ef730407`. Published modules passed their own tests.
- Home, editor and guide show `v0.4.14 · e5e4b313` with the full commit link. Desktop Chrome at 1280 × 800 and phone-sized emulation at 390 × 844 were checked for overflow, touch targets, Help, Actions, the shortcut sheet, focus mode, the design-system showcase and toast feedback. Physical-device and VoiceOver checks remain open.
- Every file in both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.14.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.14.tar.gz) matched all 671 tracked files. Observed SHA-256 `e4f126e240941dba5692f42dc5dfa89f3d3dc66f0849bc2c92d9fe739a07a4d5` and `8948fb8d93e83a919a5422be3ab49555236d6205fad32c2e9e173053582e295a` respectively. Building from the ZIP passed the dependency lock, all 402 tests, type checking, zero lint findings, both web builds and the token guardrail.
- No change to 116/131 or any validation gate. Resume BM-052 and BM-120 locally.

### Published 0.4.15 build 64

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.15) published 30 December 2026 at 09:19:36 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/a4b15034a455f2ccfb3812b1a3c4a45ba1354e20) `a4b15034a455f2ccfb3812b1a3c4a45ba1354e20`, annotated tag object `9c575d0e79e03c46998d9028878b3598a0447b8f`. The release notes, tag and prerelease status agree through the public API and GitHub CLI. No binary upload.

- The first Pages run on the initial upgrade commit failed because the workflow still checked the Blood 0.0.25 archive digest. Commit `a4b1503` updated both platform checksums to 0.0.27 and became the release commit.
- Clean local `make mac-test web-test` passed 404 Blood tests, type checking, zero lint findings, the token guardrail, relocated bundle, CLI checks and both web builds. Installed 0.4.15 build 64 after preserving 0.4.14. Verified the CLI link, bundle signature and metadata, `--version`, help, FITS process and info, and fresh Develop and Stack launches through `tests/launch-installed.sh` at 0.40 s each. Installed executable SHA-256 `2d8ef8c57735261e9cbb6521e92f2d6979c5182f65b1e0fb16d0409cbca097c5`. Manual About, dialogs and VoiceOver remain open.
- Both [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52718177261) and [Pages](https://github.com/mfellner/bloodmoon/actions/runs/52718177143) passed for the release commit. All 21 production files matched Pages artifact `9d8f2637adbc0b62f8bff95dccece559d2b6aad3064bbeb25299c58585991736`. Published modules passed their own tests. Home, editor and guide show `v0.4.15 · a4b15034` with the full commit link.
- Every file in both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.15.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.15.tar.gz) matched all 671 tracked files. Observed SHA-256 `882ad43e3f5c6d414a537c5de39fc1a23a35041f2ef047cf46a55cf91caa076b` and `55f6d17a64d2366d5bfd730d7b95cf3cb8a1ee4c58294f112f07a394278c0f97` respectively. Building from the ZIP passed the dependency fetch, all 404 Blood tests, type checking, zero lint findings, the shared token guardrail and the web build.
- No change to 116/131 or any validation gate. This release is a Blood 0.0.27 toolchain upgrade; the mixed-night timeout and other limits recorded for 0.4.13–0.4.14 remain open.

### Published 0.4.16 build 65

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.16) published 31 December 2026 at 00:43:37 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/3138db1db69170b1a24058e4bdef4442f0050ed7) `3138db1db69170b1a24058e4bdef4442f0050ed7`, annotated tag object `6e53f9637e6704fae0452c55ac986a49e5111930`. The release notes, tag and prerelease status agree through the public API and GitHub CLI. No binary upload.

- Local `make mac-test web-test` passed 408 Blood tests, type checking, zero lint findings, the token guardrail, the relocated bundle, CLI checks and both web builds. The new control pass adds local reset tests, Process picker and bypass tests, Measure result/CSV tests and export layout bounds.
- Installed 0.4.16 build 65 after preserving 0.4.15. Verified the CLI link, bundle signature and metadata, `--version`, and fresh Develop and Stack launches through `tests/launch-installed.sh` at 0.40 s each. Installed executable SHA-256 `063d4ade48c2e0661d83fa2b4bfcdd4dda1b772960a65e58c73caea56c1ff73e`. Manual About, dialogs, VoiceOver and physical pointer checks remain open.
- [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/52871231326) passed for the release commit. Its `github-pages` artifact contained 21 production files; home, editor and guide showed `v0.4.16 · 3138db1d` with the full commit link. The Apple silicon run for that commit was superseded by the evidence push. Both [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/52873053622) and [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52873053704) passed for evidence commit `57ff0e5`; the live site shows `v0.4.16 · 57ff0e51`.
- Both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.16.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.16.tar.gz) contained all 672 tracked files. Observed SHA-256 `915fe590fa7289be6265b1722af892be2b4eea416fd64db6e5532003e29eb57c` and `6714e1b35c899d8896e629d2495f584b725d9de4ecc31da5d775ff950db4aa82` respectively. Building from the ZIP passed the dependency fetch, all 408 Blood tests, type checking, zero lint findings and the shared token guardrail.
- The control audit and implementation plan is [plans/design-audit-implementation.md](../plans/design-audit-implementation.md); the user guide and design system describe the new controls. Offscreen renders of Light, Curves, Process, Measure, Export and Stack passed at 1170 × 800 and 760 × 590.
- No change to 116/131 or any validation gate. Web editor controls were not changed in this pass.

### Published 0.4.17 build 66

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.17) published 31 December 2026 at 12:39:46 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/2cd6a153ed8c4ef47880345226dc02df4ff9999d) `2cd6a153ed8c4ef47880345226dc02df4ff9999d`, annotated tag object `146fe7be97e429ebe18aadce863fae24fbbf9cc0`. The release notes, tag and prerelease status agree through the public API and GitHub CLI. No binary upload.

- Local `make test` passed 411 Blood tests, type checking, zero lint findings and the shared token guardrail. `make mac-test web-test` passed the relocated bundle, CLI round trip, overwrite rejection, both headless workspace renders, web worker, editor and large-file suites.
- Installed 0.4.17 build 66 after preserving 0.4.16. Verified the CLI link, bundle signature and metadata, `--version`, and fresh Develop and Stack launches through `tests/launch-installed.sh` at 0.40 s each. Installed executable SHA-256 `0221f1517b8dfe8f80b10318595e5ba0388b67c5e5c5cb0abed9d232bb62b677`. Manual About, dialogs, VoiceOver and physical pointer checks remain open.
- [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/52965740880) and [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52965740866) both passed for the release commit. Home, editor and guide show `v0.4.17 · 2cd6a153` with the full commit link; the Apple silicon job passed in 4m5s after queueing.
- Evidence commit `1cb2393` passed [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/52967107563) and [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/52967107559); the live site shows `v0.4.17 · 1cb2393` with the full commit link.
- Both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.17.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.17.tar.gz) contained all 677 tracked files. Observed SHA-256 `c205673b294cdc791a84aaed833b4e028aa7a4688920cd5e007d2e3cdf71b1c4` and `465374212d0619ac4ed6ef8b87abee3ee5d51dde49892cc9eb9d775123caf0cc` respectively. Building from the ZIP passed the dependency fetch, all 411 Blood tests, type checking, zero lint findings and the shared token guardrail.
- The control feedback catalog and work units are in [plans/feedback-0.4.17.md](../plans/feedback-0.4.17.md); the guide, web guide and design tracker describe the structured options, icon actions, compact History and four-frame Orion stack sample. Chrome desktop and 390 × 844 layouts were inspected with no horizontal overflow; offscreen Mac Process renders at 1170 × 800 and 760 × 590 showed no clipping.
- No change to 116/131 or any validation gate. Manual About, dialogs, VoiceOver and physical phone checks remain open.

### Published 0.4.18 build 67

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.18) published 1 January 2027 at 01:40:51 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/a83fa7079d7ae76abcac6a0d9465cb4cd8bed89d) `a83fa7079d7ae76abcac6a0d9465cb4cd8bed89d`, annotated tag object `51d48069e4535b5df15158a64f744da0c1d36276`. The release notes, tag and prerelease status agree through the public API and GitHub CLI. No binary upload.

- Local `make test` passed 411 Blood tests, type checking, zero lint findings and the shared token guardrail. `make mac-test web-test` passed the relocated bundle, CLI round trip, overwrite rejection, both headless workspace renders, web worker, editor and large-file suites. The web suite now covers Stack-workspace sample loading, sidebar collapse and drag, the separate sidebar pane and the footer guide.
- Installed 0.4.18 build 67 after preserving 0.4.17. Verified the CLI link, bundle signature and metadata, `--version`, and fresh Develop and Stack launches through `tests/launch-installed.sh` at 0.34 s, 0.58 s and 0.32 s. Installed executable SHA-256 `86e99e84be972a3f65b1b1f634b8c3d567d502fd2aee7bb23d62030648794f00`. Manual About, dialogs, VoiceOver and physical phone checks remain open.
- [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/53070193529) and [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/53070193362) both passed for the release commit; the Apple silicon job passed in 3m53s. Home, editor and guide show `v0.4.18 · a83fa70` with the full commit link. Live browser checks confirmed the four-frame sample loads from the empty Stack state, the sidebar toggle collapses and reopens the review sidebar, and the footer guide link is present.
- Evidence commit `f47204d` passed [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/53070864969); live site showed `v0.4.18 · f47204d`. Its [Apple silicon run](https://github.com/mfellner/bloodmoon/actions/runs/53070864960) initially hit a 30 s timeout in the paused-session save test and passed on rerun in 2m53s. The timeout is recorded rather than erased; the release commit run passed the same suite.
- Both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.18.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.18.tar.gz) contained all 678 tracked files. Observed SHA-256 `65cb0645996d7c534395663c6264e994536cfcc12895ba976bbafc70b7322c56` and `b48d91fd1d87631fbe79d351ff47e82af2993e9bb03a5be08cb04e5c910c9d39` respectively. Building from the ZIP fetched 12 verified dependencies and passed all 411 Blood tests, type checking, zero lint findings and the shared token guardrail.
- The feedback catalog and work units are in [plans/feedback-0.4.18.md](../plans/feedback-0.4.18.md). The four Orion sample exposures are distinct frames with different framing, brightness, contrast and noise; Star translation aligns them and Stack returns the integrated result to Develop. Help hover, Undo exclusion spacing, the separate sidebar scroll pane, sidebar resize/collapse and the 390 px layout were inspected in Chrome. Manual About, dialogs, VoiceOver and physical phone checks remain open.
- No change to 116/131 or any validation gate.

### Published 0.4.19 build 68

[Public source prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.19) published 1 January 2027 at 02:20:40 UTC. [Main commit](https://github.com/mfellner/bloodmoon/commit/96d642b86277ee97b7fc78939138af0313b6510c) `96d642b86277ee97b7fc78939138af0313b6510c`, annotated tag object `306328b3a1ad5ec17c25de0433a7a1b7f24f6da5`. The release notes, tag and prerelease status agree through the public API and GitHub CLI. No binary upload.

- Local `make test` passed 411 Blood tests, type checking, zero lint findings and the shared token guardrail. `make mac-test web-test` passed the relocated bundle, CLI round trip, overwrite rejection, both headless workspace renders, web worker, editor and large-file suites. The web suite now guards viewport-locked overflow, sidebar clamping at 280 and 440 px in its 800 px pane, wrapping labels and sample buttons, and the host resize report.
- Installed 0.4.19 build 68 after preserving 0.4.18. Verified the CLI link, bundle signature and metadata, `--version`, and fresh Develop and Stack launches through `tests/launch-installed.sh` at 0.40 s each. Installed executable SHA-256 `89dda3fabceb1690009f734e6f1a0467f8404ac693967f3889b99a3b2a456f80`. Manual About, dialogs, VoiceOver and physical phone checks remain open.
- [Publish Blood Moon](https://github.com/mfellner/bloodmoon/actions/runs/53075077541) and [Apple silicon](https://github.com/mfellner/bloodmoon/actions/runs/53075077517) both passed for the release commit. Live home, editor and guide show `v0.4.19 · 96d642b8` with the full commit link.
- Chrome checks at 1447 × 864, 1280 × 800, 1024 × 768, 900 × 600, 800 × 600, 760 × 590, 731 × 600, 700 × 500, 600 × 800, 390 × 844, 360 × 740, 320 × 568 and 844 × 390 showed no page scroll and no header or footer control outside the viewport. At 1447 × 864 the Orion image fit at 623 × 623 inside the 1087 × 625 viewport with the document locked at 1447 × 864. Sidebar drag to 280 px and 640 px, collapse and reopen, and a wide sidebar at 900 × 600 all fit; the live site matched at 1447 × 864, 390 × 844 and 320 × 568.
- Both [ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.19.zip) and [tar.gz](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.19.tar.gz) contained all 679 tracked files. Observed SHA-256 `3dab3540b1fbacbb61b765a024ec7791e2daf8bc7040971ddd49cf2fdd9cd274` and `e0e454a5e1e52d423a619573f301af4c080a89e760145e1e7d45100634a59ea4` respectively. Building from the ZIP passed the dependency fetch, all 411 Blood tests, type checking, zero lint findings and the shared token guardrail.
- The feedback catalog and work units are in [plans/feedback-0.4.19.md](../plans/feedback-0.4.19.md). The page is locked to the viewport, the sidebar track clamps to the window, sidebar panes wrap and clip their own content, the host re-reports settled sizes for the first image fit, and the 320 px header fits. Manual About, dialogs, VoiceOver and physical phone checks remain open.
- No change to 116/131 or any validation gate.