# Blood Moon release tracker

The goal is to complete an observing session from camera files to a scientifically useful master and a finished image. The [frozen 1.0 register](v1-acceptance.md) tracks acceptance independently of the preview number. At build 62, 116 of 131 items passed. All four final checks are open. See the [three Siril comparisons](siril-v1.md), [compatibility matrix](../docs/compatibility.md) and [physical checks](../docs/stable-setup.md).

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
| [0.4.3–0.4.11](stable-1.0.md#prior-preview--0411-build-41) | Builds 33–41 | [Release history](https://github.com/mfellner/bloodmoon/releases) |
| [0.4.12](stable-1.0.md#untagged-deployment--0412-build-42) | Build 42 on main and Pages | No release tag |
| [0.4.19 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.19) | Mac build 68, window-fit layout guards and responsive sidebar clamping | [Release evidence](verification.md#published-0419-build-68) |
| [0.4.18 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.18) | Mac build 67, real Orion stack sample, sidebar panes and footer guide | [Release evidence](verification.md#published-0418-build-67) |
| [0.4.17 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.17) | Mac build 66, structured options, icon actions, compact history and Orion stack sample | [Release evidence](verification.md#published-0417-build-66) |
| [0.4.16 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.16) | Mac build 65, control grammar, process picker, measure results and export layout | [Release evidence](verification.md#published-0416-build-65) |
| [0.4.15 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.15) | Mac build 64, Blood 0.0.27 toolchain | [Release evidence](verification.md#published-0415-build-64) |
| [0.4.14 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.14) | Mac build 63, shared UI tokens, discoverability and feedback | [Release evidence](verification.md#published-0414-build-63) |
| [0.4.13 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.13) | Mac build 62, CLI and web with resumable frame checks | [Release evidence](verification.md#published-0413-build-62) · [Mixed-night limit](independent-nights.md#build-62-release-repeat) |
| [Web](web.md) | [Browser editor](https://bloodmoonastro.com/app/) and [guide](https://bloodmoonastro.com/docs/) | Published on GitHub Pages |
| [0.4.1–1.0](roadmap.md) | Frame selection through validated Siril replacement | In progress. See [measurements and remaining checks](release-plan.md). |

[Distortion fits](field-fit.md) · [Moving targets](moving-target.md) · [Narrowband](narrowband.md) · [Real CCD calibration](feder.md) · [Repeat the scientific comparisons](corpus-v1.md) · [Mac validation report](validation-0.3.md) · [User guide](../README.md) · [Technical limits](NOTES.md)

## Native iOS research

- [Feasibility, community framework snapshots and prototype handoff](ios.md)

## Web research

- [Publishing experiments](web-publishing-research.md) and [current deployment instructions](../docs/web.md)
- [Editor UX research](../plans/blood-moon-ux.md) and [illustrated edition](../plans/blood-moon-ux.html) describe the original web editor at `eefe052`. The [Blood migration](web.md#blood-editor-migration--2026-12-28) changed the floating-point export default to Pipeline. The [current editor](editor-controls.md) calls this source **Processed master**.

## Release gates

- Run Blood tests, type checking and lint. Exercise the installed app and command line on Apple silicon.
- Check normal and compact window sizes, title bar clearance, keyboard navigation, cancel paths and failed operations.
- Verify exported pixel values, dimensions and metadata in an independent reader. Keep fixtures reproducible and never overwrite source data during verification.
- Record exceptions and deferred work explicitly. Avoid declaring Siril parity based on a demo image.