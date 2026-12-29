# Running Blood Moon on the web

[Homepage](https://bloodmoonastro.com/) · [Open the editor](https://bloodmoonastro.com/app/) · [User guide](https://bloodmoonastro.com/docs/) · [Deployment history](https://github.com/mfellner/bloodmoon/actions/workflows/pages.yml)

## Build and preview

Install Blood 0.0.25 using the [Mac instructions](../README.md#2-install-blood) or the pinned Linux archive in the workflow. Install Git, Node.js 22 or later, Make, Python 3 for the local server and LLD with `wasm-ld` on PATH. On macOS, Homebrew supplies the linker with `brew install lld`.

```sh
make web-test
python3 -m http.server 8759 --bind 127.0.0.1 --directory build/site
```

Open [the local homepage](http://127.0.0.1:8759/), [editor](http://127.0.0.1:8759/app/) and its [guide](http://127.0.0.1:8759/docs/). Rebuild after source changes. The worker needs HTTP or HTTPS and an `application/wasm` response for the engine. A file URL cannot start it.

## Architecture

- `landing/builder/main.blood` generates the homepage using [blood-web](https://github.com/anomalyco/blood-web/tree/c5a040364734a80a847bca44cd63f6c66fcfdd15). The first build fetches that pinned commit with Git. The generated HTML works without JavaScript. The Orion magnifier uses CSS and an accessible checkbox. The app under `/app/` loads its worker separately.
- Desktop uses the original README banner. The phone layout separates the moon and title using CSS over one optimized copy. To refresh it, run `bloodmoon process assets/banner.png site/cover-mobile.jpg bin=2 --quality=94 --force` after updating the artwork.

- `web/build.sh` assembles an image-only package from shared sources in `src/` and the adapter in `web/bridge.blood`. The pinned web lock omits native UI permissions. `make web` recreates the generated `build/site/` directory.
- `landing/builder/pages.blood` generates the guide and editor markup with Blood Web. `landing/editor/` compiles to `editor.wasm`. Blood owns the controls, keyboard shortcuts, gestures, undo history, stack selection, recipes, measurements, histogram and export choices. Local storage keeps the automatic FITS preview preference and, when explicitly enabled, one recovery history. Recovery includes operations and a checksum, which may include user-supplied sky coordinates. It omits filenames and pixels.
- The [browser host](../browser-host/) is a reusable JavaScript adapter written for this project. It forwards events, applies Blood Web output, holds local file handles and sends binary jobs to a worker. CSS supplies styling. All application logic lives in Blood.
- `host/task.mjs` compiles `engine.wasm` once per worker and instantiates it for each job. The engine reads length-prefixed files and writes an 8192-byte metadata region followed by pixel or encoded bytes. Rapid preview requests coalesce. Cancel terminates the worker.
- Both Wasm modules have zero imports. The [web tests](../web/test.mjs) drive the compiled editor through the worker protocol, checking pixels, history, rotation, stack selection, failed edits and linear FITS values. They also check that the only shipped script modules in a local build are the two generic host files.
- The transparent moon in `site/moon.png` comes from `blood run bloodmoon.icon.main` and `build/moon.png`. The Orion credit and redistribution links are in the guide. Keep `site/blood/` notices synchronized when updating Blood.

## Limits

For editing, alignment and weighting, allow up to 12 million pixels per frame, 32,768 pixels per side and under 160 MiB per file. Mixed formats, color composition and drizzle take up to 32 files, 24 million pixels and 160 MiB combined. Drizzle needs additional space for the larger result. Decoding, registration, previews and export all need memory beyond the encoded file size.

**Larger mono FITS files** open as an overview up to 2,048 pixels per side. The original can contain up to 64 million pixels, 32,768 pixels per side and 256 MiB per file. Use **Preview stretch** for display only. Stack measures every frame at full resolution. Choose **No alignment** and an unweighted method such as Mean or Median. Only combine frames on the same detector grid. For stars that moved between exposures, use the Mac or CLI for registration. **Export** and **Save master** write all linear float32 samples to FITS. Use Mac for 1:1 inspection, pixel edits and photometry. See [measurements and limits](../tracking/large-web.md).

**Bayer overview** opens a large Bayer FITS or a [supported Sony ARW](../tracking/arw.md) under the same 64 MP and 256 MiB limits. The overview samples the sensor grid. It does not show camera JPEG color. **Export** saves the full original detector as 32-bit floating-point FITS, including the Bayer pattern, even with preview stretch on. Reopen this file or the original on Mac to crop, calibrate, stack or debayer. The automatic FITS stretch preference leaves ARW files unchanged. Compressed Sony data and a sensor strip starting beyond the first MiB need separate conversion on the web.

For an observatory product with [SCI, CAT, BPM and ERR](command-line.md#extract-one-image-from-an-observation), use **Measure → Extract or measure FITS**. Choose a separate local observation, read the checksum message, select one image, then choose **Save**. **Clear observation** releases the browser’s reference to that file. Cancelling leaves the open edit and last accepted file intact. This separate download path handles up to 16,777,216 pixels per image in one observation under 160 MiB. To edit a 4096 × 4096 result, use the Mac app or CLI.

For [masked photometry](command-line.md#measure-an-observation-with-its-mask-and-errors) set **Radius** above to 3–32 px, choose an observation, then **Measure stars from CSV…**. The report uses SCI, BPM and ERR together regardless of the image selected for extraction. Keep the two files together under 160 MiB and the star list within 32 KiB. Choose the CSV again to retry. Check the last report’s radius, number of references used, exclusions, scatter and integrity warnings. A bad star list leaves the observation and last result available. No server receives your selections.

## Large FITS stacks

1. Choose **Stack → Add frames** and select up to 512 FITS files, including supported Rice compressed FITS. Check the suggested roles, dimensions and exposure lengths. Exclude mismatches. To filter the checked lights by exposure time, select a light and use the button labeled with its duration in **Quality**. **Undo match** restores the prior selection. Pin a reference if you want to keep it for later.
2. Choose your reference and alignment in **Setup**. Use **Rotation + scale** for a meridian flip. To correct field distortion, try **Star patterns** for rich fields or **Solved field** for accurate TAN or TAN-SIP images. Both need at least 32 shared stars spread across the field. Select a light other than the reference and use **Show residuals** to see a sample of the check stars. The CSV includes all the checks. If star alignment stops, choose **Review frame** to inspect the named image. You can change alignment or exclude the frame, undo the exclusion and retry. Use **No alignment** for exposures already on the same grid, detector masters or trails. Choose Mean, Median, Maximum, Sigma clipping, Trimmed mean, Noise weighted or Rejection map. **Noise weighted** gives quieter lights more weight. To match the sky to a particular exposure, pin it in **Frames**. This works even with **No alignment**. For **Moving target**, the first light sets the sky level. The browser never changes alignment automatically. Review the alignment report and check stars in each part of the night. The residual overlay describes raw lights. With calibration frames included, compare **Raw alignment report** and **Calibrated report**. The second CSV measures stars with your current dark, bias, flat and grouping settings. Stationary sensor defects can hide a field rotation. If the stars cannot confirm a flip, separate the two orientations and align their masters against the sky.
   For three or more overlapping lights, try **Joint stars**. Keep neighboring pointings together. Each link needs 32 shared stars. **Show pair residuals** checks the selected light against the reference. **Joint report** shows links across the full sequence. A missing direct match is acceptable when another exposure connects the two. Check the edges before precision measurements.

3. Include matching calibration frames for a corrected result. Choose **Night** for a UTC evening and the following morning. Check that the selected date, equipment and master groups really match. A shared master requires your own compatibility check.

   For a large mono stack with a defined active area, open **Setup → Trim each frame to TRIMSEC**. Leave it off to use the whole detector. When enabled, all included lights, biases, darks and flats must share the same detector dimensions and `TRIMSEC` rectangle. Enter extra whole pixels to remove **inside** that rectangle in left, top, right, bottom order. Top means the first stored row, even if a viewer flips the image. Zero keeps that edge of the section. Check the output dimensions before you stack. Trimming affects calibration and the saved master. Frame previews and quality scores still cover the whole exposure.

   If a flat fails, inspect the flat, bias and sensor borders. Only exclude rows or columns you have identified as unusable. A failing value inside the chosen area still stops calibration. Use a matching flat or correct the selection before retrying. Changes to the margins never rewrite the source files.

4. Save **Session** after the checks finish. Choose **Calibrate & stack** or **Stack**. The browser reads the required parts of each file in batches of at most 16 MiB. The first pass compares the selected files with the contents you reviewed. Later passes check each block before reading its samples. For aligned frames Blood builds calibration maps, registers one light at a time and reads the rows needed for each output tile. Noise weighted measures the sky and noise after calibration and before alignment. A raw Bayer stack uses three output channels when aligned. Measuring flats needs an extra pass. A single group can keep up to 96 MiB of detector corrections. For larger maps or multiple groups the editor rereads small regions of the calibration files as needed. This saves memory and can take longer. If the compressed row tables exceed 32 MiB, try one group at a time. Keep the originals unchanged. If a file changed, restore it and retry, or select the new set and review it again. The output, working arrays and compressed row directories still need memory. Some phones may require smaller groups.
5. A session saved with trimming enabled records all four margins. On Mac, use **Setup → Use full detector** to disable them or **Apply saved TRIMSEC** to restore them. Saving with trimming off writes a full-detector session. Keep the previous session to reuse its crop. See [CLI replay](command-line.md#replay-a-saved-observing-session) for session commands.
6. Choose **Cancel** to keep your list and previous image. Try again with the same selection or correct the reported problem. A retry starts the reduction again. Choose **Save master** for the linear float32 FITS before edits. Check the download before closing the page.

Use `.bmoon` for stack choices and `.bmedits` for undo history. These files contain no exposures. Add the originals and choose **Restore** to reopen a list, even if file order changed. The browser checks contents including excluded frames. Session files up to 4 MiB can be restored. The browser does not automatically persist a project. See the [full-night checks](../tracking/web-ux.md#large-fits-stacks), [Mac guide](editing.md) and [CLI guide](command-line.md).

## Build identity

The homepage and editor footers and the guide credits show the version and the first eight characters of the Git commit. Follow that link to the full revision. During build, `landing/build.sh` checks the CLI and bundle versions and generates Blood constants from the checkout. A ZIP without Git metadata shows `source` in place of a hash. Test from a clean Git checkout for a traceable deployment. The cache key is independent of the displayed version.

## Deployment

After `make web-test`, the Pages workflow runs `node web/analytics.mjs` to add Cloudflare Web Analytics to `/`, `/app/` and `/docs/`. Local builds omit the beacon. The homepage works with JavaScript disabled.

The [Pages workflow](../.github/workflows/pages.yml) verifies the Blood archive checksum, installs LLD, builds and tests the WebAssembly package, and publishes only `build/site/` on pushes to main or manual dispatch. The deploy job has Pages and identity-token permissions. The domain lives in repository Pages settings. No CNAME file is necessary. DNS points the apex at GitHub Pages and `www` at `mfellner.github.io`.

Follow the [release checklist](releasing.md) for a new version. After deployment check the homepage, `/app/`, HTTPS for the apex, the www redirect, the guide, the worker and the Wasm MIME type. Exercise a local FITS file and verify a download. To roll back, revert the affected change on main and let the workflow republish. For certificate problems follow [GitHub’s Pages HTTPS guide](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https).
