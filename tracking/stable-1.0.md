# Stable 1.0 work queue

Follow the [frozen 131-item register](v1-acceptance.md) for current priorities and stable IDs. The roadmap at `950860e` fixes scope. Keep [optional work](backlog-1.1.md) separate.

Use the [release criteria](release-plan.md) to decide when to ship. Each change needs failure tests and a reproducible user path. Keep Mac, web and CLI results comparable. Record differences in units, alignment conventions and memory limits.

| Cycle | Workflow to finish | Evidence to collect |
| --- | --- | --- |
| 0.4.1 | Cull a night on keyboard and touch, keep selection and reference visible | Full session, small screen, VoiceOver and interruption checks |
| 0.4.2 | Review calibration groups, select master rejection, repair isolated sensor defects | Mixed nights, Bayer phases, flat failure, star flux and outliers |
| 0.4.3 | Continue a long stack after restart | Kill and resume at tile boundaries, reject stale inputs, compare bytes |
| 0.5 | Inspect residuals across the field and correct calibrated lens distortion | Independent offsets, warped grids, real rotation and dither |
| 0.6 | Identify a field from a local catalog and use standards for calibration | Withheld positions and flux, parity, false matches and ambiguity |
| 0.7 | Tune the PSF and masks against the measured field | Noise, flux and nebula residuals at matched resolution |
| 0.8 | Reduce the working set on calibrated and aligned sequences | Wall clock, peak memory, disk use and CPU/GPU agreement |
| 0.9 | Bring in camera and Siril data with an explicit compatibility report | Versioned public fixtures and repeatable conversion checks |
| 1.0 | Compare complete workflows from import to a reopened master | DSLR, monochrome narrowband and moving target, release signing and real device review |

## Design checks for each cycle

- Keep the selected source, reference, current result and export intent distinct throughout a session.
- Explain a risky operation at the point of use. Preserve existing work on error, include undo and bypass and show what changed.
- Use the same names in the app, guide and terminal help. Keep related tools together. Check the narrowest layout and keyboard operation before publishing.
- Collect user actions and timings alongside scientific errors. Publish comparative claims only for measured inputs and versions.

## Verified source preview · 0.4.13 build 62

[Public prerelease](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.13) from [`57da9523`](https://github.com/mfellner/bloodmoon/commit/57da952398fbdc988a51b81667ad2e71bfd0461f). [Release evidence](verification.md#published-0413-build-62) includes both CI runs, installation, public archives and live browser checks. The [210-file reverse review](independent-nights.md#build-62-release-repeat) missed the unchanged time limit. Resume the local BM-052 and BM-120 investigation with these files. Keep the public release and previous kit fixed. Follow the [frozen register](v1-acceptance.md) and continue the matched comparisons separately. No per-iteration pushes.

## Source preview · 0.4.13 build 62

**Original request.** Max requested publication of the hands-on candidate after [BM-052 recovery](web-ux.md#bm-052--resume-frame-checks). Use the [release checklist](../docs/releasing.md) for this checkpoint. Retain the [earlier local kit](local-candidate.md), the installed build for rollback and all failed evidence. No unsigned or ad-hoc binary distribution. The [frozen register](v1-acceptance.md) remains at 116/131 with 15 open, including all four final gates.

## Hands-on testing · 0.4.13 build 61

Max prioritized a [local test candidate](local-candidate.md) on 29 December 2026. Preserve the [frozen register](v1-acceptance.md) and all previous measurements. Start from the integrated `8aab96b` source. Test a separate bundle, its exact CLI and local site. Keep the installation, remote repository and production site unchanged. Prioritize issues that block safe use before returning to field work.

## Local integration · 0.4.13 build 60

This candidate adds [bounded detector reuse](m17.md#calibrated-projection-results), [Mac verification through resume](stream-output.md#mac-checks-and-recovery) and [read checks for saved CLI sessions](stream-output.md#sharing-the-first-session-read). Keep the [failed verification trial](stream-output.md#saved-session-substitutions) and the [held-out moving object evidence](apophis.md#held-out-cameras--29-december-2026). Next check a clean build and install on the available Mac, then establish independent DSLR positions. Preserve the remaining v1 gates above.

### Earlier local integration · build 59

[Builds 43–59](verification.md#local-development-phase) cover native controls, responsive reading, recoverable observing lists across all three hosts, atomic image export, detector identity, calibration matching, replay and plate geometry. These build numbers also identify development trials. Local test versions are independent of release tags. Subsequent [local checks](verification.md) cover [solved field registration](omega-centauri.md), cancellable Mac registration and reports, guarded checkpoint publication and [large FITS stacks on the web](web-ux.md#large-fits-stacks). Finish safe full-night selection, test altered files and extend field registration to joint fits and unsolved inputs. Physical input, spoken feedback and distribution checks remain open.

Local checks also include [three editor passes](editor-controls.md), [cross-midnight nights](independent-nights.md), [joint registration](joint-sequences.md), [blind solving](sky-index.md), [independent standards](standards.md) and [moving-target development](apophis.md#repeated-comparison-and-validation-lock). Keep their failure cases open. The field checks require additional targets and camera groups before release.

## Local development · build 43

[Zoom in Develop](0.2-workspace.md#zoom-in-develop) keeps the detector position under the pointer. The AppKit smoke test covers attachment, coalescing and cancellation. Physical trackpad delivery and VoiceOver remain open.

## Untagged deployment · 0.4.12 build 42

[Canon CR2 and M17](m17.md) cover full-size raw detector counts, calibrated means and a held-out split. Next register independent stars, measure photometric and color residuals and repeat the complete workflow five times.

## Prior preview · 0.4.11 build 41

The [31-frame trial](holomon.md#pause-during-calibration-and-noise-estimation) covers cancellation within calibration and noise estimation. The [mobile Cancel check](web-ux.md#keep-cancel-in-one-place) covers a ten-file stack, retry and byte-identical download. Measure the complete night, real registration and 61 MP browsing before closing the responsiveness target.

## Prior preview · 0.4.10 build 40

[Median calibration](median-masters.md) reduces the time to form bias, dark and flat masters on trimmed images. Keep end-to-end comparisons with Siril and interactive latency checks separate.

## Prior preview · 0.4.9 build 39

[NGC 1365](lco-night.md) covers a strict cross-midnight match and detector-grid calibration. The browser handles the smaller subframes. Keep registration, calibrated color, end-to-end comparison, large browser files and a second independent night open.

## Prior preview · 0.4.8 build 38

[Landscape review and pinch zoom](web-ux.md#landscape-review-and-pinch-zoom) keep the photo, selection and reference visible on short screens. Verify small targets with assistive technology and repeat on physical phones.

## Prior preview · 0.4.7 build 37

[Raw color and calibrated registration](bayer.md) use the same stored phase for CLI, app and Wasm. Validate independent fields with matched darks before closing the camera and color goals. Keep full-sequence web capacity and the [short Safari layout](web-ux.md#simulated-iphone-safari--build-34) open.

## Prior preview · 0.4.6 build 36

[Worker startup](web-ux.md#worker-startup-and-recovery) now compiles the engine asynchronously in the document and runs image work on a separate worker. Test a new tab, cancellation and both forms of failed startup. Retain the cold Safari trials, including crashes that recovered before an image appeared. Physical Safari and spoken feedback remain open.

## Prior preview · 0.4.5 build 35

[Whole-night review](holomon.md#whole-night-quality-and-review) reuses the detection statistics. The CLI comparison and both offscreen keyboard runs passed. Keep the full interaction, night, sensor and distribution requirements open.

## Prior preview · 0.4.4 build 34

[Content-checked restart](release-plan.md#content-checked-restart) applies to Mac and CLI FITS stacks. Keep older checkpoint sets private and start a fresh one. The browser continues to use relinkable sessions. Measure interaction latency on the full night before closing the responsiveness target.

## Prior preview · 0.4.3 build 33

[Web startup](web-ux.md) lets a local image or stack take priority over Orion. Review and distribution gates remain open.

## Prior preview · 0.4.2 build 32

See [verification and next steps](verification.md), [cross-midnight field check](holomon.md), [compatibility](../docs/compatibility.md) and [stable setup](../docs/stable-setup.md). The real CCD exposures have separate date and time cards. Master frames belong to another night. Strict same-night validation remains open.

## Prior preview · 0.4.1 build 31

The [release checklist](../docs/releasing.md) covers the GitHub tag, source release, installed bundle, CLI and live revision link. Treat the numbered cycles above as acceptance targets. A preview tag does not close an outstanding check. Build 31 adds visible version and revision links on all three routes. It retains the image engine from build 30.

### Scientific baseline · 0.4.0 build 30

Build 30 was installed from source with a local ad-hoc signature. Pages serves the [editor](https://bloodmoonastro.com/app/) and [guide](https://bloodmoonastro.com/docs/). Reproduce the local checks with `make mac-test web-test` and the [regression corpus](corpus-v1.md). The build 30 local run passed 144 Blood tests, type checking, lint, bundle relocation, two headless renders, worker and editor integration, and native comparisons with Siril and WebAssembly. Live checks used an isolated Mac test bundle, Chromium and WebKit phone emulation. See [FITS stacks](m13.md), [CCD calibration, stellar fits and aperture flux](feder.md), [camera mosaics and distorted coordinates](release-plan.md) and [keyboard and touch checks](web-ux.md).

### Next work in dependency order

1. **Finish session validation.** Keep a copy of the exact input manifest for a full night crossing UTC midnight. Compare exclusions, calibration groups, reference and output after cancellation, relinking and restart. Include the longest single registration and master-building time. Test pointer, keyboard, VoiceOver and a physical phone on the same culling task. Keep platform results separate.
2. **Fit distorted fields.** Start with a linear solution. Distribute independent check stars over the corners and center. Fit one additional order at a time and require lower held-out residuals. Reject a fold or unstable inverse. The reader accepts existing TAN-SIP solutions and [quadratic fitting](field-fit.md) now reserves every fourth position for validation. Next verify an accepted fit on a naturally distorted field and measure a separate sample of residuals. Blind identification needs an indexed reference set, provenance, explicit download controls, offline reuse and tests against unrelated fields.
3. **Validate star and background processing.** Compare against a calibrated standard field with actual reference magnitudes, sky gradients and nebulosity. Quantify selection bias and spatial variation in the PSF. Keep photometry on the linear branch. Approximate star layers need substantial improvement before being used as measurements.
4. **Increase sequence capacity.** Stream output into a temporary FITS file. Bound per-date correction maps and measure memory, throughput, storage, safe cancellation and restart. Compare accelerated output with the CPU on negative, saturated and high-dynamic-range samples before exposing it as an option.
5. **Expand compatibility and distribution.** Test full DSLR, independent mono filters and an observed moving object through matching Siril reductions. Record unsupported operations, time and manual interventions. Repeat the same selection and master export on Mac and web within published limits. Verify Developer ID signing, notarization and a clean download and launch on [the available Mac](../docs/stable-setup.md#clean-tests-on-one-mac). Record whether the clean environment is physical or virtual. Keep the stable tag pending until the [release criteria](release-plan.md) are met.
