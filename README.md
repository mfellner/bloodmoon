# Blood Moon

Blood Moon is a native astrophotography editor and command-line processor for Apple Silicon. Both interfaces share the same 32-bit floating-point engine written in [Blood](https://github.com/anomalyco/blood). Processing stays on your Mac.

![Blood Moon editing the Orion Nebula on macOS](assets/studio.png)

[Orion Nebula image](https://esahubble.org/images/heic0601a/) by NASA, ESA, M. Robberto (STScI/ESA) and the Hubble Space Telescope Orion Treasury Project Team, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

**Status** · Version 0.1 implements a subset of [Siril](https://gitlab.com/free-astro/siril/). See [feature coverage, algorithms and limits](NOTES.md) before processing a session. Keep your original data.

## Install on macOS

Use an Apple Silicon Mac with macOS 15 or later, Xcode Command Line Tools 16.3 or later and [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on PATH. The toolchain and dependency revisions are pinned. Run these commands from the checkout.

```sh
make test
make install
open "$HOME/Applications/Blood Moon.app"
"$HOME/.local/bin/bloodmoon" --help
```

The build produces a locally signed app. It installs in your user Applications folder and links the CLI into `~/.local/bin`. Add that directory to PATH if needed. To run directly from the checkout, use `blood run` or `blood run -- info assets/orion.jpg`.

## Desktop workflow

1. **Open** a FITS or raster image with ⌘O. The included Orion photo is a display-ready JPEG for exploring the controls.
2. **Process** changes the working frame. Calibrate with master frames, remove gradients, reduce green, debayer RGGB data or apply detail filters. The Wavelets preset uses gains 0.4, 1.1 and 1.2. Deconvolve performs three iterations. Each operation resets display adjustments. Undo restores one previous source frame.
3. **Stack** opens a multi-file picker. In Process, click the alignment and method buttons to cycle options before selecting files. Shift handles integer offsets. Similarity handles rotation and small scale changes. Choose Align off for registered images or calibration masters.
4. **Adjust** exposure, black point, stretch, saturation and warmth. Auto sets linked levels and stretch. Click the preview to toggle a centered 2× crop. Press B to compare with the source, or ⌘Z to undo an adjustment.
5. **Measure** by clicking a star. The peak snaps within four pixels. The two circles show the aperture and outer sky boundary. Measurements use the source mono or green plane. The CLI reports all channels.
6. **Export** with ⌘S to render the adjustments and channel selection at full resolution. Zoom and Before only affect viewing. Choose **Save source as FITS** in Process to retain the working pixels without applying display adjustments.

## Command line

Only `bloodmoon` without arguments and `bloodmoon gui` open the window. All processing commands run headlessly. Paths are relative to the current directory. Existing files are protected unless the last argument is `--force`.

```sh
bloodmoon info assets/orion.jpg
bloodmoon process assets/orion.jpg orion.fits mono
bloodmoon process orion.fits detail.png crop=250,250,800,800 auto sharpen
bloodmoon stars orion.fits > peaks.csv
bloodmoon photometry assets/orion.jpg 883 1043 6
bloodmoon gui orion.fits
```

### Calibrate and integrate lights

This example assumes matched dark frames that already include bias, a pre-calibrated flat and a camera with an RGGB mosaic. Adjust the recipe for your sensor. Subtract bias separately only when the dark has already had its bias removed.

```sh
bloodmoon stack median master-dark.fits darks/*.fits
printf '%s\n' dark=master-dark.fits flat=master-flat.fits debayer=RGGB > calibrate.txt
bloodmoon stack sigma master.fits --similarity @calibrate.txt lights/*.fits
bloodmoon process master.fits final.png auto wavelet=0.6,1.1,1.2 saturation=1.15
```

A recipe contains one operation per line. Blank lines and lines beginning with `#` are ignored. In `stack`, the recipe runs on each exposure before alignment. All frames must have matching dimensions and channel counts after processing. Modes are `mean`, `median`, `trim`, `sigma`, `sum`, `min` and `max`. Omit the alignment flag for an unregistered stack or use `--align` for integer shifts.

### Work with sequences and channels

```sh
bloodmoon info capture.ser
bloodmoon frame capture.ser 12 frame.fits
bloodmoon stack mean group.fits --ser capture.ser 0 50
bloodmoon rgb combined.fits red.fits green.fits blue.fits
bloodmoon process combined.fits preview.png auto scnr
```

The SER range is a zero-based starting index and a frame count. A plain open reads frame zero. Stacking holds the selected frames in memory.

### Pixel operations

`process` executes left to right. Perform scientific operations before display adjustments, which clip to the unit interval. FITS preserves floating-point values. PNG, JPEG, WebP and PPM export 8-bit display images.

| Purpose | Examples |
| --- | --- |
| Calibration | `bias=b.fit dark=d.fit flat=f.fit debayer=BGGR` |
| Arithmetic | `add=a.fit sub=b.fit mul=c.fit div=d.fit min=e.fit max=f.fit` |
| Geometry | `crop=0,0,500,300 rotate mirror flip bin=2` |
| Color | `mono`, `red`, `green`, `blue`, `scnr`, `saturation=1.2` |
| Detail | `median`, `blur`, `sharpen`, `wavelet=0.5,1.2`, `deconv=3` |
| Tone | `background`, `auto`, `levels=100,4095`, `asinh=12`, `exposure=0.5`, `invert` |

`header` prints retained nonstructural FITS cards. `info` reports dimensions and statistics. Pixel coordinates start at the upper left. See [NOTES.md](NOTES.md) for metadata handling and the Blood ecosystem survey.
