# Blood Moon design system

The web editor and the Mac app share one visual vocabulary. Source of truth:

- `src/tokens.blood` — native colour, metric, type and motion constants.
- `src/kit.blood` — native buttons, segments, toggles, fields, choice rows and sections.
- `site/tokens.css` — the same semantic names as CSS custom properties.
- `site/style.css` — web component states and layout.
- `tests/tokens.py` — fails when the two token files drift or when the accent, focus and touch guardrails regress.

## Roles

| Role | Native | Web | Use |
| --- | --- | --- | --- |
| Ink | `INK` `#f3f3f5` | `--ink` | Primary text, numeric values, selected labels |
| Secondary | `SECONDARY` `#c3c5ce` | `--secondary` | Supporting labels |
| Muted | `MUTED` `#9ea0aa` | `--soft` | Hints, captions, inactive rows |
| Panel | `PANEL` `#1c1d21` | `--panel` | Inspector, history and dialogs |
| Card | `CARD` `#25262b` | `--card` | Nested surfaces and fields |
| Well | `WELL` `#0e0f12` | `--sky` | Image surround, inputs and wells |
| Edge | `EDGE` `#303136` | `--line` | Rules, borders and selected surface |
| Hover / pressed | `HOVER` / `PRESSED` | `--hover` / `--pressed` | Neutral pointer feedback |
| Accent | `CORAL` `#ff796b` | `--coral` | Consequential primary action and active workspace mark |
| Warning | `WARNING` `#ffb5a5` | `--warning` | Preview, clipping and loss warnings |
| Danger | `DANGER` `#ff707b` | `--danger` | Failed actions and errors |
| Success | `SUCCESS` `#75ddbe` | `--success` | Ready and completed states |

Keep the image neutral: coral never becomes a general data colour. Selection uses a neutral raised surface plus a short mark or check shape, so it survives colour-vision differences and monochrome displays.

## Contrast and focus

- Body and label text targets 4.5:1 on panel and well surfaces.
- Control boundaries and icons target 3:1.
- Keyboard focus is an independent white ring, not the accent colour.
- Disabled controls keep the disabled ink role and drop hover and press feedback.

## Metrics

| Token | Native | Web |
| --- | --- | --- |
| Title bar | 30 pt (AppKit owned) | — |
| Command row | 48 pt | header 68 px |
| Row | 32 pt | 32 px |
| Compact row | 28 pt | 28 px |
| Control | 32 pt | 32 px |
| Touch target | 44 pt | 44 px |
| Inspector | 318 pt | `clamp(332px, 26vw, 390px)` |
| History | 178 pt | — |
| Radius | 4 / 6 / 8 pt | 4 / 6 / 8 / 10 px |

Text uses 12 pt/px as the floor, 13 pt/px for primary labels and 16 pt/px for dialog titles. Numeric fields and readouts use the mono face and tabular numerals.

## Motion

Hover feedback is 100 ms; overlays close in 160 ms. Tooltips wait 500 ms and cap at 240 px. The image never animates. `prefers-reduced-motion` collapses transitions to near-zero duration, and coarse pointers keep 44 px targets.

## States

- **Selection:** neutral raised surface, short neutral mark, ink label; not a coral fill.
- **Primary action:** solid coral with dark ink, one per view.
- **Warnings:** tinted text and border role, never the primary accent.
- **Empty states:** title, one sentence and the next action. Web palette and shortcut sheet say “No actions match” and “No shortcuts match”.
- **Feedback:** web toasts use a polite live region and clear after four seconds; Mac keeps its status line and accessible descriptions.

## Implementation status

Shipped in 0.4.16:

- Native sliders use one label/track/value row with aligned numeric fields, visible field edges, a gradient Warmth track and local reset actions for Point curve and stretch.
- Process shows a persistent adjustment stack, live step summaries, tool counts and a searchable **Add effect…** picker; bypassed rows stay visible and dimmed.
- Measure has a clear empty state, Peak/Flux/FWHM/SNR result cards and **Export measurement CSV…** for the current star.
- Export groups common and extended formats, keeps channel segments inside the panel and gives the intent summary a card treatment.
- The zoom controls sit in one compact cluster; selection marks use the neutral role.

Shipped in 0.4.14:

- Shared native tokens and `src/kit.blood`; web `site/tokens.css` and token parity guardrail.
- Web accent, focus, selection, touch-target and reduced-motion pass.
- Mac accent, selection, control-height and shared-control pass; compact 760 × 590 layout checked.
- Web command palette (⌘K), searchable shortcut sheet (`?`), Help menu entries, tooltips, focus-photo mode and toast feedback.
- Mac command palette (⌘K) with filtering, arrow navigation, Enter to run and Escape to close.
- Design-system showcase in the web editor (Help → Design system).

Deferred from the research plan, tracked separately: resizable/detachable panels, a shared `landing/ui.blood` markup module, the full Playwright `tests/ui_audit.cjs` catalog, hover tooltips on native AppKit controls, and in-place confirmation for single-row destructive actions.
