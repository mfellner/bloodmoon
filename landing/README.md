# Blood Moon for the web

[Website](https://bloodmoonastro.com/) · [Editor](https://bloodmoonastro.com/app/) · [Guide](https://bloodmoonastro.com/docs/)

## Build and preview

Install [Blood 0.0.27](../README.md#2-install-blood), Git, Make, Node.js 22 or later with npm, Python 3 and LLD. On macOS, `brew install lld` supplies `wasm-ld`. Run these commands from the repository root.

```sh
make web-test
python3 -m http.server 8759 --bind 127.0.0.1 --directory build/site
```

The first build uses `npm ci` with lifecycle scripts disabled to install the locked WABT build tool under `build/link`. The [static call pass](../web/link/static-calls.mjs) replaces the fixed worker table with checked direct calls. A change to the linker's table shape can stop the build. Inspect that change before updating the pass. Run `make web-test` against both the original and shipped engines. Neither WABT nor the intermediate module ships on Pages.

Open [the preview](http://127.0.0.1:8759/) and choose **Open editor**. Rebuild after changing source. A worker requires HTTP or HTTPS. The server must serve both modules as `application/wasm`.

## How an edit reaches the screen

1. [Blood Web](https://github.com/anomalyco/blood-web/tree/c5a040364734a80a847bca44cd63f6c66fcfdd15) generates all three routes at build time. The [builder](builder/) creates accessible controls and page metadata. The guide and homepage work with scripting disabled.
2. Opening the editor loads [editor.wasm](editor/). It keeps the document state, geometry, non-destructive history, stack selection and tone values. Blood turns browser events into UI changes and worker requests. The automatic FITS preview preference persists across sessions. Optional Auto-save edits stores one local recovery history. Save `.bmoon` for stack choices and `.bmedits` for portable edit history. Neither contains image pixels.
3. The [browser host](../browser-host/) is JavaScript written for this project. It handles browser APIs, forwards events and sends local files to the worker. CSS supplies styling.
4. [engine.wasm](../web/bridge.blood) runs shared Blood algorithms from [src](../src/). A worker caches the module and instantiates it for each request. Inputs are length-prefixed files or [bounded file ranges](../web/ranges.blood) requested by Blood. Outputs contain an 8192-byte metadata region followed by pixel or encoded bytes. New preview requests coalesce. Cancel stops the worker.
5. The editor commits a preview on success and restores the last displayed settings on a failed edit. The worker transfers the result buffer directly to the host for display, download or reuse as a stack.

## Check a change

[Integration tests](../web/test.mjs) exercise both compiled modules and verify zero imports, exact pixels, stack selection, recipe compatibility, rollback and export range. For UI changes, test the Orion sample, open a real FITS, change exposure, try an invalid step and compare a named export with the CLI. Check touch and keyboard controls. See the [release record](../tracking/web.md).

With Playwright and local Chrome available, run the browser checks from the repository root after `make web-test`. `node tests/editor_controls.cjs` checks Develop. Set `BLOODMOON_STACK=1` for Stack. `node tests/editor_zoom.cjs` uses disposable Chrome profiles to compare normal and 200% page zoom. `node tests/export_sources.cjs` independently decodes signed RGB FITS, float TIFF and 16-bit PNG, exercises bypass and downloads a recipe, then verifies a failed replacement and retry. Set `BLOODMOON_CAPTURES` to a separate new directory for each run to keep screenshots outside the site. [Matched comparisons and remaining device checks](../tracking/editor-controls.md).

Run `node tests/review_resume.cjs build/BloodMoon.app/Contents/MacOS/bloodmoon` after building both hosts. It interrupts preview, validation and file identification, then checks the session and compares the resulting FITS with CLI replay. For a clean Git build, run `node tests/revision.cjs "$(plutil -extract CFBundleShortVersionString raw assets/Info.plist)" "$(git rev-parse HEAD)"` on Mac. Append `https://bloodmoonastro.com` after deployment. These checks use Chrome and Playwright WebKit.

The [Pages workflow](../.github/workflows/pages.yml) publishes the build on pushes to main. Check the three routes and both Wasm files after deployment. Confirm the [displayed revision](../docs/web.md#build-identity) matches the commit of that deployment. For a [release](../docs/releasing.md) also compare the annotated tag and installed source.
