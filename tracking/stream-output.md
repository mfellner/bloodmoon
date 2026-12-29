# Bounded linear FITS output

## Protocol · 29 December 2026

Baseline `e8a937a7971661971b2d6b0aca6db284e2457ce7`. [Previous large-calibration trials](large-calibration.md) still allocate one whole output frame plus a second complete encoded FITS buffer. Keep the existing paths, file format, defaults, command syntax, original-file protections and checkpoint format. Restrict this experiment to the output of the CLI tiled FITS engine, with or without a checkpoint. Include saved sessions. Raster exports, nonempty recipes, registration frames, master maps and the editable Mac and browser result have separate memory requirements.

| User outcome | Implementation | Failure trial | Acceptance |
| --- | --- | --- | --- |
| Save large linear stacks on a memory-constrained Mac | Send completed native tiles to a sibling staging file, using one FITS encoder. Keep only the current tile in the streaming result. | Use the 9600 × 6422 controls as two images in an unaligned mean. Repeat on signed synthetic multi-plane images with short tails. | Strictly smaller peak RSS than baseline, below 64 MiB for the large two-control mean. No full-size allocation proportional to output size. Preserve [0.8](verification.md) growth below 10% at 10× nights after manifest costs. |
| Keep calibrated samples, metadata and order | Preserve physical offsets and channel identity in disk reads, checkpoint tags and replay. Use local offsets only for output storage. | Negative and above-unity samples, RGB, Bayer, transformed, coverage edges, partial correction and interrupted weighted tiles. | Byte-identical to pre-change FITS, exact dimensions, headers and padding. Reopened references within one float32 rounding step. |
| Never lose a prior result | Exclusive creation and guarded publication after all operations, including final source and checkpoint verification. Clean up the owned stage on error. | Corrupt a late input, simulate a full destination, interrupt before publication, insert a competing output or replace the checkpoint, then retry. Test an existing disposable export and original aliases. | No partial or unintended replacement. No surviving owned stage after a handled error. After forced process death only an unpublished temporary may remain. Preserve unrelated stages and original checksums, retry and replay exactly. |

### Next

Measure the current CLI on the full-frame controls and short-tail RGB cases, then run the same driver against the changes. Verify real calibrated, registered and weighted output, the saved-session and CLI checkpoint paths, native and WebAssembly regression suites. Measure many-night map growth separately before changing the map policy. The 23 Sutherland validation lights stay sealed through development.
