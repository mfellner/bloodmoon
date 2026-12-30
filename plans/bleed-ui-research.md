# Bleed UI study · What makes it feel finished

30 December 2026 · [R44VC0RP/bleed](https://github.com/R44VC0RP/bleed) at `3f9519f` (29 December 2026, MIT) · Blood Moon baseline `57da952` · [Toolbar review](editor-toolbar-review.md) · [Earlier UX study](blood-moon-ux.md) · [Controls ledger](../tracking/editor-controls.md)

Bleed's polish is mostly system discipline rather than extra features. One token file, one component kit, one canvas-first shell, one motion and accessibility policy, and an audit tool that checks the result. Blood Moon already has good domain decisions: the eclipse, the quiet dark surround, exact numeric fields, direct measurement and clear file-safety language. The gap is that our controls are drawn ad hoc in each view and on each host, so they drift. This study records what Bleed does, what is worth taking, and a sequence for implementing it.

## Method and limits

I cloned Bleed at the commit above and read its design tokens, web stylesheet, component kit, editor views, desktop token mirror and UI audit tool. I also opened the live editor's showcase sample (`bleed.build/app?sample=showcase`) in headless Chromium to see the shell, floating tool belt, document bar and accent use in practice. I did not run a live editing session, measure frame timings or test with users. Code numbers are pinned to the commit; the live site may move ahead.

Bleed is written in the same language as Blood Moon: 294,409 lines of `.blood`, including a web editor, a native desktop editor and a shared `pkg/uikit`. That makes its source unusually relevant: we can borrow structure, not just visual impressions.

## The short version

What Bleed does that we mostly do not:

- **Measured tokens, shared by web and native.** Colour, type, spacing, row heights, radii, shadows and motion live in one named system. The desktop mirror uses the same values. Contrast ratios are written next to the colours.
- **A real component kit.** Buttons, icon buttons, fields, sliders, segmented controls, switches, tabs, histograms, dialogs, menus, toasts, tooltips and empty states have one implementation and a public API.
- **A stable stage.** The photograph sits under the panels and does not resize when a panel opens. Panels are bounded so the stage never drops below a minimum width.
- **Density with rhythm.** The inspector uses fixed section, row and field heights and a small type scale. Values are ink, not accent colour. Selection has a surface, a mark and weight, not colour alone.
- **A discoverability layer.** Tooltips show shortcuts, a command palette searches every action, a shortcut sheet is searchable, and help lives in one predictable place.
- **States are designed.** Empty states have a title, text and actions. Destructive actions arm in place. Copy buttons swap icon. Toasts pause on hover.
- **Motion and input hygiene.** Short transitions, springs for panels, no transitions while dragging, no animation on first paint, and real reduced-motion and forced-colours paths.
- **A showcase and an audit tool.** The kit can be viewed as a page, and a headless CLI captures states and checks contrast, clipping, overflow, focus, layout shifts and console hygiene.

## Findings

### 1. One measured token system, shared by both hosts

Bleed keeps its visual decisions in `web/public/css/tokens.css` (412 lines): primitive colour ramp, semantic dark and light roles, type scale, spacing, rail and panel dimensions, control heights, radii, z-index, shadows, spring durations and a `prefers-contrast: more` block. Colours carry their WCAG ratios as comments (for example `--bd-red-600` is 4.64:1 with white and 3.82:1 on the dark panel). The native desktop app mirrors the same values in `apps/desktop/bleed/tokens.blood` (488 lines). The web stylesheet then uses only tokens and a strict layer order: reset, base, shell, controls, panels, toolbelt, overlays, photo, views, motion (`app.css:11`).

Why it works: the interface looks consistent because every value has one home. Changing a state colour or a row height is one edit, and review can check the system rather than each screen.

Blood Moon today: `site/style.css` declares six root variables and then uses 59 distinct hex colours, 57 media queries and radii from 3 to 16 px, with control heights from 28 to 46 px. The four Mac UI files (`view.blood`, `chrome.blood`, `process_panel.blood`, `stack_panel.blood`) contain 28 distinct hex values, radii of 4, 5, 6 and 7, and fixed heights from 22 to 51 pt for ordinary rows and controls. The same muted text and edge colours are re-typed in several files.

Take: define semantic tokens once and use them in both hosts. Keep Blood Moon dark-only for now; the value is in semantic names, measured contrast and shared dimensions, not in adding a light theme. Decide separately whether to bundle Inter and JetBrains Mono as Bleed does (Bleed ships a metric-matched fallback so blocked fonts do not reflow). Our web UI currently depends on the system font stack, and the Mac app uses system faces; the larger win is a consistent scale, line height and tabular numerals, not a particular family.

### 2. A component kit, not a stylesheet of one-offs

Bleed's `pkg/uikit` is a public API: `kit.blood` (484 lines) has button kinds (`Primary`, `Secondary`, `Ghost`, `Danger`, `DangerArmed`, `Dev`), icon buttons that require an accessible label and reuse it as tooltip text, in-place confirmation, copy feedback, badges, keyboard chips, progress and empty states. `controls.blood` (1,231 lines) adds sections, rows, fields with label/icon/unit/mixed/scrubbing/invalid options, numeric and text fields, segmented controls, checkboxes, switches, sliders, selects, alignment grids, tabs, histogram SVG and curves SVG. `overlays.blood` (493 lines) owns popovers, dialogs, toasts, tooltips, the contextual bar and the mode switch.

Why it works: controls behave the same everywhere because they are the same function. Accessibility and states arrive with the control instead of being re-added per view.

Blood Moon today: `src/chrome.blood` has private helpers for buttons, segments, toggles, icon buttons, wells and commands. `src/process_panel.blood` and `src/stack_panel.blood` repeat `choice_row`, `tick`, `command`, `field` and `section` with small differences. `src/view.blood` defines its own `label`, `button`, `field` and `section`. On the web, `landing/builder/pages.blood` writes static markup and `landing/editor/controls.blood` renders fragments with `web.View`; styling then targets IDs and ad hoc classes. There is no shared component vocabulary between the two.

Take: promote the Mac primitives into a shared `src/kit.blood` with the existing visual behaviour as the first implementation, then move callers over without changing pixels where possible. On the web, introduce a small markup layer (for example `landing/ui.blood`) used by both the builder and the editor fragments, emitting stable classes and `data-*` state hooks. IDs can stay for commands and tests. A full rewrite to a `web.View`-rendered editor is not warranted; our functional tests are tied to the current DOM and the editor is not the problem.

### 3. A canvas-first shell with a stable stage

Bleed fixes the app to the window and lets docks sit over the canvas; the canvas keeps its position under them. The stylesheet computes covered widths (`--bd-view-l`, `--bd-view-r`) and clamps panels so the stage keeps at least 480 px. Panels can dock, float or minimise to a bar; the rail is 56 px, panels default to 240 px with a 240–500 range, and resizers have a generous hit area with a double-click reset. On narrow screens the same panels become drawers over the image with a scrim.

Why it works: opening a tool never moves the object you are judging. The eye keeps its anchor while the settings change.

Blood Moon today: `src/view.blood` computes the stage width as the window minus a 178 pt history panel and a 318 pt inspector, then re-fits the image from that width (`draw` and `stage`). At the compact 760 × 590 layout, both panels leave 264 pt for the photograph. The web editor uses a grid with a 332–390 px inspector and reflows to a 48/52 split on narrow screens. Toggling a panel can change the image scale and position.

Take: make the photo rect stable when panels toggle. Preserve centre and zoom on open/close, and only recompute fit on an explicit Fit or a window resize. Add a first-class focus mode that hides both side panels, and let the inspector be resized with a double-click reset. Detachable or floating panels stay later: the earlier toolbar review deliberately postponed them, and on a 760 pt workspace they would cover the image.

### 4. Inspector rhythm and field grammar

Bleed's inspector is built from fixed metrics: 40 px section headers, 32 px rows, 48 px field rows, 24 px controls with 32 px large controls, 33 px tab row, 9/11/13/15 px type, labels above fields, units inside or beside the field, tabular numbers and right-aligned values. Sections can fold, and an empty section offers one add action. The inspector switches with a fixed tab strip; the content scrolls beneath it.

Why it works: dense scientific controls stay scannable because the eye learns where labels, values and actions sit. Small type is deliberate and paired with strong contrast and compact rows.

Blood Moon today: the Mac inspector uses 27 pt buttons, 29 pt fields, 30 pt rows, 34 pt tab wells, 28 pt value rows and 24 pt slider tracks, with section labels at 12 pt and some hints at 11 pt. Widths are hard-coded (318 pt inspector, 278 pt sliders, 258 pt histogram). The web inspector mixes 13 px labels, 12 px values, 28–30 px controls and 44 px touch overrides, with different margins per section. Both are readable, but nothing enforces the rhythm.

Take: adopt a small fixed rhythm and apply it through the kit: 32 pt desktop rows, 28–32 pt controls with separate hit areas, 44 px touch targets, 12/13 pt body and label sizes, tabular numerals, and a standard field row with label, control, unit and reset affordance. Do not copy Bleed's 9 px labels or 24 px controls: they are tuned for a pointer on a dense design canvas and would hurt numeric reading and accessibility here.

### 5. One accent, and selection has a shape

Bleed reserves its red for primary actions and active states. Selected rows use a tinted surface plus a raised thumb and bold label; text values stay in ink; destructive controls sit in amber at rest and arm in place; component and danger roles have their own colours. Peer cursor colours explicitly exclude red so nobody looks like the user's own selection. Focus is a separate ring.

Why it works: a screen with many controls still has one obvious next action. State is not carried by colour alone, so it survives colour-vision differences and monochrome displays.

Blood Moon today: coral is used for the active primary button, the selected segment underline, numeric readouts in Measure, the current history row, warnings, toggles, the selected frame row, channel labels and the ready banner. On the web, `dd` values, slider fills, selected buttons and the selected workspace all draw on the same accent. This was the main finding of the toolbar review, and the code still shows the same pressure.

Take: finish the accent pass already agreed in `tracking/editor-controls.md`. Coral fills only the consequential primary action and the active workspace mark. Selected segments get a neutral lifted surface and a short underline or mark. Values and status read as ink or muted text; warnings get their own tinted surface and text role. Audit every `CORAL` reference in the Mac sources and every hard-coded red in `site/style.css` against that rule.

### 6. Discoverability: tooltips, command palette, shortcut sheet

Bleed treats keyboard and pointer users as one audience. Tooltips wait 500 ms, switch instantly when moving within a group (300 ms window, `update.blood:78`, `4234`), choose a side by zone (tool belt and top bar above, rail and left panel to the right, inspector to the left), cap at 240 px and include the shortcut. Icon buttons take a required accessible label that doubles as the tooltip. A command palette (`view_overlays.blood:3877`) is 480 × 380, opens from the bottom centre, groups actions, shows shortcuts and has a real empty state; the hot row follows pointer movement only, so typing is not hijacked. A shortcut sheet (`view_overlays.blood:4008`) is searchable and lays out groups in columns. Help is one predictable entry point.

Why it works: every command is reachable by name, and the interface teaches its shortcuts without a manual.

Blood Moon today: the Mac icon buttons have accessible titles, but there is no hover tooltip layer. The web uses native `title` attributes on a few controls. Help contains Guide and Mac app. There is no command palette and no shortcut sheet; shortcuts are documented in the guide and spread through `v.key` handlers in `src/view.blood` and `landing/editor/*.blood`.

Take: build one shortcut and command catalog in Blood, then use it for the Mac menu titles, web Help, the shortcut sheet and a command palette on both hosts. Add a web tooltip layer with the same timing and placement rules; keep native accessible descriptions on Mac. Start with the commands people already use (open, export, fit, 1:1, preview stretch, original, compare, undo/redo, workspace switch, stack review, process tools), not every future action.

### 7. Empty, destructive and transient states are components

Bleed has `empty_state(title, text, large, actions)` with a 292 px measure and balanced text; `confirm_btn` arms in place and moves focus to Cancel; `copy_btn` swaps copy for check; toasts have a four-second life, a progress line, pause on hover and an optional action. Destructive buttons are visually distinct from primary actions.

Why it works: the awkward moments — nothing selected, about to delete, copy succeeded — are the ones users remember. Designing them once removes inconsistency.

Blood Moon today: the Stack empty state is already strong. Export and replace have confirmation, and file-safety language is careful. But confirmations differ by view, recovery and error text is often a long inline label, and there is no transient feedback for copy, save or queue actions.

Take: add empty, error and confirm patterns to the kit and use them for Clear list, Remove, Replace, recovery and failed stack paths. Use an in-place confirm for single destructive row actions and keep the dialog for multi-file consequences. Add one live-region toast for copy, save and queued feedback, with a sticky option for failures.

### 8. Motion and input hygiene

Bleed's motion is small and specified: 100 ms hover out, 160 ms close, spring-like 367/441/588 ms for panels, `@starting-style` for popovers and dialogs, `data-dragging` to disable transitions during direct manipulation, `data-booting` to suppress animation on first paint. Reduced motion keeps opacity only and preserves the tooltip delay; forced-colours has its own rules.

Why it works: motion explains where a thing came from without making a scientific tool feel slow, and drag interactions stay exact.

Blood Moon today: motion is almost absent. The web has one `prefers-reduced-motion` rule that disables all transitions; there is no forced-colours path except a checkbox override, and no explicit dragging state. The Mac app relies on native controls for most of this.

Take: add a short motion spec to the tokens (hover, press, panel, toast, tooltip delay), disable transitions while dragging, and test reduced motion and forced colours as part of the UI audit. Keep motion optional and subtle; the image itself never animates.

### 9. Accessibility lives on the real control

Bleed puts focus and semantics on the actual input, paints the visual inside a decorative layer, and gives the icon button a real label. It hides the IME input while drawing text on canvas, sizes hit targets separately from artwork, and its desktop `describe_choice` uses selectable buttons rather than radio roles because the AppKit adapter maps radio buttons to groups.

Blood Moon already does much of this well: `hit_target`, `describe_choice`, separate decorative drawing, 44 px touch targets and browser tests for focus, obstruction and clipped controls. The lesson is to keep this discipline when the kit is extracted, and to extend it: selection should carry a shape as well as a colour, custom controls need a forced-colours path, and contrast should be checked by a tool rather than by eye.

### 10. A showcase and an automated audit

Bleed ships a component showcase and a dependency-free audit CLI (`tools/ui-audit`, 10 files; `run.ts` 1,518 lines, `inject.ts` 1,686 lines). It captures a catalog of named states across themes and viewports, snapshots layout, measures CLS, and lints the visible DOM for horizontal overflow, clipped text, WCAG contrast, broken icons, focus rings and console or WASM errors. It can compare captures and report which elements shifted.

Blood Moon already has strong functional browser checks: `tests/editor_controls.cjs` asserts clipping, obstruction, touch sizes and text sizes; `editor_zoom.cjs` checks 200% zoom; `export_sources.cjs` decodes exports; `tests/access.sh` checks the Mac accessibility tree. What is missing is a visual and layout guardrail that runs across states.

Take: add a smaller audit script for the web editor with a fixed state list (Develop Light, Curves, Process, Measure, Stack empty, Stack frames, Export, Help, zoom menu, command palette, shortcut sheet, error, 200% zoom) and viewports (1280 × 800, 760 × 590, 390 × 844, 320 × 568, 844 × 390). Check contrast, overflow, clipped text, touch targets, focus visibility, duplicate IDs, broken icons, console errors and layout shift when switching tabs or panels. Keep screenshots out of the site. On Mac, use the existing offscreen renders at 1170 × 800 and 760 × 590 plus `tests/access.sh`.

## What not to copy

- **9 px labels and 11 px body text.** Too small for scientific values and our audience. Keep 12 pt as the floor and 13 pt for primary labels.
- **24 px desktop controls as the default.** Use our 28–32 pt controls with separate hit areas, and 44 px on touch.
- **The four modes, 83 tools, large fixed tool belt and collaboration chrome.** They serve a design tool. Our workflow is narrower and should stay calm.
- **Bleed's red ramp and obsidian neutrals.** Keep the eclipse, coral and photo-neutral surfaces.
- **Floating panels everywhere.** Useful on a large display, harmful at 760 pt. Keep the earlier decision to leave detachable panels for later.
- **Rendering all editor text on canvas.** That is a rewrite with little gain for us. Borrow the component and state architecture, not the rendering model.
- **Exact layout numbers.** Our 318 pt inspector and 178 pt history panel are domain choices. Standardise the rhythm, not the dimensions.
- **An always-visible contextual bar.** Only show it when there is something to act on, and never let it take keyboard focus.

## Implementation plans

Five shippable slices. Complete them in order; the audit start can run alongside the web pass. Each slice leaves the scientific paths and existing tests intact.

### Phase 1 · Tokens and shared Mac kit

Goal: one source of truth for visual decisions on Mac, and a kit that other views import.

1. Add `src/tokens.blood` with semantic colours (ink, muted, panel, well, edge, coral, coral-tint, warning, danger, focus, histogram channels), metrics (titlebar 30, command row 48, row 32, compact row 28, control 32, control-small 28, touch 44, radii, spacing), type sizes and motion durations. Keep the existing values in this first pass so the screen does not change.
2. Add `src/kit.blood` by promoting the private helpers in `src/chrome.blood`: command buttons with kinds, icon button, segment, toggle, choice row, field, section, rule, well, histogram/curves helpers. Keep thin wrappers in the old files during migration.
3. Replace duplicated literals and helper copies in `src/view.blood`, `src/chrome.blood`, `src/process_panel.blood` and `src/stack_panel.blood`.
4. Add `site/tokens.css` with the same semantic names and values, loaded before `site/style.css`. Add a small test (`tests/tokens.py` or a Blood test) that fails if the two token files diverge. Add `site/tokens.css` to the copy list in `web/build.sh` and link it in `landing/builder/pages.blood`.
5. Document the rules in `docs/design-system.md`: roles, contrast table, type and spacing scale, focus and selection rules, motion limits.

Tests: `blood test`, `make test`, `make app`, compare offscreen Mac renders at 1170 × 800 and 760 × 590; token parity test. Exit: no palette, radius or row-height literals outside the token file and kit; the visual result is unchanged apart from deliberate normalisation.

### Phase 2 · Web editor design system

Goal: the web editor uses the same component vocabulary and stops relying on one-off ID rules.

1. Restructure `site/style.css` into tokens, base, shell, controls, panels, overlays and motion sections (or split `ui.css` and `editor.css`). Replace hard-coded hex, radii, control heights and font sizes with tokens. Remove redundant media-query overrides where a component rule can express the compact state.
2. Define the core components in CSS with a state matrix: primary/secondary/ghost/danger button, icon button, segmented control, checkbox, switch, numeric field, slider, select, tabs, section, panel, empty state, dialog, popover, toast, tooltip. Use `aria-*` and `data-*` hooks, not IDs, for state.
3. Add `landing/ui.blood` with matching `web.View` markup helpers and include it from both `landing/builder` and `landing/editor` (copy it in `landing/build.sh` like the shared editor modules). Convert `landing/editor/controls.blood` and the dynamic lists in `review.blood`/`process.blood` first; keep IDs for commands and tests.
4. Apply the accent rule from the toolbar review across CSS and markup: coral for the primary action and active workspace mark; neutral raised surface plus mark for selection; ink values; tinted warning text; independent focus ring.
5. Fix the inspector and shell rhythm: fixed tab strip, scrolling body, consistent section spacing, field rows, tabular numerals, stable photo rect when tabs or panels change.
6. Add a design-system state on the app route (`?design=1`, not linked from the UI) that renders the kit in its states for screenshots. Avoid adding a fourth published route.
7. Update the Help menu to hold Guide and Mac app plus a Keyboard shortcuts entry (implemented in Phase 4).

Tests: all existing browser checks; new screenshots at the standard viewports; contrast and overflow checks from Phase 5a. Exit: switching tabs or opening panels does not move or rescale the photo; all controls meet the size and contrast rules; the visual diff is reviewed on loopback.

### Phase 3 · Mac parity and shell behaviour

Goal: the Mac editor uses the kit, keeps the photo anchored, and exposes the same help.

1. Move `view.blood`, `process_panel.blood` and `stack_panel.blood` onto `src/kit.blood`. Standardise button, field, segment, toggle and section metrics. Keep the 30 pt title bar reservation and the 48 pt command row.
2. Keep the stage stable when the history panel or inspector toggles: preserve image centre and zoom, recompute fit only on Fit or window resize. Add a Focus photo / Hide panels command.
3. Make the inspector and history panel resizable with a generous hit area and double-click reset; persist the width with the existing preferences mechanism if one is available.
4. Add hover help if the AppKit adapter exposes it; otherwise keep rich accessible descriptions and add a Help menu with Guide, Mac app and Keyboard shortcuts. Wire the command palette and shortcut sheet from Phase 4 into the same catalog.
5. Check compact 760 × 590 behaviour and the full-screen/night views after the kit swap.

Tests: `make mac-test`, `tests/access.sh`, offscreen renders at both sizes, and a keyboard pass over the command row, tabs, inspector and dialogs. Exit: Mac and web share the same control metrics and state language; no panel toggle changes the image scale.

### Phase 4 · Discoverability and feedback

Goal: every action is findable and the interface teaches its shortcuts.

1. Create one command catalog (id, title, group, keywords, shortcut, handler) in shared Blood code. Use it to build the Mac menu labels, the web Help entries, the shortcut sheet and the command palette.
2. Add a command palette on both hosts (Cmd/Ctrl+K). Grouped rows, shortcut chips, recent commands, empty state, pointer hot-row only on movement. Exclude destructive commands unless the target is already confirmed.
3. Add a searchable shortcut sheet (Help → Keyboard shortcuts, `?` on web) with group headers and keyboard chips.
4. Add the web tooltip layer with `data-tip`/`data-kbd`, 500 ms delay, 300 ms group instant switch, side-by-zone placement and a 240 px cap. Remove duplicate native `title` attributes where the layer is used.
5. Add in-place confirm for single-row destructive actions, a copy-to-check pattern where values are copied, and one toast system with live-region announcements, a four-second life and pause on hover.
6. Add the motion spec (hover 100 ms, close 160 ms, panel spring, toast life) and the reduced-motion and forced-colours paths.

Tests: keyboard navigation for palette and sheet; focus restoration; tooltip timing and suppression after row removal; toast announcements; existing export and stack tests. Exit: every command in the catalog is reachable by palette and every shortcut is listed once.

### Phase 5 · Guardrails (start alongside Phase 2)

Goal: visual quality is checked by tools, not memory.

1. Add `tests/ui_audit.cjs` using the existing Playwright harness. Catalog states and viewports as above. For each capture, assert: no horizontal overflow, no clipped or obstructed controls, text contrast at least 4.5:1 (3:1 for large text), control boundaries at least 3:1, touch targets 44 px, desktop controls 28–32 pt, focus ring visible on keyboard focus, no duplicate IDs, no broken icons, no console errors, and no unexpected layout shift when switching tabs or panels. Write JSON and screenshots to `BLOODMOON_CAPTURES` (never to `build/site`).
2. Add the design-system state to the capture catalog so components are reviewed together.
3. On Mac, extend `tests/access.sh` for new controls and keep offscreen renders at 1170 × 800 and 760 × 590 in the Mac check.
4. Add a `make ui-test` target (browser required) and document it in `landing/README.md`. Keep `make web-test` fast and headless-safe.
5. Record only verified behaviour in `tracking/editor-controls.md`; keep physical-device and human checks separate, as that ledger requires. No remote action is part of these passes.

### Recommended sequence

1. Tokens + shared Mac kit — enabler; normalises drift.
2. Web design system + accent and layout pass — highest visible impact; controls and panels become consistent.
3. UI audit script + design-system state — protects slice 2 and later work.
4. Command palette, shortcuts, tooltips, feedback — makes tools findable.
5. Mac shell, resizable panels, focus mode, parity — brings the native app to the same system.

Each slice is a work unit, not a time box. Finish and verify one before starting the next; the audit script may start alongside the web pass.

## Acceptance criteria for the work

- Text contrast at least 4.5:1; control boundaries at least 3:1; focus ring independent of selection and accent.
- Touch targets at least 44 px; desktop controls 28–32 pt with hit areas separate from artwork.
- Coral reserved for the primary action and the active workspace mark; selection carries surface, mark and weight; values are ink.
- Opening or closing a panel does not rescale or recentre the photograph.
- No clipped or obstructed controls at 1280 × 800, 760 × 590, 390 × 844, 320 × 568 or 844 × 390; 200% zoom still works.
- Reduced-motion and forced-colours paths exist; dragging does not animate.
- All existing scientific, export, stack and CLI tests pass unchanged; output bytes and recipes do not change.
- Physical-device, VoiceOver and task-time evidence stays separate from automated checks.

## Implementation status · 0.4.14 build 63

Implemented and verified locally:

- Phase 1: `src/tokens.blood`, `src/kit.blood`, `site/tokens.css`, token parity guardrail and `docs/design-system.md`. Existing duplicated helpers and literals were moved into the kit and tokens.
- Phase 2: web accent, focus, selection, control-height and touch-target pass; `site/style.css` now consumes shared tokens and has a smaller raw-colour surface.
- Phase 3: Mac kit adoption, shared control metrics, compact 760 × 590 checks, View → Actions… and the command palette.
- Phase 4: web and Mac command palettes (⌘K), searchable shortcut sheet (`?`), Help menu entries, web tooltips, focus-photo mode and toast feedback.
- Phase 5: `tests/tokens.py` guards token parity, independent focus, accent restraint, touch targets, reduced motion and empty states. The design-system showcase is available from Help.

Deferred and kept open for a later pass: resizable or detachable panels, a shared `landing/ui.blood` markup module, the full Playwright `tests/ui_audit.cjs` catalog, native hover tooltips, and in-place confirmation for single-row destructive actions. The existing functional suites remain the regression gate.

## Open decisions

- Bundle Inter Variable and JetBrains Mono on the web (with a metric-matched fallback), or keep the system stack? Consistency across Windows and Linux is the trade for a larger download.
- Does the pinned AppKit adapter expose hover for custom tooltips, or should Mac rely on accessible descriptions and the shortcut sheet?
- Is `?design=1` on the app route acceptable as the internal showcase, or should it live in the docs route?
- Should panel widths persist in preferences, or reset on launch for a predictable 760 pt layout?
- How much of the command catalog should be shared between Mac menus and the web palette in the first pass?
