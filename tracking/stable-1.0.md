# Stable 1.0 work queue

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
