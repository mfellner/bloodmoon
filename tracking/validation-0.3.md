# 0.3.0 · Mac validation

Tested on Apple silicon on 2026-12-27 with Blood 0.0.25. The 0.2 workspace and 0.3 processing changes are distributed together. The installed CLI and app share a signed executable.

## Reproducible project checks

Run `make test` from the repository root. The release passed all 32 tests, type checking and lint. Run `make app` to build the release, then `codesign --verify --deep --strict build/BloodMoon.app`.

| Area | Evidence |
| --- | --- |
| Window | Native 1170 × 800 window inspected on Retina. Layout tests cover title bar clearance and toolbar visibility from 760 to 1170 points. |
| Editing | Blood scene input tests exercise exposure dragging, one history entry per gesture, wheel zoom, comparison, numeric histogram anchors, curve dragging, export and filename input. A 300 × 300 image occupies 150 × 150 points at 100% on a 2× display. |
| Replay | Tests cover failed edits, bypass, step reordering, parameter replacement, removal, history truncation, per-file undo position, redo and shared recipe output. |
| Delivery | Memory-backed desktop picker tests exercise cancellation, source protection, custom names, original samples and two batch inputs sharing a stem. Native picker behavior was simulated for these tests. |
| Display | Inspected Metal renders of Library, Light, Curves, Process and Export. Source selection tests show the temporary stretch leaves both edited and linear export paths unchanged. |

## Independent checks on the installed binary

These were separate local checks using Astropy, NumPy, Pillow, tifffile and zlib. They are outside the Blood test suite and add no runtime dependencies.

- Six FITS sample types passed round trips on representable values. The checks covered uint8, int16, uint16, int32, float32 and float64 inputs.
- Alignment tests covered translated frames in mean, median, minimum, maximum, trimmed and sigma modes, a rotated frame, and a 16-bit SER sequence with a calibration recipe.
- A 17 × 13 RGB float ramp spanning −0.125 to 1.125 round-tripped exactly through 32-bit TIFF. A multi-strip TIFF was read in both byte orders. Integer PNG and TIFF agreed with the clipped ramp within 0.000008.
- A separate 16-bit RGB PNG fixture exercised all five scanline filters and two IDAT chunks. The compact batch command produced distinct M42_01 and M42_02 outputs. JPEG quality 10 and 96 produced distinct readable images.
- Extracted ICC payloads for sRGB and Display P3 matched the system profiles in JPEG, PNG and TIFF. The GHS result for D = 2, B = 1, SP = 0 agreed with 3x / (1 + 2x) within floating-point tolerance.
- Astropy’s SkyView M13 FITS fixture opened as a 300 × 300 mono frame. Float TIFF preserved all pixel values. A tone-adjusted FITS retained the checked reference coordinates and pixels. A six-pixel aperture at (208, 88) yielded a 3.56 px moment-based FWHM. The crowded peak at (143, 104) failed the reliability check at that radius.

## Limits

The tests do not establish parity with Siril. The M13 check covers a survey image. Multi-night raw data, absolute astrometric accuracy, calibrated photometry, UI performance under large loads, every native dialog path and long-session stability remain unverified. See [the roadmap](roadmap.md) for the corresponding work.
