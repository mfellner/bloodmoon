# Path to replacing Siril

[Stable work queue](stable-1.0.md) · [Acceptance criteria and measurements](release-plan.md) · [Editor scenarios](web-ux.md) · [Current limitations](NOTES.md)

The current preview is [v0.4.12](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.12), Mac build 42. See the [evidence ledger](verification.md). The numbered milestones below describe acceptance targets. A published preview can include parts of several milestones. Unchecked items still require implementation or validation.

## 0.4 · Sessions and quality

- [x] [Pause and cancel inside flat measurement, light calibration and weighted sky noise on a 31-frame real sequence](holomon.md#pause-during-calibration-and-noise-estimation)
- [ ] Keep review responsive on 61 MP originals, reject stale previews during rapid navigation and measure actual registration waits.

- [x] [Compare median calibration on the same 62-frame H-alpha reduction](median-masters.md)

- [x] [Decode 16-bit Rice rows and compare a full-resolution H-alpha calibration across UTC midnight](lco-night.md)

- [x] [Keep the selected exposure, reference and view while rotating a phone in emulation](web-ux.md#landscape-review-and-pinch-zoom)

- [x] [Keep calibrated Bayer FITS in sensor coordinates until registration](bayer.md)

- [x] [Retry a failed worker or engine load and cancel during compilation](web-ux.md#worker-startup-and-recovery)

- [x] [Compare every quality row on 420 exposures and time keyboard review through offscreen Metal submission](holomon.md#whole-night-quality-and-review)

- [x] Folder import and portable stack lists with explicit relinking and source checks
- [x] Portable undo history and opt-in edit recovery in both editors
- [x] Match groups by FITS target, UTC date, exposure, filter and camera settings
- [x] Frame roles, master calibration and suggested references
- [x] Native review strip, fixed stretch and 4× region comparison, clickable quality comparisons in both editors
- [x] Pause and cancel native stacks between inputs and tiles, cancel browser workers
- [x] Save the untouched integrated master, develop it or return to the same selection on Mac and web
- [x] Apply quality limits across included lights and undo filtered exclusions
- [ ] 0.4.1 · Verify a full night of exposures, accessibility and device layouts
- [x] Per-master combination and MAD rejection with portable session settings
- [x] Cross-date light matching and flat sample and illumination checks
- [x] Portable sensor defect maps with Bayer and RGB repair and CSV import
- [x] Opt-in separate calibration masters for each UTC date, then integrate lights in original order
- [x] [Real CCD calibration and header checks](feder.md), TRIMSEC, detector border diagnostics and 32-file checkpoint replay
- [x] Opt-in noon UTC grouping for mixed dates spanning midnight with portable sessions and per-group master checks
- [ ] 0.4.2 · Verify a full cross-midnight acquisition with other camera-specific headers
- [x] Opt-in restartable unaligned and translation-aligned FITS reductions on Mac and CLI
- [x] [Check the original bytes at restart and before publication](release-plan.md#content-checked-restart). Reject a same-size, same-time substitution and quarantine mixed tiles.
- [x] Resume prealigned FITS calibration with role, estimator and date settings verified
- [x] Resume simultaneous FITS calibration and alignment across all alignment modes
- [x] 0.4.3 · Pause or cancel in-memory registration and [row-by-row integration](m13.md#interruptible-drizzle), including weighted, drizzle and filter composites
- [ ] Bound latency within a single large calibration group and noise estimation pass

## 0.5 · Registration and integration

- [x] Subpixel translations, rotation and uniform scale, constant target drift
- [x] Noise weighting, sky normalization, rejection maps and translation or similarity drizzle
- [x] Field correlation and [five real M13 exposures](m13.md) checked against independent shifts
- [x] Per-light star alignment CSV with match counts and inlier RMS
- [x] Centered two-coefficient lens correction and isolated sensor pixel repair in both editors and CLI
- [x] Per-light alignment residual overlays on Mac and web
- [x] Two-position [moving target tracking](moving-target.md) with local centroid refinement and recovery
- [ ] Joint field distortion estimation
- [ ] Compare residuals and SNR on dithered and rotated real fields

## 0.6 · Astronomy

- [x] Manual tangent-plane fitting and WCS readout
- [x] Reference-star color balance and catalog aperture reports with zero point and residuals
- [x] Guided automatic plate identification from 5–24 local stars with parity and ambiguity checks
- [x] [SHO, HOO and RGB composition](narrowband.md) with editable filter assignments and registered mono means
- [x] TAN catalog color calibration using local standard flux ratios and a shared inlier set
- [x] Read TAN-SIP distortion in both directions for Measure and catalog matching, including PC and CDELT
- [x] [Fit quadratic TAN-SIP](field-fit.md) from matched stars with independent check positions in both editors and CLI
- [ ] Blind plate identification and validation on a naturally distorted wide field
- [ ] Validate against independent photometric standards and real moving objects

## 0.7 · Detail

- [x] Range and star masks, approximate additive star separation and recombination
- [x] Multiscale denoising and configurable Gaussian deconvolution
- [x] Estimate a circular Gaussian PSF on isolated stars and apply it in the deconvolution recipe
- [x] Per-plane noise estimates and local sky contribution to aperture flux uncertainty
- [x] Compare [91 real stellar profiles](feder.md#check-automatic-stellar-width) against independent SciPy fits and export accepted peaks as CSV
- [x] [Measure changes in stellar flux](feder.md#check-aperture-flux) and warn about processing steps in both editors
- [ ] Validate noise models, nebula contamination and field-dependent blur on more real data

## 0.8 · Scale

- [x] Stream plain mean stacks and tile unregistered and translation-aligned FITS reductions from disk
- [x] [Rotation, scale and coverage-aware mean](m13.md#rotated-m13) in tiles with checkpoint support
- [x] [Calibrate and register in one tiled pass](m13.md#calibrated-rotation) after preparing per-group maps
- [ ] Stream output and bound retained maps for large numbers of nights
- [ ] Profile native and GPU paths and validate numerical agreement

## 0.9 · Compatibility

- [x] Batch recipes, [nine-command Siril import](../docs/command-line.md#siril-recipe-import) and reproducible Siril fixture runner
- [x] [Camera-tested](release-plan.md#dng-input-check) uncompressed 10-, 12-, 14- and 16-bit Bayer DNG strips and tiles in a primary directory or one raw SubIFD
- [x] Lossless JPEG Bayer DNG and camera linearization verified with Pentax and Blackmagic files
- [x] [Compare full-resolution Canon CR2 mosaics with LibRaw and a calibrated M17 mean with NumPy and Siril](m17.md)
- [ ] Add broader camera RAW and sequence interoperability and expand script coverage
- [x] Publish [regression corpus v1 and benchmark settings](corpus-v1.md) with provenance

## 1.0.0 · Validation

- [ ] Run DSLR color, mono narrowband and moving-object workflows side by side with Siril
- [ ] Compare SNR, FWHM, registration residuals, sky uniformity, color and photometric error
- [ ] Record wall time, peak memory, storage, crash recovery and manual interventions
- [ ] Document supported workflows and gaps, validate distribution signing, physical phones and accessibility
