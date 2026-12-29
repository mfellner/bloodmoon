# Sony ARW reader · BM-126

This is the camera RAW part of the existing [interchange gate](v1-acceptance.md), alongside [SER sequences](ser.md) and [Siril recipes](release-plan.md#bm-126--siril-recipe-interchange). [Sony's RAW guide](https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001661967.html) distinguishes compressed and uncompressed capture. The first target is the uncompressed 14-bit ILCE sensor plane. Never accept an embedded preview, compressed stream or uncertain layout as uncompressed data.

## Selection before download

Use the [public repository](https://raw.pixls.us/) metadata snapshot SHA-256 `7f5832461c703641e377ed53f37597049efbe40e535b9eea1f4cf3a00255b169`. Filter on CC0, Sony, full-frame 3:2, 14-bit and at most 25 MP. For development select ILCE-7M2 (851) and ILCE-7M3 (2418), with a compressed negative control from the same 7M2 (967). Reserve ILCE-9 (1542) and ILCE-7SM3 (5417) until decoder and sample comparisons are fixed. These camera tests make no deep-sky quality claims. No embedded GPS, serial numbers, individual identities or images in evidence.

Require the published file digests, exact geometry, every unscaled detector sample and channel order against independent [LibRaw](https://www.libraw.org/docs/API-datastruct-eng.html) decoding and byte extraction. Check the original capture clock, exposure and ISO with ExifTool when available. Preserve the detector grid and Bayer phase in FITS before calibration or demosaic. Report active and full sizes separately. Do not assign UTC to a local timestamp. Verify refusal before writes on unsupported packing, ambiguous directory or phase, oversized or truncated data, and changed source. Reopen, collision and source integrity are required. Exercise the same Blood decoder in the Mac app, CLI and Wasm, with explicit disclosure of any web size limit. Retain the previous CR2, TIFF and DNG checks.

The following [selection](arw-inputs.json) records the source URLs and digests before image access.
