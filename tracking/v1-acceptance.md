# Blood Moon 1.0 acceptance

**116/131 complete · 15 open · 0/4 final validation gates complete.** Frozen on 29 December 2026 by Max at local main `950860e6a84cddf34a588b7a9875f1834f7d6b3e`. The [roadmap](roadmap.md) at that revision is authoritative. Its file SHA-256 is `d30a4c974dc47d543451a516297eccb5ee5dd5d79f84aa3f69a1a6d159ec0c71`. Recover it with `git show 950860e:tracking/roadmap.md`.

BM-001 through BM-131 are the one-based checkbox positions in that frozen revision. The original 110 checked items retain their IDs. The 21 open items are reproduced verbatim below. Keep the denominator, ordering, criteria, [numerical gates](verification.md#decision-criteria), [full milestone requirements](release-plan.md) and [release procedure](../docs/releasing.md) fixed. The [workflow queue](stable-1.0.md) supplies detail. Passing a subset, changing the version, or completing a benchmark never closes the whole row. Reopen the same ID if a regression invalidates prior evidence.

Update a status and the corresponding roadmap check together only with linked evidence for the entire criterion. Run `python3 -B tests/v1_acceptance.py` to check identities and totals. Append tested revisions, results, uncertainties, failures and the exact next action to [verification](verification.md). Link new correctness, data-loss or safety failures to the affected ID there and report them promptly. No new checklist items for 1.0. Use the [1.1 backlog](backlog-1.1.md) for optional work.

## Work order

Repeat the [mixed-night browser check](independent-nights.md#build-62-release-repeat) for BM-052 and BM-120. Keep the 240 s limit for each order and verify relinking, cancellation, retry and the master. Physical checks stay open until measured.

Complete [three comparisons with Siril](siril-v1.md) for BM-128 through BM-130. Reuse the completed BM-037 and BM-062 evidence. Continue BM-102 for the moving target. Use the recorded selections, independent checks and exclusions. Measure at least five matched repetitions per workflow with the same machine, inputs, geometry, precision and warm-up policy. Include failure, recovery and reopen. Preserve failed controls. No claims of a win on incomplete comparisons. If a prerequisite is unavailable, record the exact gap and move to another open gate. Stop tuning passed criteria.

Next take remaining actionable rows in dependency order. Perform focused tests during each local change and run the integrated Mac and web suites as a batch. Keep remote checks for meaningful release checkpoints. Preserve signing, notarization, clean installation, physical devices, human checks, both CI workflows, deployed revision, immutable tag and all publication and download requirements for stable.

## Frozen open items

| ID | Status | Requirement at the freeze | Evidence and next check |
| --- | --- | --- | --- |
| BM-012 | Open | Verify physical removable media, network filesystems and power-loss recovery, including interrupted checkpoint writes. | [Recovery](release-plan.md). Repeat interrupted writes on actual media and network storage. Check original, resumable and final bytes. |
| BM-018 | Open | Repeat with human input through the physical display, VoiceOver and trackpad. | [Session replay](holomon.md). Verify real input and spoken status during pause, cancellation and recovery. |
| BM-021 | Open | Check physical Finder drags and the accessible alternative in both native window sizes. | [Window checks](0.2-workspace.md). Drag files, then use keyboard and VoiceOver to reproduce the same selection and error recovery. |
| BM-022 | Open | [Validate pointer zoom and AppKit magnification on a physical trackpad](0.2-workspace.md#zoom-in-develop) | [Zoom](0.2-workspace.md). Verify anchor, bounds and preserved view on a real trackpad. |
| BM-031 | Open | Verify astrometric accuracy, corner residuals and image quality on an independent meridian flip. [WASP-11](holomon.md#two-reserved-nights--29-december-2026) lacked measurement coverage and has two unresolved fits. | [Flip measurements](holomon.md). Keep both failures. Check coverage, corners and matched quality on a distinct complete flip. |
| BM-037 | Done | Verify DSLR positions on stars excluded from matching and run the [separate night](m17.md#prospective-independent-dslr-night) against Siril. | `950860e` [M17](m17.md#bm-037--withheld-dslr-positions), `26740c0` and `335eb3e` [M31](m31.md#bm-037-decision). Retain initial coverage failure. BM-129 still fails width and blue bias. |
| BM-052 | Open | 0.4.1 · Verify a full night of exposures, accessibility and device layouts | [Night](night-selection.md), [web](web-ux.md) and [interrupted checks](web-ux.md#bm-052--resume-frame-checks). Repeat the complete cross-midnight cull, calibration, retry and export with verified inputs and devices. |
| BM-062 | Done | Check registered quality, large-camera browser processing and matched Siril timing on an independent night with a complete narrowband calibration set. | [Independent SII comparison](helix.md#bm-062-decision) at `335eb3e` and `fbdef8b`. [Full-sensor H-alpha browser run](large-web.md) separate. Keep both NGC 896 failures. |
| BM-081 | Open | Resolve two affine ties and the development corner regression. Preserve the [independent measurements](tucanae.md#reserved-47-tucanae-results) | [Ties](tucanae.md). Reproduce both ties and the earlier regression. Apply the original affine and corner tests. |
| BM-087 | Open | [Validate joint field distortion on new independent sequences, including unsolved inputs](joint-sequences.md) | [Joint fits](joint-sequences.md). Compare independent solved and unsolved sequences with the frozen linear controls. |
| BM-090 | Done | Reduce the measured width gap without loss of SNR or aperture flux | [Solved field](field-sampling.md#bm-090-decision) at `6171965`. All six repeats passed the independent widths, flux and SNR gates. Incomplete Siril controls retained. |
| BM-100 | Open | [Blind plate identification and validation on a naturally distorted wide field](sky-index.md). One archive discrepancy and overlapping detector edges remain open | [Archive recheck](sky-index.md#bm-100--frozen-eligibility-check). Only 20/24 fields eligible against 23 required. Keep both inaccurate acceptances, overlap and the separate 18/20 failure. Check provenance if official inputs change. |
| BM-102 | Open | Validate against [independent photometric standards](standards.md#gates) and real moving objects. The [three held-out Apophis cameras](apophis.md#matched-held-out-reductions) passed the displacement and sampling checks in Blood Moon. The embedded integrity failures, small detector motion and single night keep this open. | [Standards](standards.md) and [moving objects](apophis.md). Retain integrity failures. Use independent standards and a verified track with sufficient motion. Feed BM-128–130. |
| BM-109 | Done | Validate noise models, nebula contamination and field-dependent blur on more real data | [Reserved Tarantula pair](tarantula.md#bm-109-decision) at `44a52ab`. Spatial profiles, noise, flux, matched widths and recombination passed. Very little injected flux in the approximate stars layer. |
| BM-120 | Open | Measure interactive output memory across larger nights, reduce repeated Rice decompression and test slower storage | [Interactive measurements](many-nights.md#ten-night-retention-limit) and [Rice counts](many-nights.md#compressed-oiii-field-counts) passed. Verify physically slower storage. |
| BM-121 | Done | Profile native and GPU paths and validate numerical agreement | [Physical GPU and native profile](acceleration.md#field-profile-on-apple-silicon) at `39c5dbc`. Guarded results exact. Unsafe path failed. Keep CPU in production. |
| BM-126 | Done | Add broader camera RAW and sequence interoperability and expand script coverage | [Sony detectors and refusals](arw.md#real-compressed-negative-and-decision), [SER](ser.md#two-public-captures), [eleven commands](release-plan.md#bm-126--siril-recipe-interchange) and [limits](../docs/compatibility.md) at `f65a334`. |
| BM-128 | Open | Run DSLR color, mono narrowband and moving-object workflows side by side with Siril | [Comparison evidence](siril-v1.md). Require all three complete reductions. MK lacks an independently clean track. Preserve Apophis integrity failures. |
| BM-129 | Open | Compare SNR, FWHM, registration residuals, sky uniformity, color and photometric error | [Metric gates](verification.md#decision-criteria). Keep per-workflow reference, uncertainty, sampling and failed measurements. |
| BM-130 | Open | Record wall time, peak memory, storage, crash recovery and manual interventions | [Benchmark protocol](verification.md#decision-criteria). Record five or more matched runs per workflow, error paths, restarts and actual steps. |
| BM-131 | Open | Document supported workflows and gaps, validate distribution signing, physical phones and accessibility | [Matrix](../docs/compatibility.md), [setup](../docs/stable-setup.md) and [release](../docs/releasing.md). Verify every stable deliverable, including actual launch and download. |

## Physical and human checks still open

These are parts of the rows above. Simulators, headless renders, scripted inputs, disk images and memory hosts remain separate evidence.

| Existing IDs | Evidence still needed |
| --- | --- |
| BM-012, BM-120 | [Physical removable media, network filesystems, power interruption and slower storage](../docs/stable-setup.md#storage-and-interruption-checks). Use expendable test data and a safe isolated environment. |
| BM-018, BM-021, BM-022 | Physical display, pointer, trackpad, Finder and accessible alternative at both Mac sizes. Verify actual VoiceOver speech. |
| BM-052, BM-130, BM-131 | Complete observing session, keyboard and first-time human observations, interventions, real touch in both orientations, physical phones and accessibility. |
| BM-131 | Signed, notarized clean installation on the available Mac following [one-Mac setup](../docs/stable-setup.md). Record the clean environment type. |

## Baseline and changes

| Revision | Count | Evidence |
| --- | --- | --- |
| `950860e` | 110/131 | Local baseline. All 21 entries above open. Final validation BM-128 to BM-131 open. No remote verification counted for the local candidate. |
| `39c5dbc` | 111/131 | BM-121 closed. [Numerical controls, field intervals and fallback decision](acceleration.md). All four final checks remain open. |
| `335eb3e` | 112/131 | BM-037 closed with [withheld positions, paired separate night and interrupted recovery](m31.md#bm-037-decision). All four final checks remain open. |
| `6171965` | 113/131 | BM-090 closed with [six matched width, flux and SNR checks](field-sampling.md#bm-090-decision). All four final checks remain open. |
| `f65a334`, `6171965` | 114/131 | BM-126 closed after [the final compressed and malformed input checks](arw.md#real-compressed-negative-and-decision). All four final checks remain open. |
| `44a52ab` | 115/131 | BM-109 closed on the [reserved nebula visit](tarantula.md#bm-109-decision). All four final checks remain open. |
| `335eb3e`, `fbdef8b` | 116/131 | BM-062 closed on the [independent calibrated SII and full-sensor measurements](helix.md#bm-062-decision). All four final checks remain open. |
