# Paul P. Feder Observatory calibration

Matthew Craig, [Sample raw images from thermo-electrically cooled CCD](https://doi.org/10.5281/zenodo.3245296), CC BY 4.0, Paul P. Feder Observatory, Minnesota State University Moorhead. The [Astropy CCD reduction guide](https://www.astropy.org/ccd-reduction-and-photometry-guide/) uses this sample. We extracted the observations locally and prepared trimmed copies and small cutouts for testing. No camera data are included in Git.

The archive `example-thermo-electric.tar.bz2` has SHA-256 `9a09f4df58dab967d8c876c388f0c065acd0b8b55bf9e2dc50be73c30047f77b`. The 32 FITS images are dated August 23, 2018. They include two KELT-16b r-band exposures of 90 seconds, ten biases, ten 90-second darks and ten r-band flats. The Andor Aspen CG16M records IMAGETYP, EXPTIME and SET-TEMP, with no GAIN in these headers. Check sensor compatibility manually. Leave strict per-date grouping off.

## Investigate a failed flat

Use the two lights C084 and C125, biases C001/C004/C009, darks C002/C006/C007 and flats 002/008/009. The 4109 × 4096 images specify TRIMSEC `[1:4096, :]`. Trim to that rectangle first. Combine bias and flat separately with median and run `bloodmoon flats --bias=masterbias.fit masterflat.fit`. The center was 39,144, the corner ratio was 0.914 and 3,051 nonpositive samples covered x = 0 and y = 0…4095. The reducer refused the divisor. Remove one additional left column in every original by specifying `trimsec=1,0,0,0`. These margins apply only to this dataset. A camera with an active Bayer pattern may need an even margin.

## Verify the arithmetic

Use the corrected 4095 × 4096 copies and default medians with `calibrate LLBBBDDDFFF mean` in light, bias, dark, flat order. With alignment off, independently compute the median flat minus the median bias, divide by the float64 mean and round the divisor to float32. Subtract the median raw dark from each light before dividing by this map. Average the two results in float64 and round to float32. NumPy matched every one of the 16,773,120 output samples exactly. This test isolates calibration. The two lights have a measurable shift.

For a separate arithmetic check in Siril 1.4.6 set32bits, write the lights and median dark divided by 65535 as float32 and use the same normalized flat. Apply isub and idiv to both lights. Multiply **each** by 0.5 before iadd. Scaling back to input units gave maximum absolute error 0.003671 and median absolute error 0.0000322 versus Blood Moon. Reversing the average order by adding first clipped 13 bright samples with a maximum discrepancy of 5,582.51. This comparison shares the NumPy masters and does not exercise Siril's automated preprocessing.

The browser test takes a separate 512 × 512 crop at zero-based (1792,1792) in each of the eleven trimmed files and preserves the acquisition headers under anonymous file names. Both editors recognized the two lights and nine calibration frames. The WebKit download matched NumPy on all 262,144 pixels using a flat normalized over the smaller region.

## Full-resolution run

From a clean directory with the extracted originals in `raw`, prepare copies and run the complete calibrated stack. Keep the output and checkpoint outside the input folder.

```sh
mkdir trimmed
bloodmoon batch trimmed '{name}.fits' trimsec=1,0,0,0 -- raw/*.fit
bloodmoon calibrate LLBBBBBBBBBBDDDDDDDDDDFFFFFFFFFF mean result.fit \
  --checkpoint=all.bmresume --correlation trimmed/kelt* trimmed/Bias* trimmed/Dark* trimmed/Auto*
bloodmoon info result.fit
```

The 32-input calibrated correlation run took 13.53 seconds with peak RSS of 760,152,064 bytes on Apple M4 Pro in a single run, excluding the batch trim. The 4095 × 4096 mono output reopened with mean 157.5596 and estimated noise 6.1393. Repeating the checkpoint command with a fresh output name produced an identical file. This single-night CCD dataset has two science exposures and cannot stand in for a complete DSLR, narrowband or multi-night assessment.
