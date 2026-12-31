# Editing in Blood Moon

[Back to the user guide](../README.md) · [Command-line guide](command-line.md)

These instructions cover the Mac app. For touch controls and browser downloads, see the [web editor guide](https://bloodmoonastro.com/docs/).

Use **Blood Moon → About Blood Moon** to check your version. The [release history](https://github.com/mfellner/bloodmoon/releases) lists source downloads and known limits.

## Workspaces and shortcuts

**Blood Moon → About Blood Moon** shows the app icon, version, build and credits, with links to [mfellner](https://github.com/mfellner) and the [repository](https://github.com/mfellner/bloodmoon).

**Blood Moon → Settings…** (⌘,) changes startup workspace, history visibility, automatic preview stretch for FITS and Finder reveal after export. Changes save immediately. Turning off recent files clears the list and stops recording new paths. Clearing the list leaves your originals on disk.

**File** opens images, stacks frames, loads and saves recipes and starts single or batch exports. **View** switches workspaces with ⌘1, ⌘2 and ⌘3. Use ⌘= and ⌘− to zoom, ⌘0 to fit and ⌘I to toggle the inspector.

## Working with an image

1. **Library** opens recent images, files copied in Finder or the bundled Orion sample. Use ⌘O to open one or more files. Multiple selections show a filmstrip. The app remembers up to eight paths and shows up to six on the welcome screen.
2. **Stack** opens a [frame list](#review-a-stack) where you can compare exposures before combining them.
3. **Develop → Process** keeps an [ordered list of adjustments](#edit-a-processing-recipe) that runs before the final Light and Curves controls.
4. **Light** has linked levels, exposure in stops, midtones, asinh, saturation and warmth. Each row keeps its label, track and editable value together; click a value to enter a number. **Auto tone** changes the edit and can be undone. **Reset tone** restores the starting values. Drag the white dots under the histogram to set black, midpoint and white. Double-click a slider or press Home to reset it. Shift + left/right arrows make fine adjustments. **Curves** offers three draggable points and a generalized hyperbolic stretch, each with its own **Reset** button. Page Up and Page Down scroll the settings while the inspector tabs stay in place.
5. **Inspect** with the wheel or trackpad scroll, drag to pan and press ⌘0 to fit. Compare using **Original** (B), **Split view** or **Side by side**. Original uses the opening tone. **Preview stretch** reveals faint signal without changing your edits. The histogram describes the rendered preview before clipping and night overlays. Split view includes both sides, and Side by side uses the right preview. **Clipping** highlights all-black pixels in blue and any saturated channel in red. Choose **View → Night view** to use the red display. Click or press Escape to return.
6. **Save history…** keeps the undo and redo list in a `.bmedits` file. Open the same original or unmodified FITS master before **Restore history…**. This replaces the current edit list. Keep a separate copy before restoring. Use a trusted recipe for steps that read calibration files.

7. **Auto-save edits** is opt-in for the current image. Each completed change updates one local slot. Open the matching original in a fresh app and use **Recover last**. Choose **Stop & erase** to clear it. External-file edits pause automatic recovery.

8. **History** opens from the upper left of the canvas. Use the Undo and Redo icon buttons at the top of the panel or ⌘Z and ⇧⌘Z. Click an entry to return to an earlier edit. Save & recovery holds history files and the opt-in auto-save control in a separate disclosure. Up to 64 recipe snapshots per image stay in memory. Switching between recent files restores edits within the running session. Closing the window discards unsaved work.
9. **Measure** by clicking a star. The peak snaps within four pixels. The two circles show the aperture and outer sky boundary. Measurements use the processed mono or green plane before tone mapping. The result cards show peak, flux, FWHM and sky-only SNR; **Export measurement CSV…** saves the current star. The CLI reports all channels.
10. **Export** with ⌘S. Choose a preset or set the format, filename, channels, crop and scale. Export as… opens the native destination picker. Batch export… prompts for input images and a destination directory, then applies the same recipe and export settings to each file.

## Bring files in from Finder

Drag one local image into **Library** or an unedited **Develop** view at Fit. If you have edits, an active field, a zoomed view or an unsaved result, Blood Moon adds the incoming file to **Stack** so you can return to the same photo. Dropping the current image again leaves it alone.

Several files, a SER capture or a folder always go to **Stack**. A folder contributes supported regular files at its top level in name order. Subfolders, hidden entries and links inside a dropped folder are skipped. You can drop a symbolic link to an individual image directly. If you repoint that link to another file, Blood Moon keeps each file’s recent edits separate in the current window. A drop in **Stack** keeps your current row, reference, exclusions and detail view. Finish or cancel an active job or scan before dropping more files. If a drop fails, try the same local files with ⌘O or the folder picker.

## Review a stack

**Frames** holds the roles, session controls and master settings. Check the detected roles before stacking. FITS inputs use recognized IMAGETYP, OBSTYPE or FRAME labels, then filename hints. A role you choose or restore takes priority. Exposure duration uses EXPTIME or the EXPOSURE fallback. Use **Quality** to scan, compare and match exposures. **Setup** controls alignment, residual overlays, integration and restartable jobs. Under Combine pixels click the current method to reveal the integration and mono color choices. Rejection maps require at least three lights. The footer totals valid exposure times for included lights.

For multiple nights, scan in **Quality** on Mac, then open **Frames → Calibration groups**. On the web use **Setup → Group by**. Choose **Shared** to pool all included calibration frames, **Date** to separate sets at midnight UTC or **Night** to separate them at noon UTC. Night keeps 23:00 and 01:00 together and requires a UTC timestamp in `DATE-OBS` or a date plus `TIME-OBS` for every frame. Pick a boundary outside your observing hours.

When a dark conflicts with a light, the message gives the frame number and the ISO on that file first. If another file is selected, use **Review frame** to inspect the conflict. Check both the role and your acquisition settings. A bias used to correct the pedestal of a summed dark must match the ISO of the lights. A mixed or invalid ISO warning means the header cannot establish a single usable setting. Rebuild a mixed master from consistent originals.

**Match group** follows the selected boundary. Use **Match across nights** to include several groups. Each group needs the same calibration roles and enough frames for each master method. Check the target, sensor, gain, exposure, filter and temperature tags. Blood Moon corrects each light with its group’s masters, then combines all lights in order.

![Frame list, preview and stacking controls](../assets/stack.png)

*Frame review demonstrated with four copies of the [Orion sample](../README.md#about-the-project), stretched for display.*

Click **Add frames…** to select matching exposures. Add more files later with **Add…** or ⌘O. **Use open file** starts the list with the current source, without its Develop edits. Selecting a SER capture adds individual frames, numbered from 1 in the gallery. The CLI uses zero-based frame indices. A single stacked image cannot be separated into its original exposures.

- In a wide window, click a thumbnail to select a nearby exposure. Cycle through **Stars**, **Sky**, **FWHM** and **Eccentricity** with the button beside the strip. The scale changes with the five visible frames. Tiny ticks mark unavailable estimates.
- Click a filename or use ↑ and ↓ to review frames. **Preview stretch** helps reveal faint detail and only affects the preview. **Lock stretch** freezes the current display levels for the viewer and thumbnails. Click a star to enlarge the same region 4× across frames, then click again to fit. In Moving target mode clicks mark the object instead. Hide residuals to use the magnifier.
- Toggle the checkbox or press Space to include or exclude the previewed shot. **Include all** and **Exclude all** change the whole list. **Remove** drops the highlighted row and **Clear list** empties the list. Both leave the files on disk.
- **Set reference** uses the selected light for alignment. With **Noise weighted**, it also sets the sky level for each channel, including with **No alignment**. Moving targets always use the first light. If the light is excluded, **Include & set reference** also puts it back into the stack. Excluding the reference promotes the first remaining included frame.
- Choose **Translation** for whole-pixel shifts or **Rotation + scale** when the field rotates. Both need detectable stars. Use **No alignment** for registered frames, calibration masters or trails.
- With calibration frames included, compare **Raw alignment report** with **Calibrated report** in Setup. Both use the pinned light first. The calibrated report runs the same detector corrections as integration. Pause with **P** and cancel with **Escape**. Choose a new CSV name to keep both.
- For dense fields without coordinates, choose **Star patterns**. Pin a sharp reference that shares at least 32 well-distributed stars with every other light. Inspect **Show residuals** and start with **Mean**. If matching fails, choose **Review frame**. Check the image and the reference before excluding a light.
- For already solved TAN or TAN-SIP lights, choose **Solved field** to correct relative distortion. Each light needs at least 32 common stars spread across the image. Select another light, choose **Show residuals** and inspect the check stars before integrating. The overlay samples up to 60 check stars. The CSV includes all check stars in its RMS.
- **Alignment report…** compares the raw included lights to the reference, which comes first in the CSV. Use it with Translation, Subpixel, Field correlation, Rotation + scale or Solved field. Check the match count as well as the residuals. Calibration can change the matches.
- **Mean** averages samples. **Median** uses the middle value. **Trimmed mean** discards one high and one low sample when at least three are available. **Sigma clipping** rejects outliers around the median. **Maximum** preserves the brightest samples for star trails.

For a series with mixed exposure lengths, scan first and choose an included light. In **Quality** use the button labeled with its time, for example **Keep 60 s lights**. Press **⌘K** to apply the same filter. It keeps checked lights with that exact duration and leaves calibration frames and previous exclusions untouched. If the reference drops out, the first remaining light takes its place. Use **Undo match** or **⌘Z** in the frame reviewer to restore the prior selection. Check the target and calibration groups as a separate step.

Use **Scan** to measure stars and read FITS headers, then select a light. **Match** selects matching exposures and **Best ref** ranks the included lights. Verify roles before continuing. Choose **Frames → Session → Save…** to record frame order, roles and exclusions. To restore, add every original, including excluded files, then use **Restore…** in the same section. If a browser check is taking a long time, you can [verify a saved session from Terminal](command-line.md#replay-a-saved-observing-session).

After **Scan**, choose the metric under Selected Frame, enter a minimum star count or a maximum for the other measurements and click **Apply**. The cut only affects included lights with valid measurements. **Undo** beside Apply restores lights removed by these filters. Recheck the reference before stacking.

Click **Stack** once at least two lights are included. During processing choose **Pause** or **Resume** without closing the app. **Cancel** or Escape discards the in-memory result. An optional `.bmresume` checkpoint keeps completed tiles for FITS inputs. Choose alignment for the lights, even when using bias, dark or flat frames. On restart, Blood checks the originals and reuses saved tiles. Incomplete stacks may need another calibration, noise measurement or registration pass. Mean, sigma, median, trim, maximum, noise weighted and rejection support checkpoints with every alignment option. Choose it under Setup, then reopen the same ordered selection and use Resume to continue. The window checks for cancellation between frames, groups, FITS tiles and blocks of output rows. Preparing a large master, registering one exposure or estimating noise can still delay a response. Choose **Save master** for untouched 32-bit FITS samples, **Develop result** to refine the picture, or **Review frames** to revisit your selection. Save the master before replacing it or closing the app. You can return to Stack to refine your choices until you quit. Files are reread when you combine them. Keep them available and allow enough memory for the included frames.

## Edit a processing recipe

![Transform and grouped adjustments beside the Orion sample](../assets/process.png)

**Transform** sets one clockwise rotation. Select **0°** to remove it. Horizontal and vertical flips toggle independently. Each change can be undone.

Choose tools under **Detail & noise**, **Sky & color** or **Calibration & Bayer**. The **Adjustments** list shows processing order. Uncheck a row to bypass it while preserving its position. Click the name to change parameters, then use the icon buttons to edit, reorder or remove the adjustment. Sharpen has labeled **Amount** (0–2) and **Radius** (1–4 px) fields. Wavelet gains run from fine to coarse, with separate Fine, Mid and Coarse fields. Deconvolution accepts 1–50 iterations and an optional FWHM in pixels or `auto`. For mono Bayer input, select the sensor pattern in the Debayer row.

Use **Advanced** to enter a recipe operation such as `crop=0,0,512,512`. Save a recipe to reuse it from the GUI or CLI. Recipes keep references to calibration files by path. Keep those files available and only load trusted recipes.

## Export choices

| Source | Pixels written before output crop, channel and scaling |
| --- | --- |
| Edited image | Enabled Process steps and Light adjustments |
| Input samples | Before processing. For a stack this is the integrated frame. |
| Processed master | Enabled Process steps before Light |
| Preview stretch | Automatic stretch if active. Otherwise the Mac writes Edited image. |

The summary above **Export as…** follows your source, format, channel, crop and scale. For a scientific master, use **Input samples** or **Processed master** with float FITS or TIFF. Check **Include FITS headers** for observation metadata. Integer formats clamp samples to 0–1. Edited image also limits values to this range in a float file. Scale settings average 2×2 or 4×4 blocks and omit partial edge blocks. Crop uses zero-based pixels in the selected source. Zoom, comparison, night view, aperture rings and clipping overlays stay out of exports.

**Close export** or Escape returns to the previous inspector. If a crop is invalid, check the selected source dimensions, adjust the bounds and retry. If you select one of your inputs as the destination, choose a new name. After a batch error check the destination for copies from earlier in the run.

A filename can include `{name}`, `{object}`, `{date}`, `{filter}` and `{version}`. Missing FITS values fall back to the file stem, undated and clear. The editor suggests the first available version in the initial destination. The native picker handles replacements after manual renaming or folder changes. Batch always chooses new names. Format, JPEG quality, destination and recent file paths are stored locally in `~/Library/Preferences/at.mfellner.bloodmoon.settings`.

**Share** selects a half-size JPEG at quality 92. **Print** selects a full-size 16-bit TIFF. **Archive** selects Processed master with 32-bit FITS. A preset only changes settings. Choose a preset first, then customize the other options.

For JPEG, turn on **Preview JPEG compression** to inspect a preview at the selected quality. The size estimate is for uncompressed pixels. Assigning an sRGB or Display P3 profile labels the existing RGB samples without converting them. See [the format notes](../tracking/NOTES.md) for metadata and precision limits.

## Measure a field

Use **Measure** on the linear master. Click a star to find its local peak. Keep the sky ring clear of nearby stars and the frame edge. The flux error and signal-to-noise estimate include sky uncertainty only. Review enabled processing steps if a warning appears. Use Preview stretch to see a faint source without changing the measurements. **Export measurement CSV…** writes the picked star's centroid, sky, flux, FWHM and magnitude.

**Identify field from CSV** uses 5–24 bright stars already known to be in the field. For measured pixel and catalog pairs, choose **Fit distortion from CSV** and supply 16–64 stars. **Check RMS** shows the linear and quadratic errors on the reserved stars in pixels. Use **Measure catalog CSV** to export photometry and **Calibrate color from CSV** for linear RGB standards. See [CSV formats and limits](command-line.md#catalog-photometry). Save a Processed master as FITS with headers to retain the coordinates.

## Follow a compact moving target

In **Stack → Setup** choose **Moving target**. Include equally spaced exposures in chronological order. Click the object on the first included light, then the last. X increases to the right, Y down. Step through intermediate frames to check the marker. The app looks for a compact peak within 12 pixels of the predicted position. For a diffuse comet, choose **Use constant drift** and enter a shift in pixels per included light. Check both marks again if you change the selected lights.

## Compose a color image

In **Stack → Setup** choose **SHO**, **HOO** or **RGB** to combine calibrated monochrome lights. Use **No alignment** for registered masters. Open **Frames** and check the filter for each image. On Mac, scan in **Quality** to read all FITS headers. Choose a filter manually when a label is missing. **SHO** assigns sulfur, hydrogen and oxygen to red, green and blue. **HOO** assigns hydrogen to red and oxygen to both green and blue. Matching exposures are averaged in each channel. Save a session to keep your assignments.
