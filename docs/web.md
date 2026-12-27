# Running Blood Moon on the web

[Homepage](https://bloodmoonastro.com/) · [Open the editor](https://bloodmoonastro.com/app/) · [User guide](https://bloodmoonastro.com/docs/) · [Deployment history](https://github.com/mfellner/bloodmoon/actions/workflows/pages.yml)

## Build and preview

Install Blood 0.0.25 using the [Mac instructions](../README.md#2-install-blood) or the pinned Linux archive in the workflow. Install Node.js 22 or later, Make, Python 3 for the local server and LLD with `wasm-ld` on PATH. On macOS, Homebrew supplies the linker with `brew install lld`.

```sh
make web-test
python3 -m http.server 8759 --bind 127.0.0.1 --directory build/site
```

Open [the local homepage](http://127.0.0.1:8759/), [editor](http://127.0.0.1:8759/app/) and its [guide](http://127.0.0.1:8759/docs/). Rebuild after source changes. The worker needs HTTP or HTTPS and an `application/wasm` response for the engine. A file URL cannot start it.

## Architecture

- `landing/builder/main.blood` generates the homepage using [blood-web](https://github.com/anomalyco/blood-web/tree/c5a040364734a80a847bca44cd63f6c66fcfdd15). The first build fetches that pinned commit with Git. The static page uses no client scripts. The Orion magnifier uses CSS and an accessible checkbox. The app under `/app/` loads its worker separately.
- Desktop uses the original README banner. The phone layout separates the moon and title using CSS over one optimized copy. To refresh it, run `bloodmoon process assets/banner.png site/cover-mobile.jpg bin=2 --quality=94 --force` after updating the artwork.

- `web/build.sh` assembles an image-only package from shared sources in `src/` and the adapter in `web/bridge.blood`. The pinned web lock omits native UI permissions. `make web` recreates the generated `build/site/` directory.
- `site/editor.mjs` handles local files, keyboard and touch events, canvas presentation, undo history, recipe exchange and Blob downloads. It stores only the automatic FITS preview preference in local storage.
- `site/worker.mjs` compiles the module once. `site/engine.mjs` creates fresh WebAssembly memory for each operation. Files cross the boundary as length-prefixed byte arrays. The response has a 1024-byte metadata region followed by pixel or encoded bytes. Preview changes are coalesced. Cancel terminates the worker.
- The Wasm module has no imports. Processing runs locally without a service, shared memory or GPU requirement. The smoke tests in `web/test.mjs` decode the bundled sample and check a synthetic sequence, exact pixels, format round trips and rejected input.
- The transparent moon in `site/moon.png` comes from `blood run bloodmoon.icon.main` and `build/moon.png`. The Orion credit and redistribution links are in the guide. Keep `site/blood/` notices synchronized when updating Blood.

## Limits

Up to 12 million pixels per frame, 32,768 pixels per side, 32 files, 24 million combined pixels and under 160 MiB of source data. Float buffers, decoding and export need more memory than the source files. Smaller devices may need smaller images. Projects, undo history and stack lists do not survive closing the tab. Files on disk, SER, batch processing and advanced export options are covered in the [Mac guide](editing.md) and [CLI guide](command-line.md).

## Deployment

The [Pages workflow](../.github/workflows/pages.yml) verifies the Blood archive checksum, installs LLD, builds and tests the WebAssembly package, and publishes only `build/site/` on pushes to main or manual dispatch. The deploy job has Pages and identity-token permissions. The domain lives in repository Pages settings. No CNAME file is necessary. DNS points the apex at GitHub Pages and `www` at `mfellner.github.io`.

After deployment check the homepage, `/app/`, HTTPS for the apex, the www redirect, the guide, the worker and the Wasm MIME type. Exercise a local FITS file and verify a download. To roll back, revert the affected change on main and let the workflow republish. For certificate problems follow [GitHub’s Pages HTTPS guide](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https).
