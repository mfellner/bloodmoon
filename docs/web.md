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

Up to 12 million pixels per frame, 32,768 pixels per side, 32 files, 24 million combined pixels and under 160 MiB of source data. Float buffers, decoding and export need more memory than the source files. FITS stacks use tiles for mean, median, minimum, maximum, sum, trim, sigma and rejection across all supported alignment modes. This includes calibration. Flat normalization needs an extra pass and aligned calibration can keep two correction maps per group. Other modes, including drizzle, can hold every decoded frame in memory. The encoded files and output still need to fit. Smaller devices may need smaller images. Save `.bmoon` for stack choices and `.bmedits` for undo history before closing. Reopen the matching originals to restore them. The browser does not automatically persist a project. Files on disk, SER, batch processing and advanced export options are covered in the [Mac guide](editing.md) and [CLI guide](command-line.md).

## Build identity

The homepage and editor footers and the guide credits show the version and the first eight characters of the Git commit. Follow that link to the full revision. During build, `landing/build.sh` checks the CLI and bundle versions and generates Blood constants from the checkout. A ZIP without Git metadata shows `source` in place of a hash. Test from a clean Git checkout for a traceable deployment. The cache key is independent of the displayed version.

## Deployment

After `make web-test`, the Pages workflow runs `node web/analytics.mjs` to add Cloudflare Web Analytics to `/`, `/app/` and `/docs/`. Local builds omit the beacon. The homepage works with JavaScript disabled.

The [Pages workflow](../.github/workflows/pages.yml) verifies the Blood archive checksum, installs LLD, builds and tests the WebAssembly package, and publishes only `build/site/` on pushes to main or manual dispatch. The deploy job has Pages and identity-token permissions. The domain lives in repository Pages settings. No CNAME file is necessary. DNS points the apex at GitHub Pages and `www` at `mfellner.github.io`.

Follow the [release checklist](releasing.md) for a new version. After deployment check the homepage, `/app/`, HTTPS for the apex, the www redirect, the guide, the worker and the Wasm MIME type. Exercise a local FITS file and verify a download. To roll back, revert the affected change on main and let the workflow republish. For certificate problems follow [GitHub’s Pages HTTPS guide](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https).
