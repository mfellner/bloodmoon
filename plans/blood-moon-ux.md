# Blood Moon: what the editor should make obvious

[Illustrated edition](blood-moon-ux.html) · 28 December 2026 · Web UX research and implementation brief · Blood Moon `eefe052` · Siril `1.4.6`

**Keep the photograph in place. Give people two workspaces: Develop for one image, Stack for a set of exposures.** Let them move between those workspaces without losing either the frame selection or the last good image. Measure belongs beside the image. Export should ask what the photographer wants to keep.

**Fix Export before redesigning the workspace.** I opened a floating-point FITS file, changed only the output format to FITS and downloaded it. Values from −2 to 4 came back as 0 to 1. The input file was safe, but the download was no longer an unaltered master. With Pipeline selected, the same test preserved the values.

Siril documents the opposite surprise: the file can look black because an automatic preview stretch did *not* change the pixels. OriginStack shows a useful way out by offering the stack and the picture as separate downloads.[1][2] Blood Moon can cover both cases by naming the output before asking about its encoding.

## 1. Where to put things

The new homepage already explains local processing and takes people to a working Orion example. Keep the red eclipse there. Inside the editor the nebula should be the brightest, most saturated object. Keep the dark field, quiet panels, coral action and exact numeric inputs. Spend new space on the name and state of the image, not another navigation rail.

| Surface | What belongs here | What stays out |
|---|---|---|
| `/` | Open editor, install on Mac, sample and a short explanation of device limits. | A second file picker that has to transfer local data to another page. |
| `/app/` | One tab-local session. Open a file into Develop, drop several into Stack, or start with Orion. | A mandatory project wizard, account, empty library or a separate page load for each tool. |
| Develop | One canvas. Light for the final look, Process for the ordered steps, Measure for inspecting the processed pixels. | Separate workspaces for curves, recipes, measurements and history. |
| Stack | Same canvas with the selected exposure, a frame list, alignment settings and an always visible included count. | A tiny second preview inside a blocking settings dialog. |
| Export | A short, focused choice between a picture, a master and a recipe. Show exactly what will be written. | A permanent fourth workspace, or an unexplained grid of source/format combinations. |
| `/docs/` | Deep links from the active tool, limits, recipes, original credits and the Mac/CLI path. Open help without leaving the edit. | Instructions that the user must memorize to avoid changing scientific data. |

**Navigation rule:** Open and Export are actions. Stack and Develop are places. Light, Process and Measure change only the inspector. Before is a temporary comparison. Screen stretch changes the display. Name the effect in text, even when a button is highlighted.

### Desktop layout proposal

```text
Blood Moon   Open…       Stack (3)   Develop          This tab only   Export…
───────────────────────────────────────────────────────────────────────────
Undo  Redo     Before     View: Screen stretch · preview only     Fit   1:1
┌───────────────────────────────────────────────┬─────────────────────────┐
│                                               │ Light  Process  Measure │
│                                               │ Preview histogram       │
│                 IMAGE                         │ Use stretch as edit     │
│           pan / zoom / inspect                │ Exposure          0 EV  │
│                                               │ Black, white, midtones  │
│                                               │ Color, curves ▸         │
├───────────────────────────────────────────────┴─────────────────────────┤
│ stack-2.fits · 2 of 3 frames · float FITS     Processing steps   Recipe │
└─────────────────────────────────────────────────────────────────────────┘
```

In Stack, replace the inspector and add a resizable tray below the canvas. Put **Previewing A · Excluded** in the image caption and **Reference B · 2 of 3 included** next to the action. The distinction matters: an excluded exposure is often the one a photographer most wants to inspect. Do not put an inclusion checkbox, a highlight and a star on a row without also giving each a text label.

```text
Stack    Add frames…    Return to Develop                     Stack 2 frames
┌───────────────────────────────────────────────┬─────────────────────────┐
│  Previewing A.fits · Excluded                 │ Reference  B.fits       │
│  Same zoom and pan as previous frame          │ Align      Translation  │
│                                               │ Combine    Mean         │
│  Previous   Next   Include   Compare to B     │ Check     2 compatible  │
├───────────────────────────────────────────────┴─────────────────────────┤
│  Viewing  A.fits  Excluded   │  B.fits  Included · Ref  │  C  Included  │
└─────────────────────────────────────────────────────────────────────────┘
```

These are proposed states, not screenshots. Start with a flat list for the bounded web stack. Defer a permanent left sidebar until there are multiple sessions to navigate. Keep the native Library for real recents and disk workflows; keep the same names for shared actions. The native reference selector, keyboard review and replacement check are already documented in `README.md:78–97` and `tracking/0.3.2-review.md:3–8`.

### Compact and touch layouts

In the 760 × 590 check, Orion fit in 359 × 359 CSS pixels. At 390 × 844 it fit in 293 × 293. The portrait layout is a useful starting point. The weak spot is Stack: my 4 × 2 test frame got a 116-pixel-wide preview beside the list. That is where someone is expected to judge trailing or poor focus.

- **Wide:** keep one right inspector. Offer history on demand. Put Fit, 1:1 and comparison next to the image, not in a panel that disappears on tab changes.
- **Compact:** retain the image and a single inspector. Collapse the histogram before shrinking controls. In Stack, switch the lower tray between Frames and Settings, keeping the count and action in view.
- **Phone:** let the sheet snap to image-first, half or expanded, with tap buttons as well as dragging. Keep the selected frame full width above it. Pin Previous, Next and Include/Exclude within reach. Move site links into Help; retain a short “On this device” cue near Open. Keep an escape route from an expanded sheet when the keyboard appears.
- Preserve the existing pinch gesture and buttons. A pan must not place an aperture. Provide X/Y fields, arrow nudging and a Measure button. Restore focus after dialogs and row changes. Provide visible text or patterns for clipping, plotted series and selection. Aim for 44 CSS px on frequent touch actions as a product target; WCAG 2.2 AA sets a 24 × 24 CSS px minimum with exceptions, and also covers keyboard access, alternatives to dragging and status messages.[30]

## 2. What the screenshots teach

I compared the moment a user has to make a decision: which frame to keep, what processing changed and which file to take away. The illustrations in the HTML edition are reduced research references. A screenshot establishes what was visible, not whether people understood it.

### Siril: the sequence survives a change of view

The main window places channel views over a large image, display controls below and sequence work on the right. The reference illustration is visibly an older development build. Its useful lesson is the division of space, not the exact toolbar. The documented frame selector loads a member into the main viewer while the sequence remains the object being processed.[3][4][5]

The manual tutorial moves through conversion, calibration, registration, a plot, then stacking. The plot is actionable: a suspicious point can lead to the corresponding frame or exclusion. A separate set of controls deals with rejecting values at a given pixel during combination.[6][7][8] Blood Moon should say **Exclude frame** in review and **Combine pixels** in settings. A satellite trail does not automatically mean the whole exposure must go.

The script tutorial supplies a shorter route for a conventional dataset.[9] Do not copy the directory ritual into a browser. Use one operation summary for the quick path and the detailed path. If someone already has a stacked FITS, bypass the entire sequence flow.

### DeepSkyStacker and Astro Pixel Processor: put the reference where the decision happens

DeepSkyStacker puts a checked table below the image. Its recap shows the method, exposure, missing calibration inputs and resource estimates before work starts.[21] Astro Pixel Processor's illustrated tutorial numbers the phases and marks a reference in the list. A developer reply directs someone looking in Session to the Register panel to set that reference.[22][23] That is one documented point of confusion, not a usability survey.

Adopt the recap, but make each line a shortcut to its setting. Put “Set reference” on the exposure itself. Show exposure time only if the metadata supports it. A browser without calibration inputs should say “Stacks matching exposures; no dark or flat correction here” rather than presenting empty calibration groups as errors.

### Eise and OriginStack: the two most useful web comparisons

Eise’s gallery shows a sample beside local input, analysis with an intermediate result, a ranked curve tied to the candidate image, alignment progress and a direct handoff to post-processing.[24] Its planetary frame percentages are the wrong default for deep-sky exposures. Borrow the link between the proposed cut and the photograph. Never imply Blood Moon has already scored the frames.

OriginStack’s setup screenshot names the session, summarizes the input and estimates resources. Its completion screen gives separate files useful names, including a FITS stack and a JPEG picture.[2] Blood Moon already knows some hard limits. Report those first. Do not estimate device memory from file size or claim the browser can safely use a fixed amount.

### N.I.N.A. and JS9: a number needs a subject

N.I.N.A. puts star count and half-flux radius in capture history, with autofocus events and per-exposure detail. JS9’s live Cassiopeia A example puts scale, zoom, coordinate system and file right under the image.[25][29] Borrow the location and the link to a specific exposure. Leave telescope control out. Do not label a single star's FWHM as a frame score or treat it as HFR. Until the engine supplies a reliable coordinate solution, display pixel coordinates, not sky coordinates.

### StarTools and PixInsight: show what will be committed

The StarTools module toolbar makes Keep and Cancel visible. RC Astro’s NoiseXTerminator panel inside PixInsight pairs a slider with a value and puts specialized options behind switches.[26][27] Keep Blood Moon's live sliders for cheap changes. For an expensive operation, preview a region, then offer “Apply to whole image” and “Cancel.” Siril explicitly distinguishes the preview region from the full frame.[20]

A denoised image can look brighter just because the display stretch was recomputed from different statistics. RC Astro describes this comparison trap. Siril’s **1.5 documentation**, separate from the 1.4.6 code below, describes freezing the stretch.[28][19] For inspecting noise or comparing successive exposures, lock the display mapping as well as zoom and pan. Offer “Auto per frame” for finding a faint object, and label that mode so the user knows brightness is not directly comparable.

## 3. What Siril’s code does behind the controls

I checked out tag `1.4.6`, commit `764ad6ef68ec52627ab503a8529f130d452ddd21`, from the upstream GitLab project.[10] These are source traces, not a claim that I ran GTK. File paths below are relative to `src/gui/` unless noted. The useful parts are the state transitions. Blood Moon should keep its own Blood implementation.

| Source trace | What happens | Rule for Blood Moon |
|---|---|---|
| `image_display.c:342–368` vs `histogram.c:1316–1336` | Display computes a transfer and writes to a view buffer; committing a histogram transformation records undo from the previous image.[11][12] | A preview must not create a recipe step or pick a file source. A tone change must be named and undoable. |
| `siril_preview.c:170–190` | A new preview replaces the pending timer. Hiding the preview restores the backup and notifies the view.[13] | Coalesce slider motion. On cancellation restore controls, image and history to the same revision, not just the pixels. |
| `sequence_list.c:592–635` | Toggling inclusion updates the count, reconsiders the reference, refreshes registration, stacking and the plot, then writes sequence state.[14] | Make one selection change update every dependent view. Keep it tab-local on web. Explain a reference change immediately. |
| `plot.c:2219–2258` | The plot calls the same exclusion function or opens the corresponding list row; a range can be kept. The single-frame path parses an index out of the label.[15] | Share actions across table, plot and shortcuts. Pass stable IDs, never a translated label or a sorted row index. |
| `stacking.c:715–741, 180–188` | The filter computes the eligible count, builds the input list and gates Stack at two frames. The run path checks registration consistency.[16] | Compute the count, reference, warnings and actual worker payload from one validated selection. |
| `progress_and_log.c:50–59` | Unknown duration pulses; known progress sets a fraction.[17] | “Stacking 12 frames…” with Cancel is honest. Add percentages only when the worker reports completed work. |
| `scripts/OSC_Preprocessing.ssf:24–74` | The color-camera script builds calibration masters, calibrates lights, registers, stacks and saves a named result.[18] | A stack has inputs and settings of its own. A development recipe cannot reconstruct exposures or substitute for saving a master. |

This explains why reproducing Siril’s tabs would miss the most valuable behavior. The same exposure is identifiable across the image, plot, list and job. Blood Moon can ship that consistency before it has a plot.

## 4. What I could reproduce in Blood Moon

I served an isolated copy of `build/site/` over loopback HTTP. The editor HTML, CSS, JS, engine wrapper and worker matched the source files at `eefe052`. I followed the homepage link to `/app/` in Chromium 148.0.7778.96 at 1440 × 900, then checked 760 × 590 and 390 × 844. `node web/test.mjs` passed against that build. The following are browser observations, not results from an unmodified production session.

### A master can quietly become a display copy

I generated a 4 × 2 mono `BITPIX = -32` FITS with row-major samples `−2, 0, 0.01, 0.1, 0.2, 0.3, 1, 4`. I opened it with automatic FITS preview enabled and changed the format to FITS. I decoded the first eight big-endian floats in each downloaded file, rather than judging by a viewer that might stretch it again.

| Action in Export | First | Second | Last | Suggested name |
|---|---:|---:|---:|---|
| Leave the preselected Screen stretch | 0 | 0.33333334 | 1 | `range-developed.fits` |
| Explicitly select Pipeline, no steps | −2 | 0 | 4 | `range-developed.fits` |

`site/editor.mjs:438–453` derives the default source from the current view. Changing format updates the hint, not the source. `recipe()` at `:94–99` appends automatic tone for Screen. `web/bridge.blood:46–75` applies that tone *before* encoding floats. This is a default-selection problem, not a FITS codec failure. `AGENTS.md:23–24` says screen stretch should affect export only when selected by the user.

### The reference and the selected row can move unexpectedly

With A, B and C in Stack, I unchecked A. The action correctly read “Stack 2 frames.” A remained highlighted for preview. B became the alignment reference by list order, but no row said so. I then ran Mean with alignment off, reopened the retained list, previewed B and removed A. The selected preview moved to C. Focus after choosing a preview was on the document body.

`site/editor.mjs:458–501` rebuilds rows, stores a numeric selection and sends checked files in order. `src/sequence.blood:114–128` uses the first frame for translation or similarity. The numeric position should not be the identity of the exposure. With alignment off, omit the reference requirement entirely.

### Replacement can discard work; processing errors need not

- **Navigation:** I changed Orion's exposure to +0.5 EV, clicked the moon logo and went Back. The editor showed 0 EV with Undo disabled in this browser. The logo navigates in-tab, unlike Guide (`site/app/index.html:17–19`). Do not rely on the browser retaining a live worker and document.
- **Restacking:** I set +0.4 EV on the test file. Stack warned in static text, but a successful run immediately opened `stack-2.fits` with Undo disabled. The frame list survived. The previous edit history did not (`site/editor.mjs:155–173,496–501`). No original on disk was overwritten.
- **Mismatch:** a 4 × 2 mono FITS plus a 3 × 2 RGB PPM enabled Stack. The dialog closed, the job failed with a dimensions/channels message, and the previous master stayed intact. Reopening Stack recovered both rows. Name the incompatible file *before* the run and offer to exclude it.
- **Recovery worth keeping:** an invalid 5000 × 5000 crop on Orion left the 1280 × 1280 view and removed the bad step. Measuring the image afterwards still returned values. The existing worker and preview rollback are a good base (`site/editor.mjs:24–88,146–154`).

### A comparison can change the view it was meant to check

Screen stretch → Before → Before ended in Edited, not Screen. The buttons write to one view variable (`site/editor.mjs:183–201`). The preview histogram uses sampled raster bytes, while the mean and standard deviation come from floats before final tone (`site/editor.mjs:106–144`, `web/bridge.blood:51–66`). These can legitimately disagree. Give them different titles.

At phone width, tapping + once changed the Fit label to **150%**. The 1280-pixel image was 439.5 CSS pixels wide, about 34.3% at one CSS pixel per image pixel. The label describes a multiplier relative to Fit (`site/editor.mjs:364–377`). Use “1.5× fit” or actual image scale. Reserve “1:1” for a defined pixel mapping and test on high-density screens.

## 5. The flows to build

### Open one image, then decide what to save

1. Open a JPEG straight into Develop. For FITS with the preference enabled, show **Screen stretch · preview only** and **Use stretch as edit**. Do not equate the filename extension with proof of linear data. Show the real filename and an explicit Sample tag for Orion.
2. “Use stretch as edit” takes the automatic settings for the current processed frame into Light in one undoable change. If a custom tone would be replaced, offer to keep it. A first slider move must not make a faint nebula disappear without explanation. When an edit already exists, offer **Return to my edits** instead of silently replacing it.
3. Before temporarily shows the input and restores the exact prior view on release or second press. For a fair test of just one operation, use bypass with the same display settings. If a crop or rotation changed coordinates, use labeled whole-frame views instead of a misleading split. A comparison never changes export intent.
4. Open Export with the output purpose first. Place a short summary above the download button. **Master · FITS 32-bit float · Process steps included · Light and Screen off** is more useful than a generic warning.

| User choice | Source and format | Consequence to explain |
|---|---|---|
| Share picture | Edited → 16-bit PNG or 8-bit JPEG | Includes the final Light settings. Samples outside the integer range clip. If Screen is active, offer an explicit “Use screen stretch instead.” |
| Save master | Pipeline → float FITS by default, float TIFF optional | Includes enabled Process steps, skips final Light and Screen. It cannot undo earlier nonlinear operations or guarantee the input was linear. |
| Save input samples | Original → float FITS/TIFF | No Process or Light. For a stack, this means the integrated frame before edits, not its exposures or a byte copy of the input file. |
| Save this stretch | Screen → PNG/JPEG, explicit only | Uses automatic tone on Pipeline **instead of** the custom Light pass. Does not include rings, zoom or Before. |
| Save recipe | Existing text format | Saves operations and tone. Keep the matching source or master. No pixels, frame list or session undo. |

Keep advanced source choices available. If a user explicitly wants tone-mapped float output, label it “Processed picture · tone applied” and never call it a master. Changing purpose resets incompatible defaults visibly. Changing format must not silently bake the preview into the data. Use suffixes like `-master`, `-edited` and `-screen` unless the user has typed a name. Say “Download started,” not “Project saved.”

### Review a stack, revise it and recover from failure

1. Drop multiple matching files or choose Stack. Check count and byte limits before decoding. Validate dimensions, channels and pixel totals as metadata becomes available. Show per-row Pending, Ready, Excluded or Problem. The current mode 0 decodes a frame, so run bounded checks sequentially, retain small summaries and cancel obsolete work. Avoid decoding every input concurrently.
2. Keep preview, inclusion and reference independent. Default to the first included compatible file and mark it **Reference · automatic**. Let the user pin another. If they exclude it, identify the replacement and offer Undo. For No alignment, hide the pin. Preserve the active frame by ID after a removal or sort.
3. Step with arrows, toggle inclusion with Space while the list has focus, and keep row actions accessible by touch. Compare the same star at the same scale. Add a shared stretch for browsing before adding scoring. The current frame previews request `auto` separately (`site/editor.mjs:475–480`). It can hide sky changes.
4. Summarize the *included* set, not the number imported. Show blockers inline, such as “different.ppm is 3 × 2 RGB; the other frame is 4 × 2 mono. Exclude it or choose a matching file.” Disable Stack below two compatible frames. Offer a smaller selection or the Mac workflow for size limits. Keep the manifest when a job fails.
5. Default to Mean. Explain Translation, Rotation + scale and Already aligned in terms of the exposures. For two inputs, explain why rejection will not remove a trail: the current sigma method falls back to median with fewer than three samples and trimming requires more than two (`src/sequence.blood:57–72,107–108`). Do not offer No alignment as an automatic fix for failed registration.
6. Run from a frozen list. Show the true stage and Cancel. On success, present **Save master**, **Develop result**, **Review frames**. Keep the previous document until replacement is confirmed and the new preview succeeds. Avoid caching multiple full float stacks. On cancellation or failure, keep the old image, settings, selection and a retry path.

**Web limits at the reviewed revision:** 32 files, 12 million pixels per frame, 24 million across the stack, 32,768 pixels per side, and a 160 MiB input budget including four bytes of framing per file (`site/engine.mjs:3–16`, `web/bridge.blood:5–28`). File count alone is a poor promise. Two 12 MP images already consume the pixel budget. Do not advertise a 32-frame full-resolution workflow.

### Process and measure without losing context

Light is the last pass, even though it is the first tab. Show the order as **Input → Process steps → Light** above the step list. Keep the last pass pinned. Use material names for steps, for example “Crop · 512 × 512,” with Edit, Bypass, Move and Remove. Distinguish the ordered recipe from undo history. Imported repeat operations must stay distinct. Replace the comma string for Crop with a visible rectangle and linked numeric fields, and use named choices for Bayer pattern. These are controls for existing operations, not new algorithms (`site/editor.mjs:265–330`).

**Channel is an edit today.** The RGB/R/G/B control writes to the tone recipe. For an RGB image, `develop` copies the selected value into each output plane (`site/editor.mjs:244`, `src/process.blood:81–89`). Rename it “Output appearance · Red as grayscale” or equivalent. A future inspection-only channel switch belongs on the canvas toolbar and must leave the recipe untouched.

Measure should visibly say **Processed image · Green · before Light** or **Mono**. Show the aperture and the sky annulus from 1.5 to 2 radii. Use a loupe for a small target. If the sky ring crosses an edge, say “Move inward or reduce the radius” rather than reporting a file-size problem. Show instrumental magnitude as uncalibrated and FWHM as an estimate. Label Orion readings as a demonstration on a rendered JPEG. Keep a measurement through zoom or a display-only change; invalidate it after a step changes the underlying data or geometry. Today every render clears the point (`site/editor.mjs:146–153,420–430`, `web/bridge.blood:56–61`, `src/measure.blood:11–55`).

## 6. Handoff to the web implementer

**Ship the first two changes before moving panels.** These priorities reflect consequences observed in this build. Effort is relative: S is a localized change, M crosses UI state and tests, L changes the interaction model or engine contract. Confidence refers to the observed behavior, not to untested adoption or preference.

| Order | Change and owner | Effort / regression risk | Passing result |
|---|---|---|---|
| P0.1 | Separate export intent from display in `site/editor.mjs:94–99,431–454` and `site/app/index.html:77–84`. | S / medium: existing screen-copy users. High confidence. | The 4 × 2 fixture round-trips as a master with preview on or off. Explicit Screen still works. |
| P0.2 | Protect replacement at `site/editor.mjs:155–173,496–515,524–538` and the home link at `site/app/index.html:17`. | M / medium: picker cancellation, home and sample races. High confidence. | An edited image or unsaved stack cannot be discarded by the logo, Open, drop, sample or restacking without a choice. Cancel preserves Undo. |
| P1.1 | Separate comparison from display and fix scale labels in `site/editor.mjs:183–201,364–377`. | S / low: specify the return view. High confidence. | Before toggles back exactly; view-only operations add no history. A numeric scale agrees with the rendered width. |
| P1.2 | Key frames by ID, preserve focus, mark the reference and validate inputs in `site/editor.mjs:458–501`. | M / medium: reference ordering affects results. High confidence. | Removing A while previewing B keeps B. Changing a pin changes worker order, not list order. A mismatch cannot launch. |
| P1.3 | Reuse the main canvas for Stack. Adapt `site/app/index.html:22–76,85–96` and `site/style.css:97–143`. | L / medium: zoom, focus and a narrow sheet. Medium confidence on layout. | Compare two frames at a fixed field position and return to the same Develop view on desktop and phone. |
| P2 | Add a linked quality plot, region preview and measured progress only when the engine returns the necessary data. | L / high: numerical meaning and memory. Prototype first. | Each plotted point selects the exact frame, unknown metrics stay unknown, and a preview region cannot accidentally crop an export. |

### State boundaries

- **Document:** source File or generated master, ordered enabled steps, final tone, history and last successfully rendered revision. Track an unsaved master independently of the undo cursor. A saved recipe cannot recover its pixels.
- **View:** current inspector, preview mode, previous view for comparison, display mapping, zoom, pan and measurement target. Do not serialize these as image edits. Treat a pinned preview mapping as temporary unless explicitly applied.
- **Review:** stable frame IDs, selection, included IDs, reference, alignment, combination and validation results. Derive a single run specification. When alignment is active, place the reference first in the worker payload without sorting the visible list. Retain a small record of the run with its result.
- **Job:** keep the existing exclusive versus replaceable jobs and last-good rollback. Scope a response to its document and request. Closing Review must invalidate its pending preview. Do not let a late preview replace an export or a newer document. `site/worker.mjs:1–13` currently sends completion/error, not per-frame progress.
- **Export:** freeze the requested document revision, purpose, source, format and filename when the user confirms. If an edit is still rendering, wait for that revision or explain why export is unavailable. Keep numeric processing in Blood and interaction state in the browser.

### Checks before calling it done

Run `make web-test` on the implementation branch and serve the generated `build/site/` over HTTP. Exercise the DOM as well as `web/test.mjs`; that suite checks the engine, but not which source the dialog silently selects. For shared engine changes also run `make test`, `make app`, and compare a known recipe with CLI output. Do not replace the installed app for this work.

1. **Scientific output:** decode actual downloads. Compare all eight float samples to the source at float32 precision. Repeat with a bypassed step, an enabled rotation, a nonzero exposure and Before held. Compare Pipeline with the expected transformed input, not a screenshot. Verify RGB order with unequal planes.
2. **Recovery:** exercise dirty Open, sample, drop, logo, replacement, cancellation, invalid crop and corrupt input. Try a stack immediately after a slider drag. Assert the visible image, controls, recipe and undo cursor all describe the same revision. Back/refresh protection is best effort; never promise persistence.
3. **Review:** repeat A/B/C with an asymmetric shifted-star fixture like `src/sequence.blood:153–165`. Verify reference geometry, not only an identical-frame mean. Test two files, one excluded, a duplicate, mixed dimensions, all limit boundaries and a failed alignment. The result count must equal the payload count.
4. **Inspection:** use the synthetic star in `web/test.mjs:37–42`. Compare readings through screen and tone changes. Test the sky ring at an edge, then recover with a smaller radius. No overlay should appear in a downloaded file.
5. **Interaction:** check 1440 × 900, 760 × 590, 390 × 844 and phone landscape. Use keyboard only, browser zoom, a physical touch device and a screen reader. Confirm focus after removing a row, unobscured errors, and that form fields keep their own shortcuts.

### Validate the design with photographers

Give a first-time FITS user a nearly black master and ask for a picture to send and a file to continue processing tomorrow. Ask which one retains the values **before** they click. Give an experienced stacker a small set with one visibly trailed exposure, ask them to pick a different reference, then restack without losing the first result. On a phone, ask someone to place a measurement and recover from an edge error. Record wrong-source downloads, unintentional exclusions, lost edits, requests for help and where the user looked first. Any silent master conversion or lost edit blocks release. Timing and preferred panel locations need actual users; this report did not measure them.

Keep persistent projects, large sequences, calibration paths, SER and batch workflows out of this browser iteration (`tracking/web.md:15–17`). The roadmap already gives sequence quality a home in 0.4 and registration diagnostics in 0.5. Bring those into Stack when they exist. Plate solving and annotations can later extend the same viewer without adding another top-level destination (`tracking/roadmap.md:3–20`).

## 7. Evidence and limits

The illustrated edition and the Markdown handoff contain the same findings. I examined project documentation and screenshots, read Siril source and ran local Blood Moon browser checks. I loaded JS9’s public demo and stepped through Eise’s screenshot gallery. I did not run the desktop competitors, benchmark algorithms, test deployed production, or test real phones. The Astro Pixel Processor tutorial is a community illustration, checked against a developer reply. The PixInsight comparison covers the RC Astro plug-in and its support guidance, not the entire application. Screens captured in manuals can predate the code. No claims here depend on counting features or assuming these screenshots prove user preference.

Research date: 28 December 2026. Blood Moon source `eefe05265b1bf6f6b0e44dabac22cee49dcab41a`. Test images were the bundled Orion and synthetic inputs. Reduced screenshots are for design review only, not product assets. Orion credit: NASA, ESA, M. Robberto (STScI/ESA) and the Hubble Space Telescope Orion Treasury Project Team, CC BY 4.0; shown inside resized editor captures. See `README.md:122` for the image and license links. All other interfaces and imagery belong to their credited projects. The source list links to the manuals, galleries and pinned code.

## Sources

[1] https://siril.org/faq — Siril FAQ · dark exports
[2] https://originstack.site/stack-in-browser.html — OriginStack · browser workflow, setup and results
[3] https://siril.readthedocs.io/en/stable/GUI/main-interface.html — Siril · main interface
[4] https://siril.readthedocs.io/en/stable/GUI/toolbar.html — Siril · display toolbar
[5] https://siril.readthedocs.io/en/stable/Sequences.html — Siril · sequences and reference frame
[6] https://siril.readthedocs.io/en/stable/Plot.html — Siril · registration plot
[7] https://siril.readthedocs.io/en/stable/preprocessing/stacking.html — Siril · stacking and rejection
[8] https://siril.org/tutorials/tuto-manual — Siril · manual preprocessing walkthrough
[9] https://siril.org/tutorials/first-steps — Siril · script walkthrough
[10] https://siril.org/download/2026-12-17-siril-1-4-6 — Siril · 1.4.6 release
[11] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/image_display.c — Siril 1.4.6 · image_display.c
[12] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/histogram.c — Siril 1.4.6 · histogram.c
[13] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/siril_preview.c — Siril 1.4.6 · siril_preview.c
[14] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/sequence_list.c — Siril 1.4.6 · sequence_list.c
[15] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/plot.c — Siril 1.4.6 · plot.c
[16] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/stacking.c — Siril 1.4.6 · stacking.c
[17] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/src/gui/progress_and_log.c — Siril 1.4.6 · progress_and_log.c
[18] https://gitlab.com/free-astro/siril/-/blob/764ad6ef68ec52627ab503a8529f130d452ddd21/scripts/OSC_Preprocessing.ssf — Siril 1.4.6 · OSC_Preprocessing.ssf
[19] https://siril.readthedocs.io/en/latest/GUI/toolbar.html — Siril 1.5 documentation · Auto-refresh
[20] https://siril.readthedocs.io/en/stable/GUI/roi.html — Siril · region of interest
[21] https://raw.githubusercontent.com/deepskystacker/DSS/master/Help/english/userguide.htm — DeepSkyStacker · project manual and figures
[22] https://www.astropixelprocessor.com/wp-content/uploads/wpforo/attachments/2120/1521-APP-IntroTutorial.pdf — Astro Pixel Processor · illustrated tutorial, pp. 2, 6–7, 9
[23] https://www.astropixelprocessor.com/community/tutorials-workflows/seestar-s50-and-reference-picture — Astro Pixel Processor · reference selection, developer reply
[24] https://eise.app/about — Eise · six-screen gallery
[25] https://nighttime-imaging.eu/docs/develop/site/tabs/imaging.html — N.I.N.A. · Imaging, HFR and image history
[26] https://www.startools.org/modules/introduction/interface — StarTools · interface and module toolbar
[27] https://www.rc-astro.com/noisexterminator-2-ai3-user-manual-pixinsight — RC Astro · NoiseXTerminator in PixInsight
[28] https://www.rc-astro.com/faq/noisexterminator-results-look-blown-out-or-over-exposed-auto-stretch — RC Astro · why automatic stretches can mislead
[29] https://www.js9.org — JS9 · live default FITS viewer
[30] https://www.w3.org/TR/WCAG22 — W3C · WCAG 2.2
