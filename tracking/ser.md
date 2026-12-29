# SER sequence interchange · BM-126

## Capture test fixed before retrieval

29 December 2026. Preserve the [SER 3 specification](https://free-astro.org/images/5/51/SER_Doc_V3b.pdf) pixel order. For multi-byte samples use the [Siril convention](https://siril.readthedocs.io/en/stable/file-formats/SER.html) of zero for little-endian and one for big-endian. Keep the four ordinary Bayer patterns at the first stored site, physical integer values, channel order and any complete UTC trailer. Read no time from the observer, filename or local clock. Never infer exposure duration. An unaligned mean stays on the detector. Before resampling, check the existing three-channel interpolation against a separate SciPy implementation.

Use both public [Astro4J SER test clips](https://github.com/melix/astro4j/tree/4f0d08c8e61a9146ce06a3f8ea99a8dcd3ffc447/jserfile/src/testFixtures/resources) found by inventory. Do not select by pixel values. Keep captures local, read only. These are external fixtures. Verify the header, sampling and number of frames. Do not infer the original camera or unmodified acquisition from a filename. The [Strata sample archive](https://macobservatory.com/strata-sample-data/) linked to a deleted file during selection.

| Name | Bytes | Git blob |
| --- | ---: | --- |
| `Jup_200415_204534_R_F0001-0300.ser` | 30,720,978 | `aa1b168ad6c0a881b6d15d4bbcbf5cfb5d949e89` |
| `Mars_150414_002445_OSC_F0001-0500.ser` | 28,161,178 | `72d574b0f96c65c78cbb29b365827a8eb45bd2dc` |

Require the exact Git blobs, all decoded words and all generated FITS plane orders to match an independent NumPy reader. Check times with the integer Gregorian calendar including the seventh decimal. Compare the direct mean through reopen to the float64 mean cast once to float32. Out-of-range and failed reads must preserve the previous result. Report any difference in Siril's unregistered arithmetic separately, including zero treatment. Use executable `faf0cc8b393ed015eaf6e8ffe3315b08b404a19e7e5145aa016d2551bdb03b3f` from local main `d6228a1` with the SER patch. No speed claim from this format test.

## Native failure and correction

On earlier CLI `2e43011761dfef2edfa7a575d94aa58d25d82fb80d2d1b4dfdbf3fbc10c3dfbc`, job 10365 extracted a 6 × 4 word-for-word RGGB frame and produced the correct two-frame average, yet both files had no Bayer pattern or row order. The CLI also successfully wrote frame zero from a clip with the wrong first byte and one missing its final sample byte. The first memory test used the wrong argument convention. Job 10378 then reproduced the missing pattern and acceptance of a changed header.

[The reader](../src/ser.blood) checks the 178-byte header and the full expected length, permits a complete optional timestamp array, rechecks layout and file identity on the same descriptor as the read, and rejects an out-of-range frame or timestamp. One timestamp of zero means unknown. A missing trailer does not turn a stream creation time into a frame time. This does not authenticate data or recover dropped frames. Preserve each 8- or 16-bit container word without stretching, including the 12-bit samples in 16-bit storage. Interpret color IDs 8, 9, 10 and 11 as RGGB, GRBG, GBRG and BGGR in stored order. Keep RGB or reorder BGR into RGB planes. Never infer a Bayer pattern for monochrome data.

## Controlled comparison

On the frozen executable above, jobs 10382 and 10386 passed six native tests in total including a changed header, mixed phases rejected before averaging, retry after excluding the other capture and correct indexing in Stack. The version 3 session test passed. The [format test](../tests/ser_formats.py) checked all 40,392 words across 126 generated frames. Every frame, plain mean, phase, timestamp and all Bayer color and zero-shift tracking samples agreed with independent NumPy and SciPy. Dates include years 1 and 9999, the 1900 and 2100 non-leap centuries and the 2000 leap day. Ten unsupported or damaged clips each failed extraction and stacking without replacing the earlier result. A cross-pattern pair of extracted FITS also failed.

Siril 1.4.6 CLI `7187d3d2be83fac24528c06591c305b96a6aa0e53b1834f9ba3e27a1bc2666c4` ran with one processing thread. Generated 77 × 52 uint16 pairs, one RGB, one mono and two raw, used `convert demo -ser`. Siril reversed the FITS rows on writing the top-down SER. Both RGGB tests became GBRG on disk. Two times straddled midnight, one capture had no clock. All eight extracted frames, masks of Bayer sites, clocks and four Blood Moon means matched their independent arrays. A second `convert` in a folder containing only the SER found no files. The `stack demo mean none -nonorm` command on that same file produced a 16-bit FITS.

After accounting for opposite row order the two applications agreed on 24,020 of 24,024 output samples. In each scene one pair held 0 and 12,000. Siril reported 12,000. Blood Moon preserved the true zero and returned 6,000. No correction or exclusion was applied. A marked science exposure can contain physical zeros. Keep this difference visible when transferring a recipe.

## External intake

Jobs 10404 and 10413 verified both Git objects. Jupiter has 100 frames of 640 × 480 8-bit mono, Mars 125 frames of 512 × 440 8-bit GRBG. Both timestamp arrays are complete and sorted. Use the actual frame counts, not the ranges in the names. The download SHA-256 digests are `c32b12fafc81d970858bdee05dba0b3137fdc5ea819ef1b622f9b1512b0f7600` and `ef6dba457d6e2bef94fa57d33ec3c204d3e7b38734af845237f81b03c47070da` respectively. The [external reader test](../tests/ser_field.py) checks every frame. Run it outside other measured reductions.

```sh
python3 -B tests/ser_formats.py "$cli" "$siril"
python3 -B tests/session.py "$cli"
python3 -B tests/ser_field.py "$cache" --fetch
python3 -B tests/ser_field.py "$cache" --check "$cli" "$siril"
```

## Two public captures

Executable `faf0cc8b393ed015eaf6e8ffe3315b08b404a19e7e5145aa016d2551bdb03b3f`, jobs 10439–10446. Siril 1.4.6 rejected the read-only Jupiter copy. An isolated control for both clips reproduced `SER file open: Permission denied` with mode 0400. Both succeeded on mode 0600 copies with no byte changes. The test now gives Siril a disposable writable copy, checks every byte and then removes write permission before Blood Moon opens the same file. All out-of-range extractions preserved the prior output.

| Capture | Frames and UTC stamps | Exact detector words | Blood Moon mean, SHA-256 | Median / max absolute Siril difference (ADU) |
| --- | ---: | ---: | --- | ---: |
| Jupiter | 100 | 30,720,000 | `6ca7f20ec7bb11107f624ced2516fa54b147f6b197b1a536d7875af3a115b0f7` | 0.440 / 2.070 |
| Mars | 125 | 28,160,000 | `88e1ac2972fa5520193e0b5ab390533f484453927933deeddacef9c5dbd82c14` | 0.792 / 26.016 |

All 58,880,000 decoded samples, timestamp strings, plane orders, Bayer phase and both float32 means matched NumPy exactly. Siril output was uint16. Comparisons reverse its FITS row direction. Neither output from Siril declared a Bayer pattern. The source clips contain 5,349,356 and 14,864,186 zeros respectively. Retain the measured differences. The field checks do not isolate the effect of rounding from the handling of zeros.
