# Implementation notes

## Baseline

The reference is [Siril at 45cfd57](https://gitlab.com/free-astro/siril/-/tree/45cfd57). Its [command table](https://gitlab.com/free-astro/siril/-/blob/45cfd57/src/core/command_list.h) includes over 200 entries including platform variants. Blood Moon implements an independent subset and translates [five geometry commands](../docs/command-line.md#siril-geometry-import). Only the optional comparison tests run Siril.

| Area | Available | Main gaps |
| --- | --- | --- |
| Data | Single primary FITS, SER frame access, PNG16, uncompressed TIFF, uncompressed 16-bit Bayer DNG strips, common 8-bit raster formats | Other RAW, compressed TIFF, XISF, compressed FITS, FITS sequences, extensions |
| Calibration | Bias, dark, per-plane normalized flat, four Bayer patterns | Dark optimization, bad-pixel maps, X-Trans |
| Alignment | Integer and subpixel translation, centroid-based rotation and uniform scale, constant target drift | Distortion, variable motion, mosaics |
| Integration | Mean, median, trimmed and robust means, sum, min, max, noise weighting, median sky matching, rejection map and similarity drizzle | Distorted fields, disk-backed aligned rejection |
| Analysis | Statistics, peak lists, aperture photometry, manual and guided TAN fit, reference-star balance, local catalog magnitude offsets | Blind solving, automatic catalog queries, light curves |
| Processing | Color planes, filters, stretches, gradient removal, masks, approximate star layers, wavelets, Gaussian or B-spline deconvolution | Learned separation, SPCC, field-dependent PSFs |
| Automation | Headless CLI and ordered text recipes | Siril command compatibility, sequence project files, interprocess API, plug-ins |

## Browser target

[Blood Moon on the web](https://bloodmoonastro.com/app/) uses the shared decoders, operation parser, development, stack and measurement code. The browser host uses full-resolution previews, a sampled RGB histogram and cancellable worker jobs. It retains the current file, frame selections and undo history in the tab. See [browser limits and deployment](../docs/web.md). The native workspace and CLI have additional features, including SER, calibration by path and batch processing.

## Conventions and limits

* The first stored pixel is (0, 0), displayed at the upper left. FITS rows stay in storage order. Check orientation before comparing coordinates to a viewer using a bottom-left origin.
* Primary FITS images have one plane or three planar channels. Supported BITPIX values are 8, 16, 32, −32 and −64. BSCALE and BZERO are applied before conversion to float32. Float64 and large integer data can lose precision. The reader rejects non-finite samples. The integer BLANK sentinel has no special treatment.
* FITS writes are uncompressed float32. Structural and scaling cards are regenerated. Extra cards are retained for pointwise processing and filters. Geometry changes, stacking, debayering and channel conversions discard extra cards. No WCS solution is inferred. Preserve original headers separately.
* Non-interlaced 16-bit PNG uses a full-precision path with all five scanline filters. Other PNG and ordinary raster formats use the RGB8 codec. TIFF input supports uncompressed contiguous mono or RGB strips, top-left orientation, either byte order and uint8, uint16 or float32 samples. TIFF output is uncompressed uint16 or float32. Input alpha and profiles are ignored. Integer outputs clamp to 0–1. PNG export defaults to 16 bits.
* GHS uses a normalized symmetric transfer around SP with fixed protection boundaries 0 and 1. D is the direct coefficient. Tool-specific logarithmic strength values from other applications may need conversion. The final tone pass applies levels and gain, asinh, GHS, midtones, point curve, saturation and warmth in that order. Channel isolation uses one plane after the curve.
* The Mac editor retains a source frame and current result plus bounded recipe history. Changing the pipeline replays enabled operations from the input. File-dependent steps reread their inputs. Replacing a calibration file can change a future replay. Use .bmedits to retain self-contained history across launches. The GUI’s quality proof encodes its viewport proxy and the size estimate reports uncompressed sample bytes.
* Statistics use population standard deviation and a 65,536-bin approximation to percentiles. Auto uses the 0.1 and 99.99 percentiles and a linked stretch based on the median. Mac preview controls operate on a sampled proxy, and export runs at full resolution. The histogram represents the displayed proxy.
* SER uses a 178-byte header and supports monochrome, Bayer IDs 8–11, RGB and BGR at up to 16 bits. Byte-order flag 0 means little-endian. Frame indices start at zero. The reader fetches only requested frames. Timestamps are ignored. Bayer input stays monochrome until you request interpolation.
* Field correlation uses the green or mono plane, B-spline smoothing at steps 1 and 2, and positive deviations above the smoothed median plus 2.5 standard deviations. A sparse dot product estimates the peak within ±64 px per axis. Full-field cosine similarity must reach 0.45 before local quadratic refinement. Inspect fixed defects, periodic structure and gradients.
* Stars are strict local maxima above median plus 2.5 standard deviations in the green or monochrome plane. Shift alignment uses up to 100 bright peaks per frame. Similarity fits a transform to 3×3 centroids with at least three matches and at least one fifth (rounded down) of the smaller set of up to 32 centroids. Integer translation requires at least five votes when both lists have 100 peaks. Candidate pairs come from the brightest 12 and must imply scale within 10% of unity. Sampling is bilinear. Isolated hot pixels can mislead either method. Check frames before integration. Reference geometry is preserved and out-of-bounds samples are excluded.
* Wavelet gains multiply up to eight à trous detail layers. A separable cubic B-spline filter with replicated borders generates the layers. Deconvolution uses 1–50 Richardson–Lucy iterations with a symmetric B-spline kernel by default, or a configurable Gaussian. It requires nonnegative input and can amplify noise.
* Trim drops one highest and one lowest sample when at least three are available. Sigma uses one pass around the median with a threshold of 4.4478 times the upper median absolute deviation. It falls back to the median for fewer than three samples. Neither method rescales frames.
* Photometry uses a circular aperture and mean sky between 1.5 and 2 times its radius. The centroid and approximate Gaussian FWHM use sky-subtracted moments. The reported instrumental magnitude is −2.5 log10(flux), with no zero point or exposure correction. The aperture must fit entirely inside the frame.
* Background subtraction interpolates the means of four corner patches. It can remove real extended emission. Use it only with suitable empty corners.
* Unaligned FITS-only stacks without a recipe or calibration use tiles for mean, median, min, max, sum, trim, sigma and rejection. Native reads sample ranges from disk. Wasm retains the input files. Decoded tiles target 8 MiB total plus scratch and output. Plain mean can also stream frames. Other modes can retain all decoded frames. Allow at least width × height × channels × 4 bytes per frame plus scratch and output buffers. Native jobs can pause and cancel between frames and disk tiles. Final batch work can block the GUI. Interrupted integrations must restart. Automatic recovery covers edits on the matching original only.

## Blood ecosystem research

[Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) supplies [GPU UI](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui), [native dialogs](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui/desktop) and [raster codecs](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/image). The native app, CLI, web engine and their numerical tests use Blood. Browser integration uses JavaScript, HTML and CSS. The official UI host links native macOS code, including Objective-C and Metal. The build uses Make and Apple packaging tools.

The [awesome-blood directory](https://github.com/hashgraph-online/awesome-blood) helped survey the ecosystem. [Bloodstained](https://github.com/avibarit/bloodstained) adds higher-level widgets. [Vein](https://github.com/AidenGeunGeun/Vein) and [DiskPulse](https://github.com/ngutman/diskpulse) are Mac application references. DiskPulse uses SwiftUI for presentation. [blood-fit](https://github.com/zaneenders/blood-fit) handles Garmin activity files. I found no compatible astronomy FITS package in those searches. No third-party project from this survey is linked.

## Sample image

[Hubble’s sharpest view of the Orion Nebula](https://esahubble.org/images/heic0601a/) by NASA, ESA, M. Robberto (Space Telescope Science Institute/ESA) and the Hubble Space Telescope Orion Treasury Project Team. The [screen JPEG](https://cdn.esahubble.org/archives/images/screen/heic0601a.jpg) is bundled unchanged under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [ESA/Hubble usage terms](https://esahubble.org/copyright/). Edited exports may change framing, color and brightness. Retain the credit and identify changes when sharing them.
