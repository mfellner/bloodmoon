# Blood Moon release tracker

The goal is to complete an observing session from camera files to a scientifically useful master and a finished image. A checked box means the feature has shipped in the working tree. Evidence and limits belong in the release file.

| Release | Outcome | Status |
| --- | --- | --- |
| 0.1 | Native Blood editor, processing CLI, FITS and basic stacking | Baseline |
| [0.2](0.2-workspace.md) | A productive editing workspace and predictable exports | Included in 0.3.0, two host gestures open |
| [0.3](0.3-develop.md) | Reversible development and astronomical stretches | Implemented and tested |
| [0.3.1](0.3.1-macos.md) | Native macOS menus, About and Settings | Implemented and tested |
| [0.3.2](0.3.2-review.md) | Frame selection, stack preview and reversible adjustments | Implemented and tested |
| [0.4.0](release-plan.md) | Sessions, recovery, frame quality, calibration and integration controls | Source build and browser editor |
| [0.4.1 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.1) | Mac build 31, CLI and web release identity | [Release process](../docs/releasing.md) · [Remaining work](stable-1.0.md) |
| [0.4.2 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.2) | Build 32, reversible matching and split UTC clocks | [Evidence and next actions](verification.md) · [Holomon](holomon.md) |
| [Web](web.md) | [Browser editor](https://bloodmoonastro.com/app/) and [guide](https://bloodmoonastro.com/docs/) | Published on GitHub Pages |
| [0.4.1–1.0](roadmap.md) | Frame selection through validated Siril replacement | In progress. See [measurements and remaining checks](release-plan.md). |

[Distortion fits](field-fit.md) · [Moving targets](moving-target.md) · [Narrowband](narrowband.md) · [Real CCD calibration](feder.md) · [Repeat the scientific comparisons](corpus-v1.md) · [Mac validation report](validation-0.3.md) · [User guide](../README.md) · [Technical limits](NOTES.md)

## Web research

- [Publishing experiments](web-publishing-research.md) and [current deployment instructions](../docs/web.md)
- [Editor UX research](../plans/blood-moon-ux.md) and [illustrated edition](../plans/blood-moon-ux.html) describe the original web editor at `eefe052`. The [Blood migration](web.md#blood-editor-migration--2026-12-28) changed the floating-point export default to Pipeline.

## Release gates

- Run Blood tests, type checking and lint. Exercise the installed app and command line on Apple silicon.
- Check normal and compact window sizes, title bar clearance, keyboard navigation, cancel paths and failed operations.
- Verify exported pixel values, dimensions and metadata in an independent reader. Keep fixtures reproducible and never overwrite source data during verification.
- Record exceptions and deferred work explicitly. Avoid declaring Siril parity based on a demo image.
