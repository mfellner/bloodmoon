# Sony ARW reader · BM-126

This is the camera RAW part of the existing [interchange gate](v1-acceptance.md), alongside [SER sequences](ser.md) and [Siril recipes](release-plan.md#bm-126--siril-recipe-interchange). [Sony's RAW guide](https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001661967.html) distinguishes compressed and uncompressed capture. The first target is the uncompressed 14-bit ILCE sensor plane. Never accept an embedded preview, compressed stream or uncertain layout as uncompressed data.

## Selection before download

Use the [public repository](https://raw.pixls.us/) metadata snapshot SHA-256 `7f5832461c703641e377ed53f37597049efbe40e535b9eea1f4cf3a00255b169`. Filter on CC0, Sony, full-frame 3:2, 14-bit and at most 25 MP. For development select ILCE-7M2 (851) and ILCE-7M3 (2418), with a compressed negative control from the same 7M2 (967). Reserve ILCE-9 (1542) and ILCE-7SM3 (5417) until decoder and sample comparisons are fixed. These camera tests make no deep-sky quality claims. No embedded GPS, serial numbers, individual identities or images in evidence.

Require the published file digests, exact geometry, every unscaled detector sample and channel order against independent [LibRaw](https://www.libraw.org/docs/API-datastruct-eng.html) decoding and byte extraction. Check the original capture clock, exposure and ISO with ExifTool when available. Preserve the detector grid and Bayer phase in FITS before calibration or demosaic. Report active and full sizes separately. Do not assign UTC to a local timestamp. Verify refusal before writes on unsupported packing, ambiguous directory or phase, oversized or truncated data, and changed source. Reopen, collision and source integrity are required. Exercise the same Blood decoder in the Mac app, CLI and Wasm, with explicit disclosure of any web size limit. Retain the previous CR2, TIFF and DNG checks.

The following [selection](arw-inputs.json) records the source URLs and digests before image access.

## Supplemental Sony sample access

Jobs 10647, 10657, 10669, 10685 and 10793. The selected RAW PIXLS server timed out over HTTPS from this Mac. The public mirror refused a directory request. Retain all original selections unverified. For independent implementation work, use the photographer's [Mirrorless Comparison Sony A7 III gallery](https://mirrorlesscomparison.com/galleries/sony-a7iii-sample-shots/) which offers original files for download and testing. Do not redistribute these images or publish personal metadata. Jobs 10851 and 10854 inspected the public listing anonymously. There are ten 47 MB ARWs. Before any image download, select first filename `DSC02928.ARW` for development and last `DSC03041.ARW` for a separate detector read after code and comparison freeze. SHA-256 of their public listing identifiers, in that order, is `b2e9ed94ec35f90d49ee70693581b2a36c0ad034f007e373fc425d78e0787ba7` and `7852a1db0b02cd6099bd1cf3271fc3aa26f8d3c6bb0e7c0e4e9b15cf742dafec`. Those are identity checks only. Record file digests separately and repeat downloads for source consistency. Apply the same detector, clock, metadata, refusal and reopen tests. This pair does not establish support for other cameras.

## Development evidence and refusal controls

Jobs 10856 and 10862. Two independent 49,174,016-byte transfers of the locked development file agreed on SHA-256 `7c77645edf9fea1b84d803fbd428c02aaecfd55254a5be3fdf66d3088d77b1d3`. Job 10864. The previous client rejected conversion with no output. Job 10875 reproduced the refusal on a planted 6 × 4 mosaic. The first white-level corruption changed a byte that was already 255. Changing its high byte exercised the intended failure (10885, 10890).

The first successful reader in job 10966 restored every word. Job 11060 still admitted a damaged preview marker. After validating both preview boundaries, job 11089 checked the native development binary `036324cbbb2f1abcb57ac926263b06dd763f5b4def4a30d749af1a198e2a3c52`. All 24,337,152 stored RGGB samples matched little-endian extraction and LibRaw 0.22.2 using rawpy 0.28.0. ExifTool 13.55 agreed on camera, local clock, exposure, orientation and ISO. Full 6048 × 4024, LibRaw visible 6024 × 4024 at 0,0, camera default crop 6000 × 4000 at 12,12. The reader keeps the full sensor and uses the camera crop for `TRIMSEC`. Black 512, white 16,383. Output SHA-256 `2d20222c78887fdeeca5e29eded9fd7803912677c9ae43d0be3cfc4797259cd1`. Fourteen invalid inputs failed. Collision, crop and reopen succeeded.

Job 11081. The browser streamed the same detector, previewed at 2016 × 1342 and returned the same linear FITS even after reopen. Job 11107 failed when the FITS preview preference affected an ARW file. Job 11111 passed desktop Chromium and phone WebKit after restricting that preference to FITS. These are development results. No physical phone claim.

**BM-126 crop correctness failure.** Job 11210 accepted in-bounds dimensions pointed into a JPEG payload. It could silently crop a different detector area. Job 11213 passed after requiring all three eight-byte tables in order between the sensor directory and the preview. Require the thumbnail before the sensor directory. Refuse an ambiguous DNG version tag in the ranged ARW path. The file test also substitutes plausible crop coordinates inside a preview and overlaps both crop tables. Repeat CLI, Mac and web tests against the corrected implementation before opening the reserved exposure.

## Detector and host checks fixed before the second image

Jobs 11346, 11349 and 11353–11386. The 16 invalid file cases passed after the crop fix. The first changed-strip check returned a plain object to a Blob constructor. Returning an actual Blob reached the last strip and detected the change. The Mac test originally assumed successive trim tools were additive, that a reopened FITS retained the internal RAW flag, and that saving did not add history. Correct checks use a full-width invalid margin, verify RGGB from BAYERPAT and compare all float bits and cards apart from the one mandatory source history entry. Verify both history entries and every edited sample separately. The compact and default saves then passed.

**BM-126 exposure duration failure.** Job 11397. The EXIF rational could point inside the main preview and be interpreted as a plausible exposure. The corrected decoder requires the identity strings and EXIF values before the thumbnail or raw directory, outside the directory tables. The rational and local timestamp cannot overlap. Jobs 11401 and 11404 passed the planted case and 19 refusal cases, including pointers into the preview and overlap of two capture fields. Exact same output on the original. This is a layout check. There is no embedded signature authenticating the metadata.

Jobs 11404, 11407 and 11408 fixed the following local binaries for both [detector](../tests/sony_detector.py) and host checks. Use this commit's comparison code without further adjustment before recording the second result.

| Program | SHA-256 |
| --- | --- |
| Native CLI and Develop | `1538e5d9d111ecc8af9bf587e9f228b11295e5078cc7c83578dad7445a1904e4` |
| [Mac host with scripted save replies](../tests/sony_ui.blood.in) | `8fe759fb2a16b18fe0197ed4ca69e8b5499f9305f12addcb09164eedbdd03c62` |
| Blood Wasm | `437b718af312c7f41a72c304ea6df8c526452e3fcb10fc544323b70891e19564` |

The [Mac check](../tests/sony_ui.py) matched 254,400 central preview pixels between original and reopened linear FITS. At 760 × 590 and 1170 × 800 it also checked trim, bad edit and open, undo, redo, canceled save, original and edited FITS, recovery and reopen. Offscreen with simulated panel replies. [Wasm](../tests/sony.mjs) matched native output through signed re-export and refused a changed final strip. Maximum observed Wasm memory after each call 82,509,824 bytes. [Editor](../tests/sony_editor.cjs) on Chrome 158.0.8127.108 desktop and WebKit 27.2 phone emulation matched the CLI. All tests read original files without changing them.

```sh
python3 -B tests/sony_detector.py "$cli" "$first" "$repeat" "$work" "$digest"
python3 -B tests/sony_ui.py "$cli" "$first" "$work"
node tests/sony.mjs "$first" "$digest" "$work/detector.fit" build/site/engine.wasm
node tests/sony_editor.cjs "$first" "$work" chrome
node tests/sony_editor.cjs "$first" "$work" webkit
```

## Reserved exposure

Job 11413 recorded `ef90524b91a37e5757da0dab982baadecc67591d` before download. Job 11414. Both downloads of DSC03041.ARW agreed at 49,534,464 bytes and SHA-256 `66f7556ee2922cc728f7bb7ac33843e45b5a2470aa936fece4d7bb422ba41fcf`. Job 11422 verified a clean checkout and the three fixed executable digests before running the comparisons.

All 24,337,152 detector words matched LibRaw 0.22.2 and independent little-endian extraction exactly. All 24,240,576 visible samples and 24,000,000 default-crop samples matched their respective sections. The local timestamp, ISO, orientation, exposure, black and white levels, phase and dimensions matched ExifTool 13.55. All 19 invalid cases and output collision failed safely. The full FITS SHA-256 was `676ce336e1eb111d295b55e3d313871b372ea535565eb05af677218a938a8d9c` on CLI, Wasm, Chrome desktop and emulated WebKit phone, including reopen and re-export. The Wasm calls had 1,914 reads and maximum observed memory after a call of 82,509,824 bytes. Both Mac sizes passed the same saves, undo, error and recovery checks as development. The CLI's headless views matched across all 254,400 compared pixels. The two real files are from one α7 III. There is no field result here for another ILCE, compressed ARW, lossy packing or a physical phone.

Keep the unavailable [RAW PIXLS cases](arw-inputs.json) visibly unverified. Keep compressed files unsupported. No change in color rendering or automatic white balance is implied by an exact detector read.

## Integrated replay and compressed control

Jobs 11451, 11458 and 11464. `f65a334` with the signed local app executable `bef6638f97912c82307fdc21521d5da3ca1cb1283b8a60597aa633c389245be7` reproduced both original detector FITS byte for byte. Wasm unchanged. Canon, SER, session and Siril recipe comparison details are in [verification](verification.md).

Job 11472 could not retrieve the locked CC0 development sample. Keep the five [RAW PIXLS cases](arw-inputs.json) unverified and limit claims accordingly. The [public listing](https://rawsnap.org/cameras/sony-a7-ii) also points back to the same host. For an actual compressed-file refusal control, use [Mirrorless Comparison's Sony A7 II gallery](https://mirrorlesscomparison.com/galleries/sony-a7ii-photo-samples/) with permission to download and experiment. No photos or personal metadata in the repository. Jobs 11511 and 11515 checked only the public filenames. The first of three ARWs by name is the fireworks frame ending in `-10.ARW`. Its public listing ID has SHA-256 `4f885b9f7edd22cd8118ce255a668e96bf916ffe23e3bdf7bf6c7966482b07f3`. Download twice. Require equal bytes and ExifTool confirmation of compression before testing rejection. Do not select by reader response. If it is uncompressed it cannot count as this negative control. No change to the frozen reader. Require explicit refusal with no output in both native and ranged Wasm and repeat the existing 19 malformed cases on both.

### Real compressed negative and decision

Selection `3b19b2f` preceded acquisition. Job 11517. The two independent downloads of `A7mkII-Fireworks-04-04-15-10.ARW` both contained 25,165,824 bytes and matched SHA-256 `7e875c25aa0a0e114a050550fc5a8b265f5ab838ee4fe1670d8fdd0e6f51f17f`. ExifTool 13.55 identified ILCE-7M2, 6048 × 4024, 14-bit, sensor compression 32767. The two ILCE-7M3 controls have compression 1. The reader must refuse the compressed file even though its declared sensor dimensions and bit depth match.

Jobs 11540, 11543, 11545, 11546. Both engines refused the actual compressed file. The first refusal tests incorrectly expected a format error for the disposable oversized detector. CLI reports invalid dimensions and Wasm gives the single-plane size limit. [The test](../tests/sony_refusals.py) now checks those exact messages only for that case and retains the format errors for the other cases. [The Wasm test](../tests/sony_refusals.mjs) supplies the digest of the *damaged* file to the export, so a link mismatch cannot masquerade as format validation.

Jobs 11549, 11559 and 11566. All 39 refusals passed on `f65a334` and the `6171965` bundle, including linked and unlinked Wasm, native conversion, browser probe, inspection and full-size linear export. Every process failed explicitly or threw the expected error. No output remained. Neither the 38 damaged copies nor the compressed input changed. All six downloaded originals retained their hashes. The linked and unlinked Wasm hashes on `f65a334` are `437b718af312c7f41a72c304ea6df8c526452e3fcb10fc544323b70891e19564` and `67b5bf399c538283c78b4ed291df253471502acd9c5d1e09be0b71bc789575b7`.

After [the positive checks](#detector-and-host-checks-fixed-before-the-second-image), put the two independent downloads of each of the three named gallery files under `$cache` using prefixes `mc1-` and `mc2-`. Keep them out of Git. Use ExifTool, the same Python environment as `sony_detector.py` and Node 22 or later.

```sh
python3 -B tests/sony_refusals.py "$cli" build/site/engine.wasm "$cache"
python3 -B tests/sony_refusals.py "$cli" build/web/engine.wasm "$cache"
```

BM-126 covers broader camera, sequence and script support with explicit limits. The positive camera claim is confined to the uncompressed detector layout tested on the ILCE-7M3. The ILCE-7M2 case establishes a refusal only. The five original RAW PIXLS cases are still inaccessible and unverified. No other Sony model is validated. The [SER](ser.md#two-public-captures) and [Siril recipe](release-plan.md#bm-126--siril-recipe-interchange) checks and the [matrix](../docs/compatibility.md) complete this criterion. No claim of general RAW, sequence or script compatibility.
