# Web editor delivery plan

[Research and acceptance scenarios](../plans/blood-moon-ux.md) · [Roadmap](roadmap.md) · [Web builds](../landing/README.md)

The research examined `eefe052`. Since then `876cbb6` moved the UI into Blood and made Pipeline the default for floating-point formats. Use the scenarios in the brief, with the current source under `landing/editor/` and `landing/builder/`.

## 1 · Protect work and choose an output

- [x] Choose picture, master, input samples, screen copy or recipe before encoding. Label what gets baked in. Preserve typed names. Check all eight test samples with Before, exposure, bypass and rotation.
- [x] Guard edited documents and new stacks through Open, sample, drop, restack and navigation. Cancel must preserve the image and undo. Refuse export of an unconfirmed revision.
- [x] Restore the prior display after Before. Name preview-only modes and relative Fit zoom. Keep channel edits distinct from inspection.

Chromium downloaded a 4 × 2 FITS master while Before was active after a +0.5 EV edit. All eight float samples from −2 through 4 matched the input bytes. Tests also cover explicit screen copies, replacement cancellation, restacking confirmation, bypass and rotation.

## 2 · Review a sequence

- [x] Give Stack the full image area. Keep Develop and review independent, including zoom, pan, list position and history. Check desktop, narrow and phone layouts.
- [x] Validate files sequentially. Show the selected exposure, inclusion, reference, settings, counts and blockers. Pin by file ID. Reorder the worker payload only. Test exclusion, mismatch, reference movement, failure, retry and keyboard review.
- [x] Match display stretch between frames, give results a summary and keep a way back to review.

Chromium kept B in view after removing A, showed C as pinned and blocked a 4 × 2 mono file mixed with RGB frames. Excluding the incompatible input enabled a two-frame stack. WebKit keyboard review preserved zoom with locked stretch. The engine test checks shifted star coordinates in both reference orders.

## 3 · Inspect and refine

- [ ] Add coordinate entry and nudging, aperture and sky ring, edge guidance and measurement context. Preserve measurements across display and Light edits. Invalidate when processing changes.
- [ ] Replace crop and Bayer parameter strings with structured controls. Add a visual crop rectangle, loupe, on-demand history and adjustable phone sheet.

## Later validation and engine work

Use the 0.4 quality metrics for linked frame plots. Show progress percentages only when the worker reports completed work. Prototype bounded region previews before making expensive operations interactive. Exercise physical touch devices, screen readers and first-time photographer tasks from section 6 of the brief. Track those separately from browser emulation.
