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
