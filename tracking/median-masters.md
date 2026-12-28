# Median calibration time on the NGC 1365 frames

## Reproduce

Use the [combined H-alpha set](lco-night.md#all-17-lights), including its Astropy and NumPy checks. Start with the unmodified `trim` folder and reference `master.fit`. Build both versions from source using `make app`. Set `before` to the absolute path of the preceding CLI, `after` to the new one and `lab` to the working directory in the linked experiment. Use the same Apple silicon Mac for both. In this experiment we measured the single command that takes the common trimmed files to the calibrated mean. It excludes trimming, registration, checkpoints, review and subsequent editing.

```sh
python3 -B tests/masters.py "$after"
python3 -B tests/master_pairs.py "$before" "$after" "$lab/all"
```

The second script calibrates 17 lights with 30 bias frames, ten darks and five flats in manifest order, with the UTC noon boundary. It uses a fresh temporary directory. Warm up once per program. Alternate which version runs first for five measured pairs. Record elapsed wall time and maximum resident bytes for each command with `/usr/bin/time -l`. Compare the SHA-256 of every output with the independently verified reference before removing the temporary output. Reject any difference, including header or rounding changes.

## Measurements

These trials used local builds with the 0.4.9 and 0.4.10 calibration code on the same Mac. Other release checks ran during this test. Times include filesystem caching and scheduling variation. The ranges describe these runs only.

| Trial | Previous seconds | Updated seconds | Previous peak bytes | Updated peak bytes |
| --- | ---: | ---: | ---: | ---: |
| Warm-up | 138.851 | 16.120 | 523,567,104 | 515,833,856 |
| 1 | 140.062 | 16.018 | 523,288,576 | 517,406,720 |
| 2 | 136.244 | 16.241 | 522,518,528 | 516,554,752 |
| 3 | 126.954 | 16.275 | 515,997,696 | 518,029,312 |
| 4 | 131.126 | 15.135 | 523,583,488 | 519,438,336 |
| 5 | 136.393 | 14.524 | 523,010,048 | 513,753,088 |

Median time fell from 136.244 to 16.018 seconds, an 88.2% reduction. Every pair was faster. Peak memory varied by run. All 12 outputs had SHA-256 `25f4f6fcfa353d238076ff06458a3cecbfd3667893354609c59c3405f6ce2ff2`. The independently checked master has 61,018,176 float32 values, including 726,434 negative samples. Comparing these numbers to a full Siril script with different stages would be misleading. Repeat complete workflows with matched inputs and output criteria before making a comparison.

## Why the answer is unchanged

For 1–64 inputs and at least 64 samples per master tile, the shared Blood implementation uses Batcher’s odd-even merge sorting network. It omits comparisons that cannot affect the two middle ranks. The same schedule runs on up to 256 pixel positions at once, with up to 64 KiB of sample storage. The average of the two middle values uses float64 arithmetic before the final float32 rounding. Larger groups and very small tiles use the original estimator. A single-frame tile can use its samples directly. Mean and MAD rejection have their own estimators.

Blood checks all counts from 1 through 65, including ties, ascending and descending samples, negative values, metadata, malformed methods and nonfinite inputs. Check tile lengths 63–65 and 255–257. The Python check uses a separate float64 NumPy median for 26 counts through 129. Web tests compare a numerical sort with both tiled FITS and in-memory PPM on 257-pixel RGB rows, including a 32-file stack. Storage layouts, CPU vectorization, browser performance and the proportion spent on calibration differ between workflows.
