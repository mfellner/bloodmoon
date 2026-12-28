# Web editor delivery plan

[Research and acceptance scenarios](../plans/blood-moon-ux.md) · [Roadmap](roadmap.md) · [Web builds](../landing/README.md)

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
