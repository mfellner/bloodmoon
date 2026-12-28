# Narrowband composition validation

Use prealigned, calibrated mono exposures on the same grid. Preserve physical units and the first reference's WCS. Average each filter independently. Missing coverage contributes no weight, and a channel with no coverage at a pixel reads zero. The output has no implicit stretch, color normalization, atmospheric correction or synthetic luminance. Verify the units, exposure times and calibrations before mixing different data.

## Public field

Use [Stefan Ziegenbalg’s Northern Sky Narrowband Survey DR0.2](https://www.simg.de/nebulae3/dr0_2/index.html#hips), Orion region, equatorial HiPS order 6 tile 21439. [Hα](https://www.simg.de/nebulae3/dr0_2/halpha/Norder6/Dir20000/Npix21439.fits), [S II](https://www.simg.de/nebulae3/dr0_2/sii/Norder6/Dir20000/Npix21439.fits) and [O III](https://www.simg.de/nebulae3/dr0_2/oiii/Norder6/Dir20000/Npix21439.fits) are 512 × 512 float tiles. Credit the survey and consult its [terms and WHAM attribution](https://www.simg.de/nebulae3/dr0_2/halpha/properties). The data carry a separate CC BY-NC-SA 4.0 license. No survey images are distributed in this project.

Save the three files locally as halpha.fits, sii.fits and oiii.fits. The headers lack FILTER. Choose **No alignment** and assign filters by hand. To repeat the regression, run `make app web-test` and `NARROWBAND_DIR=/path/to/tiles SIRIL_CLI=/path/to/siril-cli node web/compare.mjs`. The test verifies file hashes and runs [Siril rgbcomp](https://siril.readthedocs.io/en/stable/processing/rgbcomp.html) on temporary copies.

## Results

Native and Wasm SHO and HOO outputs matched byte for byte. Every sample matched the expected FITS physical intensity computed in NumPy from the unscaled samples using float64 BSCALE and BZERO, then rounding once to float32. Astropy's default float32 scaling differed by one unit in the last place for some pixels. Specify `do_not_scale_image_data=True` to reproduce the double-precision reference.

Siril 1.4.6 normalized inputs during composition. Multiplying its RGB values by 65535 before comparing corresponding planes gave a maximum absolute difference of 0.015685 Rayleighs or less, and a maximum relative difference below 0.000006%. HOO uses Siril's green and blue planes mapped to H, O, O. The original filter images were already processed by the survey. This check covers composition, export and scaling. It cannot validate raw narrowband calibration, dithering or full-night integration.
