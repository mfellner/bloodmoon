# Editor controls and wording

Priority from Max, 29 December 2026. Preserve the separate research handoff on local main. Start with `4f67773c7dfcbfe5f71ae78cc2556c88e2128d15`, local 0.4.13. Compare generated assets on loopback and independent offscreen Mac renders. No remote action is part of these three passes. Keep any result from a physical user or device separate from automation.

## Active queue in order

- [x] **1. Develop on Mac and web.** Distinguish the workspace, inspector tab, display toggle and output command. First change the selected workspace to a dark segment with a visible indicator. Reserve a coral fill for Export. Derive history availability from the editor, including after Undo and Redo. Keep the existing moon and Mac title region. Separate Original, Compare, viewing aids and Auto tone. Keep the current image, preview state, zoom and Fit visible. Use a named Zoom control at narrow widths. Retain the web landscape rails and route Guide and Mac app through Help. Preserve the current star through rotation and panel changes. Validate original and stretched pixels, B, undo, redo, Mac split dragging, side by side, proof, night mode, Measure, small images and 1:1. Record matched Orion renders before extending the styles.
- [x] **2. Stack on both hosts.** Keep one add command in the header and preserve folder import. Keep both navigation positions stable. Show the next Space action, inclusion, selection, reference, filename, automatic or locked preview and actual included light count separately. Keep the running action and Cancel reachable. Test three distinct frames with a long name, one excluded and a different pinned reference. Test both ends, Space twice, filter, lock, reference changes, failure, pause where supported, cancellation, retry and master ready. Check mixed roles and the 320-pixel preview. Preserve the prior image and reference on failure.
- [ ] **3. Inspector, export and recovery.** Keep tabs fixed and settings scrollable. Align editable values and units, identify the actual histogram samples and reduce competing accents. Reconcile tooltips, native menus, Help, guide, accessible names and tests. Put source, edits applied and clipping beside the final write action. Test all available choices on a stretched signed multi-channel float fixture, range, channel order, metadata, cancellation, overwrite and reopening. Preserve internal source values, saved sessions and file formats. Check busy, failure, interrupted, recovered and completed states. Include Review frame at a named alignment failure.
- [ ] **Independent verification.** Match Mac 1170 × 800 and 760 × 590 pt, desktop Chromium 1280 × 800, compact web 760 × 590, WebKit touch 320 × 568, 390 × 844, 844 × 390 and 568 × 272 CSS px. Check 200% zoom, long names and large magnification. Compare photo area, clipping, overlap and actions. Require no lost commands, incorrect selected states or misleading source labels. Check keyboard navigation without intercepting field arrows, Escape and focus return, accessible name, disabled state and selected state. Aim for 4.5:1 text, 3:1 control boundaries, independent visible focus, 44 px touch targets and 28–32 pt desktop controls. Keep the 30 pt AppKit reservation and 48 pt command row. Use normal buttons and keyboard order. Do not assign a toolbar role without its full interaction pattern.
- [ ] **Physical and human evidence.** Spoken VoiceOver, a physical trackpad and phone remain open. With consenting photographers, alternate old and new builds. Record first wrong click, time, help requests and exported range when identifying the reference, excluding a frame, inspecting a star at 1:1 and saving a stretched preview as a float master. Any wrong reference change or mistaken scientific export blocks release.

## Shared visual decisions

Preserve the eclipse and photo as the two recognizable visual elements. Keep a single continuous command row above a contextual row. Place the input identity and the precise display state immediately against the lower edge of the photo. Keep feedback outside the image. Use the existing wordmark, system controls and tabular digits, starting at 13 and 12 pt/px. Keep the image well `#0e0f12`, panel `#1c1d21`, active segment `#303136`, text `#f3f3f5`, secondary text `#9ea0aa` and coral `#ff796b`. A short indicator and a neutral selected surface distinguish the current destination. Avoid a separate filled button for each selection. Keep the inspector and history switches at the two edges. Preserve shortcuts, scientific algorithms and existing export intent.

## Evidence and restart

Baseline captures use the bundled Orion sample. Keep screenshots, binaries and temporary image copies out of Git. Append each matched comparison, failing scenario and verified change below. Resume the release roadmap after these three passes, beginning with the reserved independent fields and strict calibration feedback.

### Develop · local checkpoint 1

Built over `8d936110a1fa8e2ceec79dc87f556b4e88982b78`, compared against `4f67773`. The original toolbar failed the workspace and disabled-history assertions. The 320 px web version detached 1:1, and its toolbar used 10 px text. The new selector, independent history buttons and inline choosers leave the image clear. Mac Original uses the opening tone. Split view draws Original on the left. Side by side keeps the same order. No new processing mode or file value was introduced.

| Orion fixture | Before square side | After square side | Toolbar text under 12 px before → after |
|---|---:|---:|---:|
| Mac 1170 × 800 | 571 pt | 571 pt | Not a CSS test |
| Mac 760 × 590 | 361 pt | 361 pt | Not a CSS test |
| Chromium 1280 × 800 | 559 px | 559 px | 0 → 0 |
| Chromium 760 × 590 | 349 px | 349 px | 1 → 0 |
| Chromium 640 × 400 | 247 px | 247 px | 6 → 0 |
| WebKit 390 × 844 | 267 px | 267 px | 6 → 0 |
| WebKit 320 × 568 | 135 px | 135 px | 10 → 0 |
| WebKit 844 × 390 | 270 px | 270 px | 6 → 0 |
| WebKit 568 × 272 | 152 px | 152 px | 6 → 0 |

Mac backing scale 2, web device scale 1. Pixel differences were zero over both Mac rectangles and each browser photo's whole interior pixels. Counts include icon buttons with a small computed font even when the icon itself was larger. The new web check measures bounds, overflow and hit testing, including touch targets of at least 44 px. Fit, minus, scale, plus and 1:1 stay together. The compact path costs one extra click to expose them. Wide Mac Original takes one click and the compact path takes two through Compare. B takes one keystroke. Both inline choosers restore focus on Escape.

`make mac-test web-test` passed 258 native tests, build, CLI, headless renders, linked and unlinked web checks and worker tests. A small synthetic native frame checked the actual raster for edits, comparison and the draggable split, side by side, proof and night. Orion already spans the automatic tone range. The web test verifies no new undo entry for identical settings, then a one-stop adjustment, Auto tone, Undo, Redo, B and restoration by comparing canvas samples. Verify keyboard Help with its first link focused and Escape back to Help. Keep control and accessibility tests separate from spoken VoiceOver, which remains open.

Reproduce with `sh tests/render_editor.sh "$out/mac"` after `make app` and `BLOODMOON_CAPTURES="$out/web" node tests/editor_controls.cjs` after `make web`. Use an existing temporary parent with new output subdirectories and Playwright installed. For a pre-change checkout, copy only the capture harnesses and use `BLOODMOON_BASELINE=1`. The small Mac render builds a temporary copy with different initial window dimensions. The full size uses the actual app executable. Keep all captures local.

**Next** fix the failure in the first Stack frame at 568 × 272. Help occupies the old overlaid Add/Clear position. Move Add frames to the import slot, move Clear list away from navigation and test the integrated result controls before local integration. Follow with inspector, export and recovery. No push or live release check.

### Stack · local checkpoint 2

Built over Develop `f31dde4ae9ee67d9e67ed82de74642ff898c2884`. The first failing Mac test showed duplicate import and a missing arrow. The first web layout test caught Help underneath the old short Stack header. It then caught Help under the result controls. Both states now leave Help reachable. The web file button swaps between Open and Add frames in the same slot. Export is absent during review. The Mac workspace selector stays centered as its commands change. Frames, Quality and Setup share the same selection treatment.

The Mac 1170 × 800 and 760 × 590 three-copy Orion views retain 415 and 212 pt square images respectively. The controls keep both arrow positions, with the appropriate disabled state at either end. The next Space action, selection, reference, stretch and number of lights are independent. Changing the metric clears the cutoff as before. The chooser now names the next metric and warns about clearing an entered value. Selecting an excluded reference on Mac explicitly says it will include that frame.

The three-copy browser review kept the same square sides in desktop and short landscape. The 320 × 568 view grew from 88 to 116 px, and 390 × 844 from 193 to 237 px. The portrait default gives 44% of the workspace to the stage. Changed labels leave Expand photo, Expand tools and Restore layout accessible. The stretch moved from the footer to the frame caption. Hit tests cover first and last, the focused row's Space action twice, a different pinned reference and selected excluded frame, lock, a round trip through Develop, Clear list in session controls and the multi-file chooser. Run the same browser harness with `BLOODMOON_STACK=1`. For long names and integrated masters run `node tests/landscape.cjs --touch`. All nine sizes passed in both engines, with pinch midpoint error below 0.001 CSS px per axis and center shift 0.0051 px on rotation. The five- and 36-file failure checks covered a pinned reference, calibration, excluded and selected rows, retained zoom, inspection and retry.

`make mac-test web-test` passed 259 native cases and both web builds. `sh tests/access.sh` tested AppKit's accessibility adapter at both sizes, including selected workspace, frame, lock, disabled Previous and Undo, activation and the state change after Auto tone. These are native bridge checks without spoken feedback. The independent substitution and relink exercises rejected modified files and restored the original framing with no detected shift in four browser layouts. The separate cancellation test measured 31–50 ms and zero motion of the Cancel button.

| Public Holomon session during this pass | Chromium desktop | WebKit phone emulation |
|---|---:|---:|
| Initial 420-file review | 7.490 s | 10.117 s |
| Reversed order review | 7.959 s | 10.063 s |
| Calibrated report cancellation | 40.54 ms | 35.68 ms |
| Stack cancellation | 37.19 ms | 36.58 ms |
| Retry | 35.236 s | 27.916 s |

Single local runs, partially concurrent, before the final equal import widths and accessible Pin/Unpin names. No speed comparison is implied. Desktop arrow navigation p95 was 12.55 ms over 20 keys with a maximum of 14.98 ms. Both used the [same public files](holomon.md), restored the 48,125-byte list against a reversed file order, excluded the identified bad light after inspection and undo, matched both 36,541-byte raw and 36,583-byte calibrated reports and reopened the same master. Its SHA-256 was `d84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e`. These are end-to-end reruns of the development night. No new held-out field was used.

**Next** keep inspector tabs visible during scrolling, show the actual sample path and clipping beside export, check failure/recovery and make a final integrated local pass including the preceding checks. Keep release and physical evidence open.
