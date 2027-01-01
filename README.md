# ![Blood Moon](assets/banner.png)

**[Blood Moon Astro](https://bloodmoonastro.com/)** · [v0.4.19 preview](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.19) · [Open the editor](https://bloodmoonastro.com/app/) · [Web guide](https://bloodmoonastro.com/docs/) · [Install on Mac](#install-on-macos)

Blood Moon is an astrophotography editor for the web and Apple silicon Macs. Combine exposures, reveal faint detail in a FITS image and export a picture to share. Your images stay on your device.

**100% of the application logic is written in [Blood](https://blood-lang.org/).** That includes the Mac app, CLI, web editor and all three page generators. The same image engine runs natively on your Mac and as WebAssembly in the browser. Tune a stretch on your phone, save the recipe and [apply it to a folder of exposures](docs/command-line.md#apply-one-recipe-to-a-folder) on your Mac.

The [homepage](https://bloodmoonastro.com/#blood) works without JavaScript. The published site loads Cloudflare Web Analytics to measure visits and page performance. [Blood Web generates the HTML](landing/builder/) and CSS handles the Orion magnifier. Opening the editor loads two Blood modules and a [reusable JavaScript adapter](browser-host/) for events, files, workers and the canvas.

[Install](#install-on-macos) · [Try the Orion Nebula](#your-first-image) · [Stack exposures](#stack-exposures) · [Export](#choose-what-to-export) · [Command line](docs/command-line.md) · [Design system](docs/design-system.md)

![The Develop workspace with the Orion Nebula, edit history, RGB histogram and light controls](assets/studio.png)

## Try it in your browser

Once **Open** and **Stack** become available you can start immediately, even while Orion is loading. Choosing a local file or entering Stack stops the initial sample. A load you started yourself still has a **Cancel** button. If the engine or worker fails to start, retry **Open** or **Stack** without reloading the tab. No photo is sent to the server.

1. Visit [bloodmoonastro.com](https://bloodmoonastro.com/) and select **Open editor** to work on the Orion Nebula. Use **Open Orion stack · 4 frames** to load four separate Orion exposures with different framing, brightness and noise and try stacking. On a phone, pinch around a star to zoom. Scroll the tools below the photo in portrait or beside it in landscape. Choose **Open** for a local image, or drop multiple exposures to review a stack.
2. Try **Auto tone** and adjust **Exposure**. Use **Original** or **B** to compare. Press again to return to the previous view. For linear FITS, **Preview stretch** reveals faint signal without changing your edits. Look for **Preview only** in the caption.
3. Choose **Export**. For a photo, choose **Edited image**. For a scientific master, choose **Processed master** and FITS. Read the source, format and range beside **Download** before saving. [Compare all sources](#choose-what-to-export).

During processing, use **Cancel** in the footer to stop and return to the last result. The web editor asks before replacing edits or a new stack. **Keep current** preserves your undo history. Save important files before leaving the tab.

Use **Process → Crop** to preview a rectangle in pixels. Tool options such as Sharpen Amount and Radius, Wavelets and Denoise use labeled sliders and fields; step actions are icon buttons. The sidebar resizes from its left edge and collapses from the header. History, Save & recovery, preview stretch and the sample buttons scroll in a separate lower pane. Open **History** to revisit an earlier version with Undo and Redo or the state list. **Save history** stores up to 64 undo and redo states in a portable `.bmedits` file. Reopen the original pixels and choose **Restore history** on Mac or web. Save the original master separately. History files exclude external-file operations and have a 256 KiB limit. For crash recovery, enable **Auto-save edits** in History for the open image. Reopen the same pixels in a fresh editor and choose **Recover last**. There is one local slot per Mac account or browser profile. Editing another image with auto-save enabled can replace it. Keep separate history files for projects you want to revisit.

Tap a detail at **Fit** to zoom toward it. Drag to pan. On a narrow screen, open **Zoom** for the scale controls and choose **Done** to return. The multiplier is relative to Fit. **1:1** keeps one image pixel per CSS pixel through rotation. The viewer keeps the same point centered until it reaches the edge. In a short landscape window, look under the image for the selected exposure, its inclusion state and the reference number. **Add frames** replaces **Open** in Stack. The frame type and **Undo exclusion** can also appear in the header on short screens.

On a portrait phone, drag the divider below the image or tap **Expand photo**, **Expand tools** and **Restore layout** in the footer to cycle through sizes. Open **Help** for the guide and Mac installation instructions.

To inspect a star, choose **Measure** and tap the image or enter pixel coordinates. Use the magnifier and arrows to center the star without changing your zoom. Keep the dashed sky ring inside the frame. The readings use processed samples before Light adjustments. Changing a Process step clears them. On Mac, the result cards summarise peak, flux, FWHM and SNR, and **Export measurement CSV…** saves the current star.

For a sequence, choose **Stack → Add frames**. Preview each exposure, exclude poor shots and pin an alignment reference. When a frame row has focus, use the arrows to browse and Space to switch between Include and Exclude. The caption shows the file, inclusion, reference and preview stretch. **Lock stretch** keeps brightness comparable. **Frames → Session & folder import → Clear list** removes the rows and leaves the files on disk. Stack checks the dimensions and channels before enabling integration. **Develop** returns to the current image without losing the list. [Review and combine frames](https://bloodmoonastro.com/docs/#stack).

For a [full night in the browser](docs/web.md#large-fits-stacks), add up to 512 FITS files of up to 12 megapixels each. Choose a reference and alignment method, then Mean, Median, Maximum, Sigma clipping, Trimmed mean, Noise weighted or Rejection map. Choose **No alignment** for registered data or a detector master. Include matching calibration frames if needed. The editor checks that the files still match your review, then reads them in small batches. Cancel leaves your choices in place.

**Allow time to reopen a long night.** In a [210-file test](tracking/independent-nights.md#build-62-release-repeat), the first review took almost four minutes. After reloading in reverse order, the browser was still checking files at the four-minute test deadline. Save the `.bmoon` list after all checks finish. You can [verify and stack the list from Terminal](docs/command-line.md#replay-a-saved-observing-session) with every original, including excluded files.

For a larger **mono FITS** file, the [overview](docs/web.md#limits) shows the whole frame. Review and stack up to 64 megapixels and 256 MiB per file using **No alignment** and an unweighted method. Quality measurements and float32 FITS downloads use the original resolution. Use Mac for registration, pixel inspection or edits above 12 megapixels.

The web app needs JavaScript and WebAssembly. Mixed formats and other methods take up to 32 files, 24 megapixels combined and 160 MiB of input. Use the Mac app or CLI for larger exposures, restartable integrations, SER captures or batch exports. Select the version and eight-character revision at the bottom of the editor to see the exact source commit. See the [web guide](https://bloodmoonastro.com/docs/) or [build the site locally](landing/README.md).

## Install on macOS

**Requirements** · Apple silicon (M-series) · macOS 15 or later · Xcode Command Line Tools 16.3 or later

[Blood Moon 0.4.19](https://github.com/mfellner/bloodmoon/releases/tag/v0.4.19) (build 68) is a source preview. See the [verified build, source checksums and known limits](tracking/verification.md#published-0419-build-68). Your Mac signs the app locally. Developer ID signing and notarization are still pending. Save any work and quit earlier versions before installing. You'll use Terminal for setup, then you can launch the app from Finder or the Dock.

### 1. Prepare your Mac

If you don't already have Apple's command line tools, open **Terminal**, run `xcode-select --install` and finish the installer before continuing. If macOS says the tools are installed, you can move on.

### 2. Install Blood

Blood is the language the app is written in. Skip this step if you already have [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27). Otherwise, run the [official installer](https://github.com/anomalyco/blood/blob/v0.0.27/tools/install/install.sh) for the version Blood Moon uses.

```sh
installer=$(mktemp)
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.27/tools/install/install.sh -o "$installer" &&
  sh "$installer" --version 0.0.27
```

### 3. Download and open Blood Moon

[Download the v0.4.19 source ZIP](https://github.com/mfellner/bloodmoon/archive/refs/tags/v0.4.19.zip) and double-click it to unpack it in **Downloads**.

Run the following in Terminal. If you saved the folder elsewhere, change the first line to its location.

```sh
export PATH="$HOME/.blood/bin:$HOME/.local/bin:$PATH"
cd "$HOME/Downloads/bloodmoon-0.4.19" &&
  blood pkg fetch &&
  make install &&
  open "$HOME/Applications/Blood Moon.app"
```

The first build downloads dependencies, creates the app and opens **Library**. Check **Blood Moon → About Blood Moon** or run `~/.local/bin/bloodmoon --version` to confirm your installation. To launch it again, press **⇧⌘G** in Finder, enter `~/Applications` and double-click **Blood Moon**.

<details>
<summary>Updating, troubleshooting and removing the app</summary>

- **To update**, save your work, quit Blood Moon and repeat step 3 with the [newest release](https://github.com/mfellner/bloodmoon/releases) and its matching folder name. If you use Git, pull the changes in your checkout and run the same fetch and install commands there.
- **If Terminal can't find Blood**, run the `export PATH` line again and check `blood --version`. It should report `0.0.27`.
- **If a dependency is missing**, run `blood pkg fetch` from the directory containing `package.blood`, then retry `make install`.
- **To uninstall**, quit the app and move `~/Applications/Blood Moon.app` and its shortcut `~/.local/bin/bloodmoon` to the Trash. To remove preferences and recent paths too, delete `~/Library/Preferences/at.mfellner.bloodmoon.settings` and its optional `.recovery` file. Your images and saved recipes are separate.

</details>

## Your first image

You can try the editor without a telescope or a folder of exposures.

1. In **Library**, click **Explore sample** to open the Orion Nebula. To use your own image, press **⌘O**.
2. In **Light**, click the number beside **Exposure**, enter `0.3` and click **Set**. Try a little more **Saturation**. Double-click a slider to reset it.
3. Choose **Compare → Split view** and drag the dividing line across the nebula to compare the darker dust lanes. Try **Side by side** or press **B** for **Original**. The original uses its opening tone. Press **⌘Z** to undo an edit.
4. Press **⌘S** to open **Export**. Choose **Share**, type a name such as `Orion-first-light`, then click **Export as…** to pick a folder.

In **Develop**, point at a star and scroll to zoom around it. The Mac preview also supports a trackpad pinch over the photo. Drag to pan, click **1:1** for one image pixel per backing pixel or **Fit** for the whole field. Choose **View** for night view, full screen and the filmstrip when recent images are available. A pinch uses a quick preview until you lift your fingers. Zoom leaves edits and exported pixels unchanged.

**Does your FITS image look almost black?** Try **Preview stretch** to see faint stars without changing the saved data. When you want that look in the finished image, choose **Screen** as the export source. Use **Light → Auto tone** to start an editable stretch.

In **Develop → Process**, select a rotation angle or flip an axis. **Add effect…** opens a searchable picker; expand a tool group to try an adjustment directly. Uncheck an adjustment to compare its effect, or click its name to edit, reorder or remove it. Choosing a different angle updates the same rotation.

For an unknown wide field, try **Measure → Identify sky from index…**. On the web, expand **Identify field & catalog photometry** first. Choose a [local star index](docs/command-line.md#identify-an-unknown-wide-field). Review the center coordinates and check stars, then confirm the result against a separate catalog position. Save a FITS master to keep the coordinates. Undo removes the solution. This is experimental and [one TESS detector disagrees with its archive coordinates](tracking/sky-index.md).

Use **Measure → Identify field from CSV** for a small field with 5–24 bright stars of known RA and Dec. Put the brightest first in a [local catalog](docs/command-line.md#sky-coordinates-and-reference-color). The fit tries both image orientations and reports the number of matches and the RMS error. Check a star you left out before trusting the coordinates.

For a solved linear RGB image, open **Measure → Calibrate color from CSV**. Provide [expected R/G and B/G ratios](docs/command-line.md#sky-coordinates-and-reference-color) for 3–32 isolated standards. Check the accepted count and channel gains before applying a stretch. Use Undo or toggle **Catalog color** in Process to compare.

Measure also reports sky coordinates on a supported TAN or TAN-SIP image. Use **Process → Fit sky coordinates** on the web or **Process → Advanced** on Mac with [known catalog stars](docs/command-line.md#sky-coordinates-and-reference-color). Crop, sensor trim, flips and quarter turns [update supported coordinates](tracking/sky-geometry.md) with the pixels. Export the processed FITS image with metadata to keep the transformed solution. The original master retains its original coordinates.

If stars near the edges still miss their catalog positions, use **Measure → Fit distortion from CSV** with [16–64 measured stars](docs/command-line.md#fit-field-distortion). Keep your measured precision when entering the 64 stars. [Omega Centauri](tracking/omega-centauri.md) shows a real fit and separate validation stars. Every fourth row checks the fit. Compare the pixel errors under **Check RMS** before saving. This changes sky coordinates and preserves every image sample.

In **Process → Calibration & optics**, use **Hot & cold pixels** on individual exposures. Start at 6 sigma. Enter `6,cfa` on a raw Bayer mosaic before Debayer. Compare at 100% because unresolved stars can resemble defects. For mapped defects choose **Bad pixel map**. Supply a CSV with the header `x,y` or `cfa_x,cfa_y` for a raw Bayer frame and one zero-based column,row pair per line from the top left. The recipe stores the coordinates. Use **Lens distortion** after Debayer and before sky fitting, with coefficients calibrated for your lens.

On a nonnegative frame, choose **Deconvolution → Estimate from stars** to fit the blur width from three or more isolated stellar profiles. Enter the number of iterations, then `,auto`, or supply a width in pixels such as `3,2.5`. Start with few iterations and check for halos.

Start **Multiscale denoise** at 0.5 and compare the result at 100%. The filter now smooths small differences between nearby pixels while preserving sharp changes. Earlier recipes still open, but denoising can look different. Keep an unfiltered linear master for measurements.

Use **Stars & masks** on Mac or select a tool in **Process** online. **Star brightness** changes the estimated stellar layer without changing the background layer. **Star mask** and **Range mask** produce grayscale images. Undo or bypass the step to return to the image. These estimates can include compact nebular detail and leave star light in the background. For complementary layers, apply **Stars only** and **Reduce stars** separately to the same input at strength 1. Save each as a linear FITS master. Check the recombined image before making further edits.

Both editors can import [eleven Siril geometry and pixel math commands](docs/command-line.md#siril-recipe-import) through **Load recipe**. The importer rejects unsupported scripts as a whole.

**Use a calibrated linear master for photometry.** Sharpening or removing stars changes the light inside a small aperture. In one [62-star check](tracking/feder.md#check-aperture-flux), three deconvolution iterations raised the median measured flux inside a six-pixel radius by 27%. Measure warns when an enabled adjustment can affect flux. Display stretch and Light controls leave these readings alone.

For an isolated star, **Measure** shows the local sky variation, estimated flux error from the sky and a sky-only signal-to-noise ratio. These estimates omit source shot noise. Use [the CLI](docs/command-line.md#background-noise-and-apertures) for per-plane measurements.

With a solved FITS image open, **Measure → Identify field & catalog photometry → Measure catalog CSV** on the web or **Measure catalog CSV** on Mac reads a [local list of reference and target stars](docs/command-line.md#catalog-photometry) and saves a calibrated CSV report. The web viewer also annotates the first 24 sources. Labels stay out of exported pixels.

## Open a compressed observatory image

Choose **Open** or **Add frames** for a supported `.fits.fz`. Blood Moon reads one Rice image with a full row per tile. Supported types include 8-, 16- and 32-bit integers and [selected quantized float32 images](tracking/NOTES.md#compressed-fits). Quantization during acquisition or compression already discarded some precision. Keep the original file. The editor stops if a 32-bit detector count would lose integer precision. **Preview stretch** helps reveal the field. To preserve the sensor values, save the input as float32 FITS. Choose a new name ending in `.fits`. The output is uncompressed.

For a [Sinistro central 2 × 2 readout](docs/command-line.md#read-compressed-fits), **Open** joins the four amplifiers into one 1024 × 1024 image. The border samples are left out. Detector counts are still uncalibrated. Keep the originals and save individual linear FITS copies before stacking. A missing or failed detector checksum stops the import.

For an observation with **SCI, CAT, BPM and ERR** extensions, choose **File → Extract FITS Image** on Mac or **Measure → Extract or measure FITS** on the web. Choose science values, a bad pixel mask or uncertainties. Each save makes a separate [float32 FITS image](docs/command-line.md#extract-one-image-from-an-observation). Your current edit stays open. Keep the original with its catalogue and matching images. If you see a checksum warning, verify the original against an independent archive receipt before measuring stars.

To measure the original observation with its mask and error map, set **Radius** in Measure to 3–32 pixels. On Mac choose **Measure FITS observation…**, the file, a [star list](docs/command-line.md#measure-an-observation-with-its-mask-and-errors) and a new CSV name. On the web select the file under **Extract or measure FITS** and choose **Measure stars from CSV…**. Include at least three consistent comparison stars in the same filter. Use `?` for targets. Review excluded references, scatter and all three checksum columns before interpreting a magnitude. This experimental report leaves the open edit alone.

Use the Mac app or CLI to **edit** images above the web limit of 12 megapixels. The [NGC 1365 night](tracking/lco-night.md) includes H-alpha lights and calibrations from opposite sides of UTC midnight. Inspect each detector border before trimming. Never apply the example crop blindly to a different camera.

Use the same [detector window](tracking/detector-window.md) for all lights, bias, darks and flats. If calibration reports a mismatch, check binning and repeat the same crop and orientation from the originals. A shift of two columns can keep the Bayer pattern unchanged while moving every hot pixel.

When saving a raw master, choose **No alignment**. Use one ISO throughout each set. Blood Moon keeps the ISO when every input reports the same value. If only some of the files report ISO or the settings conflict, rebuild the master from matching files before using it as a dark or bias. Keep the FITS header with the file.

Use darks at the **same ISO** as your lights. A flat can use a different ISO if its own bias matches and the lights have matching raw darks. If one bias corrects both, use the same ISO throughout. After scanning, select a frame to check its ISO. If two settings conflict, the warning shows the indicated frame’s ISO first. If another file is selected, choose **Review frame** to inspect the conflict. Replace or exclude it before retrying. If `ISOSPEED` is missing, verify the camera setting in your acquisition log. [How the check works](tracking/m17.md#iso-safety-baseline-and-decision).

For [cameras that sum several reads](tracking/independent-nights.md), check the read count beside the exposure time after scanning. Match darks to the **total** exposure. Include bias frames when lights and darks use different read counts. A 300 s light made from five reads needs four more bias levels removed than a single-read 300 s dark supplies. Blood Moon applies that correction when stacking. Keep the raw masters and use the same camera mode and detector window throughout.

To [reuse a dark](tracking/detector-window.md#reuse-a-saved-dark), choose Median with No alignment, save the raw FITS and assign it as a dark in a shared stack. Date and Night need the timed originals. Mixed windows and resampled products cannot serve as raw detector masters.

## Keep Bayer color through calibration

For a single Bayer FITS, choose **Process → Debayer → Use file pattern**. Blood Moon reads the sensor pattern, offsets and row direction. A manual choice describes the first two rows as stored. Crop, Mirror, Flip and quarter turns update the pattern for you. If two cards disagree, check the camera settings before choosing a pattern.

To build a raw master dark or flat, combine matching FITS with **No alignment** and choose Mean or Median. **Save master** keeps the pattern so the file reopens as a mosaic. Alignment and drizzle convert each calibrated light to RGB before shifting or resizing it. Registered FITS files keep the reference light’s valid `ROWORDER` value. Check orientation when opening the master in an editor that assumes bottom-up rows. Start a **fresh checkpoint** for aligned jobs from earlier builds. The [Whirlpool example](tracking/bayer.md) explains how to check the output.

For a rotating Bayer sequence, select **Rotation + scale**. Blood Moon measures the star positions on the usual green preview, then estimates missing colors from nearby sites of the same color. Inspect bright stars at 100%. The filter can produce negative values around sharp peaks. Save a floating-point FITS to retain them. [See the detector checks](tracking/registered-color.md).

## Open a digital negative

Open a full-resolution Canon CR2 v2.0 Bayer file to see the raw detector plane. A dark border is normal. Use `trimsec` on the CLI to keep the camera’s active rectangle. To calibrate a set, crop the lights and all matching calibration files the same way. Leave the mosaic intact through calibration. Select **Process → Debayer → Use file pattern** for color. The [M17 example](tracking/m17.md) compares 5D Mark II images with LibRaw, NumPy and Siril.

Support covers the tested 12- and 14-bit lossless layouts. Small or medium RAW, CR3 and other Canon layouts need separate conversion. The camera’s local timestamp is kept as `DATE-LOC`. Supply a verified UTC clock before using Night matching. The 12 MP per-frame web limit includes the detector border. Open larger files on the Mac.

For [Sony ARW](tracking/arw.md), use a supported **uncompressed 14-bit** ILCE file. The reader keeps the full RGGB sensor, including borders, with original counts and black and white levels. It ignores the embedded JPEG. On the tested α7 III, `trimsec` takes the camera's 6000 × 4000 default crop from the 6048 × 4024 grid. The camera clock stays local. Use Mac or the CLI for calibration and color. The [web overview](docs/web.md#limits) can save the entire linear mosaic as FITS. Convert compressed Sony files separately.

Blood Moon reads a limited subset of DNG files. The sensor image must use 10-, 12-, 14- or 16-bit strips or tiles and a standard 2 × 2 Bayer pattern. Uncompressed and [some lossless JPEG camera files](tracking/release-plan.md#dng-input-check) work. A camera linearization table, when present, expands the stored codes to linear counts. Opening one image preserves the mosaic. Choose **Process → Debayer → Use file pattern** to see color. Aligning DNG lights converts each to RGB after calibration and before registration. Use matching darks and flats. The reader skips the embedded preview and applies no camera color profile, white balance or black-level correction. For other RAW formats use an external converter.

## Drop images from Finder

Drop a local image on the Mac window to open it. For several exposures, a folder or a SER sequence, drop them together to add them to **Stack**. When the current photo has edits, a zoomed view or an unsaved master, the new file goes to **Stack** and the photo stays in **Develop**. You can also use **⌘O** or the [frame list](docs/editing.md#review-a-stack).

## Stack exposures

For sky coordinates in the final FITS, choose a solved light as the reference and register on fixed stars. The [master inherits its reference grid](tracking/sky-geometry.md#registered-masters), including the matching scale for 2× drizzle. Check known stars on the reopened master. No alignment and moving-target stacks leave the sky solution unset.

After integration, choose **Save master** for a 32-bit FITS copy before edits, **Develop result** to adjust the image, or **Review frames** to revisit the same selection. Saving a master on Mac writes the original integrated FITS with its existing header. It bypasses crop, binning, channel and format preferences. Use **Export** for a derivative with your chosen settings. In the web editor, check the suggested filename and confirm the download.

Use **Frames** to choose lights and calibration frames. On Mac choose **Include all** or **Exclude all** for the whole list. **Clear list** removes all rows and leaves the files on disk. **Quality** compares exposures and filters the list. **Setup** controls alignment, residuals and integration. You can move between them without leaving the selected frame. If every included light has a valid EXPTIME, the footer totals the exposure time. Calibration and excluded frames never contribute.

For a comet or asteroid, put the lights in time order and choose **Setup → Moving target**. With equal spacing, use **Per light**. To account for a pause, skipped light or unequal exposure times, choose **Per min (UTC)** on Mac or **Min (UTC)** on the web. This uses the midpoint of each FITS exposure. Each unit keeps its own rate while you switch. For long rates, the X and Y summary rounds the display. The field, calculation and saved list keep the full rate.

Mark the object on the first and last included lights. Check the positions in between. The search recenters a compact peak within 12 pixels of the prediction. UTC tracking can follow a broader peak in noisy images. It fits the shape of the peak when there is enough detail. Start a fresh checkpoint for a marked UTC target after upgrading. It may stop on a streak, a flat top or two similar peaks. Check the indicated light before retrying. Clear the first position for constant drift. A shift of `2,-1` means two pixels right and one up per light or minute. The first included light fixes the grid even if you have pinned another reference. Check the rate and first mark after changing the list. [Try the four-frame exercise](tracking/moving-target.md) or see [UTC requirements](docs/command-line.md#track-a-moving-object).

Use **Motion report** to check how each light will shift before stacking. With calibration frames, compare **Raw motion report** and **Calibrated motion**. The first light stays fixed. Look for large differences between the predicted and measured positions, then inspect those lights. On the web, choose **Review frame** to inspect a failed measurement. **Retry report** runs the same report again. If you change the list or settings, choose the report again before stacking. Constant drift has no measured position. [Read the CSV](docs/command-line.md#motion-report).

For FITS sequences, Blood Moon checks the acquisition type in the header before falling back to filename hints. Confirm every role in **Frames**. **Scan** on Mac measures quality one file at a time. On Mac, use **↑** and **↓** to browse while a preview loads. **Space** includes or excludes the selected row even if its image is still loading. Changing rows interrupts the previous FITS preview. **Pause** keeps completed measurements. Choose **Scan** to continue. Large files can take a moment to appear, especially on slower drives. If a file fails, select it again to retry or remove the row. The web app checks files as they load. Select a light and choose **Match** or **Match group** to replace the current inclusion list with exposures sharing its target, date, filter, exposure and camera settings. Review matches before stacking. Matching keeps a compatible pinned reference. Choose **Undo match** in Quality to restore the previous checks, filter exclusions and reference before making another selection change. Browsing frames keeps this option available. Save a session to keep the current choices across restarts. **Best reference** favors sharp, round stars and more detections. You can override it.

**Match across nights** requires a target and date and ignores only the calendar date when comparing lights. Inspect the suggested calibration frames before integrating. Select a flat to check the corner-to-center brightness ratio and count of nonpositive samples. Ratios use the mono or green plane. Confirm that the sensor response is linear and unsaturated.

When you include bias, dark or flat frames, choose how to build each master. **Median** is the default. [Faster median processing](tracking/median-masters.md) applies automatically to groups of up to 64 calibration frames. **Mean** keeps every sample. **MAD** averages values within three robust standard deviations of the median and needs at least three frames of that type. Save a session to keep these choices.

To keep just one exposure length, scan the list or wait for browser checks, then select an included light. In **Quality** choose **Keep 60 s lights** for a 60-second example. The button follows the selected light. On Mac use **⌘K**. The filter only removes checked lights of other lengths. It preserves earlier exclusions and calibration frames. **Undo match** restores the choices and reference. Check the target, filters and master compatibility separately. [Example with 353 lights across midnight](tracking/holomon.md#filter-lights-by-duration).

For multiple nights, scan in **Quality** on Mac, then open **Frames → Calibration groups**. On the web use **Setup → Group by**. Choose **Shared** to pool all included calibration frames, **Date** to separate sets at midnight UTC or **Night** to separate them at noon UTC. Night keeps 23:00 and 01:00 together and requires a UTC timestamp in `DATE-OBS` or a date plus `TIME-OBS` for every frame. For Date or Night matching, select a light with a target and a valid date. A missing target leaves your selection intact. Pick a boundary outside your observing hours.

If Date or Night blocks a run, read the frame number, group date and the setting to check. **Review frame** selects the original row, including when you have excluded other files or pinned a later light. Check the header or supply the missing calibration frames. Exclude an incompatible file only if you still have a complete set. On Mac, **Retry report…** opens the calibrated report dialog again. On a short phone screen, scroll the settings for the exposure totals.

**Match group** follows the selected boundary. [Check the result](tracking/night-selection.md) for missing bias, darks or flats. If candidate files exist but none fit the selected light, check the filter, UTC grouping and detector settings. Use **Undo match** to return to the previous selection and pin. Use **Match across nights** to include compatible lights from several dates. Date and Night keep only calibration frames from groups with a matching light. Night skips frames without a UTC clock. Shared can draw compatible calibration frames from other dates. Each group needs the same calibration roles and enough frames for each master method. Check the target, sensor, gain, exposure, filter and temperature tags. Blood Moon corrects each light with its group’s masters, then combines all lights in order.

For restartable stacks on Mac, use FITS inputs. In **Setup** choose the alignment for your lights. Translation, field correlation, moving targets and rotation with scale all work with calibration frames. Choose a supported method such as Sigma clipping, then **Restartable stack → New…**. Choose a new `.bmresume` file and stack. To recover after quitting, restore the same selection, roles, master settings, order, reference and method, choose **Resume…** and stack again. Keep the `.tile.*` files beside the checkpoint. When a calibrated checkpoint already has all its tiles, Blood Moon verifies the inputs and restores the pixels without measuring flats, building masters or aligning the calibrated lights again. A missing tile triggers the work needed to fill that gap. If a tile is damaged, choose a new checkpoint. They contain processed pixels. Save your master before deleting them. After a successful restore, the status line shows the percentage of output samples read from the checkpoint. Reopen **Stack** for the exact count.

Keep a separate checkpoint for each running stack. If the checkpoint disappears, changes or gains a `.changed` warning while you work, Blood Moon stops. Keep the warning and tiles together. Check the original files and choose **New…** with another name.

**Upgrading from 0.4.3 or earlier** — start a new checkpoint. The old format cannot verify the exposures. Blood Moon now reads every source before restoring tiles and rechecks the files before showing the result. Both checks can be paused or cancelled. If it reports a mismatch, check the source files, reference and settings. If any file changed during the stack, leave the checkpoint and its companions together and use **New…** with a different name. The last good image stays open.

Keep input files unchanged until a stack finishes. The CLI checks [tiled FITS inputs](tracking/stream-output.md#input-changes-during-direct-cli-output) again before saving. On Mac, **Checking source** and **Rechecking source** also run for tiled FITS stacks without a checkpoint. If you pause during the final check, it starts again when you resume. If a file changed, wait for the capture or transfer to finish, review the frames and restart. An earlier export remains available.

For long sequences, **Mean** can read one light at a time. FITS lights without calibration use tiles for mean, median, min, max, sum, trim, sigma, weighted and rejection with all alignment modes. FITS calibration uses the same tiled methods. Flat normalization reads the flats and bias twice. Integer shift, subpixel and rotation + scale keep the reference star list between lights. Correlation and solved-field registration still need the reference image. Noise weighted measures one calibrated light at a time before combining tiles. When aligning or weighting calibrated frames, allow memory for one dark or bias and one normalized flat per group. Other methods can require the entire set in memory. Browser limits still apply.

On Mac, press **P** to pause or resume a stack and **Escape** to cancel. You can also use **Pause**, **Resume** and **Cancel** while Blood Moon reads, registers or calibrates your lights. For a long registered FITS sequence, **Combining pixels** advances within each tile. You can pause while the app gathers samples or combines them. Pause keeps the partial stack in memory until you quit. Cancel keeps your previous image, selection and reference. You can start again immediately. If a read or calculation is still finishing in the background, the new stack waits for it before writing to the same checkpoint. Before showing the result, Blood Moon prepares a preview and checks that the original files still match.

Use **Alignment report** to check the lights before stacking. With calibration frames included, choose **Raw alignment report** to inspect the originals or **Calibrated report** to measure the stars after applying the selected masters. The calibrated CSV uses the same detector correction and registration as the stack. Both list the reference first, then the remaining included lights. On Mac, choose a filename and use **P** to pause or resume and **Escape** to cancel. The Mac checks the source files again before saving. Keep the originals unchanged while it works. The existing report stays in place until the new report is ready. If another save changes the file, choose a fresh name and retry. Look for weak matches, high residuals or an unexpected rotation. [How to read the report](docs/command-line.md#alignment-report).

In **Stack → Setup** choose **SHO**, **HOO** or **RGB** to combine calibrated monochrome lights. Use **No alignment** for registered masters. Open **Frames** and check the filter for each image. On Mac, scan in **Quality** to read all FITS headers. Choose a filter manually when a label is missing. **SHO** assigns sulfur, hydrogen and oxygen to red, green and blue. **HOO** assigns hydrogen to red and oxygen to both green and blue. Matching exposures are averaged in each channel. Save a session to keep your assignments. [Try a narrowband example](tracking/narrowband.md).

For a run of overlapping pointings, try **Stack → Setup → Alignment → Joint stars**. Use at least three lights. Pin the reference and keep nearby exposures together. Each link needs 32 or more shared stars. On Mac, you can pause **Mean** or **Noise weighted** while Blood Moon combines the lights. Resume to continue from the same point. **Show pair residuals** checks one light against the reference. The [joint report](docs/command-line.md#link-overlapping-star-fields) shows whether an intermediate light connects them. The `optical-` prefix in the report means the lights shared one camera distortion model. Check independent stars near the edges. On [six reserved exposures](tracking/joint-sequences.md#local-97--reserved-visit-outcome), three had higher corner errors than a linear fit despite lower overall errors. Start a fresh checkpoint if you change alignment methods or upgrade from an earlier Joint stars build.

For star-rich exposures without a plate solution, choose **Star patterns** in **Stack → Setup**. Pin a sharp light, select another and choose **Show residuals**. Look for at least 32 shared stars spread across the field. Try **Mean** first. If alignment stops, choose **Review frame** and check the overlap with the reference. [Compare raw and calibrated alignment](docs/command-line.md#check-distortion-without-sky-coordinates) before exporting.

For exposures with accurate TAN or TAN-SIP sky coordinates, choose **Solved field** and select a reference. Inspect **Show residuals** on another light. At least 32 matching stars are required. The model uses a quadratic correction only when it predicts withheld stars more accurately. Start with **Mean**. See [field checks](docs/command-line.md#check-distortion-between-solved-exposures) for the diagnostic CSV and limits.

For a faint field where individual stars are difficult to identify, try **Field correlation**. It follows brightness patterns for translations up to 64 pixels per axis. [Try the five-exposure M13 example](tracking/m13.md).

To inspect raw alignment, select an included light other than the reference and choose **Show residuals**. Compare the calibrated CSV when using darks, flats or bias frames. Mint rings identify matched stars. Coral strokes show the direction and relative size of the remaining error. Check how many stars were matched before trusting a low RMS. These guides stay out of exports.

For a night that crosses a meridian flip, choose **Rotation + scale**. Translation and Subpixel stop when the matched stars show a half turn or too much variation for a shift. On Mac choose **View** with the indicated frame number. In the browser choose **Review frame**. Check the image before changing alignment or excluding a failed exposure with **Space**. The first failure leaves your selection, pinned reference and previous result intact.

If different stars stand out from one exposure to the next, **Rotation + scale** can also use fainter stars spread across the frame. Check for consistent residuals near the corners. A tight group in the center can hide a rotation error at the edges. Repeating patterns can give two plausible orientations. Choose a reference with distinct stars across the field and retry.

For small shifts with at least three well-separated stars, try **Subpixel**. **Noise weighted** matches each channel’s median sky to the reference and gives quieter frames more weight. With **No alignment**, set a reference to keep its sky level. Without a pin, the first included light sets the level. With a moving target, the first light always anchors the stack. **Rejection map** produces counts of rejected samples instead of a photograph. **Drizzle 2×** supports dithered translations and **Rotation + scale** with inputs up to 3 MP. Use at least three well-separated stars for rotating fields.

To remove poor exposures from the current selection, choose a metric and enter a minimum star count or maximum sky, FWHM or eccentricity. On the web open **Filter included lights**. Choose **Apply** after scanning. Unknown shape measurements stay included. **Undo filters** restores the filtered lights. Calibration rows and manual exclusions stay unchanged.

Select an exposure to see its star count, median sky, estimated major-axis FWHM and eccentricity. These measurements use the mono plane or the green channel of RGB. The display stretch has no effect on the scores. A dash means insufficient signal. On Mac, click **Stars ›** beside the filmstrip to cycle through measurements for five neighboring frames. In the web editor, use **Compare frames** and select a bar to inspect its image.

Check each role before stacking. Filenames with separate **dark**, **flat** or **bias** tokens get suggested roles. Combine matching raw darks with your lights. A dark already includes bias. When no dark is included, the bias is subtracted from the lights instead. Flats are bias-corrected if possible and normalized per channel. Leave already calibrated exposures as lights and omit calibration files.

In the web editor, **Cancel** pauses frame checks. **Resume checks** continues from the paused frame. You can also select another frame to preview it and continue checking the list. Finish the checks before saving a session, including for files you excluded.

On Mac or the web, open **Stack** and add files or a folder. On the web choose **Frames → Session & folder import → Save**. On Mac choose **Frames → Session → Save…**. This creates a small `.bmoon` file with the list order, selection, exclusions, reference, integration settings, zoom, position and any locked preview stretch. Older sessions open at Fit. In the web editor, change **Preview stretch** in **Session & folder import** to release the lock and switch between automatic and linear previews. To resume, add the same exposures and choose **Restore**. New sessions verify file contents as well as filename, size, modification time and frame index. Include the excluded files too. If an older session opens by name and date, check the originals and save again. On Mac you can pause or cancel the file checks. Keep the originals and save developed images and recipes separately.

For large mono FITS with overscan, see [detector sections in Stack](docs/web.md#large-fits-stacks). Choose **No alignment** and an unweighted method. If all checked files share a camera `TRIMSEC`, the web editor can crop that section before calibration. The crop is off by default. Check the output size and save the session to replay it on Mac or with `bloodmoon session stack`. Keep the unmodified originals.

For a large night, use the [headless FITS workflow](docs/command-line.md#save-a-large-linear-stack). The CLI writes finished tiles to disk as it works and checks the file before publishing the master. Allow space for a complete new FITS file and any checkpoints.

For a headless run, [verify and replay the session](docs/command-line.md#replay-a-saved-observing-session) with `bloodmoon session verify Night.bmoon incoming/*.fit` and `bloodmoon session stack Night.bmoon result.fit incoming/*.fit`. Supply every original once. A browser that reports whole seconds can relink only when the file match is unique and the full digest agrees.

1. Press **⌘2** and choose **Add frames…**. Select matching shots of the same target or a [SER capture](docs/command-line.md#ser-captures). If you already opened a file, **Use open file** adds its original exposures.
2. Click a filename to preview it. Use **↑** and **↓** to browse, **Space** to exclude or include a shot and **Set reference** or **⌘R** to pin a sharp guide frame for alignment. For an excluded light the button reads **Include & set reference**. Pinning it includes it again. **Remove** takes the selected frame out of the list and keeps the file on disk.
3. Choose **Translation** for small shifts, **Rotation + scale** for a rotating star field or **No alignment** for registered frames. Start with **Mean** to reduce noise. Click **Stack** with the included light count. Calibration files are separate.

To compare the same stars in successive shots, wait for a preview and press **⌘L** to lock its display stretch. Press **⌘4** for a 4× crop. **Shift** and an arrow move half a crop in that direction. Use **↑** and **↓** alone to compare the same area across frames. Press **⌘0** to fit the image and **⌘L** again to unlock. Tracking and residual views have their own overlays. Switch back to a normal preview to use the crop.

The result opens in **Develop**. Return to **Stack** to refine the selection during this session. **Export the stack before opening another image.** Choose **Archive** to save a floating-point FITS master. To apply darks, flats or a Bayer pattern to each frame before stacking, follow the [calibration example](docs/command-line.md#calibrate-and-integrate-lights).

## Choose what to export

| What you want | Source | Format |
| --- | --- | --- |
| A finished image with your edits | Edited image | JPEG or 16-bit PNG. For float on the web choose **Edited image · float**. |
| Enabled Process steps before Light | Processed master | 32-bit float FITS or TIFF |
| The input before processing | Input samples | 32-bit float FITS or TIFF |
| An automatic stretch in place of Light | Preview stretch | PNG or JPEG |

**Preview stretch** in the viewer only changes how you see the photo. Selecting it as the export source applies an automatic stretch on the web even when you turned it off in the viewer. On Mac, turning it off gives **Edited image** instead. The summary beside the final command identifies the actual output.

For a full master on Mac, choose **Archive**, keep **All** channels, **Full size** and an empty crop, then check **Include FITS headers**. Float output preserves the range at the selected step. Prior processing may already have changed it. Tone and integer output limit values to 0–1. Comparison views, clipping warnings and measurement rings stay out of exports. For a new stack, **Input samples** refers to the integrated frame. Keep the individual exposures separately.

Use a new name for each export. A Mac session or alignment report can replace a file you chose in the save dialog if the file is unchanged and available. After a disk error, free space or choose another folder and retry. If a save was interrupted, verify the result before deleting any working files. [Storage checks and limits](tracking/release-plan.md#alignment-reports-and-storage).

**To keep working later**, save a recipe with **File → Save Recipe…**. History lasts for the current session. A recipe stores the steps and settings, so keep the source image, any stacked master and referenced calibration files. Reopen the image and choose **File → Load Recipe…** to replay it.

[Editing, measurements and export options](docs/editing.md) · [Supported formats and limits](tracking/NOTES.md) · [Reproduce the benchmarks](tracking/corpus-v1.md)

## Use Terminal

The app includes `bloodmoon` in `~/.local/bin`. Run these commands from any folder to inspect the sample and save a half-size PNG to your home folder.

```sh
export PATH="$HOME/.local/bin:$PATH"
sample="$HOME/Applications/Blood Moon.app/Contents/Resources/orion.jpg"
bloodmoon info "$sample"
bloodmoon process "$sample" "$HOME/orion-preview.png" bin=2 saturation=1.15
```

If two exports use the same new image name, only the first to finish can save there. Choose a new name to retry. The Mac app also checks whether an existing destination points to an open exposure. The CLI protects existing outputs by default. Run `bloodmoon --help` or see the [command-line guide](docs/command-line.md) for batch exports, calibration, SER sequences and photometry.

## About the project

[Blood Moon](https://github.com/mfellner/bloodmoon) is an independent project by [mfellner](https://github.com/mfellner), written in [Blood](https://blood-lang.org/). The Mac app and CLI use the 32-bit floating-point engine directly. The [landing page](https://bloodmoonastro.com/) is generated in Blood with [blood-web](https://github.com/anomalyco/blood-web). The [web editor](landing/editor/) runs the controls and edit history in one Blood WebAssembly module and processes images in a separate worker. The project aims to cover the workflows photographers use in [Siril](https://gitlab.com/free-astro/siril/). Keep your current tools for other camera RAW formats, blind plate solving, automated distortion estimation and general Siril scripts. See the [validation plan and measured limits](tracking/release-plan.md).

[Compatibility](docs/compatibility.md) · [Roadmap](tracking/roadmap.md) · [Release process](docs/releasing.md) · [Release history and test results](tracking/README.md) · [Report an issue](https://github.com/mfellner/bloodmoon/issues)

The code and documentation are available under the [MIT License](LICENSE).

The bundled [Orion Nebula image](https://esahubble.org/images/heic0601a/) is credited to NASA, ESA, M. Robberto (STScI/ESA) and the Hubble Space Telescope Orion Treasury Project Team under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the credit and identify your changes when sharing an edit of the sample.