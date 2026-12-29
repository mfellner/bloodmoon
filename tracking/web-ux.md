# Web editor delivery plan

[Research and acceptance scenarios](../plans/blood-moon-ux.md) · [Roadmap](roadmap.md) · [Web builds](../landing/README.md)

[Build 62 verification](verification.md#published-0413-build-62) covers desktop, phone layouts and simulated Safari. The [three control passes](editor-controls.md) use **Original** for comparison and **Processed master** for linear processed samples. [Resume checks](#bm-052--resume-frame-checks) repairs interrupted file checks. The [210-file reverse review](independent-nights.md#build-62-release-repeat) and physical interaction tests remain open.

The research examined `eefe052`. Since then `876cbb6` moved the UI into Blood and made Pipeline the default for floating-point formats. Use the scenarios in the brief, with the current source under `landing/editor/` and `landing/builder/`.

## 1 · Protect work and choose an output

- [x] Choose picture, master, input samples, screen copy or recipe before encoding. Label what gets baked in. Preserve typed names. Check all eight test samples with Before, exposure, bypass and rotation.
- [x] Guard edited documents and new stacks through Open, sample, drop, restack and navigation. Cancel must preserve the image and undo. Refuse export of an unconfirmed revision.
- [x] Restore the prior display after Before. Name preview-only modes and relative Fit zoom. Keep channel edits distinct from inspection.

Chromium downloaded a 4 × 2 FITS master while Before was active after a +0.5 EV edit. All eight float samples from −2 through 4 matched the input bytes. Tests also cover explicit screen copies, replacement cancellation, restacking confirmation, bypass and rotation.

## 2 · Review a sequence

[Stack workspace](stack-workspace.md) documents the Frames, Quality and Setup controls. WebKit emulation verified the page width before and after stacking at 320 × 568, 375 × 667, 393 × 852, 667 × 375, 844 × 390 and 1170 × 800. Returning to Develop with a long stack title previously widened a 393 px page to 492 px. The image and controls now stay within the viewport.

- [x] Give Stack the full image area. Keep Develop and review independent, including zoom, pan, list position and history. Check desktop, narrow and phone layouts.
- [x] Validate files sequentially. Show the selected exposure, inclusion, reference, settings, counts and blockers. Pin by file ID. Reorder the worker payload only. Test exclusion, mismatch, reference movement, failure, retry and keyboard review.
- [x] Match display stretch between frames, give results a summary and keep a way back to review.

Chromium kept B in view after removing A, showed C as pinned and blocked a 4 × 2 mono file mixed with RGB frames. Excluding the incompatible input enabled a two-frame stack. WebKit keyboard review preserved zoom with locked stretch. The engine test checks shifted star coordinates in both reference orders.

## 3 · Inspect and refine

- [x] Add coordinate entry and nudging, aperture and sky ring, edge guidance and measurement context. Preserve measurements across display and Light edits. Invalidate when processing changes.
- [x] Add crop fields and a preview rectangle, Bayer pattern selection, on-demand history, 1:1 CSS pixel mapping, zoom to aperture and three portrait workspace heights.
- [x] Add a separate magnifier for the selected aperture. Verify pixel alignment after nudging, display changes and Before. Chromium and WebKit showed the expected center samples of 77, 27 and 77 after moving right and back.
- [x] Drag the portrait divider continuously and retain keyboard-accessible presets. At 375 × 667 in WebKit, an 80-pixel upward drag reduced the stage from 275 to 195 px. More image expanded it to 424 px. Cancellation restores the previous size.

Chromium and WebKit placed a synthetic star at (8.25, 8.00) and rejected an aperture too close to the edge. In Chromium, a +0.5 EV edit preserved the measurement, a 10 × 8 crop cleared it and selecting the exposure revision restored the 17 × 17 frame. WebKit displayed the fixture at 17 × 17 CSS pixels in 1:1 mode. Browser emulation covered 320 × 568 and iPhone 15 portrait layouts.

## Later validation and engine work

Linked quality plots select the corresponding frame. Verify them on full-night sequences with exclusions and a pinned reference. Show progress percentages only when the worker reports completed work. Prototype bounded region previews before making expensive operations interactive. Exercise physical touch devices, screen readers and first-time photographer tasks from section 6 of the brief. Track those separately from browser emulation.

## Build 32 · Match and recover

Choose Night on a set spanning leap midnight. Pin the second light. A light without OBJECT must leave the checks and reference intact on Match group. Pick the first light, match, undo and match again. Save the list, reload, add files in reverse order and restore. Verify the pin and compare the named master with the CLI. This passed on local Chrome desktop and emulated WebKit phone layouts in the [ledger](verification.md). CI also checks stale undo after a manual exclusion.

## Cold start · build 33

In production build 32, clicking Stack during startup sometimes left Orion in Develop. With the initial worker delayed, test that pressing Stack immediately exposes Add frames, or choosing Open loads the selected image. Reject a second input during an explicit local read. A stale sample success or failure must not change the new selection or status. After the fix Chrome 1440 × 900 and WebKit 390 × 844 emulation each loaded two local FITS in Stack and one local FITS in Develop while the sample worker was held. Repeat with a slow network, disabled cache, normal startup and a bad local file. Check both workspaces after cancelling the job.

## Simulated iPhone Safari · build 34

Safari on an iPhone 17 Pro simulator with iOS 26.3.1 showed an accessible release link on each production route. Open editor, tap Measure and rotate. The selected tab and sample remained visible. In landscape (874 × 402 points with browser controls), the fitted square sample was only about 90 points wide. With the Safari tab strip visible it shrank to about 50 points. Keep this gap open. Reclaim image area from the header and caption on short screens. Test the histogram, table and aperture panes, long filenames and a flipped device. Require a fitted square of at least 150 points at that size, all controls reachable, unchanged point of interest, no horizontal page overflow and legible release information.

On a later cold run Safari showed a page failure. The two WebContent reports broke in JavaScriptCore while instantiating the worker's Wasm function table. Reopening the direct editor URL recovered. The adapter was unchanged since build 31. Local loopback trials using the default Orion sample completed 12/12 reloads on build 31, 10/10 with build 34's deployed engine and 12/12 on the build 35 candidate. A test adapter using a synchronous constructor in the worker also completed 12/12. Those comparisons do not isolate the failure. Keep the existing adapter until there is evidence of improvement. Repeat cold starts from Safari, including across a simulator reboot and after following a text fragment. Require zero page exits and a ready, editable image in 30 independent cold launches per supported environment. Keep real devices, spoken feedback and emulation in separate rows.

## Worker startup and recovery

On an iPhone 17 Pro simulator with iOS 26.3.1, the editor could appear ready even after Safari had restarted its content process and requested the page twice. Some runs stopped at Safari's repeated failure screen. JavaScriptCore reports showed worker initialization of a WebAssembly function table. A synchronous constructor, a new worker on every request and compiling every time each reproduced the failure. Do not count warm frame reloads as independent cold starts.

The browser now streams and compiles the engine from the document, then passes the resulting module to a worker. That worker retains the compiled module by versioned URL. Every task instantiates its own mutable memory. Abort the pending fetch and terminate the worker on cancellation. A late compile must leave the new task alone. Keep only the newest queued request. After a load or worker error the user can retry in the same tab.

Prototype runs loading only the image passed 30 and 35 starts, but a build which sent a fresh module to every job still reloaded on the first attempt. With worker reuse there were 60 consecutive ready states. Adding a live Screen stretch action exposed further page failures. Separate reports involved the dynamic loader and JavaScriptCore string operations. Keep URLs as complete URL values and retain one compiled module per active URL. This is a tested change to the host. The platform cause has not been established.

### Repeat the tests

- Run `make web-test`. The Node worker check transfers a real compiled Wasm module by structured clone and checks all rendered samples. There must be no download by the worker.
- With Playwright, Chrome and WebKit installed, run `node tests/startup.cjs` locally, then `node tests/startup.cjs https://bloodmoonastro.com`. The local test serves only the generated site on loopback. A delayed request, a failed engine request and a failed worker request each have to leave Open usable in the same tab. Check that the selected input remains after another display operation and that same-origin requests are reads.
- For iOS use a disposable simulator named with the prefix `BloodMoon-Release-`. Boot it, complete Safari's first-run setup, start the serve-sim CLI for that device only, then pass its UDID and the path to `serve-sim-cli.js`. The trial used serve-sim 0.1.50. Use the same revision as the generated pages. Never target a personal simulator. Each trial terminates MobileSafari on that device, opens an independent page, requires the current version and ready image, taps Screen stretch once and checks the updated preview state through the accessibility tree. The local check also requires one document and one engine request per launch. Record any crash reports from the device. Close the helper and shut down and delete the test simulator after testing.

```sh
rev=$(git rev-parse --short=8 HEAD)
python3 tests/safari-cold.py "$QA_DEVICE" "$SERVE_SIM_CLI" "$rev" --count 30
python3 tests/safari-cold.py "$QA_DEVICE" "$SERVE_SIM_CLI" "$rev" --count 30 --live
```

An accessibility tree is useful for detecting state changes. Spoken feedback, physical input and timing to actual display require separate checks. Production requests are observed through Safari's UI and crash reports. Only the local server can count requests directly.

### Fixed worker table

Retaining the module and changing URL construction still allowed a failure in `Wasm::Table::set` during another set of trials. The import-free image engine has eight immutable function slots and a reserved null. At build time, use the [locked tool](../web/link/static-calls.mjs) to replace each indirect call with a checked direct dispatch. The browser does no linking. Unsupported table layouts stop the build. Null, wrong-type and out-of-range calls must still trap. The worker tests exercise the original and published module on the same fixtures.

A pair of iPhone 17 Pro simulators on iOS 26.3.1 each passed 30 consecutive cold starts with the linked module. Median times to the observed ready state were 2.040 and 2.058 seconds. Both trials included a working Screen stretch action, one local HTML request and one engine request per launch, and no new matching crash reports. Repeat after any worker build change. Count a diagnostic by its capture time because the system can update old reports. Simulator results cannot rule out failures in other Safari environments.

## Landscape review and pinch zoom

The WebKit 874 × 296 viewport originally fit the square Orion sample into 71 CSS pixels. A portrait rotation at 1:1 enlarged the 1280-pixel sample to 5012 CSS pixels. Resizing a zoomed preview by half retained the old translation, changing the star at the center. A two-contact gesture displaced its midpoint by 25 pixels vertically. Dragging back to the starting position also looked like a tap.

Short landscape windows now use side controls and a scrollable tool column. The caption shows the selected exposure, inclusion and reference number. A smaller header makes Add and Clear available while reviewing. The Blood viewport stores image scale separately from the Fit multiplier. It keeps pan in image coordinates through changes in scale, constrains it at the image boundary and cancels contact tracking on a resize. A tap at Fit zooms toward the chosen detail. A pinch keeps its target under the moving midpoint. A drag of more than four CSS pixels stays a drag even if it ends at the starting point.

After `make web-test`, use Node with Playwright, WebKit and Chrome available.

```sh
node tests/landscape.cjs --touch
node tests/landscape.cjs --touch https://bloodmoonastro.com
```

Require a fitted width of at least 150 CSS pixels at 874 × 296. Check that the full document fits the viewport and that controls in the test stay visible and hit-testable. Require an exact 1280-pixel width through rotation at 1:1. Keep the third long-named item excluded and the second pinned in all nine layouts. At Fit, start a pinch away from the image center, translate and widen both contacts. Require at most one CSS pixel of midpoint drift, then at most one pixel of center drift after rotating where neither axis is clamped.

WebKit measured 184 pixels at 874 × 296 and 160 at 568 × 272 in the local build. The Chrome emulation recorded 0.0011 pixels of midpoint error and 0.0113 pixels or less of center drift through rotation. These values include CSS layout rounding. The native iOS Safari simulator and physical handsets are distinct tests. Physical touch comfort, browser zoom and VoiceOver still need evaluation. Scrollable sections can contain additional controls.

### Landscape targets

The first redesign fit the image but left controls 34 to 38 pixels tall and a 21 × 20 checkbox. The next layout let header hit areas extend half a pixel outside the document. After enlarging the primary actions, Undo exclusion hid most of the first file. Test with and without that button. At 568 × 272 the hit target for the checkbox must toggle one file, including at a point four pixels from the top left. A second tap must restore the file. The pin and selected filename must survive every resize.

With taller targets, the measured square at Fit was 176 CSS pixels at 874 × 296 and 152 at 568 × 272 in Chrome and WebKit emulation. The test covers the main landscape buttons, the frame type selector and the first row when the selector moves to the header. Each tested landscape action measured at least 44 × 44 and accepted a center hit. The release link remains 28 pixels tall. In that trial the 390 × 844 portrait toolbar and the 760 × 590 compact toolbar retained smaller buttons, including 24 × 36 and 26 × 36 zoom controls. We next extended the test to those toolbars. Pinch drift was under 0.002 CSS pixels. Center shift through rotation was below 0.001 CSS pixels in this trial.

### Portrait and compact controls

Repeat Develop, Stack and the integrated result in both engines at 320 × 568, 355 × 667, 375 × 667, 390 × 844 and 760 × 590 as well as the four landscape sizes. Include height changes using **More image**, **More tools** and **Split view**. Require 44 × 44 CSS pixels per tested button, visible text and a hit at its center. Long filenames may use an ellipsis with the complete original in the title and accessibility text. The release link uses the earlier 28-pixel minimum. Require at least 60 pixels of vertical space in the scrollable frame list, with a complete checkbox reachable after scrolling.

The 320-pixel layout originally shrank **More image** into the status area during loading. **Lock stretch** overflowed its button. Keeping both buttons at their natural width and moving **1:1** beside the caption below 352 pixels made room for the label, status and Cancel. A first pass left only 17.77 pixels for the frame list when **More image** was selected. Reserving 245 pixels for review left 80 for the list. A second WebKit inspection found no clipped action labels in Develop, review or the result at the four widths checked. At 320 × 568 the square sample fits into 88 pixels during split review. Use **More image** or rotate to inspect a star. The final Chrome trial measured under 0.001 CSS pixel of pinch drift and 0.006 CSS pixel of center shift. Other tools in scrolling panels, browser page zoom, screen reader navigation and physical comfort still need checks.

## Keep Cancel in one place

The 390 × 844 WebKit check sometimes missed Cancel on a two-light integration. Recording the bounding box on three runs showed that each new progress message pushed the button sideways, by almost 18 CSS pixels on a job that finished in about 100 ms. A ten-file test caught a 23.03-pixel shift. The progress text now takes the remaining footer space to keep Cancel in one place.

After `make mac-test web-test`, with Playwright, Chrome and WebKit available, run the following command using the [Holomon originals](holomon.md). Append the production origin to repeat it after deployment.

```sh
node tests/cancel.cjs /path/to/inputs build/BloodMoon.app/Contents/MacOS/bloodmoon
```

Check frames 309–317 and one dark, verifying all ten digests. Cancel, retry, save a named FITS and require the bytes to agree with the CLI. This tests the shared master mode. These exposures lack metadata needed to match a complete observing night. Sample more than one progress label during integration. Require at most one CSS pixel of movement between paints, a reachable center, at least 44 × 44 on touch and acknowledgement in 500 ms or less.

Two trials each in emulated WebKit at 390 × 844 and 844 × 390, Chrome desktop at 1440 × 900 and Chrome phone emulation at 320 × 568 measured zero drift and 33–50 ms acknowledgement including automation. All eight exports matched. The first run used the installed build 40 as the reference. Repeat with the candidate CLI before release. Physical touch checks remain open.

## Revision links at phone sizes

The home, guide and editor revision links measured 15.39, 18.84 and 28 CSS pixels tall in mobile WebKit. All 18 touch checks failed on that engine. The landscape test had also reported 62 short editor links across both engines and treated them as exceptions. Remove the exception and require at least 44 × 44 CSS pixels. Scrolling the guide to the link and focusing it must leave it unobscured. Sample nine positions including near the four edges.

Increasing the footer height first clipped a long filename and reduced the integrated preview. The caption check failed immediately at 874 × 296. Keep the two lines in a 28 px caption. At landscape widths of 568 and above with up to 460 px of height, use the space in the toolbar for Save master, Develop result and Review frames. Require the same Orion square at Fit in Develop, Stack and the result, at least 176 px at 874 × 296 and 152 px at 568 × 272.

With the Playwright package and both browsers on hand, run from a checkout after `make web-test`. Provide the full revision to check both the displayed abbreviation and link. Append the production origin to either command for deployed assets.

```sh
node tests/revision.cjs 0.4.13 "$(git rev-parse HEAD)"
node tests/landscape.cjs --touch
```

The local candidate passed 48 revision checks and the caption, image size, touch and rotation assertions in WebKit and Chrome. The iPhone 17 Pro simulator showed a 14 pt accessibility text rectangle for the editor link. In Safari landscape, two taps 18 pt above and below the center of that text opened the intended full GitHub commit URL. The external GitHub page reported a repeated rendering failure in that simulator. A direct HTTPS read returned 200 and the expected commit title. The local candidate used its development checkout revision. Repeat against the final release, including a physical browser when available.

## Matching feedback

The first Teide cutout run showed the right text in the DOM while the fixed stacking controls covered it in portrait and landscape WebKit. A generic reveal command scrolls just enough to show the report. Require visible top and bottom hit tests, a live status, preserved keyboard focus, the correct pin after Undo and exact B and V inclusion masks. [The field procedure](night-selection.md) distinguishes eight small real cutouts from the full-size Mac roster. Physical phone and assistive technology checks remain open.

## Large FITS stacks

At `2448f1964c1f37217d9559fc94445a29f84a36b9` adding 420 files released 388 of them. The original host failed when a test file exposed only size and range reads. The first large-list test also broke the 1 MiB command limit. Once the editor could transfer a large response, Restore rejected a 155,000-byte session created by Save.

Require all 420 rows and exact ordering after reversed relink, p95 at most 100 ms for 20 desktop arrow events, cancellation within 500 ms, recovery of the selection, zoom and pin, and a byte-identical download that opens in both CLI and browser. Keep each file read batch at or below 16 MiB and each mono job below 256 MiB of Wasm linear memory. Include real uncompressed and compressed FITS. Require refusal on missing or truncated data, incorrect roles, invalid calibrations and unsupported alignment. A restart reruns integration. No browser checkpoint is implied.

The [host](../browser-host/README.md#optional-file-ranges) transfers opaque byte ranges. [Blood](../web/ranges.blood) reads the FITS headers, checks the row directory for a compressed exposure, and uses the existing tile calibration and reduction code. Each tile holds at most 4,194,304 input samples. Row directories have a separate combined 32 MiB limit. Only unaligned FITS uses this extension. Other stack paths retain their earlier resource bounds. Long control replies are retrieved without dispatching the event twice. Restore accepts the shared 4 MiB session limit.

To reproduce, build with `make web-test` and put the new CLI first on PATH. Use the [Holomon](holomon.md#reproduce-the-build-32-check) originals and the combined [LS Her](tenerife.md#ls-her-v-results) subset with their respective independent Python checks. Use the original local files, leaving their names and times intact. Node 22 or later with Playwright, Chrome and WebKit is needed for the browser checks. Run from the checkout.

```sh
python3 tests/holomon.py "$holomon" "$fresh"
node tests/night_ranges.mjs holomon "$holomon" "$fresh/clean.fit"
node tests/night_ranges.mjs ls-her "$lsher" "$combined/mean.fit"
node tests/night_browser.cjs holomon "$holomon" "$cli" "$fresh/clean.fit" chrome desktop
node tests/night_browser.cjs holomon "$holomon" "$cli" "$fresh/clean.fit" webkit phone
node tests/night_browser.cjs ls-her "$lsher" "$cli" "$combined/mean.fit" chrome desktop
node tests/night_browser.cjs ls-her "$lsher" "$cli" "$combined/mean.fit" webkit phone
```

The Node adapter tests used real disk-backed blobs and the linked module. Timings cover one local reduction each after source verification. Peak process RSS from `/usr/bin/time -l` includes Node, reads, hashes, decoded output and comparison. Wasm memory is the engine's peak allocated linear memory. Browser totals can differ.

| Observation | Verified / included | Time | Wasm bytes | Peak process RSS | Largest batch | Total transferred |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LS Her | 52 / 52 | 3.931 s | 96,665,600 | 302,858,240 | 4,792,320 | 239,540,635 |
| Holomon | 420 / 368 | 4.370 s | 61,079,552 | 289,013,760 | 8,478,720 | 1,652,131,584 |

For LS Her the 8 V lights, 34 biases and 10 darks across UTC midnight used Night. No matching V flat is available. The Holomon trial selected 353 sixty-second lights, 5 biases, 5 darks and 5 flats. Night correctly refused the mismatched metadata. The test explicitly chose shared masters for the arithmetic comparison. It cannot certify field calibration. The old Holomon FITS lacked XBINNING, YBINNING, XORGSUBF and YORGSUBF. The new FITS retained 1, 1, 1224 and 224 from the originals. All 2,174,144 prior samples matched. Whole-file SHA-256 for the current CLI and web was `22a8a618cd06bfc00457d3cca6765e8d6a43977095431607d0b9c3ea7e7b66bf`. LS Her matched `34ce7ab0fe0e1288fa4a5e2717181f4603a5f10d662e923ff6f277af23043281`.

The browser test serves the generated site on loopback. Reload and relink in reverse order. Save a session, replay through the CLI, cancel during real integration, retry and reopen the saved master. Desktop input time runs from the arrow key to reading the newly selected filename. It excludes later preview rendering. Cancellation includes dispatch and observation of the Cancelled status. WebKit phone emulation used touch at 390 × 844 and rotated to 844 × 390 and back. Only same-origin GET requests were observed, apart from local blob access. These timings do not establish physical-device performance.

| Observation and local browser | Review / reversed review | Key p95 / max | Cancel | Retry and prepare |
| --- | ---: | ---: | ---: | ---: |
| LS Her · desktop Chrome 158.0.8127.108 | 5.410 / 5.368 s | 4.15 / 4.26 ms | 36.52 ms | 5.343 s |
| LS Her · WebKit 27.2 phone emulation | 4.927 / 4.893 s | touch | 37.06 ms | 4.339 s |
| Holomon · desktop Chrome 158.0.8127.108 | 8.511 / 8.441 s | 13.57 / 14.40 ms | 50.85 ms | 14.506 s |
| Holomon · WebKit 27.2 phone emulation | 8.586 / 9.004 s | touch | 36.69 ms | 9.846 s |

All four downloads matched both the saved-list CLI reduction and the independently checked reference. One trial per combination, run concurrently on one Mac. The fresh `tests/holomon.py` run took 3.390 s in the CLI with 39,911,424 bytes peak RSS. After interruption at one tile it resumed in 5.294 s with 45,678,592 bytes peak RSS. NumPy maximum absolute difference was zero. Keep the 52 manual exclusions, large aligned jobs, late file changes during reduction, physical phones and live release verification as separate work.

### Local browser integration after the larger session limit

At `bf64c199463c594e209d57fdfc7731cc29d74109` the loopback iOS 26.3.1 simulator run stopped on start 13 after 12 passed. It saw one page and one engine request, the sample, revision, measurement and stretch controls, and the token Ready. It did not find the precise accessibility text label within the observation window. That attempt failed. A diagnostic run logged only role, line length and exact label match, using the same build, device and 16-observation limit. All 30 new launches returned the exact text label and completed the stretch tap. Minimum, median and maximum times were 2.093, 2.148 and 2.274 seconds. The transient missing label remains unexplained. Require another 30 cold starts on the integrated revision and recheck the deployed site separately.

### Check the reviewed files again

The clean build at `e099ef70162c699a330e5fb6ce00db1ea518b6ab` passed 237 engine tests and the two local suites. Safari in the iOS simulator met the original cold-start gate 30 of 30 times, including the stretch tap. Minimum, median and maximum times were 2.108, 2.171 and 3.666 s. Retain the earlier observed failure above.

In both Chrome and WebKit at that revision, replacing the second test light after inspection with a file of the same size, name and modification time silently changed the first output sample from 0.5 to 45 for two files and from 16 to 18.696969985961914 for 33. Require refusal in all four cases, preserved selection, a byte-exact retry and an unchanged previous master. Run `node tests/stale.cjs "$cli" chrome` and repeat with `webkit`. These trials only modify disposable synthetic inputs.

The editor passes full BLAKE3 digests in selection order, including a reordered reference. For ordinary stacks, residuals and reports, Blood verifies the bytes it decodes. Large stacks compare a complete scan against review, record a CRC32 per 8192 bytes and check each touched block on every subsequent read. This detects accidental changes. It does not lock a file, protect against deliberate checksum collisions or observe edits made after the last read. A cancelled job rereads the selection from the beginning. No file or fingerprint is uploaded.

Local 70 passed all four cases including the second failed replacement after a successful retry. The engine cases alter the first scan, headers, a compressed row directory and payload, flat measurement and reuse, and final padding past a 16 MiB boundary. They also cover missing and extra digests, exact 512 KiB boundaries, a short final block, 512 one-pixel inputs, reordered lights, and shortened reads.

Repeat the large FITS tests above. These Node observations include rechecking the file contents in the integration time. The separate simulated review now also uses the engine to read each file once before timing. Maximum RSS from `/usr/bin/time -l` covers both phases. The changed harness affects comparisons to the older RSS values. One trial each on the same Mac, with other tests running.

| Field | Integration | Wasm bytes | Peak process RSS bytes | Largest batch bytes | Total input bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| LS Her | 5.461 s | 96,796,672 | 500,711,424 | 16,776,128 | 499,600,576 |
| Holomon | 6.876 s | 62,324,736 | 413,581,312 | 16,733,696 | 3,845,779,968 |

| Field and local browser | Arrow p95 | Cancel | Retry |
| --- | ---: | ---: | ---: |
| LS Her, Chrome desktop | 5.58 ms | 36.96 ms | 5.335 s |
| LS Her, WebKit phone emulation | Touch | 35.95 ms | 4.830 s |
| Holomon, Chrome desktop | 15.83 ms | 46.02 ms | 17.286 s |
| Holomon, WebKit phone emulation | Touch | 38.83 ms | 12.348 s |

Chrome 158.0.8127.108 and WebKit 27.2 both preserved session, zoom and pin after reversal and cancellation. Every FITS download matched the earlier independent reference and CLI output and reopened. Verification increases I/O and elapsed time. These results cover local unaligned transfers, without claiming physical phone memory or production performance.

### Large aligned nights

On local 70 an aligned selection over 32 FITS or 24 MP cannot start. Derive a detector calibration once per group, register one light at a time against the pinned reference and read verified source rows to fill each output tile. Reuse Blood registration, resampling, master and residual routines. Keep the 16 MiB transfer, 256 MiB mono Wasm, 100 ms p95 key and 500 ms cancellation gates. Test the 52-file LS Her subset and the 420-file Holomon roster. For the 41-light Whirlpool Bayer set require less than 512 MiB Wasm, calibration before demosaicing and three output planes. Require byte agreement with the current CLI on successful jobs and explicit failure on incompatible calibration, changed input, failed registration or an unsupported reduction. Include interruption during registration, recovery of the previous result, reference ordering, report consistency and an independent pixel check. Keep these criteria open until demonstrated.

Local 71 used the linked Wasm module on the same Mac. Each row is a single timed run with other tests in progress. The original CLI digest and exported CSV matched on each field. Report times are excluded from engine integration. Peak process RSS includes the subsequent report, Node and data validation. The maximum measured input transfer was 16,776,128 bytes. Rotation and detector correction may require additional data passes.

| Field | Light / other | Engine seconds | Wasm bytes | Peak process RSS bytes | Input bytes | CLI seconds / peak RSS bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LS Her | 8 / 44 | 5.903 | 124,059,648 | 626,442,240 | 545,127,168 | 4.213 / 152,633,344 |
| Holomon | 353 / 15 | 18.224 | 80,019,456 | 497,451,008 | 5,794,817,024 | 12.479 / 109,101,056 |
| Whirlpool | 41 / 2 | 28.477 | 356,384,768 | 1,036,599,296 | 2,891,459,392 | 15.970 / 389,971,968 |

The [Whirlpool archive](bayer.md) matched the published SHA-256. The [subset manifest](whirlpool.json) omits its 30 s dark. In this historical run the 25 s lights used the bias and flat, without dark subtraction. Those two files now fail the ISO check. See [the complete field retry](bayer.md#iso-conflicts-and-the-complete-field). Use the same LS Her and Holomon combinations and limitations as the unaligned runs above. The LS Her reference was the second light. Each report used uncalibrated lights, with the reference first. The reports were byte-identical across the tested hosts, including the scientifically incorrect offsets below.

| Local editor | 20 keys p95 | Cancel during registration | Retry through master |
| --- | ---: | ---: | ---: |
| Chrome desktop · LS Her | 4.81 ms | 36.11 ms | 6.856 s |
| WebKit phone · LS Her | Touch | 37.51 ms | 5.836 s |
| Chrome desktop · Holomon | 14.49 ms | 35.73 ms | 28.622 s |
| WebKit phone · Holomon | Touch | 37.24 ms | 22.390 s |
| Chrome desktop · Whirlpool | 5.19 ms | 36.61 ms | 29.963 s |
| WebKit phone · Whirlpool | Touch | 39.79 ms | 21.929 s |

One run each on Chrome 158.0.8127.108 desktop and WebKit 27.2 phone emulation. Reverse relink, orientation, cancel, retry and FITS reopen passed. Both browsers preserved selection, scale and reference. The RGB master reopened with three planes. Synthetic tests include wrong roles, missing signal, late changes on each pass and a split registration read. An initial Bayer-derived synthetic RGB fixture had too few green peaks for a match. The planar test now uses independent red and blue planes and resolved green stars. The calibrated Bayer tests remain separate. A read-size assertion initially included reads from a larger, unrelated fixture. Each group now checks against its own input length.

Reproduce this historical comparison from the local 71 checkout with Astropy, NumPy, SciPy, Node 22+, Playwright, a built CLI and site. Set `field` to `ls-her`, `holomon` or `whirlpool`, `raw` to the corresponding directory, `cli` to the binary and `out` to a fresh directory. The first command creates the reference and CSV. Later versions must reject unsafe star matches.

```sh
python3 -B tests/registered_nights.py "$field" "$raw" "$out/$field.fit" "$cli"
node tests/night_ranges.mjs "$field" "$raw" "$out/$field.fit" build/site/engine.wasm shift "$out/$field.csv"
node tests/night_browser.cjs "$field" "$raw" "$cli" "$out/$field.fit" chrome desktop shift "$out/$field.csv"
node tests/night_browser.cjs "$field" "$raw" "$cli" "$out/$field.fit" webkit phone shift "$out/$field.csv"
```

### The Holomon flip

The independent Astropy, SciPy and NumPy [implementation](../tests/registered_nights.py) reproduced all 5,760,000 LS Her, 2,174,144 Holomon and 18,776,064 Whirlpool samples. A separate correlation of the central 512 pixels agreed within 1.5 pixels on 8/8 LS Her, 41/41 Whirlpool and **only 136/353 Holomon**. Median disagreement on Holomon was 19.31 px. The arithmetic result is reproducible. It fails as a full-night alignment.

A diagnostic used the entire Holomon frame, averaged 2 × 2 pixels, clipped relative to the median, and compared the difference of 1.3 and 10 pixel Gaussian filters at both orientations. From light 098 to 290 the normalized correlation increased from 0.13 to 0.67 after a half turn. The old similarity report instead claimed 15 matches at 0.021944 px RMS, almost no translation and a scale of 1.000004. All 15 of those common top-32 coordinates had at most one neighboring pixel above 15% of peak contrast. They are consistent with fixed detector defects. Even on LS Her the raw report described zero displacement where calibrated lights moved by up to two pixels.

Reject false zero shifts before trusting a mixed night. Detect supported star profiles, use sky pairs for rotation and compare the selected transform against independent stars and both orientations. Never auto-change the selected alignment mode. A translation-only run must refuse a confident flip, preserve existing output and offer rotation. Keep the 0.5 px held-out RMS and corner requirements in the [original gates](verification.md#decision-criteria). Require all accepted orientation labels to agree on well-constrained pairs, no false accepts on blank, repeated or impulse controls, and agreement across hosts. A calibrated report must use the exact same masters and transform as the integration. Preserve the independence of held-out star apertures. These observations informed problem discovery, so they cannot serve as a new independent field.

### Review a failed light

Local development from `7980dd75`. On the [420 verified exposures](holomon.md), keep 60 s lights and shared calibration. With the old matcher, stationary impulses passed as stars across a half turn. [Regression controls](../src/flip_tests.blood) now reject dense fixed peaks, 3 × 3 clusters, exact grids and a nearly symmetric pattern with a 0.041 pixel perturbation. Sparse undersampled inputs still need visual checks. A tilted or saturated field can lose guides. Field correlation is independent and can still lock to the sensor.

[Reproduce the geometry check](../tests/flip.py) using `python tests/flip.py CLI RAW NEW_FOLDER --split all --mask` with Astropy, SciPy and NumPy. The independent whole-frame test compares normal and reversed images with a 0.25 correlation minimum and a 0.15 lead over the other orientation. Of 353 exposures, 177 including the reference were upright and 175 were turned. Both report modes identified the same ambiguous frame 275, just before a gap. All other orientations matched. Translation flagged the half turns. A CLI mean of 098 and 290 failed in integer and subpixel shift and passed in similarity. All three stopped at 275 without writing a master.

On untouched inputs the `--split all` test found 471 independent star measurements on 114 lights, only three on the far side and none in the corners. That run failed the original 1,000-measurement and 300-frame coverage requirements despite 0.158 px RMS. Keep this failure visible. For a second test with deliberate holdouts, select every third isolated independent reference star and omit 33 × 33 regions before fitting on disposable copies of both images. Check that fitted guides miss those regions. Measure coordinates on the original samples after independent detector correction. The table covers 14 reference positions, with missing matches excluded. Individual measures within a light or at the same star are correlated.

| Held out | Measurements | Frames | RMS px | p95 px | Maximum px |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 3,224 | 351 | 0.19971 | 0.36236 | 1.79907 |
| Before | 2,127 | 176 | 0.19577 | 0.33178 | 1.79907 |
| After | 1,097 | 175 | 0.20712 | 0.40252 | 0.85759 |
| Corners | 903 | 343 | 0.17789 | 0.30055 | 1.24484 |

Use [night_browser.cjs](../tests/night_browser.cjs) with `holomon RAW CLI REFERENCE.fit chrome desktop similarity REPORT.csv` or `webkit phone` after `make web-test`. In both paths the browser kept the selected frame, pin and zoom, named `hatp16b-275.fit` on row 230, and waited for explicit review. Exclude, undo, repeat, save the list and relink in reverse. The CLI and both browsers replayed 352 lights plus 15 calibration frames. The 36,582-byte raw report matched on all three. Cancel during registration took 49.25 ms in Chrome and 37.51 ms in emulated phone WebKit. Retry took 37.685 and 29.428 s while other checks ran. Both exported and reopened the same linear master, SHA-256 `9d23230a063f762d23da3202be698fdc5ebc9c7ca7727ee438d34a9ec1099371`. CLI integration took 17.49 s and 107,282,432 bytes peak RSS. The Node range run took 26.58 s and ended at 80,805,888 bytes linear memory. These timings describe one machine under mixed load. No speed comparison is implied.

[Small and large lists](../tests/guides.cjs) cover two worker paths with a late pin and excluded rows. The new review button initially failed the 44 px landscape height target. It passed after adjusting the short landscape rule. Live deployment, spoken output, physical touch, an independent night, calibrated transforms, SNR and comparison to a linear model remain separate checks.

### Calibrated geometry

Local development from `917d855cfacf749cc5597e2ac2bfb65e297ba8bd`. On LS Her the second light had 47 raw matches at 0.350217 px RMS. Using the selected dark and bias gave 44 at 0.347328. A synthetic chart with bright stationary defects did not recover its two-column shift until the dark was subtracted. Keep both reports. Interpret the overlay as raw. Do not mix the files or interpret inlier RMS as independent astrometric accuracy.

[Calibrated CLI test](../tests/calibrated_report.py) covers disk and in-memory input, reversed reference, interleaved calibration, date refusal and a strict night through midnight. [Mac check](../tests/report.py) adds `--holomon RAW` to the existing LCO and HST trials. It submits a 368-file report with the initial reference, 15 calibrations and all 352 other lights. Pause and cancel during the registration phase, retain the previous image and retry. A 760 × 590 offscreen scene and real worker use a supplied save-panel reply. The worker and CLI both reported light 178 unmatched with all other rows present. Mac submission took at most 0.65 ms, paint 13.777 ms, cancel 11.507 ms and worker drain 17.064 ms on this run. The report took 9.229 s including the cancelled attempt. The original source scan, changed-input check and final review check are separate. A regression changed the pin after registration and replaced an existing CSV. The adoption check now compares alignment, included rows and reference, plus roles and master methods for calibrated reports.

Run `python tests/registered_nights.py FIELD RAW NEW.fit CLI` for each field. In the results folder keep the matching CSV next to the FITS. Use `--legacy-vote` only to reconstruct the earlier integer peak experiment on its baseline. For Holomon deliberately omit 275 from the 60 s roster after review. Use the calibrated CSV transforms with SciPy first-order affine interpolation, NaN outside detector coverage, float32 samples, float64 sums and one rounding for the mean. LS Her uses Night. The historical Whirlpool comparison below used the same two calibration frames as before. The current [Whirlpool test](bayer.md#iso-conflicts-and-the-complete-field) requires refusal of both conflicts before retry with only lights. Both use integer shift with independently computed slices.

| Field | Light count | Output samples | Unequal | Maximum difference | Calibrated CSV bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| LS Her | 8 | 5,760,000 | 0 | 0 | 383 |
| Holomon | 352 | 2,174,144 | 6 | 1 ULP | 36,587 |
| Whirlpool RGB | 41 | 18,776,064 | 0 | 0 | 1,753 |

Initially seven Holomon samples differed. At zero-based (647, 214), light 287 projected 5.86 × 10⁻⁷ px outside the detector. Clamping it incorrectly counted 346 samples instead of 345. This changed the mean by 0.004339218, or 4,550 ULP. A failing four-edge regression also covered the translated and rotated tile paths. Strict bilinear coverage changed exactly that pixel, to 13.486174. The other six differences remained within the one-ULP gate. The updated Holomon master has SHA-256 `994b500ae5104555231fb6a9cf7211e55939548bb6b3e2e38b1b95234332872b`. Preserve the earlier hash above only as historical evidence.

The range engine matched both CSVs and all master bytes on the three fields. Chrome and emulated mobile WebKit cancelled the Holomon report after registration began in 46.85 and 38.86 ms. They downloaded the exact calibrated CSV on retry, cancelled integration in 36.47 and 35.39 ms, then exported and reopened the same corrected FITS. This checks processing given the transforms. Independent stellar validation remains a separate requirement.

### Develop toolbar · 29 December 2026

See [the matched local comparison](editor-controls.md#develop--local-checkpoint-1). The photo keeps its dimensions. The compact Zoom chooser groups 1:1 with Fit and the separate relative scale. The short landscape layout keeps its rails. Help retains the guide and Mac installation links. Recheck Stack, in particular header overlap in the shortest landscape layout, before integration.

### Frame review toolbar · 29 December 2026

[Frame review evidence](editor-controls.md#stack--local-checkpoint-2) supersedes the older Stack footer and header measurements. The portrait split is now 44/56 by default in Stack. Keep validation, failure and cancellation in the footer and retain the named preview mapping in the caption. The measured 320 px preview with three Orion copies is 116 px square. The short landscape rails remain in place.

### Inspector and export · 29 December 2026

[Local comparison and thresholds](editor-controls.md#inspector-export-and-recovery--local-checkpoint-3) include actual 200% Chrome page zoom and the seven-layout signed RGB export and replacement test. The browser always runs automatic stretch for the explicit Preview stretch download. Check `tests/editor_controls.cjs`, `tests/editor_zoom.cjs` and `tests/export_sources.cjs` after rebuilding. Native Safari on a simulator, WebKit touch emulation and a physical phone are separate evidence.

[Fresh integrated run](editor-controls.md#integrated-verification--29-december-2026) on `7c294279` passed 30/30 cold simulator Safari launches through the stretched image, 2.191 s median and 4.664 s maximum including Safari launch and accessibility observation. Repeated control, recovery, export, zoom and image checks passed. Retain the physical-phone and VoiceOver checks.

### Group failure at small heights

See the [matched before and after results](editor-controls.md#strict-group-recovery-follow-up). In addition to button position, test text overflow, settings height, checkbox visibility, keyboard focus and the summary action during a real group error. Checking headers and handling a refusal use different footer states.

### Weight a night without alignment

A new [115-file check](weighted-nights.md#repeat-locally) uses real Holomon lights across UTC midnight. The previous website build from `7c294279` disabled Calibrate & stack and showed “No reference” with Noise weighted. In desktop Chrome 158 and WebKit 27.2 phone emulation, choose a later light, pin it, select the next, zoom, use No alignment and Noise weighted. Reject invalid strict groups and explicitly choose shared masters. Save the 13,299-byte list, stack with the CLI from reversed files, then reload the browser and relink in reverse. Preserve the same pin and zoom when rotating. Cancel at flat, sky and stacking progress, retry, save linear FITS, inspect outside the checkout and reopen. Check original hashes and reject external or non-GET traffic.

The first paired run took 3.337 and 3.319 seconds on retry. The respective worst cancellation measurements were 39.68 and 39.59 ms. A later short-screen pass measured 41.13 ms worst. Reference `hatp16b-281.fit` produced the same bytes from the old CLI with that light first, CLI session replay and both browsers. SHA-256 `f4d8a52d0cb8d994220eaba30a182b029eae8f23e6df1bfef3f83078847e3289`. See the [control changes](editor-controls.md#sky-reference-without-alignment). These are local results. Physical phone memory and interaction still need measurement.

## Frame inclusion on a short phone

The clean `3b87909c` browser run reproduced an incorrect first tap after loading long filenames at 320 × 568 and turning to 568 × 272. In 16/16 Chrome touch trials an event 4 px inside the top left of the first frame label reached the Frames tab above it. Tracing captured (331, 100) on pointer down and a retargeted (332, 90) click. The label was 44 px square but its native input was only about 20 px. WebKit passed the older case.

Keep the label and the original checkbox, with its name and keyboard behavior. On touch layouts the actual input now fills the square and draws a centered check mark. Forced colors use the system appearance. The photo stayed 152 px square. In 16/16 repeated trials the first tap excluded the light and a second included it. [The regression](../tests/landscape.cjs) requires a 44 × 44 input, includes and excludes at all four corners and the center, checks Space twice and then verifies the pin, selection, excluded light and file names through nine resizes. Both local Chrome and WebKit passed. Pinch midpoint residuals were below 0.001 CSS pixel and rotation shifted the center by 0.00505 CSS pixel in the Chromium gesture check. These are emulations.

## Retry a motion report · local 112

A missing target displayed `registration=3`. A structured alignment failure could also replace the Stack label with Retry while retaining the stack action. A cancelled stack displayed a warning about checking previews. Keep the failed light addressable by its row, remove the internal marker, state **Retry report** and repeat the original raw or calibrated request. Restore the normal Stack action on an edit. Show a preview retry hint only after cancelling a preview. Provide the approximate X and Y readout through the field description when both axes no longer fit.

[Chrome and touch WebKit](../tests/timed.cjs) checked two consecutive failures with no master, review by name, exclusion and exact CSV against the CLI. This includes a bias in row two with failed light two in row three. Both attempts retained calibration. [The real acquisition](apophis.md#field-review-cancel-and-retry) covered rotation and exact CSV and FITS with long rates. No upload occurred. Phone tests used emulation.

### Cold Safari at local build 60

At `372d115d` the first 20 attempts passed. Attempt 21 saw Ready, Orion and controls, one document request and one engine request but lacked the exact `text "Ready"` accessibility node after 16 observations. Keep the failed attempt. This resembles the earlier run at `bf64c19`. Add diagnostics that report only a known role, line length, exact label presence, privacy-label presence and bounds on failure. With identical criteria and the same clean build, a fresh 30/30 launches on the disposable iPhone 17 Pro simulator reached the exact label and changed the stretch state, one document and engine request each. Minimum, median and maximum times through accessibility observation including Safari launch were 1.989, 2.222 and 2.804 seconds. No explanation yet for the intermittent missing node. Repeat with diagnostics on the next integrated revision and retain the physical phone and spoken feedback checks.

### BM-052 · Resume frame checks

In 0.4.13 build 61 (`c46bb1ea`), cancelling while the editor checked the second example left the panel saying “Checking” and exposed `aria-busy=true` indefinitely in both Chrome and WebKit. Stacking the unchecked selection remained disabled. The same defect occurred when cancelling the initial preview. The identity read of a damaged file had a separate hazard. If that read was cancelled, later previews could skip the digest required to save an exclusion.

The editor now identifies the paused row, exposes a **Resume checks** button, clears the busy state and explains how to continue if Save encounters missing identities. Resuming validation keeps the selected preview and pinned reference. Only a cancelled identity read stays pending. A real failure does not start a retry loop. An excluded file cannot enter the stack. Its identity is still required to save the complete list. When registration identifies a failed light, **Review frame** takes precedence and opens that light.

Run `node tests/review_resume.cjs build/BloodMoon.app/Contents/MacOS/bloodmoon` with Playwright after building the site. Jobs 12382 and 12398 reproduced the defect. Job 12441 caught a draft action opening the wrong row after an alignment failure. Job 12444 passed all six desktop, compact, portrait and landscape configurations. Every check uses the real editor and worker. The observer simply clicks Cancel when the relevant status appears. Touch targets are at least 44 CSS pixels high. Tested pinning, exclusion, prevention of early save, Enter and touch resume, unchanged preview pixels, failed alignment, named frame, valid master after exclusion, return to review, file identities and reversed CLI replay. All 6,144 signed CLI output samples and 46,080 web master samples matched. These are synthetic inputs. Physical touch and screen-reader testing remain open.
