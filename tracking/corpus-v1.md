# Regression corpus v1

The [versioned manifest](../web/corpus-v1.json) records the source, ordered input names, SHA-256 digests and CLI arguments for three public fields. The [runner](../web/benchmark.mjs) verifies originals, works on temporary copies and refuses mismatched files. The observations are outside Git and the deployed site. The MIT license covers the test code. Data providers retain their own terms.

| Field | Source and usage | Coverage |
| --- | --- | --- |
| [Orion](narrowband.md) | [Stefan Ziegenbalg, Northern Sky Narrowband Survey DR0.2](https://www.simg.de/nebulae3/dr0_2/index.html#hips), [survey terms and WHAM credit](https://www.simg.de/nebulae3/dr0_2/halpha/properties), CC BY-NC-SA 4.0 | Three processed mono tiles, SHO and HOO, Siril rgbcomp scaling |
| [Asteroid](moving-target.md) | [The Schools’ Observatory educational exercise](https://www.schoolsobservatory.org/discover/activities/hunting_for_asteroids) | Four exposures, two-point motion, centroid refinement, independent aperture arithmetic |
| [M13](m13.md) | [Astropy FITS tutorial](https://learn.astropy.org/tutorials/FITS-images.html) | Five blue exposures, independent shift checks, mean and sigma integration |

## Reproduce

On macOS install Blood 0.0.25, the Wasm linker, Node 22+ and Siril 1.4.6. Check the source terms before downloading. From the project root run the following with your installed Siril executable.

```sh
make test app web-test
export SIRIL_CLI=/Applications/Siril.app/Contents/MacOS/siril-cli
node web/benchmark.mjs --fetch
node web/benchmark.mjs
```

The first invocation permits downloading missing inputs over HTTPS via curl. It checks the archive before reading named entries with unzip. The cache uses about 25 MiB in ignored `tracking/local/corpus-v1/`. The second invocation is offline. To use your own copies set `NARROWBAND_DIR`, `ASTEROID_DIR` and `M13_DIR`. Existing files are never replaced. Changes to reference pixels or benchmark commands require a new manifest version.

## Baseline

Apple M4 Pro, macOS 27.3, Blood Moon f08046b, Node 26.8.2, Siril 1.4.6. After the correctness checks, run the native CLI once to warm up and three times for measurement. Use monotonic wall time around the process including the macOS time utility, CLI startup, file reads and output write. Reopen each FITS after the timer stops. Require identical hashes across all four runs. Report median time and median maximum resident bytes. These numbers measure Blood Moon only.

| Operation | Wall time | Peak resident bytes | Output bytes |
| --- | ---: | ---: | ---: |
| Orion SHO | 7.82 ms | 16,302,080 | 3,150,720 |
| Asteroid centroid-following mean | 23.94 ms | 21,528,576 | 4,199,040 |
| M13 field correlation and sigma clipping | 209.63 ms | 49,561,600 | 5,794,560 |

The runner also exercised a deliberately changed local S II input and stopped before running any processing. The small test sets cannot establish full-night throughput, behavior on other hardware or scientific accuracy on independent raw observing runs.
