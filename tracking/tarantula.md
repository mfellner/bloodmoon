# Tarantula Nebula · BM-109

## Before accessing pixels

Measure the existing [detail and noise requirements](verification.md#decision-criteria) on independent calibrated exposures with real structured emission. Feder's [large-aperture and small-aperture changes](feder.md#check-aperture-flux) remain evidence. No claim that a single Gaussian describes every position or that an additive high-pass layer contains only stars.

Credit NASA, ESA, STScI, the [Hubble Tarantula Treasury Project](https://30dor.stsci.edu/HTTP.html), [HST program 12939](https://stdatu.stsci.edu/hlsp/http) and the [MAST archive](https://mast.stsci.edu/). Jobs 11656–11670 used [ESA's archive tables](https://hst.esac.esa.int/), without opening images. Of 226 results, keep the 72 individual `HST` level 2 WFC3/IR F160W records. Group in time order by first six characters. All 36 visits have two exposures. Use both earliest images for development. Reserve the visit nearest the median pointing among those with each center more than 210 arcsec from both development centers. The selected pair centers differ by 357.86 arcsec. The [four FLT products and query](tarantula-inputs.json) have manifest SHA-256 `cc592ce6d1c4b870e38ad3d92d899ed1b6f03170ce0ae7eefec03796743149ea`.

Keep each original read-only. Verify identity, exposure, dimensions, instrument, actual byte count, all available embedded integrity checks and finite SCI, ERR and DQ layers against Astropy. Record missing checks. Use unchanged signed SCI rates for the editor and CLI. Use the independent [pipeline ERR and DQ data](https://www.stsci.edu/files/live/sites/www/files/home/hst/documentation/_documents/wfc3/wfc3_dhb_v4.pdf) only in the verification. Do not mix the two dithers or treat correlated sky structure as independent read noise. Freeze reader, measurement code and application before opening the reserved pair.

## Measurement protocol

- Compare `noise` to an independent second-difference calculation. On the full field and each quadrant report actual pixel scatter, horizontal and vertical second differences, local ERR and differences standardized by the propagated ERR of the three contributing samples. Exclude flagged pixels from the separate sky controls. Compare regions with low and high structure. Report the dependence, including any systematic limits of an independent-noise interpretation.
- Check every `psf --csv` position against the [Feder SciPy fit](feder.md#check-automatic-stellar-width). Report accepted and failed positions, spatial distribution, field trend and local residuals. Use an 8 × 8 grid of **added** Gaussian stars. Vary FWHM linearly from 2.2 to 4.2 px across the detector and use deterministic subpixel phases. Use the nearest clean support to each cell center with 20 px edge clearance. Do not erase existing stars or structured background. Set the peak to 100 times the local median ERR and retain the original pixels separately. No independent shot noise added. This checks response to fixed signals, not source variance.
- Process the original and injected signed frames separately with `denoise=0.5`. Compare the change due to the known star, before and after the operation, at the same locations. Keep the 8 px partial-pixel aperture, 12–17 px local annulus and robust green-width fit from the [DSLR test](../tests/dslr_quality.py) on this single plane. Test absolute mean linear flux bias ≤1%, paired median width within 2% and lower residual sky RMS on the same clean, low-structure patches. Keep high-structure patches separate. Report positions and all quadrants, coverage and scatter. Preserve failed or missing fits.
- Inspect `starmask=0.5`, `range=0.5`, `stars=1` and `starless=1`. Measure background leakage on the same cells before injection and recovered aperture fraction on paired differences. Require FITS recombination within **two float32 steps on every sample**, including flagged data and negatives. An editable approximation is not a photometric star catalogue. Require unsafe deconvolution to refuse signed negatives or unusable kernels without changing an existing result. Check controls on CLI and Wasm.

These are measurements for one frozen item. Stop once its thresholds pass. If a correctness failure appears, retain the first result and add the smallest reproducible case before any repair. No extra fields or selection by outcome.

### BM-109 correctness failure

Before evaluating the field, job 11674 with the `6171965` Mac CLI wrote a 17 × 17 float32 FITS of −1 with center 10⁻⁹. `stars=1` returned 0.85837305 there and `starless=1` returned −0.85837305. Adding them yielded zero, 814,313,567 float32 steps from the original. The original itself remained intact. The existing limit is two steps. Require signed mono and RGB controls with different local color contrasts. Preserve the measured decomposition wherever it meets the limit.

Job 11677 reproduced the loss on opposite RGB contrasts. Job 11679 passed the new signed RGB control, exponent and subnormal checks and previous layer test. The CLI witness retained 4 × 10⁻⁹ in the star layer and −2.9999998 × 10⁻⁹ in the background. Reopening and adding returned 1.0000001 × 10⁻⁹, one step from the original. Require both web modules and field replay before closing anything.

## Fixed measurement details

Jobs 11672 and 11700. The two independent downloads of each development FLT matched byte for byte. Neither original supplied embedded checksums. The 17 extensions, expected sizes and all observation checks passed. [Development hashes](tarantula-development-inputs.json). Jobs 11679 and 11687 at `fc34fb2` passed all 395 native tests, relocation, zero lint and both web suites, including the signed control.

Before measuring the fields, fix these definitions for both visits. Use the nearest whole-pixel support per 8 × 8 cell with a clean 9 × 9 core, a 20 pixel edge clearance and a finite positive local error. Break distance ties in row order. This excludes flags in the injected core. Count any flags in each 37 × 37 aperture cutout. Retain all values when differencing original and injected signals. Offsets cycle through ±0.375 and ±0.125 px on both axes. FWHM increases from 2.2 at the left detector edge to 4.2 at the right. Record measured widths from both versions of each signal, including any failed fit. Use the fixed cells for every operation. Use 2,000 paired bootstrap draws with seed 109152 to describe scatter within each exposure.

For sky controls in each quadrant, take non-overlapping 16 × 16 patches with at least 75% positive-error unflagged sites. Rank by the difference between the largest and smallest of the four 8 × 8 block medians in units of local median ERR. Require at least half the sites valid in each block. The lowest and highest quarter in each quadrant are the low and high structure samples. Do not select again after denoising. Remove a least-squares plane on the identical valid subset in each patch, then report RMS of all residuals. Record leakage into the masks and detail plane on both sets. Report full-grid and local dependence without treating structured emission as random noise. Retain the complete field for all-sample recombination. Compare each CLI result with both Wasm modules. If an estimator cannot make a measurement, keep the missing result explicit.

Job 11787 used a 512 × 512 Gaussian-noise control, separate broad stars and negative input. The estimator and all 64 circular fits agreed with the independent calculations (maximum width difference 8.53 × 10⁻⁸ px). Recombination differed by at most one step. The width ratio was 0.999731 and the clean RMS ratio was 0.608432. **Denoise failed flux** at +7.068% mean bias. Retain the failure against the existing 1% limit and check both development exposures. No change to star locations or amplitude.

## Development failure and bounded correction

Job 11791 with `fc34fb2` and protocol `f1a9ca0` reproduced the planted flux failure. Denoising increased the 8 px aperture signal by 4.006% and 4.526%. Width ratios were 0.999697 and 0.998925. The sky RMS ratios were 0.98437 and 0.97513. All 153 profile fits agreed to 0.000020 px and every signed layer recombined within two steps. The additive detail layer retained only 0.094% and 0.103% median aperture flux. Keep the existing photometry warning. Report the contamination separately from recombination.

Independent clipping of signed residuals can create net signal even for an isolated star. Test one conservative replacement. Exchange opposite amounts for each pair at offsets one and two in eight directions, weighted by inverse squared distance. Limit exchanges with a Tukey biweight that vanishes at three times the expected standard deviation of a difference of independent samples (√2 times the per-plane second-difference estimate). Normalize by the full interior sum 7.5 and return missing edge weight to the central sample. Preserve the existing strength control. No tunable field coefficient. Compare to the [independent undirected-pair calculation](../tests/tarantula_diffusion.py) before validation. Keep the same 1%, 2%, sky and two-step criteria.

## Development repeat and validation lock

Job 11810 reproduced a +42.3783 count error on one synthetic plane. Jobs 11814 and 11818 fixed that test and the planted trial, and passed all 397 native tests, relocation, zero lint and the linked and unlinked suites. The synthetic flux error became −0.00239%. [Original failure](tarantula-failed.json) and [full development measurements](tarantula-development.json) include per-position results, rejected operations and limits. New mean biases −0.00203% and −0.00239%, FWHM ratios 0.99969 and 0.99899, low-structure RMS ratios 0.99842 and 0.99741. The two-scale exchange is fixed. No parameter tuning on the other visit.

Job 11818 found a byte difference on re-export of the first FITS. Job 11828 identified two negative zeros in each development image. Applying `physical = stored × 1 + 0` turns those into positive zero. Keep the unmodified signed inputs and this raw byte discrepancy. The engine already tests that exact FITS convention. Job 11830 compared every bit of both Wasm outputs with the CLI for all five operations and physical re-export, including the zero signs. It checked the only raw sign differences were negative zero becoming positive zero. The CLI and both Wasm modules rejected all unsafe operations. Every original and injected image passed the two-step criterion. Job 11833 compared all 4,112,784 denoised samples against the independent undirected calculation. Every value matched exactly.

[Validation lock](tarantula-lock.json) `b5a0b440e1009439b4d819f09e8e3a46abc5debfaa7f683123e590dd98b2b8e1`, application `44a52abbca1af1dab31eb330eb9049e002adc506`. The reserved files were absent when the lock was written. Verify both application module hashes and the CLI before acquisition and at audit. Preserve failures, including incomplete fits. No extra visit.

### Reproduce the reserved visit

Use the CLI and both Wasm modules from the lock. Build the web modules in the paths named there. Keep the four HST exposures and processing products outside the checkout. Use a fresh destination. The input reader verifies the [manifest](tarantula-inputs.json) and checks the corresponding receipt again at measurement. Compare all denoised pixels with the independent pairwise calculation and preserve the signed FITS round trip.

```sh
python3 -B tests/tarantula_lock.py check "$cli" "$cache" "$out"
python3 -B tests/tarantula.py "$cache" validation "$cache/validation.json" --fetch
cmp "$cache/validation.json" tracking/tarantula-validation-inputs.json
python3 -B tests/tarantula_detail.py "$cli" "$cache" validation "$out"
node tests/tarantula_wasm.mjs "$out" "$cli"
python3 -B tests/tarantula_lock.py audit "$cli" "$cache" "$out"
```

## BM-109 decision

The reserved pair passed all six checks on `44a52ab`. Jobs 11836 and 11895 acquired both FLTs twice, with matching [original file hashes](tarantula-validation-inputs.json). There were no embedded checksums. Job 12187 verified the lock, compared [all four denoised planes](tarantula-oracle.json) and produced the [full measurements including positions, flags, patch support and paired intervals](tarantula-validation.json). All 4,112,784 samples matched the independent exchange exactly. Stop here.

| Reserved F160W FLT | iby03cv3q | iby03cv7q |
|---|---:|---:|
| Original negatives | 173 | 91 |
| Noise estimate and independent calculation, electrons/s | 0.12235045 | 0.12507152 |
| Median unflagged pipeline error, electrons/s | 0.071315 | 0.073291 |
| Standardized second-difference scatter, x / y | 1.6534 / 1.5880 | 1.6491 / 1.5897 |
| Independent fits / reported positions | 72 / 72 | 56 / 56 |
| Median fitted width, px | 1.42107 | 1.41884 |
| Fitted x / y change across detector, px | +0.01081 / +0.01883 | −0.13593 / −0.06219 |
| Robust scatter about plane, px | 0.06662 | 0.06755 |
| Largest difference from SciPy, px | 0.00001480 | 0.00002833 |
| Measured injection pairs | 64 / 64 | 64 / 64 |
| Mean denoise flux bias at 8 px | −0.002244% | −0.001932% |
| Median width ratio | 0.998823 | 0.998416 |
| Low-structure RMS, before → after | 4.500850 → 4.500368 | 5.688781 → 5.688382 |
| High-structure RMS, before → after | 161.130611 → 161.130606 | 169.673719 → 169.673715 |
| Samples one float32 step from exact recombination, original / injected | 250 / 263 | 262 / 277 |
| Samples more than one step away | 0 | 0 |

All reported stellar centers were retained, including one and two flagged centers respectively. No reference fit reached its limit. In detector array order, the four quadrant medians were 1.415, 1.414, 1.412, 1.483 px (12, 37, 9, 14 stars) and 1.514, 1.424, 1.416, 1.403 px (7, 29, 11, 9 stars). The samples cluster in the second quadrant. There, standardized scatter reaches 2.26 and 2.30 along x. Structure contributes to the second differences. Treat the estimate as a local image statistic, unsuitable as a substitute for calibrated per-pixel uncertainty. The fitted planes describe these particular samples only.

Across the eight quadrants the paired width ratios were 0.99741–0.99997, absolute mean flux bias at most 0.00321% and low-structure RMS ratios 0.99770–0.99998. The pooled RMS reductions were only 0.01069% and 0.00701% in the lower-structure patches. Bright structure dominates even after plane removal. No claim of substantial noise suppression in these fields.

With the original sky, the fraction above half strength in the star mask rose from 0.0304% to 0.5784% and 0.0269% to 0.6380% in the high-structure patches. That includes real stars and possible nebulosity. The range mask exceeded half strength at zero low-structure sites and fewer than 0.001% of the high-structure sites. The paired median fraction of the injected 8 px signal in the stars layer was **0.0893% and 0.0769%**. The additive split provides editable detail. For photometry use the original linear pixels.

Both Wasm paths matched the CLI for all five operations, refusals and FITS reopen. Two stored negative zeros per plane became positive on physical decode as in development. All four planes retained the same number of negatives as the corresponding original. Keep both earlier failures above. These results close the field validation, with no change to the final workflow comparisons.
