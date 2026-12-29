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

## Changes between opening a selection and accepting its stack

Local 123 protocol. An uncheckpointed Mac FITS stack checks names, indices, sizes, timestamps and file identities. Test a modification that leaves all of them intact. With three synthetic 1024 × 768 lights and one dark, write to a light or dark after the first tile. Challenge an already read position and an unread one. In the latter case restore the original immediately after the next tile. Also pause with a completed result still in the worker queue and change a light or dark, then resume. Use only disposable generated exposures.

Require all six attempts to preserve the old document, review position, roles and reference, with a specific change warning. Require an unmodified retry in the same editor to match a reopened CLI mean byte for byte. Test cancellation in both checking phases, with and without a private result. Keep the existing foreground p95 ≤100 ms and pause, cancel and quiescence maxima ≤500 ms. Repeat with the 24-source M17 subset, full-size weighted controls and compressed lights. Keep checkpoint behavior and CLI results.

Local 124 protocol. A `session stack` also verifies a version 3 list before and after stacking. Change an unread sample midway through a staged write and restore it as soon as the worker uses it. Keep the same device, inode, length and modification time. Require rejection of both a light and a dark substitution, without a destination or abandoned stage. Retry each with the original pixels and require exactly 3 at all 8,388,608 locations, with the original list, reordered inputs and an excluded non-image unchanged. Test a mismatch before the first tile, interrupted checkpoint replay and a deliberately damaged master.

### Mac checks and recovery

**Baseline `5d52f78`.** The first native test failed at the expected refusal. On a real scratch filesystem [the barrier driver](../tests/stack_guard.py) demonstrated six silent acceptances. The restored light produced −17 in place of 3, the restored dark produced 140. Four edits to already consumed inputs left the value unchanged but the originals no longer matched. Also tested a 1024 × 1100 result requiring preview preparation. Both queued changes were accepted in that case too.

The new worker records a whole-selection digest and checks each block against the scan that established it. Layout and Rice row descriptors participate. Scans advance by at most 1 MiB per turn. The first runs after the layout checks and before reduction. The last runs on the private result, after preview preparation when required. Resuming a paused recheck, including a finished reply still in the worker channel, restarts that check. The UI can cancel or resume without reading the full dataset on the foreground thread. Row identity, original path and metadata checks remain at adoption. A checkpoint keeps its own manifest.

All eight changed inputs were refused with the old image, review position and reference intact. Each same-window retry and all three clean controls produced the same bytes as the CLI. This includes the larger queued result. Pausing and cancelling in the first and last scans also passed. The file mutation tests ran on disposable FITS with original nanosecond time, size and file identity restored. The memory filesystem test changes its simulated clock and separately aligns the stamp to isolate the block check.

Offscreen key dispatch on the local Mac, one interrupted run per layout. Tables give compact 760 × 590 followed by standard 1170 × 800. The last column includes the retry. All six saves matched the CLI. The comparison uses real images as stress inputs. The weighted bias pair is not an astronomical light stack.

| Inputs | Paint p95, ms | Pause, ms | Cancel, ms | Worker idle after cancel, ms | Total, s |
| --- | ---: | ---: | ---: | ---: | ---: |
| M17, 24 FITS | 1.974 / 3.017 | 1.643 / 2.309 | 10.267 / 12.513 | 0.024 / 0.014 | 23.775 / 23.862 |
| Weighted 61.65 MP controls | 2.225 / 3.311 | 1.808 / 2.232 | 8.229 / 10.138 | 0.007 / 0.007 | 3.532 / 3.660 |
| Compressed LCO pair | 1.758 / 2.866 | 1.758 / 2.328 | 8.728 / 13.293 | 0.008 / 0.008 | 4.603 / 4.759 |

M17 had taken about 20–21 seconds with the prior metadata checks. Reading all the files twice more costs time. These single runs include input dispatch and retry, with no inference about cold or external storage. A writer can still alter a source after its final read. Avoid stacking into an actively changing set. Mixed formats and non-tiled methods require separate tests.

```sh
python3 -B tests/stack_guard.py "$cli" --previous "$source_5d52f78"
python3 -B tests/stack_guard.py "$cli"
python3 -B tests/detector_cache.py "$cli" "$m17" "$lab/base/trim" "$lab/interrupted" --desktop
python3 -B tests/stack_latency.py "$sutherland" --cli "$cli" --detector
python3 -B tests/stack_latency.py "$lco" --cli "$cli"
```

### Saved-session verification cost protocol

Before the first timing comparison, keep the same uncheckpointed v3 night and ordered controls as [the duration trial](../tests/duration.py). Use all 420 Holomon originals in reverse command-line order, including 52 excluded rows, 353 sixty-second lights, 15 calibration inputs and a later reference. Require all output bytes to match `22a8a618cd06bfc00457d3cca6765e8d6a43977095431607d0b9c3ea7e7b66bf`. Reopen each master. Use one warm-up pair and five alternating measured pairs. Include launch through publication. Compare the median time and peak resident memory with the packaged local 123 CLI at `245a38a`. Allow up to 10% growth in each median as a local engineering target. Keep the additional verification even if further performance work is needed.

### Saved-session substitutions

Local 123 read the complete session before and after stacking. A reader could still consume changed bytes and miss the change after a writer restored the original. The [temporary-write test](../tests/session_inputs.py) paused only the child it created. After 131,072 samples had reached the unpublished stage, it changed one detector value beyond the midpoint of an 8,388,608-sample image. At a stage length of 4,325,376 samples it restored that value. Both times the inode, length and nanosecond timestamp matched. The prior build published **−66 instead of 3** for a changed light and **140 instead of 3** for a changed dark. The independent MemFs test also demonstrated a missing digest check before the first tile.

A version 3 list includes the digest of each original, including FITS padding and any additional extensions. Match the digest to the file when recording its read checks. Use the same rule for a checkpoint before trusting a stored tile or writing a new manifest. The frame order comes from the previously verified list. A pinned later light changes integration order. Each path still needs its own digest from the saved row. Check excluded rows too when verifying the complete list.

Both temporary changes now stopped before the altered sample could reach the unpublished stage. Both original retries reopened with 3 at all 8,388,608 locations, SHA-256 `feaf4bc50b94b753e204821f933ccf4229c1caf2b721074a3a7dfd33c0f26fba`. Forced termination after eight checkpoint tiles left an unpublished stage. A changed dark and a changed excluded non-image both stopped recovery. With those files restored the reordered retry reproduced the same digest, preserving the original tiles, list and abandoned stage. The scratch directory was discarded after the test. The MemFs test also rejected a mismatched saved digest at zero pixels with and without a checkpoint.

**Performance failure.** [Trial 124](session-guard-cost.json) retained the complete historical FITS in 12 runs and passed the memory target, but missed elapsed time. Across five measured warm pairs, 5.565 → 6.861 s median (+23.3%), peak 26,869,760 → 28,770,304 bytes (+7.1%). Session relinking and block verification each read the inputs separately. Try recording the checks from exactly the same bytes as relinking, without changing either limit. Check header, file and digest mismatch, reversed order, skipped rows, multiple scan chunks, checkpoint compatibility, damaged source refusal and lossless retry.

```sh
python3 -B tests/session_inputs.py "$prior" --previous
python3 -B tests/session_inputs.py "$cli"
python3 -B tests/session_cost.py "$prior" "$cli" "$holomon" "$historical_mean" "$lab/times.json"
```

### Sharing the first session read

Local 125 after `08fe0cd`. For an ordinary tiled FITS stack, the first complete version 3 check now records read checks from the same bytes that verify each file. Only selected FITS need a layout. A changed header, wrong row, file identity, digest or missing block list prevents reuse. The command still checks every file, including the excluded rows, before publishing. Checkpoints use their own verified manifest. The test covers reordered dark and light paths, a later reference, an excluded non-image and reads spanning several chunks.

[The same 420-file cost comparison](session-reuse-cost.json) now passes both budgets. Original input length 1,828,872,000 bytes. Five measured pairs after one warm-up, with all 12 reopened files byte-identical to the historical master. No trial changed an input.

| CLI | Median s (range) | Median peak bytes (range) |
| --- | ---: | ---: |
| Local 123, before block checks | 5.556 (5.529–5.575) | 26,853,376 (26,820,608–26,869,760) |
| Shared first read | 5.616 (5.603–5.649) | 28,688,384 (28,655,616–28,868,608) |

The elapsed-time increase fell from 23.3% to 1.1%, with 6.8% higher peak memory than local 123. These warm local results cover the stated list and file sizes. The cost of the check on an external drive or a much larger night remains unmeasured.
