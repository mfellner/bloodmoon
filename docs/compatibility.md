# Astrophotography workflow compatibility

Blood Moon 0.4.2 preview · 28 December 2026. **Measured** means the named operations ran on the same Apple silicon Mac. **Interface** means the input controls were inspected in Chrome at 390 × 844. A file chooser advertising a format does not establish decoding quality or speed.

| Workflow | Blood Moon Mac and CLI | Blood Moon web | Comparison and limits |
| --- | --- | --- | --- |
| Review and calibrate a night | FITS, Date or Night groups, shared masters, checkpointed tiles. On Mac, Undo match restores the prior selection. | Undo match and portable selection. 32 files, 12 MP per frame, 24 MP included and 160 MiB combined. | [Holomon](../tracking/holomon.md) measured on CLI with independent NumPy. [OriginStack](https://originstack.site/stack-in-browser.html) interface offers a session folder or files, log and progress picture. Its chooser includes FZ, XISF, SER and AVI. Those formats are gaps on Blood Moon web. |
| Move a Siril recipe | Nine [commands](command-line.md#siril-recipe-import), reject unsupported scripts | Same importer | [Siril 1.4.6](https://siril.org/download/2026-12-17-siril-1-4-6/) measured against synthetic data. Eight geometry and pixel operations matched exactly and binxy differed by at most 5.97 × 10⁻⁸. No general script execution or .seq project migration. |
| DSLR | Selected Bayer DNG including lossless JPEG | Same decoder within limits | [Camera fixtures](../tracking/release-plan.md#dng-input-check) are individual negatives. Canon CR2 and CR3 and Nikon NEF still need native support. |
| Narrowband | Register and combine assigned mono channels | Same SHO, HOO and RGB | [Orion](../tracking/narrowband.md) measured with processed tiles. Native and Wasm identical, Siril rgbcomp relative error below 6 × 10⁻⁸ after scale correction. Full raw filter sequence pending. |
| Moving objects | Constant drift or two marked positions with local refinement | Same on short sequences | [Four real frames](../tracking/moving-target.md) measured. Siril comparison covers the unregistered mean, maximum absolute difference 0.000027 input units. No matched moving reduction yet. |
| Planetary | SER on Mac, quality filters, global registration | Individual stills | [Eise](https://eise.app/) interface offers a Jupiter sample, planet or surface target and best-frame percentage. [Its documentation](https://eise.app/about/) describes local dewarping. Blood Moon lacks that workflow. |
| Solve and measure | Guided local star matching, TAN and quadratic TAN-SIP, aperture photometry | Same with local CSV files | [Field tests](../tracking/field-fit.md) do not establish blind solving, independent color accuracy or general wide-field correction. |

Run [corpus v1](../tracking/corpus-v1.md) for the numerical comparisons. See the [verification ledger](../tracking/verification.md) for outstanding matched timing, memory, interaction and scientific tests. No end-to-end speed or accuracy ranking follows from these checks.
