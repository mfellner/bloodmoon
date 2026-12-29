# Bounded linear FITS output

## Protocol · 29 December 2026

Baseline `e8a937a7971661971b2d6b0aca6db284e2457ce7`. [Previous large-calibration trials](large-calibration.md) still allocate one whole output frame plus a second complete encoded FITS buffer. Keep the existing paths, file format, defaults, command syntax, original-file protections and checkpoint format. Restrict this experiment to the output of the CLI tiled FITS engine, with or without a checkpoint. Include saved sessions. Raster exports, nonempty recipes, registration frames, master maps and the editable Mac and browser result have separate memory requirements.

| User outcome | Implementation | Failure trial | Acceptance |
| --- | --- | --- | --- |
| Save large linear stacks on a memory-constrained Mac | Send completed native tiles to a sibling staging file, using one FITS encoder. Keep only the current tile in the streaming result. | Use the 9600 × 6422 controls as two images in an unaligned mean. Repeat on signed synthetic multi-plane images with short tails. | Strictly smaller peak RSS than baseline, below 64 MiB for the large two-control mean. No full-size allocation proportional to output size. Preserve [0.8](verification.md) growth below 10% at 10× nights after manifest costs. |
| Keep calibrated samples, metadata and order | Preserve physical offsets and channel identity in disk reads, checkpoint tags and replay. Use local offsets only for output storage. | Negative and above-unity samples, RGB, Bayer, transformed, coverage edges, partial correction and interrupted weighted tiles. | Byte-identical to pre-change FITS, exact dimensions, headers and padding. Reopened references within one float32 rounding step. |
| Never lose a prior result | Exclusive creation and guarded publication after all operations, including final source and checkpoint verification. Clean up the owned stage on error. | Corrupt a late input, simulate a full destination, interrupt before publication, insert a competing output or replace the checkpoint, then retry. Test an existing disposable export and original aliases. | No partial or unintended replacement. No surviving owned stage after a handled error. After forced process death only an unpublished temporary may remain. Preserve unrelated stages and original checksums, retry and replay exactly. |

## Local 83 · 29 December 2026

### Memory, elapsed time and fidelity

The initial control mean exceeded the 64 MiB limit at 503,005,184 bytes. The two full-size controls are the [same public 9600 × 6422 biases](large-calibration.md). A warm-up and five alternating pairs on this Mac gave these results. Wall time includes process startup and publication, excluding the independent result checksum. RSS is the maximum resident set from `/usr/bin/time -l`.

| CLI | Wall seconds, median (range) | Peak bytes, median (range) |
| --- | ---: | ---: |
| `e8a937a` | 1.3816 (1.3750–1.4199) | 503,021,568 (503,005,184–506,396,672) |
| Stream and verify | 1.5395 (1.5109–1.5818) | 10,371,072 (10,371,072–13,713,408) |

Median peak memory dropped 97.9%. Wall time increased 11.4% in this test, including the bounded readback check. Keep that cost visible when evaluating throughput. All trials reproduced 246,608,640 bytes with SHA-256 `fcca15cdff6493b37cbbeaadbbea8f4db26657b76bfafc739621348c6e1155ca`. Astropy reopened the file and NumPy reproduced every pixel.

- [35 output cases](../tests/stream_output.py) matched the old files byte for byte. They include 437 × 303 × 3 signed exposures, all nine tile reducers, complete checkpoint replay, calibrated mean and weighted output, partial rows and plane transitions. Native tests compare local and absolute offsets with 11- and 17-sample budgets and a three-sample internal correction. The Bayer field controls reproduced 6,258,688 raw values and 18,776,064 registered color samples with and without calibration. Reopening the rotated crop reproduced 9,636 samples.
- The [Tenerife B campaign](night-selection.md#recovery-after-interruption) interrupted an older CLI after 955 tiles. Reordered sources and a damaged first tile were refused. Resuming took 26.09 s at 43,810,816 peak bytes. All 244,731,563 checkpoint bytes survived. The resulting 9576 × 6388 FITS kept `f0f7aea42c70b12c1914ceddff588d2932b4672dee59ec57aa24afbb14d697af`. Five warm replay pairs measured 14.514 s median and at most 19,824,640 bytes versus 19.155 s on the older pre-replay-optimization control. This comparison includes prior changes. A separate `info` call still peaked at 495,501,312 bytes.
- [Holomon](weighted-nights.md) weighted 10 and 100 lights with 15 fixed calibration inputs, with peak medians of 51,052,544 and 51,314,688 bytes and maxima of 51,085,312 and 53,182,464. The complete 115-file list passed reverse-order relinking, a pinned reference, three cancellation points, retry and exact reopened bytes in Chrome 158 and WebKit 27.2 phone emulation. Maximum cancellation was 45.06 ms. The number of independent calibration groups remains a separate [scaling test](many-nights.md).

### Publication and recovery

The first stream implementation missed an in-place change to an open staging file. The regression pauses the job after the first tile, edits the header and resumes the job. The CLI now hashes the emitted bytes and verifies the completed file with bounded reads. It refuses that edit, substitution of the staging entry, a competing destination, a same-size timestamp-preserving edit or replacement of a prior export, an invalid last sample and a short write with and without an existing destination. No handled failure left an owned temporary. A forced kill left an unpublished temporary as expected. Retrying preserved an unrelated temporary.

[Actual low-space trials](../tests/media.py) exhausted disposable 160 MiB APFS, HFS+ and exFAT volumes, leaving respectively 2, 2 and 3 MiB writable. All three refused the streamed write without a partial output. After freeing space they all produced `9f5ff7b1c9f2db6fe1eb0bfc99c2d456f1f0ade1a57a02c41ee56ecf7e05f552`. Each image detached and was removed. The [live checkpoint test](../tests/live_checkpoint.py) separately interrupted a run for a changed marker, deletion, a same-size edit, a symlink substitution and quarantine during export. Retry reproduced the original FITS. Existing alias, racing-writer, sidecar and session tests passed.

### Reproduce

Use the original sources and binaries described in [large calibration](large-calibration.md). The first invocation writes baseline measurements then exits unsuccessfully at the RSS gate. Use new paths for both JSON files.

```sh
python3 tests/stream_output.py "$cli_e8a937a" "$controls" "$before"
python3 tests/stream_output.py "$cli" "$controls" "$after" --baseline "$before" --compare "$cli_e8a937a" --faults
python3 tests/live_checkpoint.py "$cli" "$lco"
python3 tests/media.py "$cli" "$hst_pairs"
make mac-test web-test
```

## Input changes during direct CLI output

Local 121, 29 December 2026. A direct tiled `stack` or `calibrate` without a checkpoint did not have the session or checkpoint checks. The output stage itself was verified, which could not detect source drift. [stream_inputs.py](../tests/stream_inputs.py) uses only generated scratch files. It stops its own child after the first 131,072 samples are written, changes one float32 value without changing size, file identity or modification time and resumes. It restores the generated source for the retry and checks the original digests. No real exposure is ever modified or used as an overwrite destination.

At `8639685` all five cases published. Changing an unread light produced −56 in place of 13, and an unread dark produced 140 in place of 3. Changes in a previously consumed part of a light, an existing destination case and the aligned case could also go unnoticed even where the inspected pixel happened to remain correct.

Require five explicit refusals with a change warning, no new output or modified prior output, no temporary leaks, exact expected samples on retry and successful reopening. Keep the large compressed control under 64 MiB, keep all 35 historical FITS outputs identical and exercise prior publication faults. Report any additional time or space, including the cost of the new input scans.

### Direct input verification results

The direct command now captures header and block checks before reduction. It checks the opened object and each block being decoded. It verifies the complete ordered input digest again, then checks the staged export and file identities before publishing. Raster output from the same tiled engine uses the input checks before encoding. The existing session and checkpoint paths retain their own selection and manifest logic. The in-memory regression changes both a consumed sample and its file stamp separately to expose the difference between block and whole-set verification.

Run `python3 tests/stream_inputs.py "$prior" --previous` against `8639685` and omit `--previous` for the new build. All five changes were refused in local 121, the three prior disposable exports stayed byte-identical, and no new destination or stage remained. All five retries produced every expected sample and reopened. [Prior stage faults](../tests/stream_output.py) also passed. All 35 outputs agreed byte for byte with both the preceding CLI and `e8a937a`. The suite binary SHA-256 was `764005ab80307ac637588dfe76ae5440e17c09a0d5c6d36f9d251998308a6a19`.

Five alternating pairs after a warm-up on the same 9600 × 6422 controls with `/usr/bin/time -l` yielded the following. Both pairs use the same local build. Separate runs can give different resident peaks.

| Comparison | Median seconds (range) | Median peak bytes (range) |
| --- | ---: | ---: |
| Previous streamed `8639685` | 1.5620 (1.5531–1.5740) | 10,551,296 (10,551,296–10,551,296) |
| Local 121 | 1.6277 (1.6242–1.6405) | 14,057,472 (10,715,136–14,073,856) |
| Earlier whole output `e8a937a` | 1.3688 (1.3617–1.3773) | 506,347,520 (502,988,800–506,363,904) |
| Local 121 second series | 1.6363 (1.6348–1.6543) | 10,731,520 (10,715,136–14,106,624) |

The two additional scans and read checks cost 4.2% median time against the preceding streamed build here. Keep the extra I/O visible for slow media. These are warm local tests. No method here atomically freezes external files during a multi-file acquisition. A writer can make a change after the final check. Acquire to a separate location and process stable files. Non-tiled paths, external media and physical interruption remain separate checks.
