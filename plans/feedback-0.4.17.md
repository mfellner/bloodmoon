# Control feedback pass · 0.4.17

Source: seven screenshots from the 0.4.16 web editor, reviewed with the live controls. The Mac control pass stays intact; this pass closes the web editor gaps and adds matching Sharpen options to the shared engine and Mac editor.

## Catalog

1. **Sharpen has no options.** The tool adds only `sharpen`; the engine always uses a fixed 3×3 unsharp mask. The web and Mac editors have no amount or radius control.
2. **Text overflow in the Process editor.** In the tool row the select and Update button share space equally. The Update label crowds and clips at narrow widths.
3. **Broken tab indicator.** The active-tab mark is an absolutely positioned `::after` on a `<button>`. In the reported browser it renders below the tab well as a detached coral pill. The selected pill already carries the state.
4. **ASCII arrows and x.** Process step actions use `↑`, `↓`, `×`; Measure nudges use `←`, `↑`, `↓`, `→`; Review discard and dialog close buttons use `×`. These are text glyphs, not icon buttons.
5. **Rudimentary option fields.** Wavelets, Sharpen, Denoise, Star brightness and other scalar tools expose one raw comma-separated text input. Options are not labeled, ranged or discoverable.
6. **History panel is noisy and cramped.** History mixes the state list with Save/Restore/Auto-save/Recover/Erase, long explanatory paragraphs and stacked buttons with no spacing. There is no compact undo/redo pair inside the history panel.
7. **Measure panel is wordy.** Context and flux warnings are concatenated into one long coral line; a dense paragraph sits above the coordinates; arrow buttons are ASCII; the status hint repeats caveats.
8. **Sample button clips.** The footer row puts a long “Open Orion sample” button next to a guide link without wrapping or a minimum layout.
9. **No sample stack.** The only sample is one JPEG. Stack has no frames to demo, and its empty state offers only the generic Add frames instruction.

## Work units

1. Extend `filter` to accept `sharpen=amount,radius` (default behavior unchanged), validate bounds, and add engine tests.
2. Add structured option schemas for Sharpen, Wavelets, Denoise, Stars only, Reduce stars, Star mask, Range mask, Star brightness, Deconvolution, Lens distortion, Bin, Multiply, Offset and thresholds in the web Process panel. Render labeled sliders with numeric inputs, units and live canonical recipe values; keep raw text for coordinate/map tools that genuinely need lists.
3. Add matching structured Sharpen and Wavelet fields in the Mac Process step editor, with labels, units and explicit Update; keep recipe strings canonical.
4. Replace ASCII action glyphs with shared SVG icon buttons (move up, move down, remove, edit, nudge arrows, discard, close) with accessible labels and tooltips.
5. Fix Process tool row layout so the select shrinks and Update stays fully visible; fix Measure/Review/Dialog icon spacing.
6. Remove the detached tab indicator rule; rely on the selected neutral pill and add a clear focus ring.
7. Redesign History as a compact panel: Undo/Redo icon row, state list, then a secondary Save & recovery disclosure with a two-column action grid and short copy.
8. Trim Measure copy: short context line, separate short flux warning, concise instruction line, detailed help inside a disclosure; replace nudges with icons.
9. Rebuild the sample area with full-width sample buttons that wrap; add a four-frame Orion sample stack asset set and a loader that opens it in Stack. Add the action to the palette and Stack empty state.
10. Update docs, web tests, Mac tests, release metadata and verification; run full gates and publish 0.4.17.

## Status · 0.4.17 build 66

Implemented all ten work units. The engine validates `sharpen=amount,radius` with defaults unchanged. Web Process exposes labeled range and numeric controls for Sharpen, Wavelets, Denoise, Stars only, Reduce stars, Star mask, Range mask, Star brightness, Deconvolution, Lens distortion, Bin, Multiply, Offset and thresholds; the Mac step editor has labeled fields for the same parameter families. Step actions, Measure nudges, Review discard and dialog close use SVG icon buttons. History is compact with Undo/Redo and a Save & recovery disclosure. Measure copy is shortened. The four-frame Orion stack loads from the editor footer, empty Stack state and Actions palette. Local checks passed; release evidence is recorded in [tracking/verification.md](../tracking/verification.md#published-0417-build-66).
