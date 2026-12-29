# Moving target registration

Use the [Schools’ Observatory exercise](https://www.schoolsobservatory.org/discover/activities/hunting_for_asteroids) and its [four FITS files](https://www.schoolsobservatory.org/media/1076) as a demonstration fixture. Keep the files outside Git. The archive SHA-256 is `a34c169f3fd6300423a6dbf5e840501f618bc9ab0a297b6be820ac6dfa52de20`. Its headers label the object Asteroid Epoch 0 through 3. Treat this as educational data. Independent science exposures are a separate release requirement.

## Workflow

1. Preserve constant-rate shifts for diffuse objects. Use the first included light as the origin.
2. Let the observer mark a compact target on the first frame and a later frame. Derive a drift in pixels per included light. Retain the origin and rate in session files and CLI options.
3. Recenter near the predicted position independently in each exposure. Reject empty, ambiguous or off-frame positions. Keep the original unchanged if any frame fails.
4. Compare peak, aperture flux and width with constant motion. Check agreement between native, streamed, tiled and browser outputs.

## Independent positions

SciPy Gaussian smoothing at sigma 1.5 and a 9 × 9 maximum filter, excluding peaks near the stationary field in other images, found the brighter moving peak at (178,701), (192,710), (204,720) and (214,730) in zero-based array coordinates. The field drifts up to about two pixels. The fainter candidate near (302,108) requires separate verification.

## Repeat the comparison

Extract ah-demo-1.fits through ah-demo-4.fits into one directory. Keep their original names. Run `make app web-test`, then `ASTEROID_DIR=/path/to/files SIRIL_CLI=/path/to/siril-cli node web/compare.mjs`. The runner checks each file hash, runs Siril on copies, compares unaligned means and checks the native and WebAssembly tracking paths.

In Setup, choose Moving target, mark (178,701) on the first light and (214,730) on the fourth. Use Mean. The equivalent CLI option is `--track=12,9.66667,178,701`. Clear the start position to compare constant motion. Check the predicted path carefully after excluding or reordering frames.

| Method | Peak | Flux at radius 6 | FWHM in pixels |
| --- | ---: | ---: | ---: |
| Fixed drift, mean | 123.83 | 2101.73 | 4.945 |
| Refined centroid, mean | 143.72 | 2149.04 | 4.815 |
| Refined centroid, sigma | 148.37 | 2149.14 | 4.812 |

All three methods match byte for byte between the CLI and browser engine. A 134-pixel-wide WebKit phone preview gave approximate taps at (177,694) and (207,724). Refinement recovered the exact same FITS master as the CLI using the integer peak positions. In a separate unregistered integration, multiplying the Siril 1.4.6 normalized mean by 65535 gave a maximum absolute difference of 0.000027 input units. No Siril motion comparison is implied.

This exercise uses the original per-light mode and assumes nearly equal intervals. [UTC tracking](apophis.md#utc-motion-through-gaps) also permits unequal intervals. For local refinement choose an isolated compact source and keep the prediction at least 14 pixels inside the image. Use constant drift for diffuse or crowded targets. Inspect the result. Motion tracking does not identify a physical object or infer its orbit.

## Sky contribution to aperture error

With the same aperture (178, 701, radius 6), the first exposure has flux 2200.75, local sky σ 5.1021 and sky-only SNR 32.1946. The four-frame centroid-following mean has flux 2149.04, sky σ 2.1068 and sky-only SNR 76.1333. Bilinear interpolation correlates neighboring samples. The latter ratio can therefore overstate the improvement in detection significance. The comparison runner recomputes the local statistics from the downloaded samples by a separate two-pass calculation.

## Public acquisition

The [Apophis field plan](apophis.md) reserves three additional cameras for testing a gap in a real acquisition. For irregular UTC sequences the [profile fit](apophis.md#compact-elliptical-sources--local-116) can refine an accepted window by up to half a pixel. Start a fresh checkpoint for an older marked UTC run. The per-light example above is unchanged. The four-frame exercise remains a regression check.

The [matched development comparison](apophis.md#matched-development-results--local-115) covers the 28-light and 18-light means, a detected scaling issue, measurement uncertainty and the limits of assisted Siril tracking.
