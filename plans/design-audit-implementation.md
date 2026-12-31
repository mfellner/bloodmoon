# Design audit implementation plan

Source audit: `mobbin-controls/site/index.html` plus the live Pixelmator Pro inspection
(0.4.15 build 64). Scope: improve the existing Blood Moon control UI/UX; keep the
scientific pipeline, CLI recipes and export bytes compatible unless a change is
explicitly covered by a test.

## Workstream 1 — Control grammar

1. **Slider rows.** Replace the two-line label/value + track rows in Light, Curves,
   Measure and Export with one row: label, track, numeric field. Keep the existing
   semantic names (`Exposure`, `range`, `digits`) and keep keyboard arrows, Home and
   double-click revert. Give the numeric field a visible border, hover and focus
   affordance, tabular mono digits and a stable width.
2. **Units.** Keep units in the label (`Exposure (EV)`, `Radius (px)`) and in the
   accessible value. Show percent in the accessible slider description.
3. **Section reset.** Add local reset actions for Point curve and Generalized
   hyperbolic stretch; keep the existing global tone reset. Add a bottom inset so
   the last slider is never hidden by the status bar.
4. **Accent budget.** Selected segments, checked boxes and toggle checks use a neutral
   raised surface or neutral mark. Coral remains for the primary action and active
   workflow CTA.
5. **Gradient tracks.** Warmth uses a blue-to-orange track; numeric values stay ink.

## Workstream 2 — Process effect stack

1. Always show an `Adjustments` stack with an `Add effect…` entry, including the empty
   state.
2. Give each applied tool a persistent row: enable/bypass, name, live summary,
   disclosure chevron. Bypassed rows stay in place and dim; stored values remain
   reachable.
3. Add an inline effect picker with a search field, grouped results and an Add action.
   Selecting a tool applies it and closes the picker.
4. Show tool counts in group headers and keep the recipe Load/Save actions separate
   from adding one effect.
5. Keep the existing recipe order, bypass and parameter update semantics.

## Workstream 3 — Measure output

1. Keep the four input/identify actions, but separate them from results.
2. Add a compact result surface when a star is selected: Peak, Flux, FWHM and SNR
   metric cards plus the existing detailed readings.
3. Add `Export measurement CSV…` for the current star with a guarded save dialog and
   an atomic text write.
4. Show a clear empty state before a star is picked.

## Workstream 4 — Export layout

1. Fix the Channels/summary collision: fixed intent block, scrollable options with
   bottom inset, explicit channel segment widths.
2. Group common formats first and put the extended formats behind a clearly labelled
   second row; keep format and bit depth labels together.
3. Add a card treatment to the intent summary and keep Cancel/Close and Export actions
   fixed at the bottom.
4. Preserve signed RGB intent, metadata and preview fallback behavior.

## Workstream 5 — Zoom and chrome

1. Put Fit, minus, percentage, plus and 1:1 into one compact zoom cluster in the
   caption row; preserve all keys and wheel/pinch behavior.
2. Keep the canvas-first layout, one inspector at a time, and the existing workspace
   segment. No new floating toolbars.

## Workstream 6 — Reference patterns not copied

- Do not add Pixelmator's layer stack, style presets or ML naming. Blood Moon is a
  linear astro pipeline; borrow the effect-row and section grammar only.
- Keep the Library entry screen, histogram, curve graph and scientific precision.
- Keep the export intent language and source protection.

## Verification

- Add/adjust editor tests for one-row slider input, local resets, process picker and
  bypass persistence, measurement CSV, export format grouping and zoom cluster.
- Run `blood test`, `make test`, `make mac-test` and `make web-test`.
- Render 1170 × 800 and 760 × 590 screenshots and inspect Light, Curves, Process,
  Measure, Export and Stack.
- Update version/build metadata and release docs for the next checkpoint.

## Status · 0.4.16 build 65

All eight workstreams above are implemented on the Mac control surface. Added tests cover local curve/stretch reset, the Process picker and bypass persistence, the Measure result surface and CSV export, export format/channel bounds and the zoom cluster paths. Offscreen renders verified Light, Curves, Process, Measure, Export and Stack at both window sizes; Light and Export were inspected for alignment, clipping and summary separation. Web editor controls remain unchanged in this pass.
