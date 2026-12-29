# Blood Moon from Terminal

[Back to the user guide](../README.md) · [Formats and limitations](../tracking/NOTES.md)

Run `bloodmoon --version` to identify your installed release and `bloodmoon --help` for the command list. [Install the Mac app and CLI](../README.md#install-on-macos) together.

Only `bloodmoon` without arguments and `bloodmoon gui` open the window. All processing commands run headlessly. Paths are relative to the current directory. Existing image files are protected by default. If another export finishes first, the command exits with an error. Choose a new name and retry. The last argument `--force` permits replacement of an existing, independent export on commands that support it. An input, including a linked copy or a calibration image named in a recipe, stays protected. Keep source and destination folders stable during a run. If a volume cannot accept a new image safely, try a local folder.

Explicit input paths can be symbolic links to regular images. This includes a link in a stack or an observing list. Keep the original file and its link stable while the job runs. If a link is broken, fix it and retry. A saved session checks the target image bytes. For a restart use the same paths and targets, and choose a regular checkpoint file in a writable folder.

### Save a large linear stack

Use `.fit`, `.fits` or `.fts` for linear, planar float32 output. For example, from a folder of matched, prealigned light frames, run

```sh
bloodmoon stack mean deep.fit light-*.fits
bloodmoon info deep.fit
```

For a direct `stack` or `calibrate` using the tiled FITS engine, the CLI reads the inputs before reduction and again before publishing the master. Allow time for these checks, especially on slower disks. Keep the sources in place and unchanged. On a change warning, finish any copies or captures, verify the selected files and retry. A previous output stays untouched. This check also applies when that engine produces a raster. Input recipes, mixed formats and non-tiled methods can use a different path.

The CLI writes one complete tile at a time for supported FITS reductions in `stack`, `calibrate`, `resume` and `session stack`. Before publication it reads the staged file back and verifies the bytes. Keep enough free space beside the destination for one entire new master, even when replacing an older export. A checkpoint needs additional space for its manifest and completed tiles. Detector maps, registration and noise measurements still need working memory. During aligned calibration the native engine reuses overlapping detector corrections within the same command. They occupy memory only and expire with the job. An operation recipe, mixed formats, other output formats and the interactive editors can require the full image in memory.

If a write fails, leave the original images where they are. Free space or choose a destination on another volume, then retry with the same settings. After a forced termination the folder may contain a hidden `.blood-tmp-` file. It is an unfinished export. Resume from the `.bmresume` file and its companion tiles. Keep temporary files from other jobs intact.

### Check a large master

Use `bloodmoon info deep.fit` for the dimensions and each plane’s minimum, maximum, mean, approximate median and population standard deviation. Use `bloodmoon header deep.fit` for the retained metadata cards. Both commands check the full image before printing. For FITS they read small regions, so you can inspect a large master without loading every pixel into memory. Statistics take two passes, including two decompressions on Rice files. Leave the file unchanged until the command finishes.

### Read compressed FITS

Open a single `RICE_1` image with one row per tile. Supported types are 8-, 16- and 32-bit integers and float32 with `SUBTRACTIVE_DITHER_1` in the [four-column layout](../tracking/NOTES.md#compressed-fits). The float decoder returns the values represented by the compressed file. Keep the input for provenance.

For a supported image in an empty working directory, use

```sh
bloodmoon info exposure.fits.fz
bloodmoon process exposure.fits.fz linear.fits
bloodmoon info linear.fits
```

`.fz` is an input extension only. `process` writes a new uncompressed float32 primary image. A batch pattern of `{name}.fits` removes both filename suffixes. Use a separate output directory. Stack and Calibrate can read supported compressed and ordinary FITS together. Confirm the same detector crop, binning, gain and filters. For a night across UTC midnight, see the [NGC 1365 procedure](../tracking/lco-night.md). The web limit is 12 MP per expanded frame. See [codec limits](../tracking/NOTES.md#compressed-fits).

For raw Sinistro `central_2k_2x2` exposures with four Rice SCI amplifiers, `info`, `header` and `process` use the full active detector. For a sequence, create an empty folder and run

```sh
mkdir linear
bloodmoon batch linear '{name}.fits' -- night/*.fits.fz
```

Use these copies for tiled stacks. Each 1024 × 1024 file keeps the original uncalibrated counts, exposure time and [per-amplifier gains](../tracking/NOTES.md#sinistro-central-window). Overscan and the other extension headers stay in the original. Keep it for calibration work. Do not use `plane SCI` to extract one amplifier. This readout has no single science extension.

If the bias-corrected flat contains nonpositive samples, check the detector area before combining. For the [Cerro Tololo 2024 ON files](../tracking/2024-on.md#full-section-failure-and-common-section-check), only the first and last rows failed throughout. Prepare every bias, flat and light with the same explicit margins in a new directory. Use `bloodmoon batch field '{name}.fits' trimsec=0,1,0,1 -- linear/*.fits` after creating `field`. The margins apply in left, top, right, bottom order. Other nights need their own checks. Keep the full linear copies.

### Extract one image from an observation

An observatory file can contain a science image, a source catalogue, a mask and a map of uncertainties. With the [supported four-extension layout](../tracking/NOTES.md#explicit-observation-extraction), choose the image to save. Keep the untouched observation and use a new output name each time.

```sh
bloodmoon plane observation.fits.fz SCI field.fits
bloodmoon plane observation.fits.fz BPM mask.fits
bloodmoon plane observation.fits.fz ERR uncertainty.fits
bloodmoon header field.fits
```

`SCI` saves the recorded science values. `BPM` saves the numerical mask codes without applying them. `ERR` saves the supplied uncertainties. Consult the data provider for units and mask definitions. Each output is a single uncompressed float32 primary image. This operation does not apply the mask, propagate uncertainties, extract the `CAT` table or run the current edit. `--force` is refused. Each extension must have a unique name in that order. `EXTVER` may be omitted or set to integer 1. The Mac app and CLI accept at most 256 MiB and 67,000,000 pixels per image in this path.

Check `BMPLANE` and `BMCKSUM` in the output. `PASS` means both embedded checks on the selected input extension passed. `MISSING` means one or both checks were absent with no detected mismatch. `FAILED` means an embedded check failed. The last two states allow diagnostic extraction with a warning. Verify the archive bytes independently before using the values. A successful command confirms that the image was saved. It makes no claim about the rest of the observation or the accuracy of the instrument.

### Orion examples

Run the Orion examples from the source directory in order. The first `process` command creates `orion.fits` for the later commands. The `gui` lines open the editor. If you already have your own FITS image, use its path instead.

```sh
bloodmoon info assets/orion.jpg
bloodmoon process assets/orion.jpg orion.fits mono
bloodmoon process orion.fits detail.png crop=250,250,800,800 auto sharpen
bloodmoon stars orion.fits > peaks.csv
bloodmoon photometry assets/orion.jpg 883 1043 6
bloodmoon gui orion.fits
```

To review and select exposures in the Stack workspace, run `bloodmoon gui lights/*.fits --panel=stack` or `bloodmoon gui capture.ser --panel=stack`. Put filenames before the panel flag.

## Develop and deliver

```sh
bloodmoon gui orion.fits --panel=curves
bloodmoon process orion.fits rotated.fits rotate=270
bloodmoon process orion.fits print.tif auto ghs=2,1,0.15 curve=0.20,0.52,0.80 --depth=16
bloodmoon process orion.fits master.tif --depth=32
bloodmoon process orion.fits small.jpg auto bin=2 --quality=92
bloodmoon process assets/orion.jpg orion-16.png --depth=16 --compact --profile=srgb
```

Use `rotate` for a 90° clockwise turn or give an explicit angle with `rotate=90`, `rotate=180` or `rotate=270`. As with any CLI operation, explicit consecutive turns run in order. The editor updates its rotation in place.

## Apply one recipe to a folder

Choose **File → Save Recipe…** in the Mac editor or **Process → Recipe → Save recipe** in the [browser editor](https://bloodmoonastro.com/app/) and save the file as `look.txt`. Run the following from the directory containing both the recipe and a `lights` folder of FITS images.

```sh
mkdir -p finished
bloodmoon batch finished '{object}_{date}_{version}.png' @look.txt -- lights/*.fits
```

The `--` separator marks the start of the input paths. Batch writes new files, printing each path as it goes. It stops on the first failure and keeps the copies already written. Use a template ending in `.png`, `.jpg`, `.tif`, `.fits` or `.webp`.

On Mac, Blood Moon prepares the new file beside its destination. On exFAT this also requires an exclusive reservation for a new filename. After an interruption or a disk-full error, keep your originals, free space, choose a different name and verify the completed FITS with `bloodmoon info`. An interrupted save can leave a hidden `.blood-tmp-` file or an empty reservation. Avoid changing the destination in another app while saving. [How we tested the filesystems](../tracking/release-plan.md#alignment-reports-and-storage).

## Tune a stretch

Use `bloodmoon process orion.fits result.png @look.txt` to apply the recipe to a single image. The generated `develop=` line applies all tone settings in a single pass. Separate CLI operations each materialize a new image. `ghs=D,B,SP` uses direct stretch strength, local shape and a normalized symmetry point. D = 0 leaves tones unchanged. B = 0 is exponential and B = −1 is logarithmic. `midtones=M` maps M to 0.5. `curve=Y25,Y50,Y75` sets output levels at 25%, 50% and 75% with linear interpolation. `warmth=N` adjusts red and blue in opposite directions from −1 to 1.

Use `--strip` to remove extra FITS headers. RGB PNG, JPEG and TIFF support assigning the Mac’s sRGB or Display P3 profile via `--profile=srgb` or `--profile=p3`. Assignment labels existing samples and does not convert color spaces.

## Prepare camera frames

For a one-plane FITS containing `BAYERPAT`, use `bloodmoon process sensor.fit color.fit debayer=auto`. This reads `XBAYROFF`, `YBAYROFF` and `ROWORDER`, with zero offsets and top-down order by default. A crop, flip, mirror or quarter turn writes the new pattern for the first two stored rows. Old section cards and sky coordinates are removed. Refit the sky solution after a geometry change. For example, `bloodmoon process sensor.fit turned.fit crop=501,401,73,44 rotate=90` keeps the raw sites. Run `bloodmoon process turned.fit rgb.fit debayer=auto` on that result. Choose a manual pattern only if you know the order at the first stored sample. A direct conversion retains exposure and sky coordinates.

Use `bloodmoon stack median dark.fit darks/*.fit` for a raw master. Keep the header. Check for `ISOSPEED` before reusing the result. A `BMISO` warning means some ISO entries were absent, conflicting or invalid. Rebuild that master with consistent settings. Both role-based calibration and the `dark=` and `bias=` operations refuse an incompatible ISO. A flat can have its own ISO. The generic `sub=` operation does pixel arithmetic without calibration checks. Include only frames with the same stored pattern. An unaligned FITS mean or median keeps that pattern. A rejection map records counts. For `--align`, `--subpixel`, `--similarity`, `--correlation`, `--track` or drizzle, the engine converts the calibrated sensor array to RGB before sampling it on a new grid. To resume an aligned job from an earlier version, use a fresh checkpoint name. Old aligned tiles used different interpolation arithmetic.

For [supported Canon CR2](../tracking/m17.md) files, `bloodmoon process camera.CR2 sensor.fit` writes the full unscaled mosaic, including the optical border. Use `bloodmoon process camera.CR2 active.fit trimsec` to keep a valid camera crop, or `bloodmoon process camera.CR2 color.fit trimsec debayer=auto` for RGB. Use a new destination for each command. For large sets, `bloodmoon batch prepared "{name}.fits" trimsec -- *.CR2` prepares the raw planes for disk calibration. Create `prepared` first and check the dimensions and camera settings. Do not mix the full sensor and trimmed grid. The decoder applies no white balance, black correction or profile. EXIF local capture time remains local.

For a [supported Sony ARW](../tracking/arw.md), run `bloodmoon process camera.ARW full.fit` to keep every unscaled 14-bit RGGB sample. Check `bloodmoon info full.fit` before processing. Use `bloodmoon process full.fit crop.fit trimsec` only if you want the camera's default crop. It can differ from another reader's active area. Use the same crop on every calibration frame. `DATE-LOC` is a camera clock without a UTC offset. Orientation is recorded in `BMORIENT` and leaves the detector grid unchanged.

For a supported Bayer DNG (10, 12, 14 or 16 bits, strips or tiles, uncompressed or lossless JPEG SOF3), use `bloodmoon process sensor.dng mosaic.fit` to save linear sensor counts and BAYERPAT. Use `bloodmoon process sensor.dng color.fit debayer=auto` for RGB. A stack of DNG lights automatically demosaics after per-file recipe steps or master calibration, before registration. For a master dark or bias, first convert each calibration input to mosaic FITS, then combine without alignment. The reader applies the DNG LinearizationTable when present and sets BMLINEAR in the mosaic FITS. This changes encoded values into linear counts. Lossless JPEG requires a single interleaved scan per block with unit sampling, prediction 1–7, no point transform and no restart markers. No active-area crop, black subtraction, rotation, white balance or color correction is implicit. Validate your own camera before relying on a scientific measurement.

For a camera with a FITS TRIMSEC card, `bloodmoon batch trimmed '{name}.fits' trimsec -- *.fit` copies the indicated active rectangle in storage order to an existing folder. Sections use one-based inclusive limits. A colon selects the whole axis. To remove an additional bad column on the left use `trimsec=1,0,0,0`. Margins are left, top, right, bottom. Use identical geometry for lights and calibration frames. On a known Bayer image an odd starting offset changes the saved pattern. Only use identically trimmed lights and calibration frames. Two different crops can have the same size and pattern. Trimming, rotating and flipping keep the original detector values and copy `GAIN`, `RDNOISE`, `DARKCURR`, `SATURATE` and `MAXLIN` when present. The last two describe the camera limits. They never clip an output value. The trim updates supported sky coordinates and removes old section cards. This operation does not subtract overscan.

Use `bloodmoon flats --bias=bias.fit flat.fit` on combined raw masters to check the actual divisor. Extra columns give the zero-based inclusive bounding rectangle of all nonpositive samples after bias subtraction. Empty bounds mean none were found. See the [Feder Observatory worked example](../tracking/feder.md).

Use `bloodmoon flats *.fit` to check center level and the ratio of corner brightness to center. Each window is one eighth of the shorter dimension, capped at 64 pixels. The center and each corner use the mono or green median. The ratio uses the median of four corners and reports −1 if the center is nonpositive. Nonpositive samples are counted across all planes. This check uses raw values and cannot determine the sensor saturation level.

Use `bloodmoon quality *.fit` for CSV measurements in input order. Unknown FWHM or eccentricity is reported as −1. Measurements use the mono or green plane. The width is an estimate based on moments of bright peaks above a local sky level.

## Build calibration masters

Use `bloodmoon calibrate LLDF mean master.fit first.fit second.fit dark.fit flat.fit` for prealigned exposures. Supply one role per file in order. L means light, B bias, D raw dark and F flat. Use at least two lights. Calibration groups combine by median by default. Insert `--masters=median:mad:mean` after the output path to combine bias by median, dark by MAD clipping and flat by mean. Each group can use any of the three methods. MAD requires at least three inputs for each group that uses it and averages values within 3 × 1.4826 median absolute deviations of the pixel median. Confirm exposure, sensor, gain and temperature compatibility before running.

For summed reads, use `calibrate` and supply raw bias, dark and flat files. For example, `bloodmoon calibrate LLBDF mean result.fit --masters=median:median:median:night a.fits.fz b.fits.fz bias.fits.fz dark.fits.fz flat.fits.fz` removes a bias pedestal per read. Match the dark to the total integration time. Use the same detector mode and gain. Check `SUBREAD` and `NSUBREAD` if an input is rejected. Individual `process` subtraction steps do not infer the exposure strategy. See the [five-read check](../tracking/independent-nights.md).

For aligned or noise-weighted FITS stacks, a single calibration group can keep up to 64 MiB of detector corrections in memory. Larger corrections and multiple groups use small regions of the detector. During native registration and stacking, nearby exposures can reuse corrections from the same detector group. Each region is read in bounded pieces as needed. Keep the originals in place through the last tile. Combining several nights can take longer on slow storage.

Append `:date` to the three master settings to build separate sets for each UTC calendar date. For example, `bloodmoon calibrate LLLDD mean out.fit --masters=median:mean:median:date a1.fit b1.fit a2.fit dark-b.fit dark-a.fit` corrects three prealigned lights from dates A and B. The input dates come from DATE-OBS. Provide matching OBJECT, INSTRUME, GAIN, binning and light settings. Darks require matching EXPTIME and SET-TEMP, flats require matching FILTER. Each date needs at least one light and every calibration role used elsewhere. The app rejects incomplete groups and applies MAD limits per date. To keep a session crossing midnight together, use `--masters=median:mean:median:night`. Groups run from 12:00 UTC inclusive to 12:00 UTC exclusive the following day. Frames need `DATE-OBS` in the form `YYYY-MM-DDThh:mm:ss` with optional fractional seconds and trailing Z. A date in `DATE-OBS` plus a separate `TIME-OBS` clock also works. A complete `DATE-OBS` takes precedence. An explicit `TIMESYS` must be UTC. Dates without times, offsets, leap seconds and invalid dates are rejected in this mode. Changing the boundary invalidates a checkpoint.

If a Date or Night check fails, `Input 3` refers to the third filename after the options, including calibration files. In `calibrate` and `registration --roles=...`, match that position to the third role. For a missing role, the number identifies a light from the incomplete group. Check the indicated FITS field, the boundary and the matching frames before retrying. Group validation runs before writing a master or emitting CSV. A separate `Light 3` alignment error counts only lights.

For role-based calibration and registration, check `ISOSPEED` on the indicated input if the command stops. In a warning such as `Input 3 · ISO 200 differs from 1600`, input 3 reports ISO 200. Conflicting or invalid cards in one file produce a warning without a guessed value. Match dark and light ISO. Use the same ISO for a flat and the bias that corrects it. If that bias also corrects the lights or adjusts the dark read count, match all four roles. A missing ISO stays unknown. Check the original settings before running the command. Correct the list or select a suitable frame and retry with a fresh output name.

For a calibrated and aligned result use `bloodmoon calibrate LLDF sigma master.fit --checkpoint=night.bmresume --similarity a.fit b.fit dark.fit flat.fit`. Choose the alignment after any master and checkpoint options. `--align`, `--subpixel`, `--correlation` and `--track=DX,DY` also work. The first light defines the grid. Calibration happens in the original detector coordinates before finding stars or interpolating pixels.

To resume a prealigned FITS calibration use `bloodmoon calibrate LLDF mean master.fit --checkpoint=night.bmresume a.fit b.fit dark.fit flat.fit`. Put `--masters=...` before the checkpoint option if needed. Repeat with the same inputs, roles, settings and order. Blood validates saved tiles before reuse. If any tiles are missing, it repeats flat normalization and any required sky or alignment measurements. Choose a new output name if you already have a master.

A calibrated checkpoint with all its tiles can [replay without preparing the masters again](../tracking/night-selection.md#recovery-after-interruption). Keep every input and companion file. Missing tiles are computed again. A damaged tile or changed input stops recovery. Preserve the previous result and choose a new checkpoint name.

## Calibrate and integrate lights

The first light sets the output coordinates. Star alignment keeps a supported TAN or TAN-SIP solution from that light in the FITS result. If the calibration files come first, their sky coordinates are ignored. Drizzle doubles the resolution and rescales the solution. Use `bloodmoon sky result.fit X Y` to check a position on the final grid. [See the grid and metadata checks](../tracking/sky-geometry.md#registered-masters).

Start in a directory with `darks/`, `lights/` and `master-flat.fits`. Stacking needs at least two matching images per group.

This example assumes matched dark frames that already include bias, a pre-calibrated flat and a camera with an RGGB mosaic. Adjust the recipe for your sensor. Subtract bias separately only when the dark has already had its bias removed.

```sh
bloodmoon stack median master-dark.fits darks/*.fits
printf '%s\n' dark=master-dark.fits flat=master-flat.fits debayer=RGGB > calibrate.txt
bloodmoon stack sigma master.fits --similarity @calibrate.txt lights/*.fits
bloodmoon process master.fits final.png auto wavelet=0.6,1.1,1.2 saturation=1.15
```

A recipe contains one operation per line. Blank lines and lines beginning with `#` are ignored. In `stack`, the recipe runs on each exposure before alignment. All frames must have matching dimensions and channel counts after processing. Modes are `mean`, `median`, `trim`, `sigma`, `sum`, `min`, `max`, `weighted`, `rejection` and `drizzle`. Omit the alignment flag for an unregistered stack or use `--align` for integer shifts.

## Replay a saved observing session

Save a `.bmoon` list in **Stack** on the Mac or in the web editor. Use `session verify` before a long run. Supply every original once, including rejected exposures and calibration frames. The files can arrive in any order. Keep the names and modification times when copying a night. A SER capture supplies all its frames.

For a session from the browser, finish checking the entire list before saving. Choose **Resume checks** if interrupted. The download is named `Session.bmoon`. Substitute that name for `Night.bmoon` below and adjust the input pattern to include the original formats, such as `*.fits.fz`. [The 210-file review](../tracking/independent-nights.md#build-62-release-repeat) verified the same saved selection in the CLI with the inputs reversed.

```sh
bloodmoon session verify Night.bmoon incoming/*.fit
bloodmoon session stack Night.bmoon result.fit --checkpoint=night.bmresume incoming/*.fit
bloodmoon session stack Night.bmoon fresh.fit incoming/*.fit
```

A session saved with **Trim each frame to TRIMSEC** enabled uses format 4. `session verify` checks every file and prints the four extra margins in left, top, right, bottom order. `session stack` reads the original FITS files directly, applies the common section and extra margins, then calibrates on that grid. Supply the original files including any unchecked rows. Use **No alignment** and an unweighted tiled method. A changed crop needs a fresh checkpoint, even if both output images have the same size. Older builds reject a version 4 session. For an explicit batch crop, see `trimsec` above.

### Keep one exposure length

To keep checked lights of exactly 60 seconds, write a new session and verify it before integrating. Include all the original files again, even exposures you excluded earlier.

```sh
bloodmoon session duration Night.bmoon Sixty.bmoon 60 incoming/*.fit
bloodmoon session verify Sixty.bmoon incoming/*.fit
bloodmoon session stack Sixty.bmoon Sixty.fit incoming/*.fit
```

Each included light needs a readable positive FITS exposure time in seconds. A missing, repeated or conflicting value, no matching lights, a changed source or an existing destination stops the command. The new list keeps the order, view, bands, selected row, existing exclusions and all calibration choices. An excluded reference moves to the first retained light. An unpinned list stays unpinned. Reopen the original list to undo. Verify the target, filter, camera settings and calibration compatibility independently. [Full-night verification](../tracking/holomon.md#filter-lights-by-duration).

Apply the same detector crop and orientation to each role. To [reuse a saved median dark](../tracking/detector-window.md#reuse-a-saved-dark), leave alignment off and use shared masters with an explicit D role. A [mismatched window](../tracking/detector-window.md) stops calibration before the checkpoint is created. Keep outputs outside the input glob. To restart after interruption, repeat the second command with the same list, paths and checkpoint. If the previous result exists, choose another output. The checkpoint option works for eligible tiled FITS jobs only. Omit it for SER, camera RAW and in-memory methods. See [Stack and resume](#stack-and-resume) for checkpoint storage.

`verify` matches the complete version 3 or 4 list, including each file’s content digest. An excluded frame may be unreadable as an image. Verification does not certify metadata, alignment or calibration. `stack` applies the saved inclusion flags, roles, filters, master methods, grouping, registration and integration order. Night still requires matching metadata. A display stretch, zoom and pan never enter the linear FITS. Existing outputs are protected even if you supply `--force`. Avoid editing inputs or writing to the destination while processing.

For a [tiled FITS session](../tracking/stream-output.md#saved-session-verification-cost-protocol), the CLI also checks the blocks it reads against the saved inputs. Allow time to verify the whole set, including excluded files, before the new master appears. If a changed-file warning interrupts the run, finish any pending copies and check the originals before retrying.

If verification fails, reopen the originals in the editor. Older lists require manual inspection and a new save. Missing, extra, duplicate or changed files fail before reduction. When a browser exposes only whole seconds, versions 3 and 4 accept a unique match within that second with the same filename, byte count, sequence index and full digest. A changed timestamp in a different second needs a new session. Keep checkpoints and lists local. They can identify your files.

## Stack and resume

For Bayer inputs, `--similarity` measures star positions on the bilinear green plane, recovers missing colors on each calibrated light and then transforms the three planes. The result can include negative values near bright peaks. Use float FITS to retain them. Keep `debayer=auto` for a separate bilinear conversion. Start a new checkpoint for a rotating Bayer stack from an earlier version. To finish an old checkpoint, use the version that created it.

Try `bloodmoon stack weighted master.fit --subpixel light*.fit` for translations. The weighted mean matches each channel’s sky to the first light and estimates relative variance with adjacent differences. Put your reference first even if you omit the alignment option. For FITS without a recipe, Blood measures one light at a time and combines the result in tiles. A recipe or mixed formats can retain all decoded frames. `rejection` counts outliers from the sigma method, with zero rejections below three samples. `drizzle` doubles both dimensions with a drop width of 0.8 input pixels. Use `--similarity` for rotation and uniform scale within 10%. The engine clips each inverse-transformed square to output pixels and divides by coverage. Use inputs up to 3 MP and expect zero in uncovered pixels.

For a restartable FITS reduction run `bloodmoon resume sigma night.bmresume master.fit --correlation first.fit second.fit third.fit`. Use `--align`, `--subpixel`, `--track=DX,DY` or `--track-utc=DX,DY` for other translations, or `--similarity` for rotation and uniform scale. Omit the option for unaligned frames. Repeat the command after interruption. Give a fresh FITS output name if a completed file already exists. Mean, median, min, max, sum, trim, sigma, weighted and rejection work with checkpoints. Aligned mean divides each value by the number of contributing exposures. Missing tiles can require another registration or sky measurement pass. Allow disk space for the output and roughly four extra bytes per sample.

Use the same working directory, inputs, order and settings. The version 2 manifest stores a BLAKE3 digest covering the exact path strings, file sizes, modification times, full file contents, reducer, registration, calibration settings and tile size. It contains no readable file list. This adds two input scans to a successful restartable run. Regular stacks skip both. Restartable stacks check the FITS header and verify each block again as it is decoded, including after a pause. Keep originals unchanged while processing. A scan does not lock the files.

The adjacent `.tile.*` files contain float samples, offsets, a manifest identifier and checksums. Keep them private and use one writer per checkpoint. Missing tiles are recomputed. Mismatches and corruption stop the run before publication. If the final scan detects changed inputs, a `.changed` marker prevents reuse of potentially mixed tiles, even if you later restore the originals. Keep it with the other files. Use a new checkpoint name after such a change, after a settings change or when upgrading from a version 1 checkpoint created by 0.4.3 or earlier.

Blood Moon checks the manifest again between steps, before publishing tiles and after staging the final FITS. A missing, altered or linked manifest and a new `.changed` marker stop the run. Each new checkpoint or tile needs an unused name. Two reductions claiming the same name can conflict even with identical inputs. [Recovery tests](../tracking/night-selection.md#checkpoint-changes-during-a-run) include changes during export. The checks do not lock the directory.

## Track a moving object

Use `--track=DX,DY` for motion per included light with equal time intervals. Use `--track-utc=DX,DY` for pixels per minute between exposure midpoints, including gaps. Put the lights in time order. X increases right and Y down in the source image. Both modes use the first included light as the grid. A fixed detector rate is a linear prediction. It does not estimate an orbit or correct field rotation.

```sh
bloodmoon stack mean regular.fit --track=2,-1 t1.fit t2.fit t3.fit
bloodmoon stack mean elapsed.fit --track-utc=12,-6 t1.fit t2.fit t4.fit
bloodmoon resume mean run.bmresume tracked.fit --track-utc=12,-6,35,70 t1.fit t2.fit t4.fit
```

UTC tracking requires a FITS start time in `DATE-OBS`, or a date plus `TIME-OBS`. For example, `2024-02-29T23:59:37.125Z` and `EXPTIME=5.75` put the first midpoint at 23:59:40 UTC. A second midpoint at midnight follows 20 s later. With `12,-6` the predicted displacement is 4 pixels right and 2 up. Missing `TIMESYS` means UTC, and the optional `TIMEUNIT` must be `s`. Give a positive duration in seconds in `EXPTIME` or `EXPOSURE`. Both can occur if they agree. Resolve repeated or contradictory cards, invalid clocks and non-increasing midpoints before stacking. The error counts included lights starting at 1. Do not repair an original in place.

The saved list stores the unit, rate and optional first position. Original files supply the times on each run. Keep units unchanged for a checkpoint. Start a new checkpoint for marked UTC runs made with either earlier local centroid estimator. Keep the existing checkpoint for constant drift or per-light tracking. Calibration frames do not advance either clock. For the calendar range and fractional precision see [timing conventions](../tracking/NOTES.md#moving-target-times).

For a compact target supply its approximate starting pixel after the shift. For example, `bloodmoon stack mean tracked.fit --track=12,9.66667,178,701 ah-demo-*.fits` predicts (178,701) in the first frame and refines the position in each image. The search uses the mono or green plane and requires a distinct peak within 12 pixels of the prediction. Per-light refinement requires a peak six robust standard deviations above the local sky and support from neighboring pixels. UTC refinement compares smoothed peaks and measures a center with a window sized for the source. It can follow a broader seeing disk. When a compact elliptical Gaussian fits the peak and sloping background, the fit refines the center by up to half a pixel. If that fit is unreliable, the accepted window measurement stands. It rejects weak or elongated sources, a flat peak with four equal maximum samples, and some close pairs. Leave room around the source for sky measurement. Neither method identifies the object. Inspect the motion report and the images before using the result. The output follows the measured first centroid. Use a constant shift for diffuse targets. See the [exercise and measurements](../tracking/moving-target.md).

### Motion report

Use the same tracking option and light order as the stack. Standard output contains a CSV only after all the positions have been checked. Use a fresh destination if you redirect it. The shell can truncate a file before Blood Moon starts.

```sh
bloodmoon registration --track-utc=12,-6,35,70 t1.fit t2.fit t4.fit
bloodmoon registration --track=2,-1 --roles=BLLL bias.fit a.fit b.fit c.fit
```

`light` counts included lights from 1. `step` starts at zero and increases in included-light intervals (`light`) or elapsed minutes (`utc_minute`). `dx_px` and `dy_px` map a point on the first light to its source position on that row. For example, an offset of 2,−1 samples two pixels to the right and one up. The stack moves those samples back to the first light's grid. Read the numeric columns as double precision, including values in scientific notation. To reproduce the transform, use `dx_px` and `dy_px` directly. Keep all digits.

With a first mark, `predicted_x_px` and `predicted_y_px` follow the entered rate. `measured_x_px` and `measured_y_px` show the measured position, including on the reference. Coordinates start at (0,0). A large difference calls for checking the image. This is a detector measurement, without an orbit fit or a guarantee of identity. With no mark, the four position columns are empty. `status` is `reference` for light one, then `constant` or `refined`. Calibration frames only contribute to corrections. On failure check the named light, the clock and the mark before retrying.

## Combine monochrome exposures

Use `bloodmoon stack sho orion.fit sulfur.fit hydrogen.fit oxygen.fit` with prealigned lights that contain FITS FILTER labels. Choose `hoo` for two filters or `rgb` for ordinary red, green and blue lights. To assign filters explicitly use `bloodmoon stack sho:SHHO out.fit s.fit ha1.fit ha2.fit o.fit`. Supply one uppercase letter per light, in file order. The example averages both hydrogen frames into green. For HOO the oxygen average is used twice. Inputs require equal dimensions, linear intensity and compatible units. Calibrate each group first. For shifted, unregistered fields supply a star alignment option after the output path. Moving target alignment is unavailable for color composition. See [measurements and limitations](../tracking/narrowband.md).

## Work with sequences and channels

```sh
bloodmoon info capture.ser
bloodmoon frame capture.ser 12 frame.fits
bloodmoon stack mean group.fits --ser capture.ser 0 50
bloodmoon rgb combined.fits red.fits green.fits blue.fits
bloodmoon process combined.fits preview.png auto scnr
```

The `rgb` command takes three matching monochrome images.

### SER captures

The Mac and CLI read monochrome, uncompressed Bayer, RGB and BGR SER files. A plain open reads frame zero. The `--ser` example above starts at zero and takes 50 frames, through index 49. A mean with no alignment can stream one source at a time. Other combinations can retain all selected frames in memory.

Use `frame` with a FITS output to preserve the stored samples. Use `process frame.fits color.fits debayer=auto` on an extracted Bayer frame to make a separate color file. An unaligned mean retains the mosaic. Alignment converts Bayer data to RGB before resampling. Blood Moon keeps zero-valued measurements in a mean. See the [Siril comparison](../tracking/ser.md#controlled-comparison).

A complete optional UTC trailer supplies `DATE-OBS` per frame to 100 ns precision. A zero timestamp stays unknown. The capture supplies no exposure duration, so timestamps alone cannot enable `--track-utc`. Check the original file if the signature, declared frames or optional trailer are incomplete. Keep the original unchanged and choose a separate destination.

## Alignment report

```sh
bloodmoon registration similarity reference.fit light02.fit light03.fit > alignment.csv
```

Choose `shift`, `subpixel`, `correlation` or `similarity`. For faint fields use `bloodmoon stack mean master.fit --correlation light*.fits`. The report’s `field_score` is the normalized dot product at the integer peak before fractional refinement. The independent centroid counts can be low even when the fields agree. The app uses the same calculation with **Alignment report** in Stack. The command above measures the original lights without applying calibration or resampling. Rows start at 1 with the reference, then follow the remaining light order. The transform maps reference pixel centers to source coordinates as `(a*x - b*y + dx, b*x + a*y + dy)`.

For a calibrated report, put `--roles=` after the method, followed by any `--masters=` settings and then the original inputs. Use exactly the same order, corrections and grouping as the integration. Here the first included light is the reference.

```sh
bloodmoon registration similarity --roles=DLLF --masters=median:median:median:night dark.fit ref.fit light.fit flat.fit > calibrated.csv
bloodmoon calibrate DLLF mean master.fit --masters=median:median:median:night --similarity dark.fit ref.fit light.fit flat.fit
```

Choose a fresh CSV name. The shell opens it before the command starts. The CLI writes the report only after checking all selected bytes again. Each light has one row. Missing or rotated matches remain visible in the report so you can inspect them before committing to a stack. Use `shift`, `subpixel`, `similarity`, `correlation`, `field`, `star-field` or `joint-field`. For `pairs`, `star-pairs` and `joint-pairs` use the original or separately calibrated lights.

For exposures on both sides of a meridian flip use `--similarity`. A `rotation` row means the star positions disagree with a simple shift. Inspect a frame reported as `unmatched` before changing your input list. Failed integration reports the one-based light number in processing order, with the reference first. Calibration exposures do not count toward that number. The command leaves the destination untouched. To inspect the candidate stars in zero-based coordinates, run `bloodmoon stars light02.fit --guides`. A `sparse` profile can include unresolved detector artifacts.

The three star methods (`shift`, `subpixel` and `similarity`) check fainter, widely spaced pairs when bright stars provide too few matches. Recovery requires at least 12 distinct matches across the field, at least a third of the smaller guide list and RMS at most 0.5 pixel. Repeating shapes can make the orientation uncertain. Try a different reference with distinctive stars near the edges. Keep the original inputs and previous outputs.

Use a new checkpoint path for those methods after upgrading from an earlier matcher. The command refuses to combine previously aligned tiles with a new fit. Keep the matching version of the program if you need to finish an older checkpoint.

`matched` counts unique pairs from at most 48 guide stars within 1.5 pixels of their predicted positions. `rms_px` is the root mean squared distance for these pairs only. A tiny RMS with few stars can indicate a false match. Check `weak` rows with fewer than three pairs. An `unmatched` row has no fitted transform. Measure independent stars to estimate accuracy.

### Check distortion without sky coordinates

For a well-populated star field, measure the relative distortion directly from the pixels. Put the reference first. Use images of equal size and channel count, with a similar scale and substantial sky overlap.

```sh
bloodmoon registration star-field reference.fit light02.fit light03.fit > models.csv
bloodmoon registration star-pairs reference.fit light02.fit light03.fit > stars.csv
```

The first report maps zero-based reference pixel centers onto each light. The second reports the measured pairs and signed errors. The model needs at least 32 distinct pairs distributed across the overlap. Every fourth pair checks the fit. Compare the check RMS in pixels and look at the errors near the edges. An `unmatched` row means the stars could not establish a reliable mapping. Inspect for saturation, repeating sensor patterns and limited overlap. Try another reference with more shared stars. This report does not determine celestial coordinates or write a plate solution.

Choose **Star patterns** in either editor or pass `--star-field` when stacking. These commands create separate outputs. For the last two, supply a matching dark.

```sh
bloodmoon stack mean aligned.fit --star-field reference.fit light02.fit
bloodmoon resume mean night.bmresume restarted.fit --star-field reference.fit light02.fit
bloodmoon registration star-field --roles=LLD reference.fit light02.fit dark.fit > corrected.csv
bloodmoon calibrate LLD mean master.fit --star-field reference.fit light02.fit dark.fit
```

The reference sets the output grid. Only its existing sky coordinates can carry over. A new light needs a good match to that reference even if it matches another light. Star patterns and Solved field use eight samples per axis to interpolate between pixel centers. Values stay in floating point. Very sharp edges can have small negative lobes. This mode does not support Drizzle. Start a fresh checkpoint if you change alignment or used an earlier four- or six-sample Star patterns build. For an older Solved field checkpoint with `field/cubic64`, resume with the original build or use a new checkpoint path. Your saved observing list still opens. Changing a calibration frame or estimator can change the matches.

### Link overlapping star fields

Try **Joint stars** when some lights overlap a neighboring exposure better than the reference. Start with at least three lights of the same size and channel count. Put the reference first and keep adjacent pointings together. Use the originals or separately calibrated copies. Choose unused report names because the shell opens them first.

```sh
bloodmoon registration joint-field reference.fit middle.fit far.fit > joint.csv
bloodmoon registration joint-pairs reference.fit middle.fit far.fit > links.csv
```

Read `status` and `depth` first. A `matched` light shares stars directly with the reference. A `linked` light reaches it through one or more intermediate exposures. A depth of 2 means one intermediate. `links` counts neighbors, and `matched` in the numeric column counts measured pairs across those links. A star can occur in more than one pair. Use `track` in the second CSV to group measurements of the same star. Exposure numbers start at 1. Each row gives the measured pixel centers on those two detectors. The role applies to the whole track. `check_rms_px` and `linear_check_px` compare the chosen model with the affine joint fit using the same check stars.

Each output row maps the original reference grid to one detector. Multiply coefficients for each of `u` and `v` by `1, x, y, x², xy, y², x³, x²y, xy², y³` using the suffixes in the header. Unused coefficients are zero. Pixel centers start at zero. This is a relative alignment only. Existing sky coordinates play no part in the fit.

Each link needs at least 32 unambiguous stars spread across the image. With more than six lights the search considers the reference and the two previous lights for each exposure. A disconnected or inconsistent set stops the report before the first row. Inspect the indicated light, move a bridging exposure next to it, choose a reference with more overlap or exclude the problem light and retry. Inspect independent stars near the edges for precision work.

An `optical-quadratic` or `optical-cubic` model uses one distortion correction for the camera with separate shifts, rotations and scale for each light. Blood Moon keeps the original joint model when the shared correction cannot be measured or fails to improve the check stars. See the [development measurements](../tracking/joint-sequences.md#local-95--measured-development-result). Use a fresh checkpoint after updating from an earlier Joint stars build.

With **Mean** or **Weighted**, Blood Moon accumulates aligned lights in input order. If you interrupt the job, a [checkpoint](../tracking/joint-sequences.md#local-96--bounded-turns-and-a-verified-master) retains only complete tiles. Keep the input files, their order and the options unchanged. Resume recomputes any unfinished tile.

Use the report to check the connections before stacking. `--joint-field` is available with `stack`, `calibrate` and `resume`. The last two examples use one matching dark. `joint-pairs` accepts lights alone. For calibrated links use separately calibrated light files.

```sh
bloodmoon stack mean combined.fit --joint-field reference.fit middle.fit far.fit
bloodmoon resume mean joint.bmresume restarted.fit --joint-field reference.fit middle.fit far.fit
bloodmoon registration joint-field --roles=LLLD reference.fit middle.fit far.fit dark.fit > corrected.csv
bloodmoon calibrate LLLD mean calibrated.fit --joint-field reference.fit middle.fit far.fit dark.fit
```

The stack keeps the reference grid and its sky coordinates, if present. Each light contributes only where its detector covers the grid. The eight-sample filter reads the original or calibrated light once per resampling. Choose a method other than Drizzle. Keep alignment, settings, ordered inputs and bytes unchanged to reuse a checkpoint. Only compatible FITS reductions support tiled reads. Allow memory for the decoded sequence with a recipe, SER, other formats or channel composition.

In **Stack → Setup**, choose **Joint stars** in **Alignment**. The pair preview checks the selected light against the reference alone. Use the alignment report for the full sequence. After a failure, inspect **Review frame**. On Mac **Retry report** repeats the same raw or calibrated check with a new destination prompt. Save a `.bmoon` list to keep your order and settings.

### Check distortion between solved exposures

Use `field` to measure a map between two or more images that already carry accurate TAN or TAN-SIP sky coordinates. The reference comes first. The same stored dimensions and channel count are required after conversion of Bayer lights. Keep the original solution on every file.

```sh
bloodmoon registration field reference.fit light02.fit light03.fit > models.csv
bloodmoon registration pairs reference.fit light02.fit light03.fit > stars.csv
```

Once the report looks good, use `bloodmoon stack mean registered.fit --field reference.fit light02.fit light03.fit`. The same option works with `calibrate` and `resume`. Choose **Solved field** in either editor. The saved observing list keeps this setting. Both the overlay and CSV use uncalibrated lights. Applying master frames can change the matches and residuals. The registered FITS carries the reference sky grid. Solved field interpolates with eight samples per axis and can produce small negative lobes near sharp edges. Resume an old four-sample checkpoint with its original build. Start a new checkpoint path to use the current sampler.

The guide must locate each candidate within 1.25 pixels. The fit uses measured star centers from the green or mono plane. It needs at least 32 unique pairs spread across the image. Every fourth pair is a check. `model` says whether the affine or the quadratic predicted those checks better by the required margin. `fit_rms_px` and `check_rms_px` use separate stars. `linear_check_px` is the baseline. `unmatched` means the field failed the coverage, accuracy or stability check. Inspect that row before using the result.

The coefficients map reference pixel `x,y` to source pixel `u,v` with zero-based centers. Each row of six coefficients multiplies `1, x, y, x², xy, y²` in order. The pairs file reports the image number starting at 2, the role, both measured positions and the measured source minus the prediction in pixels. See the [Hubble comparison](../tracking/omega-centauri.md#relative-field-registration) for limits and independent checks.

## Background noise and apertures

Run `bloodmoon noise light.fit master.fit` on linear files. For each plane, it samples horizontal and vertical second differences at up to 32,768 interior pixels. It reports 1.4826 × MAD / √6 in input units. A value of −1 means insufficient pixels. This estimates independent Gaussian noise. Correlated resampling, mosaics, compression and fine detail can bias it.

`bloodmoon photometry star.fit 518 375 6` measures each plane around column 518, row 375, with a six-pixel radius. The final three CSV columns report the standard deviation of pixels in the sky ring, sky-only error of the net flux and flux divided by that error. A flat sky returns −1 for the ratio. If the aperture contains A pixels and the ring contains B pixels, the error is σ × √(A + A²/B). The second term accounts for estimating the mean background. See the [NMSU aperture uncertainty notes](https://astronomy.nmsu.edu/holtz/a535/ppt/ASTR%20535%2003%20Uncertainties%20Videos.pdf#page=64).

Use a clean ring between 1.5 and 2 aperture radii. The estimate assumes independent pixels and locally uniform background. It omits source photon noise, calibration uncertainty and covariance. Do not treat it as a complete uncertainty on calibrated magnitudes.

## Catalog photometry

Use `bloodmoon identify image.fit field.csv solved.fit` to fit a TAN solution from a local catalog of **5–24 bright stars** in the field. Use the CSV format below, brightest first. Magnitudes are ignored for identification. The solver tests both orientations using pairs among the first 12 entries and brightest 12 detections. It scores up to 32 detections and requires at least five matches and half the catalog, with a matching RMS at most 0.5 pixel. Ambiguous equal-count matches are rejected. The output adds BMSTARS and BMRMS (fit RMS in arcseconds). Confirm against a withheld star. This assumes a small, low-distortion field and a local list of likely members. No online lookup is performed.

Run `bloodmoon catalog solved.fit stars.csv 4 > measurements.csv` with a TAN solution and an aperture radius in pixels. Use up to 128 isolated sources in the same passband, with their ICRS coordinates in degrees. Replace these examples with positions from your own field.

```csv
id,ra,dec,known_mag
Comparison1,10.0,5.0,11.0
Target,10.0,5.04,?
Comparison2,10.05,5.01,11.02
```

Identifiers start with an ASCII letter or digit and may also contain spaces, dots, underscores or hyphens. The reader requires at least one standard and complete apertures including the sky annulus. It measures the mono or green plane. The zero point is the median of known minus instrumental magnitudes. RMS is the scatter about this fitted offset. One reference will always give zero RMS. This is not an independent uncertainty estimate. No color-term or atmospheric correction is applied. Use linear, unsaturated data.

A row must identify a distinct star. Two names for the same rounded pixel or positions less than half a pixel apart are refused. Keep the list within 32 KiB and include the header.

### Measure an observation with its mask and errors

Use the original [four-extension observation](#extract-one-image-from-an-observation) with a solved science image. This experimental report works directly from SCI, BPM and ERR. The CAT extension is ignored. Confirm that ERR holds **one-sigma errors in the same units as SCI** and that a zero mask means a usable sample. Missing unit labels cannot establish these conventions. Confirm them with the data provider. Verify the input independently if any embedded check is missing or fails.

Use the same `id,ra,dec,known_mag` format, adding at least a third comparison to the example above. A comparison needs a known magnitude in the observed passband. Enter `?` for each target. Keep sources isolated, more than two radii apart, with sky visible to three radii in every direction. Use a whole-pixel radius from 3 to 32. The following example makes a new temporary directory so the shell cannot truncate a previous report.

```sh
out=$(mktemp -d) &&
  bloodmoon catalog observation.fits.fz stars.csv 6 --observation > "$out/stars.csv" &&
  head "$out/stars.csv"
```

Read stdout only on success. A rejected request writes no report bytes, though shell redirection may create an empty file. Warnings go to stderr. On the Mac select **Measure FITS observation…** in Measure. In the browser choose **Measure → Extract or measure FITS → Choose observation…** then **Measure stars from CSV…**. The preview, active adjustments and the image selected for extraction do not affect the results.

- `x,y` are zero-based predicted positions. `centroid_x,centroid_y` give the refined center. `radius` and the approximate second-moment `fwhm` are in pixels.
- `flux` is the fractional aperture sum after subtracting `sky` per pixel in SCI units. `sky_pixels`, `masked` and `rejected` count accepted, unusable and clipped sky samples. `flux_error` and `snr` use the ERR map, including the sky mean.
- `role` is `reference`, `outlier` or `target`. A robust fit needs at least three consistent comparisons and a strict majority. Review `used`, `excluded` and each `residual` (known minus measured magnitude, blank for targets). `zero_point` and `rms` refer to the included comparisons.
- `mag` is the estimated magnitude in the supplied reference system. `mag_error` is the statistical flux contribution alone. `zero_error` is the fitted offset’s formal uncertainty. Neither covers all catalog, color, atmospheric, crowding or detector errors. Check independent stars before relying on accuracy.
- Review `check_sci`, `check_bpm` and `check_err` separately. `FAILED` and `MISSING` are warnings even when the report completes. Keep the original and the matching list together. See [the calculation](../tracking/NOTES.md#masked-observation-photometry) and [field tests](../tracking/standards.md).

## Identify an unknown wide field

Use a linear mono or demosaiced RGB image with well-separated stars across the field. The experimental solver needs no pointing, scale or orientation hint. Both editors and the CLI use the same local index. No catalog comes with the app.

To prepare an index, supply a UTF-8 CSV headed `id,ra,dec,mag`. Give each star a unique integer from 1 to 4,294,967,295. Use ICRS degrees at the observing epoch, right ascension in [0, 360) and declination in [−90, 90]. Smaller magnitudes rank brighter. Use finite values from −40 through 80. The limit is 150,000 rows and 16 MiB. Spread stars over the sky of interest, including the faint stars needed for checks. Every fifth data row is reserved for checking.

```sh
bloodmoon sky-index stars.csv wide.bmsky
bloodmoon blind exposure.fit wide.bmsky located.fit
```

Choose new file names. Index creation refuses replacement. The image command writes a FITS copy with the same pixels, a TAN-SIP solution and a short report on standard output. `rms_px` and `check_rms_px` are detector errors in pixels. The FITS cards `BMSTARS` and `BMCHECK` count fitted and check stars. `BMRMS` is the fit in arcseconds and `BMVRMS` is the check RMS in pixels.

For a reproducible example, from a source checkout with Python, NumPy and Astropy, the following downloads the [Hipparcos table from HEASARC](https://heasarc.gsfc.nasa.gov/W3Browse/star-catalog/hipparcos.html) once. Choose a fresh folder. The script verifies its checksum and creates an index input and an independent star list. The [research example](../tracking/sky-index.md) uses J2019.0. Account for proper motion and the brightness range of your own exposures before using a different catalog or epoch.

```sh
python3 tests/hipparcos.py hipparcos.tdat.gz reference --fetch
bloodmoon sky-index reference/index.csv hip2019.bmsky
```

On Mac, choose **Measure → Identify sky from index…**. In the web editor, first expand **Identify field & catalog photometry**. Select the `.bmsky` file. Cancel leaves the image and any earlier solution in place. On Mac use P to pause or resume and Escape to cancel. A successful fit adds a reversible Process step. Keep the original with its edit history to reopen it without the index. Reordering steps that change pixel values can invalidate the solution. Remove the solution and identify the edited field again.

Review the reported center, fit and check errors. Verify a separate star near an edge. A fit requires at least 16 stars across four quadrants and eight separate checks across at least three quadrants, with each RMS at most 0.5 pixel. The internal checks do not prove absolute accuracy. [One development field exceeds the independent limit](../tracking/sky-index.md). A small or crowded field may lack a unique match. Try a catalog better matched to the image, the guided CSV method or measured positions below.

## Sky coordinates and reference color

For a small field, identify at least three non-collinear stars and supply their zero-based pixel centers and ICRS coordinates in degrees. The first star sets the tangent point. Use more than three for a meaningful fit residual. Replace the illustrative coordinates below with your own.

```sh
bloodmoon process input.fit solved.fit solve=8,8,359.99,0,14,8,0.01,0,8,14,359.99,0.02
bloodmoon sky solved.fit 8.25 8
bloodmoon header solved.fit
```

The fit writes a TAN projection with a CD matrix. BMRMS is the tangent-plane RMS residual in arcseconds. The reader supports RA/Dec TAN and TAN-SIP in degrees with an explicit CD matrix or both CDELT values and optional PC elements. Use `bloodmoon sky image.fit X Y` to read a zero-based detector position. Both SIP axes must declare orders 2–5. Catalog positions use the numerical inverse of the forward polynomials. Ambiguous headers, unsupported distortions and failed convergence stop measurement. The fit itself remains a linear TAN fit. Crop, trim, flip, mirror and quarter turns carry the supported celestial WCS into the output pixel grid. A legacy TAN header can supply CROTA2 with both CDELT values when it has no CD or PC matrix and any CROTA1 agrees. Blood Moon writes a CD matrix. Unsupported or incomplete solutions can be omitted. Look for HISTORY in the output and run `bloodmoon sky` to confirm. Refit after binning or lens correction. See [coordinate checks](../tracking/sky-geometry.md). A manual solution needs independent check stars.

### Fit field distortion

Run `bloodmoon fitsip input.fit matches.csv solved.fit` or choose **Measure → Fit distortion from CSV**. On the web, expand **Identify field & catalog photometry**. Use a CSV headed `x,y,ra,dec` with 16–64 distinct stars in the current image. Enter zero-based X and Y in pixels from the top left and ICRS right ascension and declination in degrees. Place the first star near the center. Spread stars over the detector, including all corners. Distribute rows 4, 8, 12 and every following fourth star separately across the same area. These check stars stay out of both fits. Keep the CSV within 32 KiB. A single `fitsip` step accepts up to 8,192 bytes so all 64 stars can retain double precision in saved edits.

**Check RMS** compares the linear and quadratic models on the check stars in pixels. The quadratic model must improve RMS by at least 15% and 0.001 pixel. Any miss above two pixels, insufficient coverage or unstable geometry stops the operation. Check your correspondences and consider a linear solution if the field is already well corrected. Save a processed FITS master to retain TAN-SIP. The original pixel values stay unchanged. See [measurements on two CCD fields](../tracking/field-fit.md) and [twelve WFC3/IR exposures](../tracking/omega-centauri.md).

### Calibrate reference colors

Calibrate several reference stars with `bloodmoon fieldcolor solved.fit colors.csv 6 balanced.fit`. Use a linear RGB image with a TAN solution. Set the aperture radius in pixels, here 6. The CSV header must be `ra,dec,red_green,blue_green`. Each following row contains ICRS degrees and expected **linear flux ratios** in the instrument's bands. For example, `359.999,23.5,1.25,0.875` describes a standard with red flux 1.25 times green and blue flux 0.875 times green. Supply 3–32 stars. Keep them unsaturated, more than four radii apart and at least two radii from the image edge.

Blood Moon subtracts a sky annulus in each channel. Centroids must lie within 1.5 pixels of their predictions. The same three or more stars, constituting a majority, must give both gains within 10% of the respective medians. Their median gains scale red and blue. Green stays fixed. Review the counts and gains in Measure during the edit. The CSV coordinates and ratios travel in recipes. FITS export contains the corrected pixels. Check a withheld star and use standards appropriate to the filters and observing conditions. This operation does not transform magnitudes between photometric systems.

For a linear RGB exposure use `starcolor=X,Y,RADIUS,R/G,B/G` to match background-subtracted stellar flux ratios against a known reference. Green remains fixed. Avoid clipped or blended stars. This is a single-reference adjustment with no atmospheric correction.

## Detail and masks

Use `cosmetic=6` for isolated hot and cold pixels. The threshold is 3–30 sigma. Add `,cfa` before demosaicing a single-plane Bayer exposure. Compare before and after at full scale, especially on undersampled stars. Sensor edges and clusters are left alone.

Use `badpixels=0,0,1,0` to replace the first two samples in the top row from nearby unmasked values. Each pair is a zero-based column and row. Add `,cfa` for a raw Bayer mosaic. Apply before cropping, orientation changes and demosaicing. The nearest nonempty square up to three steps out supplies the median in each plane. A Bayer step spans two pixels to preserve the filter phase. The entire edit fails if a position is out of bounds or no good neighbors remain. Keep the operation within 4096 bytes.

For a centered Brown model use `lens=K1,K2` after Debayer. The source radius is `r × (1 + K1 × r² + K2 × r⁴)` with unit radius at the corner pixel center. Each coefficient must be within ±10 and the radial derivative must stay positive. Bilinear interpolation fills uncovered borders with zero. Crop them before stacking. A nonzero correction clears the old sky solution. Coefficients from other normalizations require conversion.

Start with `denoise=0.5`. The strength ranges from 0 to 1. The filter exchanges signal between similar pixels one and two steps apart. Each plane uses its own noise estimate. Strong differences stay sharp. A zero estimate or an image too small to estimate the noise leaves that plane unchanged. This replaces the earlier soft threshold, so a saved recipe can give different results. Keep the original linear master for measurements.

For nonnegative data try `deconv=3,2.5` for three Richardson–Lucy iterations with a Gaussian FWHM of 2.5 pixels (0.5 to 12). Use `bloodmoon psf image.fit` to estimate a circular Gaussian FWHM from at least three isolated stellar profiles on the mono or green plane. `deconv=3,auto` repeats the measurement on the current input. The estimator fits a constant local sky, peak height, center and width. It accepts widths of 1–12 px and rejects nearby peaks or poor fits. Use `bloodmoon psf image.fit --csv` to see the accepted peaks and individual widths. Avoid saturation. A noisy or crowded field can fail. Omitting the width keeps the original B-spline kernel.

Make complementary layers from the same source and strength. Add the saved star layer back to the background to check the split.

```sh
bloodmoon process linear.fit stars.fit stars=1
bloodmoon process linear.fit background.fit starless=1
bloodmoon process background.fit restored.fit add=stars.fit
```

Use **float FITS** for both layers. Integer output can clip negative residuals. The split limits detail near zero when adding the stored layers back would erase a faint signal. The star layer can include compact nebulae and leave substantial flux in the background. Measure star flux on the original image. Use `stargain=0.6` to adjust the estimated stars directly (0–3). `range=0.5` and `starmask=0.5` output soft masks. Inspect them for compact nonstellar structure.

## Pixel operations

`process` executes left to right. Perform scientific operations before display adjustments, which clip to the unit interval. FITS preserves floating-point values. TIFF defaults to unsigned 16-bit. Use `--depth=32` for float TIFF. PNG defaults to 16 bits and accepts `--depth=8` or `--compact` for higher compression at 16 bits. JPEG, WebP and PPM export 8-bit display images. JPEG quality ranges from 1 to 100.

| Purpose | Examples |
| --- | --- |
| Calibration | `bias=b.fit dark=d.fit flat=f.fit debayer=BGGR` |
| Arithmetic | `add=a.fit sub=b.fit mul=c.fit div=d.fit min=e.fit max=f.fit` |
| Geometry | `crop=0,0,500,300 rotate mirror flip bin=2` |
| Color | `mono`, `red`, `green`, `blue`, `scnr`, `saturation=1.2` |
| Detail | `median`, `blur`, `sharpen`, `wavelet=0.5,1.2`, `deconv=3` |
| Tone | `background`, `auto`, `levels=100,4095`, `asinh=12`, `exposure=0.5`, `invert` |

`header` prints retained nonstructural FITS cards. `info` reports dimensions and statistics. Pixel coordinates start at the upper left. See [NOTES.md](../tracking/NOTES.md) for metadata handling and the Blood ecosystem survey.

## Restore an edit

Use `bloodmoon process input.fits rendered.fits @input.bmedits` to apply the selected history revision including Light settings. The decoded samples must match. A regular recipe is better for applying the same settings to different images.

## Siril recipe import

Use `bloodmoon migrate geometry.ssf` to print a Blood Moon recipe or `bloodmoon process input.fit result.fit @geometry.ssf` to apply one. **Load recipe** also accepts these files on Mac and web.

Only the following lines are recognized. Blank lines and full-line comments are allowed. Remove file handling commands yourself and work from a copy of the script. Unrecognized syntax, script I/O and unsupported options reject the entire import.

| Siril | Blood Moon |
| --- | --- |
| `mirrorx` | `flip` |
| `mirrory` | `mirror` |
| `rotate 180` | `rotate=180` with or without `-nocrop` |
| `rotate 90 -nocrop`, `rotate 270 -nocrop` | `rotate=270`, `rotate=90` in FITS storage order. Both swap width and height. Siril crops a quarter turn without `-nocrop`, so import refuses that form. |
| `neg` | `invert` computes 1 − value, including signed inputs. |
| `thresh lo hi` | Adds two editable steps, `threshlo=lo` and `threshhi=hi`. Use integers with 0 ≤ lo < hi ≤ 65535. |
| `crop x y w h` | `cropbottom=x,y,w,h` using the input height at this step |
| `binxy n` | `bin=n` for integer factors 2–16 |
| `fmul k` | `fmul=k` for a positive factor. Retains finite out-of-range values. |
| `offset n` | `offset=n` adds n / 65535 then clips to 0–1. Use integers from −65535 to 65535. |
| `threshlo n`, `threshhi n` | `threshlo=n` sets a floor and `threshhi=n` sets a ceiling at n / 65535. Use integers 0–65535. |
| `requires 1.4.0`, `requires 1.4.6`, `set32bits` | Accepted as declarations |

The import limit is 32 KiB and 64 resulting steps. Both bounds of `thresh` must fit. If a line fails, your current edit stays in place.

Use the ADU operations on normalized images only. Offset can destroy physical counts. On the web use Process → Pixel math. On Mac enter the recipe token in Advanced. See the [Siril 1.4.6 command reference](https://siril.readthedocs.io/en/stable/Commands.html). These conversions were tested with plain float FITS in storage order. Check orientation on files with special row-order conventions. Use even dimensions divisible by the bin factor.
