# Implementation notes

## Baseline

The reference is [Siril at 45cfd57](https://gitlab.com/free-astro/siril/-/tree/45cfd57). Its [command table](https://gitlab.com/free-astro/siril/-/blob/45cfd57/src/core/command_list.h) includes over 200 entries including platform variants. This project implements an independent subset. It does not execute Siril or consume Siril scripts.

| Area | Available | Main gaps |
| --- | --- | --- |
| Data | Single primary FITS, SER frame access, common 8-bit raster formats | RAW, TIFF, XISF, compressed FITS, FITS sequences, extensions |
| Calibration | Bias, dark, per-plane normalized flat, four Bayer patterns | Dark optimization, bad-pixel maps, X-Trans |
| Alignment | Integer displacement voting, centroid-based rotation, translation and uniform scale | Distortion, moving targets, mosaics |
| Integration | Mean, median, trimmed and robust means, sum, min, max | Drizzle, weighting, normalization, disk-based integration |
| Analysis | Statistics, peak lists, single-object aperture photometry | Catalogs, plate solving, WCS updates, calibrated photometry, light curves |
| Processing | Color planes, filters, levels, asinh, gradient removal, wavelets, fixed-PSF deconvolution | Masks, star separation, SPCC, generalized hyperbolic stretch, fitted PSFs |
| Automation | Headless CLI and ordered text recipes | Siril command compatibility, sequence project files, interprocess API, plug-ins |

## Conventions and limits

* The first stored pixel is (0, 0), displayed at the upper left. FITS rows stay in storage order. Check orientation before comparing coordinates to a viewer using a bottom-left origin.
* Primary FITS images have one plane or three planar channels. Supported BITPIX values are 8, 16, 32, −32 and −64. BSCALE and BZERO are applied before conversion to float32. Float64 and large integer data can lose precision. The reader rejects non-finite samples. The integer BLANK sentinel has no special treatment.
* FITS writes are uncompressed float32. Structural and scaling cards are regenerated. Extra cards are retained for pointwise processing and filters. Geometry changes, stacking, debayering and channel conversions discard extra cards. No WCS solution is inferred. Preserve original headers separately.
* Raster inputs use Blood's image codec and are treated as RGB8, even for higher-depth PNG. Alpha and color profiles are ignored. Raster exports clamp each sample to [0, 1] and quantize to 8 bits. Use FITS throughout calibration and integration.
* Statistics use population standard deviation and a 65,536-bin approximation to percentiles. Auto uses the 0.1 and 99.99 percentiles and a linked stretch based on the median. Preview controls operate on a sampled proxy, and export runs at full resolution. The histogram represents the displayed proxy.
* SER uses a 178-byte header and supports monochrome, Bayer IDs 8–11, RGB and BGR at up to 16 bits. Byte-order flag 0 means little-endian. Frame indices start at zero. The reader fetches only requested frames. Timestamps are ignored. Bayer input stays monochrome until you request interpolation.
* Stars are strict local maxima above median plus 2.5 standard deviations in the green or monochrome plane. Shift alignment uses up to 100 bright peaks per frame. Similarity fits a transform to 3×3 centroids with at least three matches among the 32 brightest stars. Candidate pairs come from the brightest 12 and must imply scale within 10% of unity. Sampling is bilinear. Isolated hot pixels can mislead either method. Check frames before integration. Reference geometry is preserved and out-of-bounds samples are excluded.
* Wavelet gains multiply up to eight à trous detail layers. A separable cubic B-spline filter with replicated borders generates the layers. Deconvolution uses 1–50 Richardson–Lucy iterations and a fixed symmetric B-spline point spread function with approximately one pixel of standard deviation. It requires nonnegative input and can amplify noise.
* Trim drops one highest and one lowest sample when at least three are available. Sigma uses one pass around the median with a threshold of 4.4478 times the upper median absolute deviation. It falls back to the median for fewer than three samples. Neither method rescales frames.
* Photometry uses a circular aperture and mean sky between 1.5 and 2 times its radius. The centroid and approximate Gaussian FWHM use sky-subtracted moments. The reported instrumental magnitude is −2.5 log10(flux), with no zero point or exposure correction. The aperture must fit entirely inside the frame.
* Background subtraction interpolates the means of four corner patches. It can remove real extended emission. Use it only with suitable empty corners.
* All sequence frames are resident in RAM. Allow at least width × height × channels × 4 bytes per frame plus scratch and output buffers. Large jobs can block the GUI. There is no cancellation or crash recovery.

## Blood ecosystem research

[Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) supplies [GPU UI](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui), [native dialogs](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui/desktop) and [raster codecs](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/image). All application and test sources are Blood. The official UI host links native macOS code, including Objective-C and Metal. The build uses Make and Apple packaging tools.

The [awesome-blood directory](https://github.com/hashgraph-online/awesome-blood) helped survey the ecosystem. [Bloodstained](https://github.com/avibarit/bloodstained) adds higher-level widgets. [Vein](https://github.com/AidenGeunGeun/Vein) and [DiskPulse](https://github.com/ngutman/diskpulse) are Mac application references. DiskPulse uses SwiftUI for presentation. [blood-fit](https://github.com/zaneenders/blood-fit) handles Garmin activity files. I found no compatible astronomy FITS package in those searches. No third-party project from this survey is linked.

## Sample image

[Hubble’s sharpest view of the Orion Nebula](https://esahubble.org/images/heic0601a/) by NASA, ESA, M. Robberto (Space Telescope Science Institute/ESA) and the Hubble Space Telescope Orion Treasury Project Team. The [screen JPEG](https://cdn.esahubble.org/archives/images/screen/heic0601a.jpg) is bundled unchanged under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [ESA/Hubble usage terms](https://esahubble.org/copyright/). Edited exports may change framing, color and brightness. Retain the credit and identify changes when sharing them.
