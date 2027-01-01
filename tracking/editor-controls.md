# Editor controls and wording

Priority from Max, 29 December 2026. Preserve the separate research handoff on local main. Start with `4f67773c7dfcbfe5f71ae78cc2556c88e2128d15`, local 0.4.13. Compare generated assets on loopback and independent offscreen Mac renders. No remote action is part of these three passes. Keep any result from a physical user or device separate from automation.

All three passes shipped in [0.4.13 build 62](verification.md#published-0413-build-62). The release also includes [Resume checks](web-ux.md#bm-052--resume-frame-checks) for an interrupted preview or file check. Physical and human verification remains open.

## Active queue in order

- [x] **1. Develop on Mac and web.** Distinguish the workspace, inspector tab, display toggle and output command. First change the selected workspace to a dark segment with a visible indicator. Reserve a coral fill for Export. Derive history availability from the editor, including after Undo and Redo. Keep the existing moon and Mac title region. Separate Original, Compare, viewing aids and Auto tone. Keep the current image, preview state, zoom and Fit visible. Use a named Zoom control at narrow widths. Retain the web landscape rails and route Guide and Mac app through Help. Preserve the current star through rotation and panel changes. Validate original and stretched pixels, B, undo, redo, Mac split dragging, side by side, proof, night mode, Measure, small images and 1:1. Record matched Orion renders before extending the styles.
- [x] **2. Stack on both hosts.** Keep one add command in the header and preserve folder import. Keep both navigation positions stable. Show the next Space action, inclusion, selection, reference, filename, automatic or locked preview and actual included light count separately. Keep the running action and Cancel reachable. Test three distinct frames with a long name, one excluded and a different pinned reference. Test both ends, Space twice, filter, lock, reference changes, failure, pause where supported, cancellation, retry and master ready. Check mixed roles and the 320-pixel preview. Preserve the prior image and reference on failure.
- [x] **3. Inspector, export and recovery.** Keep tabs fixed and settings scrollable. Align editable values and units, identify the actual histogram samples and reduce competing accents. Reconcile tooltips, native menus, Help, guide, accessible names and tests. Put source, edits applied and clipping beside the final write action. Test all available choices on a stretched signed multi-channel float fixture, range, channel order, metadata, cancellation, overwrite and reopening. Preserve internal source values, saved sessions and file formats. Check busy, failure, interrupted, recovered and completed states. Include Review frame at a named alignment failure.
- [x] **Independent local verification.** Match Mac 1170 × 800 and 760 × 590 pt, desktop Chromium 1280 × 800, compact web 760 × 590, WebKit touch 320 × 568, 390 × 844, 844 × 390 and 568 × 272 CSS px. Check 200% zoom, long names and large magnification. Compare photo area, clipping, overlap and actions. Require no lost commands, incorrect selected states or misleading source labels. Check keyboard navigation without intercepting field arrows, Escape and focus return, accessible name, disabled state and selected state. Aim for 4.5:1 text, 3:1 control boundaries, independent visible focus, 44 px touch targets and 28–32 pt desktop controls. Keep the 30 pt AppKit reservation and 48 pt command row. Use normal buttons and keyboard order. Do not assign a toolbar role without its full interaction pattern.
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

### Inspector, export and recovery · local checkpoint 3

Develop `f31dde4` and Stack `05541528c5748f4832ee949dc1bf3eae5b85d301` are the preceding local changes. Preserve the saved source numbers on Mac and the option values in the web form. Only the final command or destination dialog can produce a file. Both hosts now use [the same description logic](../src/export_intent.blood) for the actual path and range.

| Expected outcome | Failure observed or challenged | Acceptance and local result |
| --- | --- | --- |
| See the inspector tabs and edit a number without losing position | Mac scrolled the tab strip. Moving File name below the fold initially broke keyboard input. | Both Mac sizes kept tabs and output summary stationary. Page Up and Page Down reached the last option with unchanged zoom. Escape returned to Curves. The Process test rotates, edits, removes, opens a group and activates a tool by keyboard. |
| Distinguish display values from measurements | The Mac histogram counts 8-bit proxy RGB before clipping and night overlays. The browser samples preview RGB. | Labels say preview. Mac Side by side uses the right raster. Split uses the combined raster. Measure uses the processed samples. Seven browser sizes checked Original, B, Measure and returning to Light. |
| Know what will be written | No summary grouped with Download. In short landscape it was possible to lose the final action. The menu batch path skipped the inspector. | Subtitle and range stay beside the final action. All six web choices kept Download, Close and the complete summary visible at all seven sizes. Mac picker requests carry actual source, format and clipping, verified with the memory host. The menu itself needs a live check. |
| Recover without changing a good result | Truncated replacement, invalid crop, missing input, occupied name, source alias and a failed worker | After accepting a truncated FITS, browser canvas, edit and independently decoded export stayed unchanged. Retrying with a complete file of the same name succeeded. The isolated Wasm event test injected an export error and checked retry arguments. Native tests kept history, input, crop and zoom intact and saved a new name. |
| Operate by keyboard, mouse and touch | AppKit initially exposed a number without its edit name. Desktop input and range measured 22 and 21 px. WebKit calculated a 23 px select despite a 44 px minimum. | AppKit adapter pressed Edit Exposure, Archive and Close export and confirmed the selected source and format. The browser field, slider and tone commands met 28 px desktop and 44 px touch. Source, format, filename, close and download measured at least 44 px in both dimensions. |

**Independent output verification.** [The browser test](../tests/export_sources.cjs) creates a signed 4 × 2 RGB FITS with distinct planes, source range −2 to 4, object, filter and UTC time. It mirrors rows and applies −1 EV with preview stretch on. It reads FITS float samples, walks TIFF tags and interleaving and reverses PNG filters, including the low bytes of 16-bit samples. Input and processed values are exact, floating tone differs from the reference by at most 10⁻⁶ and PNG by at most one code. Repeating TIFF with the mirror bypassed restores input order, and the recipe retains the bypass. Browser Preview stretch also passes with the display switch off. Mac uses Edited image in that case, independently tested on a signed 2 × 1 RGB fixture. The tests include batch naming through three collisions. Neither a recipe nor an edited float image recreates unmodified inputs.

**Matched images.** Run `sh tests/render_editor.sh <new-directory>` in each built checkout. Use `BLOODMOON_CAPTURES` with `tests/editor_controls.cjs`, `BLOODMOON_STACK=1` for its Stack variant, and `tests/export_sources.cjs` in separate directories. To capture the older UI, run the current scripts with `BLOODMOON_BASELINE=1` from the baseline checkout with its own `build/site`. Run `python3 tests/compare_editor.py MAC_BEFORE MAC_AFTER WEB_BEFORE WEB_AFTER` with Pillow for Develop. The 2× Mac comparison at 760 × 590 and 1170 × 800 and the seven browser interiors had zero differing pixels. Browser image bounds remained identical to `4f67773c`. The tested header, stage, tabs and layout controls went from 35 aggregate findings to zero. Sizes and layout rules are in the first two checkpoints. Extra Mac renders cover Process, Curves and Measure. The gallery and screenshots are local only.

**Zoom and contrast.** `node tests/editor_zoom.cjs` checks two temporary headless Chrome profiles using the same physical-sized window. At 100% and 200% zoom the CSS viewport was 1280 × 833 and 640 × 416, with device pixel ratio 1 and 2, visual viewport scale 1 both times. Keyboard focus reached the numeric control, source, format, filename, download and returned to Export on Escape. Contrast calculations from the palette gave 6.47 to 1 for secondary text on panel, 4.98 on selected segments, 7.48 for the action label on coral, 3.73 for the unfilled track against the panel and 3.30 for the numeric field border against its fill. These spot checks do not certify every state or assistive technology.

**Observing rerun during the pass.** Chrome 158 desktop and WebKit 27.2 phone emulation used 420 public Holomon files. First review took 7.492 and 9.096 s, reverse relinking 7.452 and 9.021 s. Twenty desktop keys measured p95 13.75 ms and maximum 14.21 ms. Both restored the same flags and 48,125-byte list, recovered light 230 with inspection and undo, matched both reference reports and reopened the same master digest recorded above. Calibrated report cancellation took 43.04 and 38.32 ms, stack cancellation 35.61 and 35.24 ms, retries 33.639 and 27.419 s. These single local runs preceded the last control-size and picker-title edits. No physical phone or independent night is inferred.

**Local gate.** `make mac-test web-test` ran 264 native tests, checking, zero lint findings, relocated bundle and CLI tests, headless renders, both web builds and worker checks. The final adapter, keyboard, touch, export and zoom scripts passed. The nine-size layout run and pinned-light retries also passed during this pass. The physical and human checks above remain open.

**Next** verify a fresh checkout, compare the rebuilt captures, run simulator Safari, exercise the installed app and CLI, and then resume the independent field checks. Preserve the local-first release hold.

## Integrated verification · 29 December 2026

Develop `f31dde4a`, Stack `05541528` and inspector, export and recovery `7c294279` are in local main. Verified a fresh checkout of `7c29427932e5b61c42dc1c4432f768cbfedacc24`, 0.4.13 build 59 on Apple silicon. This identifies the installed local test build. No publication or CI query.

- `make mac-test web-test` passed 264 tests and clean lint. Repeated the six Mac panels at both sizes, paired desktop and mobile controls, signed RGB outputs, damaged replacement and real 200% page zoom. All nine matched Develop interiors were pixel identical. The local comparison gallery contains 41 pairs and 15 supplementary captures. Both browser engines loaded the gallery and all 97 image digests matched. The gallery stays outside release artifacts.
- AppKit pinch, drop and accessibility activation checks passed. The clean browser checks included nine sizes, revision links on all three pages, corrupt data rejection, failed relink, reversed recovery and the CLI master at four sizes. Cancellation took 32–51 ms with zero measured drift. Safari on a disposable iOS simulator showed the stretched image on 30 of 30 cold launches, including the first. Minimum 2.067 s, median 2.191 s, maximum 4.664 s through observation. No physical-device claim.
- Installed the verified bundle with a recoverable previous copy. Installed executable SHA-256 `74d45343d132f32dc2e2068e24c477b363248679e17f9b82847f191c279ae69f` matched the clean build. Outside the checkout, verified CLI identity, help, FITS processing and reopen, invalid input, collision protection, calibration and both offscreen workspaces. Two mirrors restored all 1,638,400 float samples exactly in Astropy. A `BMGRID` card records the restored detector geometry.
- A pilot launch probe saw a window but a stale readiness flag. `sh tests/launch-installed.sh` observes AppKit notifications and readiness before the launch request, then requires a matching new instance, a real window, fresh process state and normal exit. Both workspaces passed at 0.51 s through first observation in the repeat. This is separate from About, spoken VoiceOver and the user study, which remain open.

**Next** resume independent, reserved field checks. Preserve the controls, matched fixtures and three pass gates for subsequent integrated runs.

## Strict-group recovery follow-up

Local 76 adds an explicit review action for a frame that blocks calibration. A [full exercise](night-selection.md#diagnose-a-strict-group--29-december-2026) includes a later pinned reference and a prior exclusion. In matched synthetic captures the initial split buttons on 568 × 272 collided and left a 4 px settings viewport. At 320 × 568 the viewport was only 46 px. The regression requires at least 60 px for a frame, no label spill, a fully reachable checkbox, correct focus and exact master samples. Exposure totals and the settings shortcut scroll with the controls during a short-screen error. Header reading uses a separate busy state.

On 568 × 272 the resulting viewport was 61 px, the two actions were 116 × 44 px each and the photo stayed 175 × 117. On 320 × 568 the viewport was 94 px, the actions 147 × 44 and the photo 174 × 116. The original six photo sizes were unchanged. A broader test caught a summary button moving away during long-name import. The nine-size check passed again after separating the loading state.

## Sky reference without alignment

With Noise weighted selected, a pinned light defines the output sky even without geometric registration. The Mac used this light but hid Set reference. The web editor hid the pin and reordered by list position, so its sky could disagree with CLI session replay. Keep the pin and the status visible on both hosts. Ordinary unaligned Mean and moving targets retain their previous behavior. Keep the alignment report and residual overlay unavailable without registration.

Compare the [matched native views and browser test](weighted-nights.md#repeat-locally). Selection 9 of 31 and reference 8 show independently in Mac review at both sizes. Verified the accessible Set reference action via scene activation, then switched to moving targets without dropping the prior reference. The 115-file browser case retains selection 19, reference 18 and zoom. Earlier phone renders wrapped the disclosure mark onto its own line. The settings shortcut now uses the picker names and keeps the arrow beside both lines. At 568 × 272 the ordinary list had only 43 px. Sharing the last row between the settings shortcut and Stack fits the full 48 px row with at least 60 px for scrolling. The image width in the existing landscape fixture stayed at 152 px. The separate error layout still passes [the strict-group exercise](night-selection.md#diagnose-a-strict-group--29-december-2026).

## Further field review · Sutherland

In the real 112-file review both Mac inspectors showed `WISE J151344.9-591600 · Night 2…` and hid the observing date, filter, exposure and five reads. The compact settings ended flush against the fixed summary. The regression checked each visible field and the footer gap at both sizes. Wrap between complete fields using the actual font width. Separate the action area from the scroller and use `300 s` instead of `300.0 s` without changing the saved value or truncating fractional exposure times. Repeat matched Frames and Quality renders on frame 9 with the same zoom, target and calibration selection. Check the browser label in the [same development sequence](independent-nights.md).

## Star patterns · Local 87

Acceptance remains the three-pass review. In Setup, the eighth alignment choice left Hide residuals clipped at 760 × 590. Group the choices at 28 points per row with 1 point between. Compare the solved and unsolved versions of the same WFC3/IR exposures, both with and without the overlay. A blank candidate must preserve the pin, last result and zoom. See [measurements and commands](unsolved-fields.md#development-and-recovery).

The WebKit phone pickers measured 23 px high despite a CSS minimum of 44 px. Report and residuals buttons were 35 px. Keep native selects with a separate disclosure mark, wrap them into one column when two values cannot fit and measure each actual box. On 320 × 568, 390 × 844, 844 × 390 and 568 × 272 the active controls measured 44 px high. The narrowest picker was 142 px wide. Desktop Chrome at 1440 × 900 and 760 × 590 also kept both values visible without page overflow. These are emulated layouts and a headless Mac view.

## Moving-target rates · local 112

The field held the exact rate, but a long decimal hid Y on a 760-point Mac and a 390-pixel browser. Display a compact approximate X,Y pair beside the editable text when it exceeds 12 bytes. Keep short, invalid and four-part text out of the preview. Switch units twice and require the original strings. At 937.963 seconds the original pair must still predict (−5,+2) to within 10⁻¹² pixel. The test passed.

Using the same seven kb88 SCI frames, first-light mark and appearance, the two 2× offscreen Mac renders differed only at the rate label. At 1170 × 800 and 760 × 590 the changed regions in the point-sized images were 198 × 14 at (921,231) and (511,231). In the [full acquisition](apophis.md#field-review-cancel-and-retry), the sampled image regions on both browser layouts stayed identical before and after the edit, including on rotation. Save and reopen compare the actual FITS. Browser screenshots also contain the changing local revision. These checks cover compact controls, not physical gesture or VoiceOver testing.

## Save the integrated file · local 114

An actual Mac save in the offscreen [motion trial](apophis.md#save-and-reopen-the-same-master) added an export-history entry, although the observer had chosen Save master. Require identical bytes on all three platforms. Exercise signed pixels, an existing HISTORY and BUNIT, original and edited states, incompatible crop and binning, cancellation, a collision with the source, then a successful save. Preserve existing cards and saved preferences. Keep the settings entry on an ordinary export. The new test failed on the old path and passed after the change.

### Calibration controls and conflict recovery

Baseline `372d115d`. The 760 × 590 native status truncated a mismatched dark warning to “against the matching frame…”. Neither it nor the browser or CLI disclosed the competing numbers. The WebKit phone screenshot showed the calibration options compressed below the two alignment and combination controls. With alignment off, the current status claimed the frames were already aligned.

Keep matching, grouping, files, pin, zoom and read counts unchanged. Present the normalized pair when the two known numeric ISO values conflict. For a mixed or unusable ISO, flag the header without guessing or exposing the source value. Require one-based frame identification and a complete warning for ISO 200 vs 1600 in the compact status. Reproduce wrong dark, bias, flat, malformed source, mixed master and known-value mismatch across dates. Require no file or checkpoint change, exact retry, Undo, choice persistence and byte-identical output. Avoid any claim about prior alignment when the operation is off.

Measure each active Stack select with real browser geometry, native control activation, an accessible name, no overflow, a visible disclosure mark and reachable focus. Require at least 44 × 44 CSS px for touch, 39 px height on desktop, no clipping of calibration options and no loss of image area. Match 1170 × 800 and 760 × 590 Mac renders, Chrome 1440 × 900 and 760 × 590, WebKit touch 390 × 844, 844 × 390, 320 × 568 and 568 × 272. Check an excluded conflict, Undo and saved session after relinking. Keep actual phone and VoiceOver separate.

### ISO and picker results · local 126

Built from `52e363e`. An ISO 200 dark on ISO 1600 lights now reports “ISO 200 differs from 1600. Check ISOSPEED.” This fits after the frame number and date on both Mac widths. A bad or mixed header produces a warning with no header text or guessed value. The comparison uses the original detector checks. An independent review questioned whether a bias at a different ISO could still work with a three-read dark on single-read lights. That dark needs a pedestal correction before subtraction. A new paired control recovered [6, −2] with the correct two-read bias, rejected the other ISO, and refused a calibration-only group. No matching condition changed.

Use `tests/iso.py` with `--keep` and pass that directory and an empty destination name to [stack_pickers.cjs](../tests/stack_pickers.cjs) after building the site. The initial test counted 26 picks below 44 px on WebKit. Including the filter picker raised that count to 30. A first change left the label above the picker on the shortest screen. A second left the lower edge of four menus covered by the scroll area. A narrower row and space for the scroll indicator fixed those hit tests. Keep the system menu, show the arrow on the control and give the longest options space. Group by shows the UTC boundary. The alignment-off note no longer implies the inputs have been registered.

The final run checked ten native selects per size, including a separate filter, three master settings and an error. It checked the accessible name, all option widths, vertical and horizontal bounds, and hits at the center, two corners and the arrow. All measured at least 44 px wide, with these heights. The desktop keyboard experiment initially expected ArrowDown to commit a menu choice. Plain Chrome on this Mac also left its native select unchanged. Tab traversed the four calibration menus, arrows left the selected frame alone and typing M cycled Mean, MAD and Median. An operating system picker and spoken feedback still need direct testing on a phone.

| Browser and size | Photo before and after | Minimum height |
| --- | ---: | ---: |
| Chrome 1440 × 900 | 989 × 659 | 39 px |
| Chrome 760 × 590 | 416 × 277 | 44 px |
| WebKit 390 × 844 | 356 × 237 | 44 px |
| WebKit 844 × 390 | 384 × 256 | 44 px |
| WebKit 320 × 568 | 174 × 116 | 44 px |
| WebKit 568 × 272 | 175 × 117 | 44 px |

Compared pixels at the same bounds in three captures per browser size against `372d115d`. All 18 photos matched. A disposable Mac harness used the same six generated FITS files in order wrong, second, dark, first, flat, bias. In the headless Stack initial state it turned alignment off, pinned the fourth frame, selected the second and requested integration. At 1170 × 800 and 760 × 590, every pixel outside the footer was identical at 2× backing scale. The full message remained visible. Desktop Develop, export and recovery tests also passed at 100% and the separate Chrome zoom test passed at 200%.

With all [43 Whirlpool entries](bayer.md#iso-conflicts-and-the-complete-field), both browsers identified flat ISO 23 then bias ISO 200 against ISO 500. Both preserved the pin, exclusion, view and session, matched the 1,733-byte CSV and reopened the same signed linear master. Chrome arrow p95 4.38 ms and cancellation 37.25 ms. WebKit emulated touch cancellation 39.90 ms. Retry 25.442 and 17.385 seconds, respectively. Timing includes concurrent tests.

## Implementation pass · 0.4.14 build 63

The Bleed UI study led to one shared token and kit layer, a web and Mac accent/selection pass, command palettes, a searchable shortcut sheet, tooltips, focus-photo mode, toast feedback and a design-system showcase. `docs/design-system.md` records the rules; `plans/bleed-ui-research.md` records what shipped and what remains open. Local checks: 402 Blood tests, zero lint findings, token guardrails, `make mac-test web-test`, desktop and phone browser checks at 1280 × 800 and 390 × 844, and offscreen Mac renders at 1170 × 800 and 760 × 590. Physical-device and VoiceOver checks remain separate.

## Window fit pass · 0.4.19 build 68

The 0.4.18 window-fit screenshot became six work units in [plans/feedback-0.4.19.md](../plans/feedback-0.4.19.md). The editor document is locked to the viewport, the stage and viewport clip their own content, and the sidebar grid track clamps to the available width. Sidebar panes hide horizontal overflow and wrap preference labels and sample buttons. The host re-reports element sizes after layout settles so the first image fit is correct, and the 320 px header uses compact controls. Chrome checks covered desktop and phone layouts, sidebar drag limits, collapse, and the loaded Orion image without page scroll or clipped header/footer controls.

## Stack sample and sidebar pass · 0.4.18 build 67

The 0.4.17 stack screenshot and notes became nine work units in [plans/feedback-0.4.18.md](../plans/feedback-0.4.18.md). The Orion sample buttons now work in both workspaces, including the empty Stack state and footer. The four sample exposures derive from the same Orion image with different framing, brightness, contrast and noise, align with Star translation and stack back into the Develop result. The Help caret uses `::before` so its hover tooltip renders correctly, and Undo exclusion has 12 px clearance above the frame rows. The inspector is split into the tool scroll and a separate lower `#sidebarExtra` scroll containing History, Save & recovery, Preview stretch and the sample buttons. Both sidebars have a drag handle, the header toggle collapses or restores them, and the User guide link is in the footer.

Local checks: 411 Blood tests, type checking, zero lint findings and the shared token guardrail; `make mac-test web-test` passed; Chrome desktop and 390 × 844 layouts were inspected; the stack sample aligned and integrated in the browser. Manual About, dialogs, VoiceOver and physical phone checks remain open.

## Control feedback pass · 0.4.17 build 66

The seven 0.4.16 web editor screenshots became ten work units in [plans/feedback-0.4.17.md](../plans/feedback-0.4.17.md). Sharpen now accepts `amount,radius` (amount 0–2, radius 1–4 px) with defaults unchanged and bounds validation. Web Process uses labeled sliders and numeric fields for Sharpen, Wavelets, Denoise, star tools, masks, Deconvolution, Lens distortion, Bin, Multiply, Offset and thresholds, with a text field for FWHM `auto`; the Mac step editor uses matching labeled fields. Step actions, Measure nudges, Review discard and dialog close use SVG icon buttons with accessible labels. The Process tool row keeps Add/Update visible, the detached tab indicator is gone, History has Undo/Redo above the state list and Save & recovery in a disclosure, Measure copy is shorter, and the footer plus empty Stack state load a four-frame Orion stack sample.

Local checks: 411 Blood tests, type checking, zero lint findings and the shared token guardrail; `make mac-test web-test` passed, including the relocated bundle, CLI round trip, overwrite rejection and both headless renders, plus the web worker, editor and large-file suites. Chrome desktop and 390 × 844 layouts were inspected with no horizontal overflow; offscreen Mac Process renders at 1170 × 800 and 760 × 590 showed no clipping. Manual About, dialogs, VoiceOver and physical phone checks remain open.

## Control audit pass · 0.4.16 build 65

The Mobbin and live Pixelmator Pro comparison became [eight implementation workstreams](../plans/design-audit-implementation.md). The Mac app now uses one-row slider controls with aligned editable value fields, neutral selection marks, a Warmth gradient, local Curves resets, a persistent Process stack with live summaries and a searchable **Add effect…** picker, Measure result cards with CSV export, grouped export formats and a compact zoom cluster.

Local checks: 408 Blood tests, type checking, zero lint findings and the shared token guardrail. `tests/render_editor.sh` rendered Light, Curves, Process, Measure, Export and Stack at 1170 × 800 and 760 × 590; the Light and Export inspectors were inspected for clipping and alignment. Web editor controls were not changed by this pass; its existing browser suites still run in the release gate. Manual About, dialogs, VoiceOver and physical pointer checks remain open.
