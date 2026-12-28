# Web publishing research and handoff

**Update · 2026-12-28** — [Blood Moon](https://bloodmoonastro.com/) and its [guide](https://bloodmoonastro.com/docs/) are deployed with HTTPS enabled. The [release tracker](web.md) and [deployment guide](../docs/web.md) supersede the pre-deployment research below. The repo now has an MIT license.

## Initial assessment

The December 2026 prototype showed that the engine could compile to WebAssembly. Large stacks were the main memory constraint. We chose a local browser editor alongside the Mac app and CLI. The notes below record the original experiments and alternatives. See the [current architecture](../landing/README.md) for what shipped.

The domain uses GitHub Pages with apex A and AAAA records and a www CNAME pointing to `mfellner.github.io`. The first experiment used Blood 0.0.25 and the WebAssembly linker from LLD.

## Original rollout proposal

1. Build the static site and deploy it to Pages. Options: a `site/` directory in the repo with a GitHub Actions workflow using `actions/configure-pages`, `actions/upload-pages-artifact`, `actions/deploy-pages`; or a dedicated repo. With `build_type: workflow`, the custom domain stays in repo settings and no `CNAME` file is needed in the artifact (the API already reports the domain).
2. First deploy should be a real landing page plus the browser demo (bundled Orion sample, real wasm engine). Once deployed, confirm the Pages build succeeds, the certificate issues, then enable Enforce HTTPS (`gh api -X PUT repos/mfellner/bloodmoon/pages -f https_enforced=true` or Settings -> Pages).
3. Then web editor v0: split the engine from `std.sys.Fs`, add a wasm entry point, wire `ui.web.Surface` host, open FITS/PNG/JPEG via File API, develop/stretch, export PNG/JPEG via Blob download, prefs in localStorage. No stacking in v0.
4. Later: stacking for smart-telescope-sized frames with memory guardrails, JSON recipe exchange with the CLI, optional server-side `linux-x64` Blood build for large stacks.

How to re-check state:

```sh
dig @1.1.1.1 +short A bloodmoonastro.com
dig @1.1.1.1 +short AAAA bloodmoonastro.com
dig @1.1.1.1 +short www.bloodmoonastro.com
gh api repos/mfellner/bloodmoon/pages
gh api repos/mfellner/bloodmoon/pages/builds
curl -sI http://bloodmoonastro.com
```

## Verified locally (2026-12-27)

1. Engine probe: copied `frame`, `process`, `tone`, `detail`, `color`, `alignment`, `measure`, `sequence`, `ser`, `delivery` into a scratch package and built `--target wasm32-unknown-unknown --emit cdylib`. Built, 0 imports, ran in Node/V8.
   - `assets/orion.jpg` (1280×1280) decode + JPEG re-encode inside wasm: 15 ms, valid output.
   - 64×64 float FITS → stats → automatic stretch → develop → wavelet → 16-bit PNG: valid PNG.
   - Module with FITS, PNG16, TIFF, JPEG codecs and develop/wavelet/deconvolution retained: 1,069,065 bytes raw, 403,437 gzip.
2. UI host: built Blood's own `tools/ui-preview` (`pkg/ui/web` + `pkg/ui`) with the 0.0.25 toolchain: `surface.wasm` 791 KB (283 KB gzip), ~140 KB JS, 34 KB WGSL. Served over localhost and rendered interactive GPU switches in a real browser.

The prototype used an image-only lockfile to avoid granting native UI capabilities to the web engine. To reproduce the current build, run `make web-test` from the repository root. It builds both WebAssembly modules, generates the pages and tests the UI and worker together.

Blood API notes learned during the probe: current syntax has no `use` and no `let mut`; free functions are called as `blank(n, n, 1)`, not `Frame.blank`; `@export("name")` requires a single string literal; exported results must cross the C ABI as scalars, `[u8]` buffers or `@repr(C)` records, not `Vec<u8>`; JS allocates output buffers via `blood_alloc(n, 16) >>> 0` and passes `mut out: [u8]`.

## What the port touches

- Engine: `fits(bytes)`, `encode_fits`, `develop`, `wavelet`, `deconvolve`, `stars`, `register`, `stack` are already memory-based. `std.sys.Fs` appears 54 times (load/save/deliver, SER, delivery profile, export, prefs). Split into byte-based core plus a thin native fs shim.
- UI: `view.blood` (616 lines) uses `ui.View`, `ui.Box`, `ui.Style`, canvas strokes and text, which is the API `ui.web.Surface` drives. Replace `macos.blood` (217 lines AppKit menus/window), `ui.desktop` (open/save dialogs, clipboard, reveal, prefs), `std.sys.Env`/`Process` (`HOME`, `/usr/bin/open`). Browser equivalents: File API drag-drop, Blob downloads, localStorage, in-app menu.
- Awkward: recipes and batch export reference paths; browsers have no paths. File System Access API is Chromium-only; Safari needs download fallback.
- Threads: wasm is single-threaded (`Tasks.width() == 1`). The app is single-threaded today; long jobs block the tab unless chunked.

## Limits

- wasm32 address space is 4 GB, often less in Safari. Frames are resident f32: 24 MP RGB = 288 MB per frame. Stacking 20 such frames is ~5.8 GB and will not fit. Smart-telescope stacks (2–8 MP) are fine. Large stacks need tiled/out-of-core (roadmap 0.8) or a server.
- No wasm threads: SIMD128 yes, native Apple Silicon still faster for heavy stacking.
- WebGPU is in Safari 26, Chrome and Firefox; the host also has a Canvas 2D fallback.
- GitHub Pages cannot set custom response headers, so COOP/COEP (needed only for SharedArrayBuffer threads) is not available there; switch to Cloudflare Pages or Netlify if threads become necessary.
- GitHub Pages soft limits: 1 GB site, ~100 GB/month bandwidth, 10 builds/hour. `.wasm` is served with the correct MIME type.
- Blood is new (repo created 2026-12-12); `ui.web` is a fresh adapter proven by `ui-preview`, not by a full app. Pin 0.0.25 and budget for churn.

## Market

Browser-local astro editors already exist: AstroSlide DeepSky (Seestar/Dwarf FITS editor, free plus $12 full-size), FITS Studio for DWARF (WebGL2, no upload), PureJsImage (align/stack, 32 MiB per file, 2048 px sides), Star Trail Stacker (deep-sky stacking, calibration, sigma clip), Cosmos Darkroom (guided editor, credits for server GPU), Nyxaion (cloud stacking plus browser viewer), TotalStacker (cloud, private beta), Filepeek (FITS viewer). Common formula: nothing uploaded, no account, smart-telescope first, free core plus one-time export fee or credits.

Gap: these are beginner/smart-telescope tools. Blood Moon has calibration, alignment, integration, GHS, deconvolution, photometry, CLI and recipes. A browser version fits best as a try/teach/share surface for the real pipeline and a funnel to the Mac app, including iPad/iPhone Safari, which the Mac app cannot reach. A paid standalone web app competes with free Siril and $12 tools.

## Website and distribution

The homepage introduces Blood Moon, links to the web editor and explains where processing happens. The web guide covers input limits, supported formats, privacy and credits. The source distribution is MIT-licensed. The Orion sample retains its separate CC BY 4.0 attribution.

The Mac app installs from source. Publishing a signed and notarized Mac download remains a separate release task.
