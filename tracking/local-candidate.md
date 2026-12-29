# Local test candidate · 0.4.13 build 61

## Handoff priority

Max requested hands-on testing on 29 December 2026 at 22:20 UTC. Prepare the separate local app, headless tool and web editor from `8aab96bf745ede92594ff8c308a23e4220377b2c` before new dataset searches or tuning. Build 61 distinguishes this app from installed build 60. No installation, publishing, pushes or CI. Preserve unsaved windows and user edits. Keep the [frozen count](v1-acceptance.md), failed evidence, scientific thresholds and [release requirements](../docs/releasing.md) intact. This is a local preview. It carries no stable approval.

## Test procedure

Build a clean revision with `blood pkg fetch` and `make mac-test web-test`. Copy the signed app, CLI and generated site to a fresh local directory outside the build tree. Record the full revision, checksums and test results. Confirm a fresh background launch, both workspaces, compact and default sizes, local file input and output, undo, export intent, reopen, overwrite rejection, invalid input, cancellation and retry. Compare recovered pixels with the independent references. Use localhost for the editor and test the same generated site in desktop Chrome and phone-sized WebKit. Rerun the affected paths after any safety fix. Keep physical and human checks separate.

Use disposable copies or the included examples for hands-on testing. In Develop compare the original with an edit, undo, then export to a new name. Choose linear FITS for the editable data or Screen for the displayed stretch. In Stack load matching files, select a reference, save the session, cancel and retry, then reopen the exported FITS. Saved sessions refer to the original files. Keep those files available for relinking. Leave the existing app in place and use the explicit candidate paths to avoid opening the older build.

The [verification ledger](verification.md) records the artifact revision and evidence. The [compatibility matrix](../docs/compatibility.md) and [physical setup guide](../docs/stable-setup.md) list format limits and remaining manual checks.
