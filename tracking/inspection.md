# Inspecting a large FITS master

## Before implementation · 29 December 2026

A streamed stack can still force the CLI to load a full frame to show its header or summary. A photographer should be able to check a large result with the original metadata, exact statistics and no partial or misleading output. Compare the frozen `f1f362a` engine against a regional read using the same engine, per-plane order and format detection. The independent camera run stays isolated on that frozen engine.

- Use the restored 9576 × 6388 Tenerife master. Include a large public Rice bias. Generate a signed float32 ramp with ties at a fixed width and exactly 10× as many rows. Run each size and command five times after warm-up on the same Apple silicon Mac. Report median and maximum resident bytes, time range and exact stdout digests. Require both commands to stay below 32 MiB RSS on these inputs. Check the existing 10% growth gate separately on the fixed-shape nightly stack. Report the cost and growth of inspection as pixel count increases. No memory claims for other formats.
- Require byte-identical output for every valid sample against the prior CLI. Verify mean, sigma, extrema and histogram-based median against independent NumPy on the controlled grid. Include a constant plane, signed and scaled samples, interleaved plane boundaries, partial regions, 16-bit and 32-bit Rice, an unfamiliar extension, a non-FITS file with a FITS extension and the existing SER path. Preserve the quantile definitions and per-sample float64 addition order. Verify smaller budgets directly in Blood.
- Reject a damaged late sample, a malformed row, a truncated plane, a nonfinite value and a file changed between passes. Print neither partial header cards nor partial statistics. Compare original digests after both commands. The new path may take extra I/O for repeat validation. Measure it, including on compressed data. Keep detailed stellar detection and the editable Mac master separate.
- Run the local integrated suites and compare the external CLI on a completed, restored stack. Record any missed timing or accuracy targets before addressing them.

## Baseline

The original CLI failed all ten 32 MiB checks. Median RSS for the 6,291,456 to 62,914,560 sample ramp grew from 56,573,952 to 509,558,784 bytes for `info` and 55,918,592 to 508,903,424 for `header`. The real 9576 × 6388 result required 495,501,312 and 494,944,256 bytes respectively. Signed and scaled inputs, RGB, a repeated constant, format detection, SER frame 0, histogram median and all eight rejection tests already passed. Preserve their behavior.

## Results · Local 85

A native FITS candidate shares the original content probe with the resident decoder. The extension alone cannot change a JPEG into a FITS file. SER remains a sequence. Read and verify the FITS header, the Rice descriptor table when present, then the image extent in at most 1 MiB blocks. Keep a four-byte check per 8192 bytes and validate the blocks that supply each region. Statistics use the same two ordered passes as the resident image, at most 131,072 samples per region, one plane at a time. Header display validates the data once. No header or statistics are printed before the final consistency check.

The first version missed edits to a header longer than the first block touched by pixel data. A 131-card regression reproduced that failure with equal-size metadata. Re-reading and comparing the complete header and row-directory digest catches it. The tests also check nonfinite values in the final plane, a replaced block and region sizes from a single sample to more than a plane.

### Memory and elapsed time

[Measurement script](../tests/inspect_fits.py). Same Apple silicon Mac, one warm-up and five repetitions of each size and command per build, including process startup and stdout. Results are local under development load, without a dedicated performance machine. Times use a monotonic wall clock. RSS comes from `/usr/bin/time -l`. The 4096-column ramp repeats a signed quarter-ADU pattern over 1536 and 15,360 rows. Half-open regions and exact sums allow an independent histogram and population sigma check. The real inputs are the [restored Tenerife master](stream-output.md), the 9600 × 6422 Sutherland bias 92418509 and the first 2400 × 2400 development science frame in the [frozen manifest](sutherland-plan.json). No reserved light was used.

| Input and command | Prior RSS median / max bytes | Regional RSS median / max bytes | Prior seconds median [range] | Regional seconds median [range] |
| --- | ---: | ---: | ---: | ---: |
| ramp1-info | 56,573,952 / 56,573,952 | 7,929,856 / 7,929,856 | 0.03101 [0.02987–0.03323] | 0.04182 [0.04071–0.04189] |
| ramp1-header | 55,918,592 / 55,918,592 | 7,356,416 / 8,454,144 | 0.01615 [0.01575–0.01625] | 0.01558 [0.01549–0.01633] |
| ramp10-info | 509,558,784 / 509,558,784 | 8,060,928 / 9,191,424 | 0.24202 [0.23939–0.25911] | 0.34378 [0.34234–0.34562] |
| ramp10-header | 508,903,424 / 508,903,424 | 7,471,104 / 8,585,216 | 0.09361 [0.08968–0.09601] | 0.09498 [0.09398–0.10048] |
| master-info | 495,501,312 / 495,501,312 | 8,060,928 / 9,568,256 | 0.23129 [0.22649–0.24421] | 0.32282 [0.31805–0.32832] |
| master-header | 494,944,256 / 494,944,256 | 7,471,104 / 7,471,104 | 0.08844 [0.08593–0.09365] | 0.09223 [0.08934–0.09370] |
| rice16-info | 290,684,928 / 290,684,928 | 7,995,392 / 8,470,528 | 0.71872 [0.70717–0.73005] | 1.37043 [1.35195–1.37488] |
| rice16-header | 290,062,336 / 290,078,720 | 7,208,960 / 7,913,472 | 0.57241 [0.55926–0.58225] | 0.61077 [0.60201–0.61413] |
| rice32-info | 34,570,240 / 34,586,624 | 7,536,640 / 8,257,536 | 0.07346 [0.07188–0.07692] | 0.13479 [0.13341–0.13686] |
| rice32-header | 33,980,416 / 33,980,416 | 7,208,960 / 7,208,960 | 0.06154 [0.06040–0.06205] | 0.06355 [0.06277–0.06376] |

All regional peaks were below 32 MiB. A second Rice decode makes `info` slower on compressed files. The uncompressed stack also pays for block verification. These results cover the two read-only CLI commands. Source checks scale with file size. The [fixed-size ten-night stack test](many-nights.md) measures a different limit. The editable image, thumbnails, stellar profiles and other codecs require their own measurements.

### Exact output

Tenerife master input SHA-256 `f0f7aea42c70b12c1914ceddff588d2932b4672dee59ec57aa24afbb14d697af`. Both builds produced these same stdout digests. The extra five inputs exercised both commands and preserved all previous bytes. Four malformed inputs were rejected by both commands with no stdout. Rechecking the input digests found no changes.

| Input and command | SHA-256 |
| --- | --- |
| ramp1-info | `4494a5bb9861af7f76d9d6685238c6ab933bc3e3f0154c364690983b7066d3dc` |
| ramp1-header | `5357987da87a9016adcd033800511c8987aa2300191dbab99165f3224b7af6e3` |
| ramp10-info | `e5044f61dd4b24d480e8ddcea4055a5c710676db63520e033ab6a30db947729e` |
| ramp10-header | `5357987da87a9016adcd033800511c8987aa2300191dbab99165f3224b7af6e3` |
| master-info | `2826e6adb742791abab5b1749393cf05e8d96231bb353965ae970822838c7e95` |
| master-header | `7573d2c2590f1d3235e1e1655560f57b659c2353cf5219d4ae6f1d9e428daf57` |
| rice16-info | `3029e1430bee80e3af3a54c9432fafe55d13de1f8d220a2467b0ec0ea85ca828` |
| rice16-header | `e852ed70e6d32b4ebae9739119e9efdd5b536298e3a695d86d38e459d98937d8` |
| rice32-info | `875a7d37ddc3ec011d2aee44afd5d9a13d5789d5696bf320e9a09847365f7a78` |
| rice32-header | `82d50187482f8e984332e0320253830b9ce3d11f0fb34c0bdf06db1d63583777` |

Use absolute paths to both binaries, new JSON outputs and the same public inputs. The prior build writes its measurements before failing the peak limit. Run from a checkout with the script, NumPy and Astropy.

```sh
python3 tests/inspect_fits.py "$cli_f1f362a" "$raw" "$restored" "$before"
python3 tests/inspect_fits.py "$cli" "$raw" "$restored" "$after" --baseline "$before"
make mac-test web-test
```

## Local 88 · Explicit links to images

**Observed failure.** On `5cfb7c92`, `info` and `header` opened a valid FITS through a symbolic link, then a tiled mean of the same files failed with an incomplete pixel array. The decoder measured the link itself. This reproduced on two synthetic 4 × 4 images and on the six [solved HST pairs](omega-centauri.md#held-out-mean-stacks). A first fix to lengths and dates passed the CLI case, but two real files with equal dates and lengths at one path silently shared a Mac edit, and an in-flight job accepted the wrong target.

**Correction and limits.** Follow a selected read path to a regular file. Check size, modification time and file identity in memory. Carry the identity at read time into the native editor. Keep distinct histories in the existing eight-entry window cache. Re-read complete bytes for portable session digests and checkpoint verification. Never store local file identifiers in a session. Folder expansion still skips links. Save destinations, existing checkpoint manifests and staging files keep directory-entry checks. Keep source folders stable. These identity checks do not claim to detect every concurrent in-place modification with a restored timestamp.

**Repeat.** The [CLI test](../tests/linked_inputs.py) runs in `make mac-test`. For the [native state transitions](../tests/linked_ui.blood.in), run `python3 -B tests/linked_inputs.py "$cli" --native` with the scientific test environment. The latter builds the current checkout separately. Both use temporary fixtures. Link the eight LCO development files under their original basenames in a temporary directory, then run `python3 -B tests/live_checkpoint.py "$cli" "$links"`. Run the inspection comparison above and the six solved cases with links for `input.fit`. Compare output to the same selection of regular files with `cmp`.

- Tested local arm64 binary SHA-256 `84ee2f580b35e7f2334e2bae80813512b0dec5e6ca431f13587d08184b589a04`. Integrated Mac and web suites passed, including 296 Blood tests, a relocated bundle, link checks, the existing overwrite cases and two workspace renders. The existing large-copy lint advisory in the star-pattern code remains.
- Relative, absolute and chained links read successfully. Missing, cyclic, directory and named-pipe targets were refused without publishing. Linked output and checkpoint substitutions failed. A replacement with the same length and date failed session verification and resume. Restoring the original allowed a byte-identical retry. The native test rejected the changed job and recovered each file's own edits after two further switches. This is native code exercised offscreen.
- All six linked HST means matched the regular-file controls byte for byte. All prior [inspection](#results--local-85) inputs and textual reports agreed. The real master `info` peaked at 9,650,176 bytes across five repetitions.
- On linked full-size LCO inputs, interruption after the first tile followed by a conflict marker, deleted manifest, changed manifest with restored timestamp or replacement by a link each rejected the result. A conflict during final output also left no published file. Fresh two-light mean SHA-256 `573db82394f81848afd19f9a8c2003d5a4411e8e6a78dedb0a113f7adbdedd8a`.
