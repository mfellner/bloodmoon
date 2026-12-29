# Match a three-filter night

Use **Night** to group an evening with the following morning. Choose a light and **Match group**. The report counts the checked lights, bias, darks and flats. If candidate files exist for a role but none matched, the report names that role first. Check the filter, readout, gain, exposure, set point and UTC grouping before stacking. An omitted role means there were no such inputs in the list. The report describes the selection and does not measure optical quality. **Undo match** restores the previous checks and pinned reference.

## Independent roster

The [Tenerife plan](tenerife.md) and [input manifest](tenerife.json) cover 169 public LCO exposures. We acknowledge the Las Cumbres Observatory global telescope network and the Gordon and Betty Moore Foundation’s support of the 0.4 m network upgrade. Keep images outside Git and follow the linked archive conditions.

The instrumented Mac importer used only FITS headers and Rice row tables. For each of 60 lights the harness chose another compatible pin, locked the view at 4× and (0.25, 0.75), applied Date and Night, compared every included and excluded role against independent Python date arithmetic and undid each match. Each trial also restored a previously filtered row. All 20,280 decisions matched. An earlier build gave the same generic notice with or without usable flats. The new messages matched the independent counts for all 120 combinations.

| Filter | May 12 UTC | May 13 UTC | Full observing night |
| --- | --- | --- | --- |
| B | 11 lights, 5 flats | 9 lights, 0 flats | 20 lights, 5 flats |
| V | 12 lights, 0 flats | 8 lights, 0 flats | 20 lights, 0 flats |
| rp | 12 lights, 0 flats | 8 lights, 5 flats | 20 lights, 5 flats |

Each calendar set has 15 full bias and 5 dark frames. Each Night set has 30 and 10. Every candidate V flat is a 2400 × 2400 subframe. None is suitable for the 9600 × 6422 V lights.

## Interaction

The first compact browser test found that the new report was underneath the fixed controls on WebKit. Testing both edges by hit detection caught the problem even though the text was in the DOM. Blood now asks the host to reveal the report while leaving keyboard focus on the activating control. Chromium at 1440 × 900 and 320 × 568 and WebKit at 390 × 844 and 844 × 390 passed. Touch here is emulated. Eight real 96 × 64 development and calibration cutouts exercise the two readouts, including an incompatible V flat with exactly the same displayed size. Full-resolution files exceed the browser limit.

```sh
python3 tests/roster.py "$ORIGINALS"
node tests/group.cjs "$ORIGINALS" "$CLI"
```

Use Python with Astropy and NumPy, Node 22 or later with Playwright, Chrome and WebKit, plus the built application and site. Supply the directory of verified `ID.fits.fz` files in `ORIGINALS`. To repeat the browser test on a published revision, append `https://bloodmoonastro.com` and use the matching installed CLI. `tests/roster.py` builds an instrumented executable from the checkout, so its timings refer to the instrumented code.

## Numerical protocol

Run `tests/teide.py` with the absolute CLI path, originals directory and a new work directory. Use `--fetch` only to obtain missing files. Run `--prepare --run --checkpoint` first with `--split development`, then `validation` and `combined`, in that order. Keep the work directory between stages. The test verifies all original hashes before and after each run. Allow room for 110 full-resolution float crops, two result files per band and split, checkpoints and temporary data. The test never overwrites a previous band directory.

The reference uses per-pixel median darks, a per-pixel median bias subtracted from the median flat, the global mean of that corrected flat, float32 corrections and a float64 sum of lights. V is a dark-only control. Compare every signed output sample within a single float32 rounding step. Require exact agreement on decoded inputs, identity of fresh and replayed files, finite positive flat divisors, successful reopen and a maximum celestial round-trip error of 10⁻⁶ pixel on a 9 × 9 grid per light. Report values at or above 60,000 ADU and tails beyond six robust standard deviations from the median. Estimate the latter from every 97th sample using 1.4826 times median absolute deviation. These counts include genuine bright sources. No value is clipped or discarded. This experiment measures calibration in detector coordinates. Registration, final photometry and competitive timing need separate evidence.

## Matching more than one night

A compatible dark used to be checked even when the only light from its night belonged to a different target. A missing clock could also survive selection in Night and stop the stack later. Match across nights now finds the dates of compatible lights first. It checks a bias, dark or flat only if that group has a matching light. Date accepts a calendar date alone. Night also requires a UTC clock. Shared can pool compatible calibration frames regardless of their date. Check that the selected roles have enough samples in every group before stacking.

The ten-row native control puts the unrelated dark before the first light, includes the first night on both sides of midnight and adds a second night, an impossible leap day and two missing clocks. Night selects three lights and two darks. Date selects four lights and three darks. Shared keeps the unrelated date available. All flags and the chosen reference survive Undo.

The browser test adds nine **modified copies** to the eight real cutouts. A prior light, bias and dark represent a second night. The six other changes are a dark from a night with no light, a missing clock, wrong gain, two incorrect exposures and an incomplete detector transform. The expected selection is three lights, two bias, two darks and no flats. All 17 flags, the warning and Undo agreed on all four layouts above. Choosing the missing clock or damaged transform as the anchor left the selection and pin intact. The altered files exercise boundary conditions and do not constitute a second field acquisition.

A separate 420-file Holomon regression kept the last good result on cancellation and reopened the same 2,174,144 signed samples on both layouts. The 95th percentile across 419 navigation keys was 2.413 ms at 760 × 590 and 3.606 ms at 1170 × 800. The two measured cancellation turns took 3.772 and 4.445 ms. These are instrumented Mac timings during other verification work.

## Detector means for M101

These tests use the [frozen Tenerife roster](tenerife.md) and a local Apple silicon development binary for 0.4.25, SHA-256 `dac79710c5097e08b311192b4311da8bf5de046c52d672e7d8111b3bcbe591cf`. The 30 held-out lights came after the development run with the same executable and criteria. The 50 eligible calibration frames are shared across splits. All 59 incorrect readouts were refused. Every one of the 169 original digests matched before and after the runs.

The first 80 crops took 68.561 s, with peak resident memory of 1,394,278,400 bytes. The 30 additional validation crops took 20.794 s, peaking at 1,122,713,600 bytes. The 110 files occupied 26,916,278,400 bytes. All **6,728,863,680** detector samples matched Astropy. Across all lights the largest inverse WCS error at 4,860 points was 1.95 × 10⁻¹⁰ pixels. The lights, flats and darks contained 112,294, 2,628 and 2,929 samples at or above 60,000 ADU respectively. No bias or output reached that threshold.

All nine means matched the independent calculation at **every one of 61,171,488 pixels per result**. Each byte comparison with replay passed, and the CLI reopened every result. V used the dark alone. B and rp also used positive bias-corrected flats. Times are seconds for individual runs, with other verification work on the same Mac. Peak bytes refer to the first calibration in each row. Tail counts use the six-sigma rule above. Keep the negative values when reopening these FITS files.

| Split | Band | Calibrate | Replay | Reopen | Peak bytes | Negative | Tails |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | B | 26.463 | 17.057 | 0.267 | 532,447,232 | 80,707 | 1,183,831 |
| Development | V | 18.901 | 10.949 | 0.25 | 532,922,368 | 30,080 | 815,607 |
| Development | rp | 26.345 | 16.991 | 0.2 | 528,728,064 | 22,167 | 1,264,465 |
| Held out | B | 26.947 | 17.794 | 0.269 | 534,888,448 | 82,739 | 1,162,787 |
| Held out | V | 21.239 | 11.541 | 0.26 | 531,398,656 | 30,966 | 801,493 |
| Held out | rp | 26.627 | 17.666 | 0.252 | 522,600,448 | 24,515 | 1,441,843 |
| Combined | B | 29.975 | 19.136 | 0.211 | 524,304,384 | 81,655 | 1,459,379 |
| Combined | V | 22.315 | 13.023 | 0.236 | 524,795,904 | 30,474 | 879,108 |
| Combined | rp | 32.763 | 24.702 | 0.335 | 528,580,608 | 23,240 | 1,655,031 |

| Split | Band | SHA-256 of first and replayed FITS |
| --- | --- | --- |
| Development | B | `e800515a284cd349b3c42df4ca262966498eb562e8f11f189e9dabb55126065a` |
| Development | V | `959aca778b07361d39ebfa417d8951ddb3f1605e76724b2c37c4c87b96f72562` |
| Development | rp | `dcdda4127aa4ce6e2841ce7a8547eab1e7d999b60c05f1e697cd8ba5f4f79b6f` |
| Held out | B | `08060bca01e3e83616e6173bd88898d81a3f15e1371ef6bfd1cda2718277ef8c` |
| Held out | V | `f3b0ead0ae84c442c62f9159a7a28d96a912bad3925120f498ef71eaf6a302f3` |
| Held out | rp | `ef5ae28a1ace47eac79a23411b426e5656e1fbacca4061c2c96acca84e1014e4` |
| Combined | B | `f0f7aea42c70b12c1914ceddff588d2932b4672dee59ec57aa24afbb14d697af` |
| Combined | V | `fda3dd9766f82a2ad0b6ba36813ad0d35047b69e3826827957670b933bba7bcf` |
| Combined | rp | `f75bd3ab431792c7ca198e135d416292edc985d50af342b42cb36f84c6604aa0` |

## Recovery after interruption

Calibrated replay used to measure flats again even when every tile was complete. With alignment, it also built the correction maps and registered every light. The regression test found a 29-sample preparation step on a complete checkpoint. Now each tile is checked for its length, address, count, tag, checksum and finite values before use. Preparation starts at the first missing tile. A gap does not prevent reuse of subsequent sound tiles. A damaged tile still stops the operation. Source checks still run before replay and before publication. This optimization covers calibrated FITS stacks on Mac and CLI. The browser uses portable sessions.

The synthetic RGB control covers a complete set and a missing tile at the start of the second plane, both with tracking and without alignment. All 273 restored samples agreed on full replay and no preparation step ran. With a missing tile the program reused 244 samples, recomputed 29 and reproduced the full reference. It refused a different tile size, changed manifest, altered tag, incorrect offset, extra or missing bytes, a NaN and a quarantined checkpoint.

For a real trial, prepare the combined Tenerife work directory above. Run `python3 tests/replay.py OLD_CLI NEW_CLI WORK NEW_DIRECTORY`. Use an empty, previously nonexistent output path. The test stops only its own first process with SIGKILL after at least half the B result has landed. It requires the destination to remain absent, rejection of reordered crops and one modified tile, successful retry and byte identity with the independently checked result. All 65 crop hashes and recovered tile hashes must remain unchanged. After one warm-up pair, alternate the order for five complete replays in each binary. Require a lower median and peak resident memory below 600,000,000 bytes for the candidate.

The first interruption stopped at 951 tiles after 19.451 s. Reordered input and one corrupted tile both failed without producing an image. Restoring the original test tile allowed recovery in 28.378 s and reopen in 0.256 s. The complete checkpoint took 244,731,563 bytes. The result matched the combined B digest above and all crop hashes were unchanged.

The second trial stopped after 954 tiles. Reordering and damage were refused again. After successful recovery the paired test used the same saved checkpoint on the same Mac for every run. Baseline binary SHA-256 `51799681303f4101346251423714b6e2b2c17c11b729fd71a584572ed974e436`, candidate `7aa559d04f06582ff2ddc32fa488c9b47a9231792b5e2c7e99e49402be8d30a1`. The five measured pairs in seconds were 19.487 / 14.361, 19.651 / 14.429, 19.712 / 14.465, 19.721 / 14.613 and 19.672 / 14.570. The median fell from 19.672 to 14.465 s, down 26.47%. Maximum candidate peak was 509,575,168 bytes. Every FITS matched, including both warm-ups. No crop or completed checkpoint changed. These local runs shared the machine with other verification work. They measure validated replay of this field only.

## Checkpoint changes during a run

On local revision `96906fbb3d3a2dfc460723558a816cb30a5318b`, adding a `.changed` marker after the first tile still produced a FITS and exit 0. Two regression tests failed. Require nonzero exit with no destination or leaked staging file, preservation of the conflicting bytes and earlier tiles, then byte identity with a clean stack after repairing only the private test fixture. Manifest and tile reads now use the expected byte count on a checked file descriptor. The Mac rechecks before accepting a result. The CLI rechecks between staging and publication. Creation is exclusive. A last-instant change by another program between separate filesystem calls is still possible.

Run `python3 tests/live_checkpoint.py CLI RAW_DIRECTORY` with the verified [NGC 1365](lco-night.md) files. The test pauses only its own CLI process, using the first two development frames. A new marker, missing manifest, same-length edit with restored modification time and symlink to an identical copy each stopped after one completed tile. A fifth case added the marker during final FITS staging. All five exited 1, preserved conflicts, left no output and recovered the clean FITS after the test restored its own fixture. SHA-256 `3c21df2ee8dbd8fa38c5ae400f0e1a8d451927e8684009964e604e0518b67308`. Never remove the marker to recover an actual observing session. Pick a fresh name.

`tests/media.py` checked eight tiles and refused a quarantine and a damaged first tile on APFS, HFS+ and exFAT images. On each, four concurrent reductions with distinct methods shared a new checkpoint path and separate destinations. One succeeded and three refused. The winner matched both a fresh reduction and an unchanged replay. Each image detached successfully. Tests used local CLI SHA-256 `16118f05e1f7a44544229f1243e7013b7145ce4f44a1bbd582fe9fb1a8541ee3`. Physical drives, network storage and loss of power remain open.

Before bounding record reads, the combined M101 B trial stopped after 952 tiles. Recovery took 24.127 s. Five replay pairs with the earlier baseline gave medians of 18.797 and 13.884 s. Candidate `ce75352ebce0a98a4f0fbb1a660dc52a5318b1a350affa11f21da0b0d6b4b5ff` peaked at 509,149,184 bytes across the measured pairs. This measures the accumulated replay work since the reference, including the earlier optimization that skips master preparation.

With bounded record reads the test stopped at 949 tiles after 18.039 s, rejected both reordered inputs and damaged data and recovered in 24.505 s, peaking at 520,847,360 bytes. The paired complete replay times in seconds were 18.979 / 14.041, 19.049 / 14.068, 19.001 / 15.295, 19.626 / 14.667 and 19.853 / 14.710. Medians were 19.049 and 14.667 s. Maximum candidate peak across the pairs was 510,132,224 bytes. Other local verification ran concurrently. Every successful output matched `f0f7aea42c70b12c1914ceddff588d2932b4672dee59ec57aa24afbb14d697af`.

## Diagnose a strict group · 29 December 2026

**Outcome.** An incompatible calibration frame can be identified without guessing which file or changing the reference. For a wrong flat, review the indicated frame, compare its FILTER with the light and exclude it only if a suitable flat remains. Missing-role checks identify a light from the affected group. Check the indicated group date before adding exposures.

The frozen [two-night check](holomon.md#two-reserved-nights--29-december-2026) reported a detector mismatch for a missing target. The Mac calibrated report also said “Frame 4 · Input 3” for the flat on row 3 when row 4 was pinned. The same Blood check now carries the input index and reason through in-memory and tiled planning. It checks UTC, missing roles, per-group MAD counts and matching headers against the same selection predicates. The CLI counts **all** input files. Mac and web map back to the original row, including excluded files. On Mac **Retry report…** opens the calibrated report dialog. It cannot start a stack.

- Reproduce with `make mac-test web-test` and `node tests/group_recovery.cjs build/BloodMoon.app/Contents/MacOS/bloodmoon` with Playwright, Chrome and WebKit available. The fresh signed-float fixture crosses leap midnight. The CLI refused the bad flat in both stack and report before writing, then recovered with the compatible flat. The prior CSV, reference and last good image survived the native failure. The Mac footer originally overflowed by 38 pt. At 760 and 1170 pt both actions fit, keyboard activation chose the correct job and the accessibility tree exposed both names.
- Browser checks at 1280 × 800, 760 × 590, 390 × 844, 844 × 390, 320 × 568 and 568 × 272 cover keyboard or touch, live error, summary navigation, focus return to the correct row, pin and exclusion preservation, retry and all 6,144 signed samples. Repeat `node tests/landscape.cjs`, `node tests/guides.cjs` and `node tests/group.cjs RAW CLI` for the separate nine-size, alignment failure and Teide controls.
- CLI SHA-256 `e99fc72426a4d2153ed3fb53cbbf0d65afce4db9392b571c43cd3f909f2e7a7a` rejected both WASP-11 attempts with missing OBJECT and Nunki with missing bias for the light group. Both manual flat paths again matched all 691,278 samples exactly. This does not resolve the absent acquisition metadata. The original science failure remains recorded.

### Rechecking the review clock

The original header probe expected nine observation fields. Adding the per-light midpoint broke that assumption. On local `372d115d` the revised [roster test](../tests/roster.py) verified all 169 source digests twice and checked the 60 UTC start stamps and 300 s durations against the original SCI headers. All midpoints matched an independent Gregorian date calculation to the exact half-nanosecond tick. All 20,280 Date and Night decisions and the undo, pin, zoom and stretch checks passed. Match p95 0.014125 ms, maximum 0.015375 ms, excluding import, drawing and user input. This measures header selection alone.
