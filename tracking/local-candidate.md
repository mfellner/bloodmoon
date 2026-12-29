# Local test candidate · 0.4.13 build 61

For current testing use the [published source preview](verification.md#published-0413-build-62) or install [build 62](../README.md#install-on-macos). The earlier build 61 handoff below remains a record of the original kit and its limitations.

## Superseding publication request

At 22:38 UTC on 29 December 2026 Max requested a public source prerelease after a [frame check recovery correction](web-ux.md#bm-052--resume-frame-checks). Use 0.4.13 build 62 and the [release process](../docs/releasing.md). The path and fingerprints below describe the unchanged build 61 kit. In that earlier kit, selecting another frame will restart a cancelled check even if the message still says “Checking”. Select a damaged file again or remove it from the list if its missing identity blocks Save. Build 62 offers **Resume checks**.

## Handoff priority

Max requested hands-on testing on 29 December 2026 at 22:20 UTC. Prepare the separate local app, headless tool and web editor from `8aab96bf745ede92594ff8c308a23e4220377b2c` before new dataset searches or tuning. Build 61 distinguishes this app from installed build 60. No installation, publishing, pushes or CI. Preserve unsaved windows and user edits. Keep the [frozen count](v1-acceptance.md), failed evidence, scientific thresholds and [release requirements](../docs/releasing.md) intact. This is a local preview. It carries no stable approval.

## Test procedure

Build a clean revision with `blood pkg fetch` and `make mac-test web-test`. Copy the signed app, CLI and generated site to a fresh local directory outside the build tree. Record the full revision, checksums and test results. Confirm a fresh background launch, both workspaces, compact and default sizes, local file input and output, undo, export intent, reopen, overwrite rejection, invalid input, cancellation and retry. Compare recovered pixels with the independent references. Use localhost for the editor and test the same generated site in desktop Chrome and phone-sized WebKit. Rerun the affected paths after any safety fix. Keep physical and human checks separate.

Use disposable copies or the included examples for hands-on testing. In Develop compare the original with an edit, undo, then export to a new name. Choose linear FITS for the editable data or Screen for the displayed stretch. In Stack load matching files, select a reference, save the session, cancel and retry, then reopen the exported FITS. Saved sessions refer to the original files. Keep those files available for relinking. Leave the existing app in place and use the explicit candidate paths to avoid opening the older build.

The [verification ledger](verification.md) records the artifact revision and evidence. The [compatibility matrix](../docs/compatibility.md) and [physical setup guide](../docs/stable-setup.md) list format limits and remaining manual checks.

## Ready for local use

Candidate `c46bb1ea8058de1880a900bd3e95959b80717c0d`, version 0.4.13 build 61. The clean worktree is `build/candidate161`. From the main checkout, use `build/candidates/0.4.13-61/`. This ignored, private directory contains the following files.

| Local entry | Purpose |
| --- | --- |
| `Blood Moon.app` and `Open Mac Candidate.command` | Launch a separate instance. Build 60 and its normal CLI link were left intact. |
| `bloodmoon` | Relative link to the exact executable inside this bundle. Invoke `./bloodmoon` from the kit. |
| `Open Web Editor.command` and `site/` | Serve the generated editor on loopback with Python 3. Stop with Control-C after saving. Only the site directory is served. |
| `Examples/Orion.jpg` and `Examples/Stack/` | Bundled picture and three monochrome variations for testing. These are display-derived examples. |
| `README.md`, `REVISION` and `SHA256SUMS` | Hands-on steps, full commit and checksums. Run `shasum -a 256 -c SHA256SUMS` from the kit. |

All 37 entries verified before handoff. Manifest SHA-256 `06e114b9a2598d1bc8fe5fcba92f72ff266395e93815ad1ebdb6030f2710c09f`. Mac CLI `ddf1201c5c1a027c39580389d7c4134f5a467863409eb8245c6d40ccf3cd0093`. Editor `88835df7a83dc09fd4907881aa9c7d0d8d20456d10a82f9115b4deb1ef8d753c` and engine `06988347cdd889c3cccf6330b188e82559c153c1fa8e8db94a2165e7da2cdc31`. No image data from external observing sets was included. The local revision link is unpublished.

### Evidence

- Jobs 12313–12319, 12328–12330, 12338. Clean Mac and web suites passed, 401 of 401 tests and zero lint findings. Verified packaged app and site byte equality to the build. New background AppKit Develop and Stack windows each ready at 0.50 s with disposable homes. Both closed normally, preserving the installed app and command. Compact and default renders and accessibility harness passed. Verify actual speech and focus with a human.
- Jobs 12332–12336. The first smoke check incorrectly expected the bundled +0.25 EV example to yield a mean over one. Exposure is a clamped tone step. The example mean agreed with NumPy in **all 1,638,400 samples**. A separate untoned 18,437-sample signed input checked the range requirement independently. The stacked result retained 7,144 negatives and 7,605 samples above one within one float32 step. Mirror and its inverse, PNG 16, malformed FITS, collision protection, changed source, session replay and restart passed using the staged executable outside the checkout.
- Jobs 12330, 12340, 12347 and 12350–12351. Desktop Chrome and phone-sized WebKit through the packaged launcher opened the example, mirrored, undid, redid and exported the same processed FITS as the CLI. Both saved the three-frame session, reversed input order, relinked and reopened the same mean. SHA-256 `2e01c776117f1bff338224d098bb3342ca93d65034e9ca110e1725ce51115f34`. Local checks covered all three revision links, intentional failure, recovery, both phone orientations, signed output and source choice. The launcher refused requests outside the site and closed the test port. The [Helix](helix.md#editor-replay) session from WebKit restored in the compact and default Mac Metal harness. The actual CLI replayed its saved result byte-for-byte, `afeca643211db2c0b4b2f1ec232e20cd4dd3e6c521da50e2eeb9ca969a85deb3`.
- [BM-052](independent-nights.md#bm-052--reopen-the-mixed-detector-list) remains open. On the integrated code before packaging, the initial 210-file review took 235.901 s. The reversed second load exceeded the 240 s timeout. Preserve that failure. Use a smaller group for the first hands-on test. Physical devices, real VoiceOver and trackpad input, first-time use, removable media, network filesystems and interrupted writes, Developer ID signing, notarization and clean installation remain open.

Leave this kit intact. Any replacement must have its own revision, build and fresh destination. The source branch can advance while this build is being tested.
