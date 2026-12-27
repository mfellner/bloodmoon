# Blood Moon

Blood Moon is a native astrophotography editor and command-line processor for Apple Silicon. Both interfaces share the same 32-bit floating-point engine written in [Blood](https://github.com/anomalyco/blood). Processing stays on your Mac.

![Blood Moon editing the Orion Nebula on macOS](assets/studio.png)

[Orion Nebula image](https://esahubble.org/images/heic0601a/) by NASA, ESA, M. Robberto (STScI/ESA) and the Hubble Space Telescope Orion Treasury Project Team, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

**Status** · Version 0.3.1 implements a subset of [Siril](https://gitlab.com/free-astro/siril/). See [feature coverage, algorithms and limits](NOTES.md) before processing a session. Keep your original data. The [release tracker](tracking/README.md) records completed work, checks and open issues.

## Install on macOS

Use an Apple Silicon Mac with macOS 15 or later, Xcode Command Line Tools 16.3 or later and [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on PATH. The toolchain and dependency revisions are pinned. Run these commands from the checkout.

```sh
make test
make install
open "$HOME/Applications/Blood Moon.app"
"$HOME/.local/bin/bloodmoon" --help
```

The build produces a locally signed app. It installs in your user Applications folder and links the CLI into `~/.local/bin`. Add that directory to PATH if needed. To run directly from the checkout, use `blood run` or `blood run -- info assets/orion.jpg`.

## macOS menus

**Blood Moon → About Blood Moon** shows the app icon, version, build and credits, with links to [mfellner](https://github.com/mfellner) and the [repository](https://github.com/mfellner/bloodmoon).

**Blood Moon → Settings…** (⌘,) changes startup workspace, history visibility, automatic display stretch for FITS and Finder reveal after export. Changes save immediately. Turning off recent files clears the list and stops recording new paths. Clearing the list leaves your originals on disk.

**File** opens images, stacks frames, loads and saves recipes and starts single or batch exports. **View** switches workspaces with ⌘1, ⌘2 and ⌘3. Use ⌘= and ⌘− to zoom, ⌘0 to fit and ⌘I to toggle the inspector.

## Desktop workflow

1. **Library** opens recent images, files copied in Finder or the bundled Orion sample. Use ⌘O to open one or more files. Multiple selections show a filmstrip. The eight most recent paths appear in the session, with up to six shown on the welcome screen.
2. **Stack** lets you cycle alignment and integration methods before selecting files. Translation handles integer offsets. Rotation + scale estimates a similarity transform. Choose No alignment for registered images or calibration masters.
3. **Develop → Process** adds ordered steps before the final tone controls. Use the buttons or type an operation such as `deconv=5`. Click a step to edit, ↑ to move it earlier, On to bypass or × to remove. Save a recipe before closing the app or switching away from an unsaved stack. A recipe references any external calibration files by path. Keep them available and only load trusted recipes.
4. **Light** has linked levels, exposure in stops, midtones, asinh, saturation and warmth. Drag the white dots under the histogram to set black, midpoint and white. Click a value to enter a number. Double-click a slider or press Home to reset it. Shift + left/right arrows make fine adjustments. **Curves** offers three draggable points and a generalized hyperbolic stretch.
5. **Inspect** with the wheel or trackpad scroll, drag to pan, and press ⌘0 to fit. Compare using B, Split or Pair. Screen stretch temporarily replaces tone adjustments with an automatic stretch. Clipping highlights all-black pixels in blue and any saturated channel in red. The moon button opens a red viewing mode. Click to return.
6. **History** opens from the upper left of the canvas. Click an entry, use ⌘Z to undo or ⇧⌘Z to redo. Up to 64 recipe snapshots per image stay in memory. Switching between recent files restores edits within the running session. Closing the window discards unsaved work.
7. **Measure** by clicking a star. The peak snaps within four pixels. The two circles show the aperture and outer sky boundary. Measurements use the processed mono or green plane before tone mapping. The CLI reports all channels.
8. **Export** with ⌘S. Choose a preset or set the format, filename, channels, crop and scale. Export as… opens the native destination picker. Batch export… prompts for input images and a destination directory, then applies the same recipe and export settings to each file.

### Export choices

| Source | Pixels written before output crop, channel and scaling |
| --- | --- |
| Edited | Enabled processing steps and final tone controls |
| Original | Input samples before processing |
| Pipeline | Enabled steps without final tone adjustments |
| Screen | Automatic display stretch if active, otherwise Edited |

Zoom, comparison, night view, aperture rings and clipping overlays never enter an export. For linear masters use Original or Pipeline with float FITS or TIFF. Integer formats clamp samples to 0–1. Scale settings average 2×2 or 4×4 blocks and omit partial edge blocks. Crop uses zero-based pixels in the selected source.

A filename can include `{name}`, `{object}`, `{date}`, `{filter}` and `{version}`. Missing FITS values fall back to the file stem, undated and clear. The editor suggests the first available version in the initial destination. The native picker handles replacements after manual renaming or folder changes. Batch always chooses new names. Format, JPEG quality, destination and recent file paths are stored locally in `~/Library/Preferences/at.mfellner.bloodmoon.settings`.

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

### Develop and deliver

```sh
bloodmoon gui orion.fits --panel=curves
bloodmoon process orion.fits print.tif auto ghs=2,1,0.15 curve=0.20,0.52,0.80 --depth=16
bloodmoon process orion.fits master.tif --depth=32
bloodmoon process orion.fits small.jpg auto bin=2 --quality=92
bloodmoon process assets/orion.jpg detail.png --depth=16 --compact --profile=srgb
mkdir -p finished
bloodmoon batch finished '{object}_{date}_{version}.png' @look.txt -- lights/*.fits
```

Save `look.txt` from Process to replay the same steps and final tone in the CLI. The generated `develop=` line applies all tone settings in a single pass. Separate CLI operations each materialize a new image. `ghs=D,B,SP` uses direct stretch strength, local shape and a normalized symmetry point. D = 0 leaves tones unchanged. B = 0 is exponential and B = −1 is logarithmic. `midtones=M` maps M to 0.5. `curve=Y25,Y50,Y75` sets output levels at 25%, 50% and 75% with linear interpolation. `warmth=N` adjusts red and blue in opposite directions from −1 to 1.

Use `--strip` to remove extra FITS headers. RGB PNG, JPEG and TIFF support assigning the Mac’s sRGB or Display P3 profile via `--profile=srgb` or `--profile=p3`. Assignment labels existing samples and does not convert color spaces.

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
