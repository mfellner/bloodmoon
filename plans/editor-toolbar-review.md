# Blood Moon editor review · Toolbars and language

29 December 2026 · Mac and web · Baseline `4f67773`, local v0.4.13 · [Earlier workflow study](blood-moon-ux.md) · [Roadmap](../tracking/roadmap.md)

An observer zooming into a faint star should be able to tell **which exposure is visible, how it is being displayed and what will be saved** without opening a panel. The Orion image and the quiet dark surround already work. The controls compete for attention. Start by making a selected workspace, a preview toggle and a command look different from one another.

## Start here · Implementation handoff

1. **First local change — Develop on Mac and web.** Separate workspace selection, inspector tabs, toggle state and commands. Make the current preview explicit close to the image. Keep Before and zoom discoverable at small widths. Distinguish the Light adjustment from a preview stretch. Demonstrate the result with matching Orion captures at default and compact sizes before spreading the treatment.
2. **Second — Stack.** Remove duplicate entry points within a view, stabilize the navigation controls, correct the Space hint, separate inclusion from reference and keep the running action in reach. Use the same control styles as Develop.
3. **Third — Inspector, export and recovery.** Apply the vocabulary below to tooltips, menus, help, accessible names and tests. Put the actual pixel source and clipping risk beside the final action. Validate the busy, failure, cancellation and result states as carefully as the idle view.

These changes belong in the local development cycle. Preserve the scientific algorithms, file formats, shortcuts, saved sessions and the meaning of existing export choices. Leave toolbar customization, detachable panels and new editing modes for later. The order above is a recommendation. Record what actually lands in the verification ledger.

## What I inspected

I used the existing `build/verify68` checkout at the baseline above. I rendered Mac Develop and Stack with the built executable at 1170 × 800 points, and opened its generated site over loopback in Chromium at 1280 × 800 and WebKit at 390 × 844, 320 × 568 and 844 × 390 CSS pixels. I inspected the Orion sample and a stack of two named copies, measured web button boxes and fonts, and read the view and event code. The Mac renders omit the menu bar. Compact Mac findings below come from layout conditions. Browser dimensions simulate phones. Physical touch, VoiceOver and user task times still need testing. Competitor observations use published manuals and interface illustrations, with no claim of hands-on testing or measured preference.

| Observation | Consequence for an observer | Change to test |
|---|---|---|
| Mac Develop gives Develop, Export, Light, RGB and Fit the same solid coral fill. Undo and Redo look available in the initial render. | A destination, an output command and three different selections all ask for the same attention. | Reserve a filled accent for the next consequential command. Give selected segments a neutral lifted surface and a visible mark. Derive disabled history actions from actual availability. |
| Mac Stack shows both Add frames… and Add… for the same picker. Space Include appears even on an included frame. The previous and next chevrons disappear at opposite ends. | It is easy to look for two import policies, accidentally exclude a light or lose the pointer position while blinking frames. | Keep one Add frames… in the header, preserve folder import separately, show the next Space action, and reserve both arrow slots at all times. |
| Mac hides Before at stage width ≤530 pt and night mode at ≤480 pt. Pair does not say what it pairs. | Opening a panel can make comparison appear unavailable. | Keep a named Compare control with the active choice visible. Offer Original, Split view and Side by side. Keep B available. Give secondary view commands a named overflow path. |
| On the web the Fit button becomes a multiplier relative to fit. At 320 px, 1:1 moves out of the cluster, beside the caption. At 390 px, Screen stretch wraps in 10 px text. | The reset action changes its name. Actual size looks like metadata. Large touch targets alone do not ensure readability. | Keep Fit a verb with a stable location. Separate the zoom readout. Put all scale actions together in a compact Zoom menu if space runs out. |
| At 320 × 568 Stack the footer showed “Auto stre…”. The two-copy preview was only about 87 px square. In landscape the side controls already protect image height. | A key display state is lost while the observer tries to compare faint objects. | Keep the landscape rails. Move persistent display state into the image caption and use the footer for work progress. Make the existing photo expansion control easy to find. |
| Web Develop has Guide and Mac app in the command row. Stack leaves Open and Export disabled alongside Add frames and Stack. | Permanent links compete for space with commands for the current task. | Put help and installation in a predictable Help menu, preserving destination and credits. Reuse the import slot for Add frames in Stack. Never imply Export will save the selected exposure if it targets a prior result. |

### Why these patterns fit

| Primary reference unless noted | What the interface does | Decision for Blood Moon |
|---|---|---|
| [Siril 1.4.6 toolbar](https://siril.readthedocs.io/en/stable/GUI/toolbar.html) · [illustration](https://siril.readthedocs.io/en/stable/_images/toolbar.png) | The display selector names the active mapping. A visually distinct cluster puts minus, plus, fit and actual size together. Visualization has its own scientific caveat. | Put the current mapping beside the photograph. Retain the zoom cluster. Use words for less familiar astronomical symbols. |
| [Siril frame selector](https://siril.readthedocs.io/en/stable/Sequences.html#frame-selector) | The sequence stays active while you inspect a row, change inclusion or choose a registration reference. | Give preview, inclusion and reference independent indicators. A highlighted row must never silently become the reference. |
| [PixInsight dark calibration tutorial](https://pixinsight.com/doc/docs/DC_tutorial/DC_tutorial.pdf#page=20) · [independent STF explainer](https://pixinsight.com.ar/en/video/pixinsight-stf-screen-transfer-function-86.html) | A screen transfer makes faint structure visible before processing. Two apparently bright views can still contain linear samples. | Show “Preview stretch” persistently when active. Explain the export implication in the output panel. Avoid the acronym STF in the primary interface. |
| [StarTools interface](https://www.startools.org/modules/introduction/interface) | Toolbars follow the current module. The illustrated main view keeps file identity and magnification in predictable positions. Local previews reduce the cost of experiments. | Change the task-specific actions in place. Keep filename, magnification and progress stable when switching inspectors. Avoid covering the stars with floating actions. |
| [Lightroom Classic workspace](https://helpx.adobe.com/lightroom-classic/desktop/workspace/workspace-basics.html) | Library views change the available toolbar actions. Compare exposes operations on the compared pair. Users can narrow the set of visible tools. | Show frame decisions in Stack and comparison in Develop. Begin with two well-chosen defaults before offering a layout editor. |
| [Capture One controls](https://support.captureone.com/hc/en-us/articles/360002491618-Customizing-user-interface) · [Before/After](https://support.captureone.com/hc/en-us/articles/360002617817-Brushing-in-adjustments-on-layers) | Tools can occupy fixed and scrolling areas. One comparison tool offers full and split presentation. | Keep the inspector switcher fixed and let settings scroll beneath it. Give comparisons one parent and a direct shortcut for the common case. |
| [Affinity desktop interface](https://www.affinity.studio/help/workspace-interface/) | The active Studio determines the tool set. The context toolbar exposes options for the tool in use. | Keep workspace navigation separate from tool options. In Measure, give a point-picking instruction where the comparison hint normally lives. |
| [Photoshop contextual task bar](https://helpx.adobe.com/photoshop/desktop/get-started/learn-the-basics/boost-workflows-with-the-contextual-task-bar.html) | The selection determines likely next actions close to the work. | After a failed alignment, offer Review frame next to the named failure. Anchor it outside the image so it cannot hide a guide star. |
| [darktable 5.6 darkroom](https://docs.darktable.org/usermanual/5.6/en/darkroom/darkroom-view-layout/) | Image overlays, proofing and guides share a dedicated area near the viewer. Processing modules and snapshot comparison have distinct homes. | Group clipping, stretch and viewing aids near the preview. Keep operations that change saved samples in the inspector. Provide visible alternatives to secondary clicks on touch. |

The most useful combination is Siril’s explicit display state, Capture One’s comparison hierarchy and StarTools’ stable image identity. A large icon palette, a floating suggestion bar and a permanent installation link would each cost space in a 760-point workspace. Retain Blood Moon’s eclipse, dark surround, exact numeric fields and direct access to measurements.

## Layout contract

The diagrams describe groups. The exact x positions can follow the existing Mac and web layouts. A vertical line marks a boundary between tasks. Keep the current number of rows.

~~~text
Mac · Develop
☾ Blood Moon  Open…     Library   Stack   Develop                 Undo  Redo   Export…
History   Original  Compare ▾       Preview stretch   View ▾  Inspector  │ Light  Curves  Process  Measure
                          photograph                                   │ histogram and settings
M42 · Orion Nebula    Edited                         Fit   −   45%   +   1:1
Ready                                                Mean 0.2329    σ 0.1649    32-bit float

Stack · while inspecting an excluded light
☾ Blood Moon  Add frames…      Library   Stack   Develop
Frames                  │  17 of 42 · Excluded · M42-017.fit           │ Frames  Quality  Setup
Include all  Exclude all│  ‹ Previous      Include      Next ›          │ Frame type    Light
                        │                  photograph                  │ Reference     M42-006.fit
                        │  Preview stretch   Lock stretch               │ 35 of 42 lights included
                        │                                              │ Stack 35 lights
~~~

**Mac.** Reserve AppKit’s top 30 pt, preserve the transparent moon and keep the 48 pt command row. Use a single segmented workspace group. Keep history and inspector switches attached to their respective edges. A compact Compare menu can absorb Original, but the active state must still be legible. The wide view may keep a direct Original toggle. Don’t imply that opening a menu applies an edit. Preserve Library on Mac and the existing two workspaces on web.

**Web.** Use the same labels and families with the existing header, canvas toolbar and caption. Keep the web-only comparison a single Original toggle until other modes exist. At narrow widths collapse secondary controls by measured available space. For example, a 320 px row can fit Undo 44, Redo 44, Original 64, Stretch 68 and Zoom 68 with 4 px gaps and 8 px outer insets. Keep “Preview only” in the caption whenever stretched. Open Zoom to expose Fit, −, current scale, + and 1:1. Keep the camera position through a resize. Preserve direct buttons where space permits. Never hide Cancel behind a menu. Always test long names and large zoom values.

**Inspector.** Use a fixed tab row and one scrolling settings area. Separate groups with spacing and thin rules. Align labels left, tabular values right, and units consistently beside values. Keep values directly editable. Keep the RGB histogram lines meaningful without giving every slider and value the same accent as the action button. Label whether the histogram describes a preview or measured samples. Check that the actual computation agrees with the label.

**Visual rules to prototype.** Use the existing near-black image well `#0e0f12`, panel `#1c1d21`, selected segment `#303136`, label `#f3f3f5`, secondary text `#9ea0aa` and coral `#ff796b`. Use dark type on coral. Keep the existing wordmark face, system UI for controls, and tabular digits for scientific data. Start at 13 pt/px for primary control text and 12 for secondary text. Measure actual host metrics. Use 16-point optical icons, consistent line weight, 4 units between related controls, 12–16 between groups, 28–32 high desktop targets and 44 CSS px touch targets. Group related segments in a single enclosing surface. Give quiet commands an obvious hover and pressed state. Mark selection with a check, underline or indicator as well as color. Use an independent high-contrast focus ring. Keep night mode and the actual image colors intact.

## Words that match the operation

| Existing wording | Proposed visible wording | Behavior or supporting text |
|---|---|---|
| Before / Split / Pair | Original / Split view / Side by side | B toggles the original comparison. Label both sides with their real render state. Web restores the previous view. Mac uses the original tune for comparison, so avoid promising raw sensor values. |
| Screen stretch | Preview stretch | “Reveals faint detail for viewing. Your edits stay unchanged.” Show “Preview only” while on. In Stack distinguish automatic from locked stretch. |
| Auto in Light / Reset | Auto tone / Reset tone | A tone adjustment is undoable. Keep web’s existing “Use stretch as edit” and “Return to my edits” branches when appropriate. |
| 100% / 1:1 | 1:1 | Describe one source pixel per backing pixel on Mac and per CSS pixel on web. A multiplier relative to fit must include “× fit”. Never convert that multiplier directly to a percent of actual size. |
| All / None / Clear list | Include all / Exclude all / Clear list | Separate removing rows from excluding them. State that files stay on disk. Keep destructive actions away from frequent review actions. |
| Space Include | Space to exclude / Space to include | Derive the verb from the current row. While busy or blocked, explain why the action is unavailable. |
| Stars › | Metric · Stars › | This cycles Stars, Sky, FWHM and Eccentricity and clears the cutoff field. Name the next metric in help and warn if the field is populated. Reserve ▾ for a real chooser. |
| More image / More tools / Split view | Expand photo / Expand tools / Restore layout | The normal portrait split is 48/52 in the base phone rule and can be 38/62 in Stack. The third action restores the default proportions. |
| Pipeline / Screen / Original / Edited | Processed master / Preview stretch / Input samples / Edited image | Keep internal values stable. Add “Before Light”, “Includes display stretch” only when true, “Before processing” or “Includes Light” as appropriate. For Screen with stretch off, explain the actual fallback. |
| Share / Print / Archive | Share preset / Print preset / Archive preset | A group heading “Presets” also works. Picking a preset changes settings. Only the final Export or Save command writes output. |

Use sentence case for custom controls and platform conventions in native menus. Use an ellipsis for a command requiring another choice. Use a disclosure mark for a menu. Keep scientific terms such as FITS, FWHM, RGB and Asinh and provide units and help. For ambiguous failures, give the object, consequence and recovery, for example “Couldn’t align M42-017.fit. Review the reference stars.” Offer Review frame. Never promise that a file was preserved unless the failure path guarantees it.

## State and verification checklist

- [ ] **Develop.** Start with Orion. Check empty undo history, apply Auto tone, undo and redo. Toggle preview stretch, Original and B. On Mac also test split drag, side by side, JPEG proof and night mode. Check actual pixels, the active label and history after each transition. A viewing operation must leave edits untouched.
- [ ] **Zoom.** Compare Fit and 1:1 on a known image, a smaller-than-window image and a high-DPI screen. Check panel collapse, compact overflow, return from Measure, browser rotation and focus restoration. Keep the same star centered where bounds allow.
- [ ] **Stack.** Load three distinct frames. Select an excluded frame with a different reference. Verify navigation at both ends, Space twice, filter, lock, reference changes and a long filename. Check the included count against the actual job, including calibration roles. Preserve input and reference on failure. Exercise pause where supported, cancel, retry and master ready.
- [ ] **Export.** From a stretched preview export input, processed, edited and explicit screen choices where supported. Independently read a signed float fixture containing values below 0 and above 1. Verify channel order, clipping warnings, metadata, cancellation and collision safety. A wording change must never remap an existing source.
- [ ] **Access.** Check keyboard-only navigation, focus visibility, Escape and focus return, accessible action names, selected or pressed state and meaningful disabled states. Protect arrow keys inside fields and during frame review. Use native buttons with normal Tab order or implement the full [WAI toolbar pattern](https://www.w3.org/WAI/ARIA/apg/patterns/toolbar/) with one tab stop and directional movement. Never add a toolbar role alone. Check [WCAG 2.2](https://www.w3.org/TR/WCAG22/) 1.4.3, 1.4.11, 2.4.7, 2.4.11, 2.5.3 and 2.5.8. Aim for 4.5:1 normal text, 3:1 essential control boundaries and 44 px touch targets. WCAG AA minimum target size is 24 CSS px with exceptions. The larger touch goal is a product choice.
- [ ] **Evidence.** Capture matched Mac 1170 × 800 and 760 × 590, desktop Chromium and phone WebKit 320 × 568, 390 × 844, 844 × 390 and 568 × 272. Compare available image area, missing controls, clipping, overlap and action counts. Check 200% browser zoom, keyboard and screen-reader labels. Keep binaries and captures out of Git. Record actual test results, open physical-device checks and the baseline commit.
- [ ] **Human check.** Ask photographers unfamiliar with the redesign to identify the reference, exclude a frame, inspect a star at 1:1 and save a float master while preview stretch is active. Alternate the old and new builds. Record first wrong click, time, help requests and actual exported range. Treat any mistaken scientific export or reference change as a release issue. This is a proposed study.

### Code map for the implementation

- [Mac controls, stage and delivery](../src/view.blood) · [comparison state and picker](../src/studio.blood) · [frame review](../src/stack_panel.blood) · [metric cycle](../src/stack_review.blood) · [filmstrip](../src/filmstrip.blood). Split the generic active boolean into appearance and semantic state. Prefer the existing accessible hit-target helpers where applicable. Keep hit regions, names and keyboard routes in sync.
- [Web layout](../landing/builder/pages.blood) · [styles](../site/style.css) · [view state](../landing/editor/jobs.blood) · [commands](../landing/editor/controls.blood) · [zoom](../landing/editor/viewport.blood) · [sheet cycle](../landing/editor/main.blood). Keep stable IDs where possible. Work in the builder and editor sources. HTML is generated.
- Extend [native layout tests](../src/editor_tests.blood), [review tests](../src/review_tests.blood) and [browser checks](../tests/landscape.cjs). Replace brittle copy assertions with equivalent behavior and accessible-name checks when labels change. Use the pinned Blood skill and repository test commands. Keep the current local-first workflow.
