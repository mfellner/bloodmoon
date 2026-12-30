# Working on Blood Moon

Blood Moon shares a Blood engine across the Apple silicon app, headless CLI and [web editor](landing/README.md). Keep image algorithms, file codecs and scientific tests in Blood. Blood Web generates all three routes in `landing/builder/`. Keep editor behavior in `landing/editor/` and browser bindings generic in `browser-host/`. Styles, notices and artwork live in `site/`. Never hand-edit generated HTML. Use [the user guide](README.md) for workflows, [NOTES.md](tracking/NOTES.md) for numerical conventions and [tracking/](tracking/README.md) for release plans and evidence.

## Build and verify

- Use the toolchain pinned in `package.blood` and the matching [Blood skill](https://github.com/anomalyco/blood/blob/v0.0.27/skills/blood/SKILL.md) when editing Blood. The official installer also puts it at `~/.blood/toolchains/v0.0.27/share/skill/SKILL.md`. Run `blood pkg fetch` on a fresh checkout. Keep `package.lock` intact unless changing dependencies.
- From the repository root, run `blood test` while iterating. It only checks reachable code. Run `make test` for tests, checking and lint, and `make app` to compile the entry point, sign the bundle and check the version.
- Run `make mac-test` on Apple silicon for a relocated bundle check, CLI round trip, overwrite rejection and two headless workspace renders. Test the built binary directly. `make install` replaces the user's app and CLI link. Use it when installation is part of the task. Keep build products, user images and preferences out of Git.

```sh
bin=build/BloodMoon.app/Contents/MacOS/bloodmoon
out=$(mktemp -d)
"$bin" process assets/orion.jpg "$out/sample.fits" mono
"$bin" info "$out/sample.fits"
"$bin" gui --panel=light --headless-render "$out/editor.png" --frames 3
```
- For web or shared changes run `make web-test` with Node 22+ and `wasm-ld`. Serve `build/site/` over HTTP. Check both desktop and phone layouts, local open, exports and failure recovery. The Pages workflow publishes pushes to main. Keep private research, local files and generated binaries out of the artifact.

## Invariants worth testing

- `Frame.data` holds planar float32 samples. FITS may contain negatives and values above 1. Preserve physical units until an explicit tone or integer-output step. Test range and channel order with a small synthetic frame.
- Keep GUI replay and CLI recipes on the shared `operation` and `develop` paths. For new operations, check undo, bypass, failed replay and agreement with CLI output. Screen stretch affects export only when the user selects Screen.
- Test output collisions and cancellation with `std.sys.MemFs` and `ui.desktop.Host.Memory`. Never use `--force` on an original exposure.
- AppKit owns the top 30 points. Preserve the transparent toolbar moon and the tiled app icon. Check the compact 760 × 590 layout as well as the default size. Native menus and dialogs require a live Mac check. Offscreen renders omit the menu bar.
- Follow [the release checklist](docs/releasing.md) for each iteration. Bump `VERSION`, CLI help, `CFBundleShortVersionString` and the integer `CFBundleVersion` together. Verify the live hash against the pushed commit and the annotated release tag. Record verified behavior and open gaps in the matching tracker. Keep the GitHub author credit as `mfellner`.
