# Path to replacing Siril

See the [delivery plan and acceptance criteria](release-plan.md) for native, CLI and browser work through 1.0.0.

## Web editor · before 0.4

Follow the [UX delivery plan](web-ux.md) for tab-local work. Protect exports and unsaved images first. Then give frame review the main viewer and make measurements accessible. Keep project storage, large sequences and quality scoring in the later milestones below.

## 0.4 · Sessions

- [ ] Persist projects, import directories, group by target, night, exposure and filter
- [ ] Classify lights, darks, flats and biases, match calibration masters
- [ ] Filmstrip and quality plots for FWHM, sky, eccentricity and star counts
- [ ] Guided calibration with rejection review, warnings and resumable jobs

## 0.5 · Registration and integration

- [ ] Robust multi-star alignment, subpixel transforms and distortion correction
- [ ] Weighted integration, normalization, rejection maps and drizzle
- [ ] Compare residuals and signal to noise on dithered and rotated data

## 0.6 · Astronomy

- [ ] Plate solving, WCS round trips, annotations and catalogs
- [ ] Photometric color calibration, aperture photometry and accuracy reports

## 0.7 · Detail

- [ ] Range and star masks, star separation and recombination
- [ ] Noise models, multiscale denoising and PSF deconvolution

## 0.8 · Scale

- [ ] Tiled out-of-core processing and disk-backed sequences
- [ ] Profile native and GPU paths, cap memory and validate numerical agreement

## 0.9 · Compatibility

- [ ] Batch automation, script migration, file interoperability and regression corpus
- [ ] Publish repeatable benchmarks with exact inputs, settings and software versions

## 1.0 · Validation

- [ ] Run DSLR color, mono narrowband and moving-object workflows side by side with Siril
- [ ] Compare SNR, FWHM, registration residuals, sky uniformity, color and photometric error
- [ ] Record wall time, peak memory, storage, crash recovery and manual interventions
- [ ] Publish supported workflows and remaining gaps with evidence before claiming parity
