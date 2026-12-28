# Checking a distortion fit

[Editor and CLI instructions](../docs/command-line.md#fit-field-distortion) · [Feder observations](feder.md) · [Release criteria](release-plan.md)

Use a quadratic TAN-SIP fit when independent positions justify the extra terms. A linear TAN solution and a quadratic polynomial are fitted to the same three quarters of the supplied stars. The first position sets the tangent point. The quadratic model uses a normalized detector grid and QR least squares. The polynomial root gives CRPIX, the local Jacobian gives CD and inverse CD transforms curvature to SIP coefficients. The correction Jacobian must have Frobenius norm below 0.5 at all four corners. Its entries are affine in position, so this bounds the norm over the rectangle.

The output includes BMSTARS for the fit count, BMRMS for its angular RMS in arcseconds, BMLRMS for the linear check RMS and BMVRMS for the quadratic check RMS, both in pixels. Every fourth row is reserved for these checks. Use another set of independent stars for final accuracy estimates. The check stars have already influenced model selection. No image resampling or blind matching occurs.

## Synthetic recovery

An external Astropy model used a 640 × 480 detector, CRPIX (319, 243), CRVAL (359.99°, 46.6°) and CD rows (−0.00032, 0.00021) and (0.00021, 0.00032). The coefficients of x², xy and y² were (2e−5, −1e−5, 3e−6) and (−8e−6, 1e−5, −3e−5). NumPy seed 20261228 produced 32 positions with the anchor at the reference pixel. At 500 separate positions the largest discrepancy was 1.4e−9 pixels with ideal input. With independent Gaussian noise of 0.03 pixels per coordinate, check RMS decreased from 0.945 to 0.059 pixels. A new set of 500 positions had median error 0.013 and maximum 0.0492 pixels.

Chromium and WebKit exported solutions that agreed with the CLI within 1e−6 pixel. The image data were identical to the input. Replacing the fourth X coordinate with a nine-pixel error in Chromium left the successful fit intact through undo, redo and export. Run `blood test -k "quadratic field"` for a smaller deterministic fixture and rejection checks.

## Independent catalog checks

The [Feder Observatory](feder.md) KELT-16b C084 and C125 exposures retain an existing approximate solution. Use the original detector geometry for these checks. Use the [ESA Gaia Archive](https://gea.esac.esa.int/archive/) with this ADQL query.

```sql
SELECT TOP 10000 source_id,ra,dec,pmra,pmdec,phot_g_mean_mag,phot_rp_mean_mag
FROM gaiadr3.gaia_source
WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',314.26,31.66,0.5))
AND phot_g_mean_mag BETWEEN 10 AND 16
```

Of 3,790 results, consider rows with finite values, applying 2.64 years of linear proper motion from J2016.0 with the cosine correction for RA. This approximation omits parallax and atmospheric effects. Project to the original grid in Astropy. Order by increasing G. Skip sources within 30 pixels of a border or 25 pixels of another catalog source. Fit a circular Gaussian and constant sky by unweighted SciPy least squares on a 21 × 21 patch. Require peak below 49,000, contrast above 1,000, sigma between 2 and 4 pixels, displacement under 6 pixels and residual standard deviation under 4% of amplitude. Swap the closest detection to (2048, 2048) into the first position. Use the first 48 of 94 stars on C084 and the first 24 of 38 on C125. Keep all remaining detections separate.

| Exposure | Check stars | Check RMS linear → quadratic | Additional stars | Additional RMS linear → quadratic | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| C084 | 12 | 0.15054 → 0.12965 px | 46 | 0.18217 → 0.18378 px | Rejected |
| C125 | 6 | 0.17000 → 0.14996 px | 14 | 0.12875 → 0.11349 px | Rejected |
| C084 with simulated extra distortion | 12 | 0.32291 → 0.12945 px | 46 | 0.67609 → 0.18384 px | Accepted |

The first two rows use independent NumPy least squares and inversion to score both candidate models. Blood Moon rejected both inputs without writing an output. Neither cleared the 15% threshold. For the last row add 3e−7 u² + 1e−7 uv to measured X and subtract 4e−7 v² from Y, where u and v are offsets from (2048, 2048). This changes the supplied positions only. Astropy read the actual exported linear and quadratic FITS headers for scoring. This experiment validates a response to planted distortion. A naturally distorted field remains necessary.

This work used data from the [ESA Gaia mission](https://www.cosmos.esa.int/gaia), processed by the [Gaia Data Processing and Analysis Consortium](https://www.cosmos.esa.int/web/gaia/dpac/consortium). National institutions, particularly those participating in the Gaia Multilateral Agreement, provided DPAC funding. See [Gaia DR3](https://doi.org/10.1051/0004-6361/202243940). No catalog extract or exposure is distributed here.

## Natural distortion

A [twelve-exposure WFC3/IR test](omega-centauri.md) on Omega Centauri includes six held-out exposures. Quadratic TAN-SIP beat the linear fit on separate reference stars and in all four corners of every exposure. The individual plate test requires measured correspondences. Keep the two Feder refusals above as controls.
