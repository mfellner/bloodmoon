# Path to replacing Siril

[Stable work queue](stable-1.0.md) · [Acceptance criteria and measurements](release-plan.md) · [Editor scenarios](web-ux.md) · [Current limitations](NOTES.md)

[v0.4.13](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.13) is the latest verified source preview, Mac build 62. Build 42 reached main and Pages without a release tag. See [publication and test evidence](verification.md#published-0413-build-62) and the [frozen register](v1-acceptance.md). At publication, 116 of 131 requirements had passed and all four final validation gates remained open. The numbered milestones below describe acceptance targets. A published preview can include parts of several milestones. Unchecked items still require implementation or validation.

## 0.4 · Sessions and quality

- [x] [Interrupt obsolete FITS reads, pause without losing results and bound peak ranking](lco-night.md#interrupt-a-superseded-frame--29-december-2026). Local checks on compressed and plain FITS, a whole observing night and dense synthetic fields.
- [x] [Review the actual row behind an incompatible calibration group and retry without changing the pin](night-selection.md#diagnose-a-strict-group--29-december-2026)
- [x] [Verify Develop, Stack and export controls locally on both hosts](editor-controls.md). Physical interaction and spoken accessibility remain separate checks.

- [x] [Reject equal-size crops from different sensor positions before calibration](detector-window.md)
- [x] [Preserve the detector footprint of a separately integrated master through reuse](detector-window.md#reuse-a-saved-dark)

- [x] [Reopen a saved detector position and locked stretch after reverse relinking](holomon.md#reopen-the-same-star-in-a-saved-night)
- [x] [Reject changed session exposures with the same length and timestamp](holomon.md#verify-every-exposure-when-reopening)
- [x] [Verify and reduce a saved list from the command line using explicitly supplied originals](holomon.md#replay-a-mac-or-web-session-in-the-cli)
- [x] [Keep one complete image when concurrent exports share a new name](release-plan.md#concurrent-image-exports)
- [x] [Cancel Mac alignment reports and test replacement conflicts, low space and interruption on three disk images](release-plan.md#alignment-reports-and-storage)
- [x] [Refuse checkpoint collisions and late quarantine on local disk images](night-selection.md#checkpoint-changes-during-a-run)
- [ ] Verify physical removable media, network filesystems and power-loss recovery, including interrupted checkpoint writes.

- [x] [Pause and cancel inside flat measurement, light calibration and weighted sky noise on a 31-frame real sequence](holomon.md#pause-during-calibration-and-noise-estimation)
- [x] [Keep keyboard review responsive and reject late results on eight 61 MP lights](lco-night.md#background-reading-on-the-mac)
- [x] [Pause and cancel 61 MP registration on Mac, retry immediately and compare the FITS with the CLI](lco-night.md#cancel-during-registration)
- [x] [Reject all incompatible V flats on a second real night and validate a dark-only master across midnight](tenerife.md#ls-her-v-results)
- [x] [Measure full-night foreground review and registration on the real worker queues](holomon.md#foreground-results--29-december-2026) in both offscreen Mac sizes.
- [ ] Repeat with human input through the physical display, VoiceOver and trackpad.

- [x] [Compare median calibration on the same 62-frame H-alpha reduction](median-masters.md)

- [x] [Test an AppKit file drop with a private pasteboard](0.2-workspace.md#files-from-finder)
- [ ] Check physical Finder drags and the accessible alternative in both native window sizes.
- [ ] [Validate pointer zoom and AppKit magnification on a physical trackpad](0.2-workspace.md#zoom-in-develop)

- [x] [Decode 16-bit Rice rows and compare a full-resolution H-alpha calibration across UTC midnight](lco-night.md)

- [x] [Reopen and reduce 420-file and cross-midnight FITS sessions locally in the browser](web-ux.md#large-fits-stacks)
- [x] [Refuse changed input between review and browser integration, including later tile reads](web-ux.md#check-the-reviewed-files-again)
- [x] [Process aligned browser stacks within tested memory limits, with reports, cancel and retry](web-ux.md#large-aligned-nights)
- [x] [Recognize a half turn on Holomon and review a failed light before retry](web-ux.md#review-a-failed-light).
- [x] [Report calibrated geometry and compare every registered mean sample to an external calculation](web-ux.md#calibrated-geometry).
- [x] [Reuse reference stars between lights and compare 348 common lights against Siril on the development night](holomon.md#matched-registration-across-a-meridian-flip)
- [x] [Reduce masked RMS and corner p95 on the development night without accepting the ambiguous light](holomon.md#profile-refinement-on-the-development-night)
- [ ] Verify astrometric accuracy, corner residuals and image quality on an independent meridian flip. [WASP-11](holomon.md#two-reserved-nights--29-december-2026) lacked measurement coverage and has two unresolved fits.
- [x] [Keep one light duration without changing calibration roles or earlier exclusions](holomon.md#filter-lights-by-duration)
- [x] [Keep the selected exposure, reference and view while rotating a phone in emulation](web-ux.md#landscape-review-and-pinch-zoom)

- [x] [Recover a 16th DSLR light when the brightest stars change and reject a repeated field](m17.md#when-different-stars-stand-out)
- [x] [Check additive ISO pairs in role-based calibration and recover the same selection in both editors](m17.md#checking-the-actual-additive-pairs)
- [x] [Retain ISO through separately saved raw masters and reject incompatible direct edits](m17.md#reopening-separate-masters)
- [x] Verify DSLR positions on stars excluded from matching and run the [separate night](m17.md#prospective-independent-dslr-night) against Siril.
- [x] [Keep calibrated Bayer FITS in sensor coordinates until registration](bayer.md)

- [x] [Retry a failed worker or engine load and cancel during compilation](web-ux.md#worker-startup-and-recovery)

- [x] [Compare every quality row on 420 exposures and time keyboard review through offscreen Metal submission](holomon.md#whole-night-quality-and-review)

- [x] Folder import and portable stack lists with explicit relinking and source checks
- [x] Portable undo history and opt-in edit recovery in both editors
- [x] Match groups by FITS target, UTC date, exposure, filter and camera settings
- [x] [Report missing calibration roles after matching](night-selection.md)
- [x] [Limit timed calibration groups to dates with matching lights](night-selection.md#matching-more-than-one-night)
- [x] [Recover completed calibrated tiles before rebuilding masters](night-selection.md#recovery-after-interruption)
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
- [x] [Decode 32-bit Rice camera sums, use the actual read count for bias and recover a 72-file development run](independent-nights.md)
- [x] 0.4.2 · [Verify the complete cross-midnight Sutherland acquisition and camera-specific headers](independent-nights.md#sutherland-complete-night--29-december-2026)
- [x] [Check the second M83 acquisition](independent-nights.md#m83-full-cross-midnight-run) for multi-filter compatibility, controls after noon UTC and missing dark exposures. B, V and rp passed detector checks. Reject H-Alpha with no 600 s dark.
- [x] Check registered quality, large-camera browser processing and matched Siril timing on an independent night with a complete narrowband calibration set.
- [x] Opt-in restartable unaligned and translation-aligned FITS reductions on Mac and CLI
- [x] [Check the original bytes at restart and before publication](release-plan.md#content-checked-restart). Reject a same-size, same-time substitution and quarantine mixed tiles.
- [x] Resume prealigned FITS calibration with role, estimator and date settings verified
- [x] Resume simultaneous FITS calibration and alignment across all alignment modes
- [x] 0.4.3 · Pause or cancel in-memory registration and [row-by-row integration](m13.md#interruptible-drizzle), including weighted, drizzle and filter composites
- [x] [Bound latency for a large detector, deep calibration groups and sky estimation](large-calibration.md) and [repeat on the complete Sutherland night](independent-nights.md#sutherland-complete-night--29-december-2026)

## 0.5 · Registration and integration

- [x] Subpixel translations, rotation and uniform scale, constant target drift
- [x] Noise weighting, sky normalization, rejection maps and translation or similarity drizzle
- [x] Field correlation and [five real M13 exposures](m13.md) checked against independent shifts
- [x] Per-light star alignment CSV with match counts and inlier RMS
- [x] Centered two-coefficient lens correction and isolated sensor pixel repair in both editors and CLI
- [x] Per-light alignment residual overlays on Mac and web
- [x] [Keep reference sky coordinates in registered FITS and 2× drizzle](sky-geometry.md#registered-masters)
- [x] Two-position [moving target tracking](moving-target.md) with local centroid refinement and recovery
- [x] [Estimate relative field distortion on solved images and compare disjoint check stars](omega-centauri.md#relative-field-registration)
- [x] [Measure pairwise field distortion on unsolved exposures in the CLI](unsolved-fields.md)
- [x] [Apply unsolved maps in both editors and verify calibrated stacks, sessions and failure recovery](unsolved-fields.md#local-87--apply-the-map)
- [x] [Check the revised sampler on six reserved pairs](tucanae.md#reserved-47-tucanae-results) against fixed aperture, width and sky SNR limits
- [ ] Resolve two affine ties and the development corner regression. Preserve the [independent measurements](tucanae.md#reserved-47-tucanae-results)
- [x] [Diagnose joint maps across overlapping lights and identify disconnected groups in the CLI](joint-sequences.md)
- [x] Resolve the two [joint dither corner failures on development data](joint-sequences.md#local-95--measured-development-result) against both affine references
- [x] Keep [60-light Mean and Noise weighted](joint-sequences.md#local-96--reusing-a-star-index) responsive and measure memory growth
- [x] [Keep deep Median, Sigma clipping, Trimmed mean, Maximum and Rejection responsive with exact resumed output](joint-sequences.md#local-98--deep-combination-and-interruption) on 60 repeated lights in both Mac sizes and retry in both browser engines
- [x] [Apply joint maps to stacks, sessions, calibration and restart on Mac, CLI and web](joint-sequences.md#local-94--integration-gate-before-implementation)
- [ ] [Validate joint field distortion on new independent sequences, including unsolved inputs](joint-sequences.md)
- [x] [Compare residuals and sky-only SNR on dithered and rotated real fields](omega-centauri.md#held-out-mean-stacks)
- [x] [Compare core width and flux to an independently registered external master](omega-centauri.md#comparison-with-siril-and-an-independently-resampled-reference)
- [x] Reduce the measured width gap without loss of SNR or aperture flux

## 0.6 · Astronomy

- [x] [Keep supported celestial coordinates on crops, trims and detector turns](sky-geometry.md)

- [x] Manual tangent-plane fitting and WCS readout
- [x] Reference-star color balance and catalog aperture reports with zero point and residuals
- [x] Guided automatic plate identification from 5–24 local stars with parity and ambiguity checks
- [x] [SHO, HOO and RGB composition](narrowband.md) with editable filter assignments and registered mono means
- [x] TAN catalog color calibration using local standard flux ratios and a shared inlier set
- [x] Read TAN-SIP distortion in both directions for Measure and catalog matching, including PC and CDELT
- [x] [Fit quadratic TAN-SIP](field-fit.md) from matched stars with independent check positions in both editors and CLI
- [x] [Test full-precision field fits against separate catalog stars on real distorted exposures](omega-centauri.md)
- [ ] [Blind plate identification and validation on a naturally distorted wide field](sky-index.md). One archive discrepancy and overlapping detector edges remain open
- [x] [Use the original science, mask and uncertainty planes together for catalogue photometry](standards.md#development-measurements-and-reproduction) and preserve the separate open edit
- [ ] Validate against [independent photometric standards](standards.md#gates) and real moving objects. The [three held-out Apophis cameras](apophis.md#matched-held-out-reductions) passed the displacement and sampling checks in Blood Moon. The embedded integrity failures, small detector motion and single night keep this open.

## 0.7 · Detail

- [x] Range and star masks, approximate additive star separation and recombination
- [x] Multiscale denoising and configurable Gaussian deconvolution
- [x] Estimate a circular Gaussian PSF on isolated stars and apply it in the deconvolution recipe
- [x] Per-plane noise estimates and local sky contribution to aperture flux uncertainty
- [x] Compare [91 real stellar profiles](feder.md#check-automatic-stellar-width) against independent SciPy fits and export accepted peaks as CSV
- [x] [Measure changes in stellar flux](feder.md#check-aperture-flux) and warn about processing steps in both editors
- [x] Validate noise models, nebula contamination and field-dependent blur on more real data

## 0.8 · Scale

- [x] Stream plain mean stacks and tile unregistered and translation-aligned FITS reductions from disk
- [x] [Rotation, scale and coverage-aware mean](m13.md#rotated-m13) in tiles with checkpoint support
- [x] [Calibrate and register in one tiled pass](m13.md#calibrated-rotation) after preparing per-group maps
- [x] [Tile Noise weighted, reuse completed tiles and keep the selected sky reference](weighted-nights.md) on a single calibrated night
- [x] [Interrupt large detector reads, deep median and clipped groups and long weighted tiles](large-calibration.md) with byte-identical restart
- [x] [Stream CLI tiled FITS output, verify staged bytes and guard replacement](stream-output.md)
- [x] [Refuse an input changed during a direct tiled CLI reduction](stream-output.md#input-changes-during-direct-cli-output)
- [x] [Bound retained corrections across ten nights](many-nights.md) for aligned and noise-weighted FITS
- [x] [Inspect restored FITS headers and statistics using regional reads](inspection.md)
- [x] [Reuse bounded correction ranges in calibrated projection](m17.md#calibrated-projection-results) and [verify saved session tiles while checking the list](stream-output.md#sharing-the-first-session-read)
- [ ] Measure interactive output memory across larger nights, reduce repeated Rice decompression and test slower storage
- [x] Profile native and GPU paths and validate numerical agreement

## 0.9 · Compatibility

- [x] Batch recipes, [nine-command Siril import](../docs/command-line.md#siril-recipe-import) and reproducible Siril fixture runner
- [x] [Camera-tested](release-plan.md#dng-input-check) uncompressed 10-, 12-, 14- and 16-bit Bayer DNG strips and tiles in a primary directory or one raw SubIFD
- [x] Lossless JPEG Bayer DNG and camera linearization verified with Pentax and Blackmagic files
- [x] [Compare full-resolution Canon CR2 mosaics with LibRaw and a calibrated M17 mean with NumPy and Siril](m17.md)
- [x] Add broader camera RAW and sequence interoperability and expand script coverage
- [x] Publish [regression corpus v1 and benchmark settings](corpus-v1.md) with provenance

## 1.0.0 · Validation

- [ ] Run DSLR color, mono narrowband and moving-object workflows side by side with Siril
- [ ] Compare SNR, FWHM, registration residuals, sky uniformity, color and photometric error
- [ ] Record wall time, peak memory, storage, crash recovery and manual interventions
- [ ] Document supported workflows and gaps, validate distribution signing, physical phones and accessibility
