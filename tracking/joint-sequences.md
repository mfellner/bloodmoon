# Joint registration across a sequence

## Active queue · 29 December 2026

1. **Measure linked lights.** Find common stars on the mono or green plane. Add opt-in `registration joint-field` and `registration joint-pairs` diagnostics. Identify a light that matched via another exposure. Keep Star patterns and Solved field unchanged. Test a rotated and distorted bridge, reverse order, a disconnected component, a bad cycle and a repeated pattern. Publish no fictitious map.
2. **Apply the result.** Use the same fit in stack, calibration, resume and reports in all three clients. Keep the reference grid, pixel support, calibration choices and metadata. No extra transformations of intermediate images. Preserve session state and the last master on failure. Split detection, link search, solution and sampling into interruptible steps. Verify bounds and cancellation in each phase, direct and indirect reports, stale checkpoint and changed source refusals, relink, export and reopen. Check both editors and keep dedicated controls reachable at compact widths.
3. **Prove accuracy.** Test new independent rotations, offsets, a bridge and a meridian flip, including at least one separate acquisition. Hold out complete exposures before looking at pixels. Keep [the previous failed checks](tucanae.md), compare to independent positions, real paired Siril trials and non-overlap controls. No completion from a synthetic chain.

## Local 93 · Specification before implementation

Baseline `f29f7a10` can only fit each light to the first image. No direct correspondence means no output. Use an opt-in method so existing sessions, direct comparisons and checkpoints retain their semantics.

- Keep at most 400 measured centers per light. For short lists compare all pairs through six lights. For longer lists use the reference and the two nearest prior neighbors in list order. This limits the number of attempted edges to at most three per light. Never keep a decoded exposure to form a link after measuring its stars.
- Require an unambiguous one-to-one match, ≥32 shared stars, spread over ≥6 cells and ≥45% of both axes. Reject a repeated pattern and a cycle joining two distinct positions on one detector. Anchor the first image. A missing direct match is acceptable only via a verified connected path. Fail a disconnected component with the original light ordinal.
- Give every physical star one identity across its connected detections. Separate whole identities into fit and check sets before the global fit. Require at least 24 fit and 8 independent check correspondences per accepted link. Exclude every check identity from all normal equations. Initial matching and link screening see candidate stars, so these checks do not replace external positions.
- Solve for maps from each detector into the fixed reference by minimizing squared disagreements of corresponding measured centers on all fit edges. Compare affine and quadratic models. Build one small diagonal block per light and one cross block per link. Reject singular systems and nonconvergence. Fit the reverse maps from neighboring positions in the common grid to actual detector positions, avoiding self-predictions. The sampler always goes directly from the reference to an original light.
- Prefer the quadratic only with more than 5% and 0.001 px improvement on excluded check identities. Require fold-free maps, fit and check RMS ≤0.5 px and maximum ≤1.5 px. Verify a convergent round trip over the usable detector area. Reject a conflicting component before writing a table or a master. Retain the previous ≥250 independent star, RMS strictly below affine, corner, flux, width and SNR requirements for real science acceptance.
- Use independent dense least squares with the published correspondences to check fitted positions to 10⁻⁷ px. Synthetic controls need maximum positional error ≤0.1 px on a known grid, no accepted false links and results for a chain where direct registration fails. Preserve thresholds for every unsuccessful trial. A speed change must preserve output bytes. Keep p95 interaction ≤100 ms and maximum cancel acknowledgement ≤500 ms on the integrated clients.


### Development failure before the reverse-map change

Local 93c passed the synthetic bridge (worst 0.003900 px), reverse order, cycles and independent dense fits. The five 47 Tuc development exposures connected through all ten edges. The six Omega development exposures connected through thirteen. The quadratic inverse failed its 0.5 px round-trip check on Omega lights 5 and 6 at 0.513 and 0.635 px on the 13 × 13 grid. A second three-image case (`ibcj01ttq`, `ibcj01u9q`, `ibcj07e0q`) reached 0.762 px. Neither failure published a table. Additional inverse-closure weights still exceeded 0.5 on a denser grid in the independent calculation.

A quadratic map need not have a quadratic inverse. Test a direct third-degree detector fit against the same training stars, retaining the quadratic common system. Select it only if the pooled check RMS beats **both** lower degrees by more than 5% and 0.001 px and every guard passes. Never add fitted positions as target observations. Use a 25 × 25 round-trip grid containing all 13 × 13 positions and require at least 3 distinct rows and columns and 12 usable checks to reject one-corner slivers. Check the derivative over the whole rectangle with tensor Bernstein coefficients, including interior folds. Check the tile extrema against full image sampling. Keep the same external targets and preserve the original failure.

### Development audit · local 93g

Local CLI SHA-256 `fdce2523875980714606765c76814b987fcfee47e7b6dc652309875433cf7b35`. [The synthetic test](../tests/joint_sequence.py) computes an independent dense rectangular least-squares solution in NumPy. It never uses the production normal equations. All four mono orderings and an eight-light green-only RGB series agreed within 10⁻⁷ px in predicted positions and RMS. Maximum known-position error 0.003900 px. The direct method returned unmatched for the last light of the three-light chain. Joint returned depth 2 in both orders. Blank, truncated, too few, mismatched, disconnected, grid and translated duplicate patterns refused with empty stdout. The conflicting cycle, near-singular system, interior fold, tiny overlap, per-edge error boundaries and cubic source row support have separate Blood tests.

[The external audit](../tests/joint_fields.py) uses the original [Omega](unsolved-fields.md) development folder and [47 Tuc](tucanae.md) development pairs and cache. Use the first F110W witness for the whole 47 Tuc sequence. Keep every potential seed farther than 5.2 px and measured tie farther than 4 px in **every** detector, using independent WCS projections and associated observed positions. Blood sees only stripped F160W samples. The linear comparison includes both the joint affine and, when available, a direct affine on that link's training pairs. Require better RMS and no worse populated corner p95 against both. Intervals are percentiles of 2,000 star resamples, conditional on the exposures. Stars and detectors recur. These development data are not an independent release trial.

| Light | External stars | Joint affine | Direct affine | Selected RMS and 95% interval, px | Worst corner change, px |
| --- | ---: | ---: | ---: | --- | ---: |
| ibcj01u9q | 474 | 1.721786 | 0.101360 | 0.081012 [0.078185, 0.083944] | +0.003940 |
| ibcj04jdq | 710 | 2.852070 | 2.886902 | 0.089814 [0.080922, 0.099133] | −1.897347 |
| ibcj04jtq | 583 | 2.294639 | 2.037535 | 0.084622 [0.076494, 0.093349] | −2.001026 |
| ibcj07e0q | 684 | 4.057720 | 4.038358 | 0.079377 [0.074166, 0.084951] | −3.203680 |
| ibcj07elq | 486 | 3.963834 | 3.776924 | 0.079683 [0.071835, 0.088661] | −3.859620 |
| ib6v14drq | 1175 | 0.086047 | 0.073994 | 0.072610 [0.069980, 0.075682] | +0.005235 |
| ib6v17msq | 1022 | 0.097562 | 0.094238 | 0.069564 [0.061782, 0.078562] | −0.046238 |
| ib6v19bzq | 766 | 0.231389 | 0.239562 | 0.092917 [0.083822, 0.102748] | −0.181852 |
| ib6v19deq | 912 | 0.307793 | 0.304927 | 0.089243 [0.078198, 0.102031] | −0.263381 |

Omega used 13 links, 2,454 correspondences and 541 tracks. The cubic won. The former three-light failure also passed. 47 Tuc used all ten links, 985 correspondences and 175 tracks. The quadratic won. Both reversed sequences passed the independent fit check. Mixing two Omega and two 47 Tuc exposures failed at light 3 in both field orders. **External gate failed, 7/9.** RMS improved in all nine but corner p95 rose for one Omega corner and two 47 Tuc corners. Keep the two dither failures open along with the earlier pairwise failures. Do not select or tune a model on reserved data.

```sh
python3 tests/joint_sequence.py "$cli" "$fresh"
python3 tests/joint_fields.py "$cli" "$omega_stripped" "$tuc_development" "$tuc_cache"
```

## Restart

Local 93 completes the opt-in CLI geometry diagnostics. Next carry those maps through in-memory and disk stacking, calibrated reports, checkpoints and both editors. Keep the two corner failures open. Investigate correlated repeated detections, outlying centroids and model bias on the development fields. Freeze a candidate before opening any new exposure for validation.

### Local 94 · Integration gate before implementation

Start at `b30f4a1`. The CLI reports a bridge but cannot yet stack it. Require a three-light chain with the middle light in either position, repeated RGB and a real cubic example. Predict all output samples independently from the public models with the constrained 8-tap filter. Require at most 1 float32 ULP per output, exact reference-only borders, bit-for-bit disk, memory and checkpoint samples, matching stack and calibrated report identities, and unchanged input hashes. Reject modes that cannot honor the reference, disconnected sets, insufficient lights, changed originals, stale recipes and output collisions. Check raw and calibrated reports with different role orders and compare both editors' exports to the CLI. Reopen sessions with reversed picks and verify the pin, light order and chosen method. Do not label a pairwise residual overlay as a joint result.

Use one star catalog per input, at most three attempted links per light and one final sampling map per detector. Yield between exposures, links, global model fits and output tiles on Mac. Release each tiled detector after measurement. Never integrate a light before the global solution. Preserve all earlier pairwise modes. Web uses the same Blood math in its existing worker. Jobs must be cancellable before publishing and leave the last good result recoverable. Keep the 100 ms p95 interaction and 500 ms maximum acknowledgement limits and distinguish virtual from physical hardware.

### Local 94 · Sampling and editor integration

Pilot 94e (CLI SHA-256 `045a50d616f6184e5c1db2f06391e3956f11c922c6590a5a95962cc79040c547`) passed `make mac-test web-test` with 307 tests. Mark the phase enumeration as copyable to clear the remaining lint advisory. Baseline 93g rejected `--joint-field`. The [pixel oracle](../tests/joint_stack.py) solves independent constrained interpolation weights, casts each light to float32 before reduction, and rejects any pixel outside one ULP. Use a fresh directory, the original Omega development inputs and the same software as [the pair trials](tucanae.md).

```sh
python3 tests/joint_stack.py "$cli" "$fresh" --omega "$omega_stripped"
sh tests/access.sh
python3 tests/star_ui.py "$cli" "$omega_stripped" "$mac_after" --joint --dark "$test_dark"
node tests/field.cjs "$omega_stripped" "$cli" joint-field "$web_after" "$test_dark"
python3 tests/compare_editor.py --joint "$mac_before" "$mac_after" "$web_before" "$web_after"
```

For the matched baseline, run the same Mac harness with `--before --source` pointing to the earlier source and serve its generated site using `joint-before`. Use the same six exposure IDs in both views. The synthetic dark comes from `tests/field_stack.py`. The compact Mac pilot had pushed the report below the fold. A shared Alignment and Combine pixels disclosure design now keeps both controls and the report visible. Open one at a time. Escape or choosing an option restores keyboard focus. The AppKit probe found the actual selected button and pressed through both alignment states at both sizes. This does not measure VoiceOver speech or physical input.

- The three-frame bridge and its reverse each took 0.06 s. All 524,288 output pixels matched exactly, as did 786,432 samples of the eight-light green-only RGB control. The six-light Omega master took 0.40 s and peak RSS was 24,510,464 bytes in one local run. Of 1,028,196 output samples one differed by one ULP. All 303 samples covered by the reference alone were exact. Only a plate on the reference propagates.
- Forced disk and memory results agreed for Mean, Median, Weighted, Sigma and Rejection. Both checkpoint passes reproduced the file. Changed originals, different alignment, too few lights, an extra blank, Drizzle and output collision failed safely. A structured synthetic dark changed the result. Precorrecting the inputs gave the same samples and rows. Wasm packed and bounded reads agreed for raw and calibrated bridge reports, Mean, Weighted and Median. Failed identity checks refused altered inputs.
- Six Omega inputs in both editors, with and without a synthetic dark, reproduced the CLI masters. The direct pair preview showed 60 check stars at 0.069 px RMS and distinguishes that check from the full network. Session restore from reversed picks, reference, locked stretch, detail, failure identification, exclusion, undo, retry, export and reopen were tested in their respective harnesses. Cancelling raw and calibrated reports emitted no table. A changed pin invalidated a pending report. One regression test exposed a retry that would start a stack after a report failed. The retry now keeps the raw or calibrated request and opens the destination prompt.
- Four offscreen Mac trials of detection, link matching, model fitting and tile integration had worst phase p95 82.50 ms and maximum cancellation 21.15 ms. Chrome and emulated mobile WebKit cancellations were 33.02 and 31.68 ms. These are local timings. They exclude actual phone hardware and physical display latency.
- All sixteen matched Setup and overlay photos were pixel-identical. Mac 760 × 590 and 1170 × 800 had square photos of 424 and 830 physical pixels at 2×. Web 1440 × 900, 760 × 590, 390 × 844, 320 × 568, 844 × 390 and 568 × 272 measured 659, 349, 237, 116, 270 and 152 px square. Phone controls were at least 44 px tall. No outbound file requests. Check the original [control review](editor-controls.md) for broader coverage.

### Next acceptance work

Keep `b30f4a1` and local 94 as comparison points. Reproduce the two dither regressions before changing registration. Compare robust estimators on development-only observations with unmodified external masks and both linear references. Preserve the existing cubic and quadratic guards. Test a new held-out acquisition only after freezing a candidate. Measure a longer sequence and compare the resulting stars, sky and cost with Siril. The earlier failed fields, independent meridian flip, physical accessibility and clean distribution gates remain open.

### Local 94 · Clean integrated rerun

Revision `a42751fd1b1db6be396e8f7f7105cf778f512264`, CLI SHA-256 `4b871e5a808f210b88b020255e2ac5c922ffcce97dbb93834ff2a4825505ba4c`. `make mac-test web-test` passed all 307 tests with zero lint findings. AppKit adapter checks passed at both sizes. All four joint FITS files were byte-identical to pilot 94e. The six-light HST run took 0.41 s at 24,444,928 bytes peak RSS. One of 2,338,916 samples differed from the independent calculation by one float32 rounding step. In four offscreen Mac trials the maximum tile p95 was 70.07 ms and the slowest cancel took 21.01 ms. Chrome and emulated mobile WebKit took 32.96 and 33.14 ms to cancel. All sixteen matched images retained the same photo pixels. This is a local integration, with no tag or remote run.

### Local 95 · Dither investigation

Keep the same 11 development lights, external association rules, seed exclusions, thresholds and incumbent linear controls. Reproduce the local 94 errors on the identical stars. Test bounded influence, repeated-track weighting, brightness-dependent centroid shifts and saturation checks separately. Keep every link, fold, round-trip and independent dense-solve requirement. For any change in measured ties verify the previous affine and joint models on exactly the same external stars as well as the new controls. Never improve the comparison by worsening the baseline. Verify an unchanged or better synthetic bridge, a disconnected field, known blends and distorted stars. Change the checkpoint recipe if output coordinates change. Reserve new acquisitions for a frozen method.

### Local 95 · Shared camera specification before implementation

Clean 94f reproduced both development failures on the same stars. In a separate rectangular least-squares prototype, robust reweighting, inverse track frequency, magnitude terms, wider centroid kernels and weighting the reference more strongly each left at least one populated corner worse than a linear control. Huber weights on the two unconstrained fits moved Omega to −0.01100 px but 47 Tuc to +0.00930 px. No change to detection, tie assignment, calibration or external sampling.

**Hypothesis.** When all lights come from the same camera, separate distortion maps can mistake measurement noise for changes in the optics. Keep one quadratic correction `G(x) = x + D [x², xy, y²]` on centered detector positions, in units of half the longer image side. Fit one affine pose `A_i` per light with the reference pose fixed to identity. Minimize disagreement between `A_i G(x)` and `A_j G(y)` on **training** pairs with a Cauchy weight at 2.385 times the radial median divided by √(2 log 2). Start from the affine common fit. Recompute the scale at each iteration. Add a penalty `0.08² ‖D‖²` to discourage large corrections for small motions. This constant was chosen in development. It is not a measured camera property. Zero regularization left a +0.00141 px corner and 0.1 increased held RMS above the existing 47 Tuc quadratic. The prototype at 0.08 improved pooled held RMS and eight of nine external RMS values over 94f, with +0.00007 px on one light. Its narrowest passing margin was only 0.00028 px. Require independent exposures before claiming generalization.

- Solve with the existing sparse pose blocks and a six-variable Schur complement. Check rank before regularization and finite updates. Reject nonconvergence after 24 steps. Allow cancellation between iterations. No dense square over the whole sequence. No check detections enter the parameter fit.
- Evaluate the composed maps `G⁻¹ A_i G` and `G⁻¹ A_i⁻¹ G`. Project each onto the existing polynomial basis on a uniform 21 × 21 grid for direct evaluation. This is a numerical representation of the fitted functions. No grid samples enter star matching or the camera fit. Require projection deviation ≤0.1 px on a 25 × 25 grid, both directions, plus all existing closure and regularity checks.
- Only challenge an accepted curved fit. Use the same polynomial degree. Require strictly better pooled check RMS than the incumbent, each prior lower-order gain and all maximum, per-edge, fit and check limits. For a cubic also require the original gain over the quadratic representation of the same camera. Reject a folded camera, rank failure, inconsistent or non-improving model without discarding the existing checked solution. Preserve all earlier failure cases and all original affine controls.
- Compare coefficients through predicted positions to a dense independent rectangular solution to 10⁻⁷ px. Retain the old pair tables byte for byte. Test a known common camera and an inconsistent one. Record wall time, memory, progress, cancellations, byte agreement, original hashes, external per-light changes and unsuccessful runs. Repeat the integrated gate, switch the joint checkpoint identity and keep this local.

### Local 95 · Measured development result

The 95a integrated build (CLI SHA-256 `9040d955ffd38f90d496ddcab5d74ff080fb1c8c2eba2de194577bdd5373dfc7`) passed `make mac-test web-test` with 309 tests and no lint findings. [The independent solution](../tests/joint_optics.py) forms the full rectangular Jacobian with NumPy, checks rank, solves by least squares and uses Newton's method to invert the fitted camera. All predicted grid positions agreed to 10⁻⁷ px in both sequence orders. The four `joint-pairs` tables were byte-identical to 94f. The existing affine controls and all external counts are unchanged.

| Light | 94f RMS | 95a RMS and 95% interval, px | Worst corner change vs better affine p95, px |
| --- | ---: | --- | ---: |
| ibcj01u9q | 0.081012 | 0.075918 [0.073025, 0.078730] | −0.026486 |
| ibcj04jdq | 0.089814 | 0.083877 [0.074508, 0.093490] | −1.909892 |
| ibcj04jtq | 0.084622 | 0.080680 [0.072649, 0.089355] | −1.986218 |
| ibcj07e0q | 0.079377 | 0.076268 [0.070756, 0.082126] | −3.192755 |
| ibcj07elq | 0.079683 | 0.077182 [0.068821, 0.086438] | −3.870637 |
| ib6v14drq | 0.072610 | 0.070774 [0.068095, 0.073918] | −0.000279 |
| ib6v17msq | 0.069564 | 0.069338 [0.061466, 0.078342] | −0.046374 |
| ib6v19bzq | 0.092917 | 0.092625 [0.083447, 0.102483] | −0.184775 |
| ib6v19deq | 0.089243 | 0.089310 [0.078341, 0.102029] | −0.274228 |

All nine passed the same external geometry test on development data. The two dither failures against affine are resolved here. `ib6v19deq` rose by 0.000067 px relative to the prior joint solution. These estimates have uncertainty. The smallest corner margin on `ib6v14drq` is too small to infer a reliable advantage on new images.

The synthetic bridge, reordered inputs, incompatible fields, repeated RGB and analytic checks passed. Moving every check star by 20 px left the estimated lens and poses identical. Identical poses could not identify a lens. The previous checkpoint replayed in 94f and failed safely in 95a, with no changed checkpoint or tile. All 2,338,916 samples matched the independent calculation exactly. One six-light run took 0.39 s, peak RSS 24,461,312 bytes. Mac offscreen runs at both sizes included pause and cancel in both new phases. The longest cancellation was 19.93 ms. Chrome and emulated mobile WebKit took 32.66 and 32.50 ms. Sixteen matched Setup and overlay photos were pixel-identical. Desktop and mobile reports, sessions, exports, retry and calibrated means passed. These checks cover six different field exposures. See the longer replay below.

### Local 96 · Long sequence regression before repair

[The stress test](../tests/joint_scale.py) repeats the same six public Omega inputs ten times under distinct names. These are repeated pixels for scaling tests only. Use the same software as `tests/star_ui.py`.

```sh
python3 tests/joint_scale.py "$cli" "$omega_stripped" "$fresh"
```

The compact 95a trial connected 60 lights with 51,938 directional observations. The CLI took 0.40 s at 24,985,600 bytes peak RSS with six and 5.35 s at 39,288,832 bytes with sixty. The 60-light output matched the offscreen Mac byte for byte. Camera refinement p95 was 5.45 ms, matching 21.07 ms and the slowest cancel 78.26 ms. **Failure** during pixel combination, p95 115.18 ms, maximum 115.66 ms. The rise in raw RSS also exceeds the 10% target. Keep the memory gate open and measure retained registration data separately from output and input manifests.

Keep the same output grid and sample order. Bound work between yields by retaining partial sums and counts. Keep finite contributors only and make partial tiles ineligible for checkpoint publication. Test raw and calibrated means, Weighted, RGB boundaries, changed inputs, replay after interruption, a failure after at least one source, rerun and exact bytes on all clients. Require ≤100 ms p95, ≤500 ms maximum acknowledgement, exact CLI agreement, no abandoned partial output. Compare the same 6 and 60 cases at both sizes and report costs. Preserve the earlier failure. Freeze before testing an independent acquisition.

### Local 96 · Bounded turns and a verified master

The first interruption test paused a registered mean after part of a tile. The old reducer never exposed that point. A second test interrupted the final noise pass and found an advanced survey cursor with no matching transform. The [disk reducer](../src/disk.blood) now checks cancellation before advancing a survey channel. It advances the source cursor only with the corresponding signal. A failed next read leaves the existing sum unchanged. Pending pixels never count as a checkpoint tile. Both Mean and Weighted finish in original exposure order with float64 sums and denominators. Missing support contributes to neither. The [web range reducer](../web/ranges.blood) follows the same rule.

- Count decoded rows and sampling work between turns. For long registered runs without checkpoints, bound both accumulation planes together to 1 MiB. Keep previous checkpoint dimensions and recipes. An ordinary registered strip reuses cleared storage. Recheck the input bytes even when reusing the allocation. Read uncompressed FITS through 1 MiB pages cut at verification boundaries. The decoded strip can still span the detector on a rotation.
- Stream shape votes from 16 catalog roots at once. Check exact translation and half-turn keys in every bucket that could reach the ambiguity threshold. The collision test forces many unequal keys into one bucket. Compact tie records retain the same fit and check identities, with an explicit size check.
- [Failure tests](../src/disk.blood) interrupt before a read, remove a later light, retry, resume and compare another tile partition. They exercise growing and shrinking strips, changes in the last page and short reads. [Sample checks](../src/frame.blood) cover signed zero. WebAssembly checks an 18-light overlap against the packed path and changes a later block during a split read before retrying.

**Development costs and rejected candidates.** Splitting means alone reached 13.47 ms p95 with 6.41 ms cancellation. Peak RSS still rose from about 25 to 31 MB. Two five-pair trials with smaller temporary data still failed at +12.97% and +20.37% raw growth. Narrower tiles reached 6.12 s for sixty lights. With buffer reuse and 65,536 samples on long runs, growth was +7.35% for Mean and +6.35% for Weighted but Weighted slowed from 4.95 to 5.36 s. Allowing extra buffer capacity also increased peak use. Keep the same memory threshold and report time alongside it.

Use the same stripped Omega development inputs and environment as [the joint tests](#local-94--clean-integrated-rerun). Run sequentially. The [cost test](../tests/joint_cost.py) warms each fresh-process pair once, alternates order five more times and compares every FITS hash with the baseline for that count. Compare all fields of both CSV reports exactly. Measure wall time and peak resident bytes using macOS `/usr/bin/time -l`. Require <10% median peak RSS growth for ten times as many lights, including the complete manifest.

```sh
for method in mean weighted
do
  python3 tests/joint_cost.py "$before" "$cli" "$omega_stripped" --mode "$method"
  python3 tests/joint_scale.py "$cli" "$omega_stripped" "$fresh/$method-small" --method "$method"
  python3 tests/joint_scale.py "$cli" "$omega_stripped" "$fresh/$method-wide" --method "$method" --default
done
```

Headless UI on the first integrated candidate `76770fd51f0868cf870c8cb2b161ca0bfe7b0f714bc53a7c775f4d01a4f26bbb`. Each replay used 60 entries and 51,938 directional observations. The offscreen scene timed a job turn through presentation, paused and checked the unchanged fraction, dispatched Escape in six phases, retried and checked the selected light, pinned reference, detail zoom and locked stretch. Every reopened FITS matched the CLI exactly.

| Method | Window | Combine p95 / max, ms | Highest phase p95, ms | Slowest cancel, ms | Completed run, s |
| --- | --- | ---: | ---: | ---: | ---: |
| Mean | 760 × 590 | 9.71 / 55.31 | 10.97 | 10.31 | 5.664 |
| Mean | 1170 × 800 | 9.82 / 48.39 | 11.90 | 11.23 | 5.883 |
| Noise weighted | 760 × 590 | 9.62 / 45.47 | 11.33 | 10.11 | 6.005 |
| Noise weighted | 1170 × 800 | 9.79 / 63.20 | 12.16 | 10.44 | 6.334 |

480 combination turns per run. Matching stars was the slowest phase by p95. The integrated `make mac-test web-test` ran 314 Blood tests with zero lint findings. AppKit adapter checks passed. The four reference images matched 2,338,916 independently computed samples exactly. Nine of nine development light comparisons passed. All 16 matched Mac and browser photo regions were identical to the comparison renders. Desktop Chrome and phone-emulated WebKit acknowledged cancel in 34.64 and 31.12 ms on the six-light sequence.

The first integrated candidate used 81,920 samples per long tile. With six lights Mean took 0.40 s at 16,678,912 bytes. With sixty it went from a baseline 5.48 s (5.46–5.50), median RSS 39,436,288 bytes, to 4.89 s (4.88–4.90) and 18,251,776 (17,170,432–19,021,824) bytes. That is +9.43% median growth. Weighted went from 16,777,216 to 18,857,984 (17,219,584–19,005,440) bytes. **Failure** at +12.40%. Its sixty-light time also rose from 4.95 s (4.94–4.98) to 5.03 s (5.02–5.04). Both methods preserved every FITS and CSV byte.

### Local 96 · Reusing a star index

A light in a long sequence compares with up to three neighbors. Index its measured centers once and release that index when moving to the next light. Continue after a failed link without changing the dependent neighbors' index. A seven-catalog test checks all 15 attempts, including an unrelated field. Inline the sampling branch and fit the two accumulation planes in 1 MiB when there are more than 16 inputs outside checkpoint mode.

Local 95 CLI `9040d955ffd38f90d496ddcab5d74ff080fb1c8c2eba2de194577bdd5373dfc7` versus integrated CLI `7f1f8f8b13ffeccd94dd80b1599925a338467d0c4d8bd78548d3682c7a5109b1`. Each cell gives the median and range of five timed trials, including process startup. Peak RSS includes the manifest. Input copies were read-only and the originals and all copies were hashed again.

| Method | Lights | Before, s | After, s | Before, bytes | After, bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mean | 6 | 0.41 (0.40–0.41) | 0.36 (0.36–0.36) | 24,985,600 (24,969,216–25,001,984) | 16,613,376 (16,580,608–17,989,632) |
| Mean | 60 | 5.53 (5.50–5.53) | 4.57 (4.56–4.58) | 38,682,624 (34,537,472–47,054,848) | 17,874,944 (15,695,872–18,104,320) |
| Weighted | 6 | 0.42 (0.42–0.42) | 0.37 (0.37–0.37) | 24,068,096 (23,986,176–28,409,856) | 16,678,912 (16,613,376–16,711,680) |
| Weighted | 60 | 4.95 (4.93–4.95) | 4.71 (4.70–4.73) | 31,014,912 (25,755,648–31,129,600) | 17,842,176 (16,809,984–18,268,160) |

Median growth with ten times the lights was 7.59% for Mean and 6.97% for Weighted. At 60 lights the time savings were 17.36% and 4.85% respectively. The FITS hashes, full pair tables and joint summaries matched the prior CLI exactly. `make mac-test web-test` passed 315 Blood tests and lint. AppKit adapter checks, all nine external development checks, the four independent image comparisons and all 16 matched photo regions passed. Web cancellations took 32.98 and 37.15 ms. The current reader refused the incompatible pre-camera checkpoint without rewriting it.

Both offscreen Mac sizes passed again on the final candidate, including the 24 cancellations, reversed-row session reload, resumption of the view state, export and reopen. Every method and size used 560 combination turns. Durations in milliseconds except the total.

| Method | Window | Combination p95 / max | Highest phase p95 | Longest cancel | Completed run, s |
| --- | --- | ---: | ---: | ---: | ---: |
| Mean | 760 × 590 | 8.22 / 48.38 | 8.82 | 8.72 | 5.412 |
| Mean | 1170 × 800 | 8.60 / 52.36 | 9.12 | 8.98 | 5.700 |
| Noise weighted | 760 × 590 | 8.34 / 53.62 | 8.93 | 8.43 | 5.932 |
| Noise weighted | 1170 × 800 | 8.57 / 48.58 | 9.60 | 7.96 | 6.090 |

[Cross-version recovery](../tests/joint_restart.py) used the same six exposures ten times each.

```sh
python3 tests/joint_restart.py "$before" "$cli" "$omega_stripped"
```

Complete replay preserved all prior files. Withholding the final two tiles and swapping two inputs caused an explicit refusal. Restoring the correct order regenerated both missing tiles byte for byte. Mean recovered in 2.03 s at 15,794,176 peak bytes (30 tiles, 4,113,587 checkpoint bytes). Weighted recovered in 2.59 s at 18,874,368 peak bytes (8 tiles, 4,113,059 checkpoint bytes). Fresh direct output, intact replay and interrupted recovery matched, including after a rejected collision.

- Mean SHA-256 `9582e7edef5edf8b99efce0482e83cbde4fa1ea0fde67368d3600191d11fa3d0`.
- Weighted SHA-256 `2c53349fb85db2c5cf27fbf1684cf8ab5b9922570ca809c7d3012af9e09429e3`.

This proves the two reductions on this stress case. Keep the sort-based modes, larger independent acquisitions, physical interaction, accessibility and installed-release verification open. The next steps are a frozen joint measurement on new acquisitions and a 60-light compact regression for Median, Sigma clipping and Trimmed mean.

### Local 97 · Independent visits frozen before retrieval

**Question.** On six new exposures of 47 Tuc, can a single camera model reduce astrometric error across the field while preserving real point-source flux, resolution and sky SNR? Freeze `c7474c383cbdf7e9c4eaac5712aba78b13d05c94`, the [Local 96 binary](#local-96--reusing-a-star-index), [test](../tests/joint_trial.py) and [input manifest](joint-holdout.json) before any of the seven new calibrated images are retrieved. SHA-256 of that manifest is `eb54062aca91ae164fbf02e34bb1bdf6fc71effd97a56fa18d38ccb40e6cb08d`. Run once and retain every failure. A later fix needs fresh data.

- [MAST](https://mast.stsci.edu/) public HST program 11677, WFC3/IR calibrated FLT. Select by pointing, time, duration and orientation in the public archive metadata. Use long exposures from the start and end of the visit 15 and 21 groups with intermediate positions in visits 16 and 20. The first F160W light is the fixed reference. F110W in visit 15 supplies independent star identities. The visits do not overlap any earlier pair list. This is overlapping sky on the same instrument. It cannot establish performance on another camera.
- Use the existing [47 Tucanae protocol](tucanae.md#measurement-protocol). Confirm metadata against the manifest and check all available FITS checksums. Strip WCS, preserve every SCI value and exclude all candidate seed and matching neighborhoods across the entire graph, including intermediate lights. Neither engine sees the witness, sky coordinates, uncertainty or bad-pixel arrays. Retain the internal one-in-four track checks separately.
- Require every linked light to have ≥250 independent positions, ≤0.5 px RMS strictly below the same-tie joint affine and any available direct affine. Require central and corner coverage for each, all four corners overall, and no increase in p95 in any populated corner relative to either comparison. Report empty regions and 95% resampling intervals. Require exact reference outside overlap and ≤1 float32 step everywhere against an independent eight-tap calculation.
- Match independently located, positive-aperture stars inside every detector by witness ID. Use ≥100 stars and ≥50 paired widths, absolute deviation of the median ratio to the mean of the six input fluxes ≤1%, FWHM at most 2% wider than WCSLIB with a SciPy cubic spline and no measurable paired sky SNR deficit against affine with the same kernel, the spline or a successful Siril output. Use 2,000 draws with seed 42. A paired difference interval whose upper bound is below zero fails. Never exclude an output based on its discrepancy.
- Run five alternating CLI comparisons on the same Mac, with one thread requested in Siril 1.4.6 (`7187d3d2be83fac24528c06591c305b96a6aa0e53b1834f9ba3e27a1bc2666c4`). Use [global star registration and mean stacking](https://siril.readthedocs.io/en/stable/Commands.html) with a homography, unclamped cubic interpolation, no rejection and no normalization. Check each run log and require all images. Verify the 65,535 sample conversion on the exported reference to within 0.0001 at p99.9. Count zero samples, negative means and negative outputs independently. Use the actual FITS products unchanged. Include process startup. Record retained output and intermediates separately from input copies and test fixtures.

```sh
python3 tests/joint_trial.py "$cli" "$siril" "$dev_cache" "$dev_out"
python3 tests/joint_trial.py "$cli" "$siril" "$new_cache" "$new_out" --split validation --fetch
```

**Development dry run.** Both engines completed the five previously used lights. All four geometric checks passed. There were 192 common positive stars and 128 paired widths. The Blood flux ratio was 1.007263, FWHM 1.43554 px against 1.47690 for WCSLIB and 1.51275 for Siril. All three paired sky SNR intervals included zero. Two of 1,028,196 samples differed from the independent calculation by one rounding step. All 3,421 single-contributor samples matched exactly. Recomputing a mean omitting zeros from Siril's own registered intermediates gave 1,001 negative means. Flooring those at zero reproduced its entire output. Blood retained 2,443 negative samples on its own different maps. This describes the tested command and data. Two separate single trials with extra log checks on the second are insufficient for a speed claim.

### Local 97 · Reserved visit outcome

**Failed.** The [frozen protocol](#local-97--independent-visits-frozen-before-retrieval) was committed at `06a11a613d658dfbee1bb9cff6da5cf86f9aea83`. [Seven receipts](joint-holdout-sha256.json) match the downloaded files after use. None supplied FITS CHECKSUM or DATASUM cards. The test stopped with `geometry` and `common_stars` false. A lower RMS did not prevent individual corner regressions. Keep both requirements open. Do not select or tune a model on these results.

All 15 links connected, with 1,315 measured pairs in 186 tracks. The 1,620 external reference candidates remained disjoint from seeds and links. Every relative map used shared quadratic optics. The entries below give RMS in pixels, 95% resampling intervals and the change in each corner's p95 against the better affine comparator, in the order returned by `omega.regions`. Positive means worse. An empty region contributes no comparison.

| Exposure | External / center | Global / direct affine | Joint [95%] | Four p95 changes, px (sample count) |
| --- | ---: | ---: | ---: | --- |
| ib6v15daq | 979 / 295 | 0.075253 / 0.065286 | 0.064126 [0.062193, 0.066124] | +0.000372 (60), **+0.008665 (40)**, +0.005706 (54), −0.006250 (35) |
| ib6v16hjq | 1047 / 292 | 0.062126 / 0.057076 | 0.056438 [0.054357, 0.058557] | +0.000951 (44), +0.000540 (64), −0.001612 (54), −0.000675 (50) |
| ib6v20ddq | 979 / 289 | 0.067264 / 0.062729 | 0.060152 [0.057297, 0.063952] | +0.000056 (38), +0.003603 (69), +0.000705 (36), −0.008444 (50) |
| ib6v21f4q | 545 / 163 | 0.195716 / 0.194481 | 0.086830 [0.075835, 0.098036] | empty, −0.248246 (49), empty, −0.350893 (52) |
| ib6v21hnq | 715 / 246 | 0.289363 / 0.277270 | 0.089362 [0.079935, 0.100958] | empty, −0.308913 (52), empty, −0.417113 (48) |

The independent sampler matched all 1,028,196 output samples exactly, including the 392 with reference support alone. Only 93 positive stars remained inside all six lights. The minimum is 100. No inference about flux, SNR or FWHM from this sequence. Both products were deterministic across [five alternating pairs](joint-holdout-cost.json). Pixel hashes in that file use big-endian float32 from each output in its stored units.

| Engine | Time, median [range] | Peak RSS, bytes [range] | Retained result and working files, bytes |
| --- | ---: | ---: | ---: |
| Blood Moon | 0.23 s [0.23, 0.24] | 19,644,416 [19,628,032, 19,709,952] | 4,118,400 |
| Siril 1.4.6 | 1.00 s [0.99, 1.03] | 74,809,344 [74,629,120, 75,284,480] | 28,831,909 |

The exported Siril reference differed from the native input by 0.000015 at p99.9 and 0.001939 at maximum after unit conversion. Its registered planes had 1,097,999 zero samples. A nonzero mean reproduced the final file exactly when its 720 negative means were floored at zero. Blood retained 2,097 negative samples under its own transformations. This comparison covers these commands on a single Mac. Faster processing cannot close a failed science check.

**Next experiment.** Return to the original development visits only. Test whether camera and pointing parameters can be estimated with less centroid noise using spatially distributed joint tracks. Keep the existing affine comparators. Require a disjoint field with enough footprint overlap for the common-aperture and corner checks. Freeze source, parameters, inputs and test before retrieving its reserved observations.

### Local 98 · Combination failures before repair

On `c7474c3` the 60-light compact test failed the existing 100 ms p95 gate for Median (169.87 ms), Sigma clipping (167.75 ms) and Trimmed mean (144.42 ms). They had 30 combination turns each. Maximum turn times were 170.40, 168.10 and 146.32 ms and cancellation was 107.76, 111.01 and 102.49 ms respectively. The corresponding CLIs took 5.76, 5.90 and 5.46 seconds and peaked at 38,125,568, 38,223,872 and 27,820,032 bytes. Preserve sample order, use bounded gathering and reduction, recover after a missing input or cancellation and match the original files exactly. Include rejection maps and Maximum. Keep every original threshold, including the independent memory scaling check.

### Local 98 · Deep combination and interruption

The first interruption test reached 116,508 published pixels before the test could remove the next light. The web worker returned a single 0% stacking message. Hold a verified prefix of source rows until the next turn. Do not mix it with a failed read. Cap the work for both gathering and reduction, including a separate limit for insertion sorting. On Mac a rectangular patch advances within an output band. A checkpoint still contains only whole tiles using the existing partition and key. The browser requests no new ranges while finishing a reduction. These are scheduling changes. All reductions use the same sample order and arithmetic.

For direct native registered combinations other than Mean and Noise weighted, target 393,216 gathered float32 samples across the inputs (1.5 MiB). For a rotated field use near-square pieces with whole output rows per band. Compute bounds for **both** detector coordinates, including internal extrema of quadratic and cubic fields. Include full kernel support. For ordinary uncalibrated FITS, read row groups in bounded pages and decode only the columns inside the footprint. Mosaics and calibration keep complete source rows until the neighboring samples and the raw-coordinate correction have been applied. Checkpoints retain their previous tile sizes. None of these sizes bound the entire process.

Reusing rows alone reduced one 38.13 MB Median run to 24.3 MB. A first rectangular version peaked at 26.92 MB, then 22.05 MB after retaining the column width in the last band. Those failed the existing 10× memory scaling requirement. Further pilots used a contiguous source buffer and changed both axes. Preserve the 100 ms p95, 500 ms cancel and <10% peak growth gates.

The new regressions cover a failed read after one successful contribution in the same turn, no publication before the complete tile, a paused calibrated 20-light Bayer half-turn, the final partial band, every sample of tilted and curved maps, a verified rectangular read spanning pages and a partial Rice read starting one pixel into the second row. The first web build rejected a disk-only test placed with the common codec. Moving that test beside the file reader kept the codec independent of filesystem imports.

Candidate CLI SHA-256 `72a9f7907a018fdafa66be27400bd983c26c33791da071e7cd9a37c4d3df2e9f` against `c7474c3`. Integrated local `make mac-test web-test` passed 320 Blood tests and zero lint findings. AppKit adapter checks passed at both sizes. All 2,338,916 independently computed samples matched. All 16 matched photo crops were identical. Chrome and phone-emulated WebKit retained the last good result on a blank final light and matched the CLI after exclusion, undo, retry, export and reopen. Cancellation took 33.19 and 33.12 ms on six lights.

Reproduce from the [joint sequence corpus](#local-96--reusing-a-star-index). Repeat `tests/joint_cost.py OLD NEW OBSERVATIONS --mode METHOD` and `tests/joint_scale.py NEW OBSERVATIONS EMPTY_DIRECTORY --method METHOD` with and without `--default`. Run `tests/joint_restart.py OLD NEW OBSERVATIONS --methods median sigma trim max rejection`. With the built site and Playwright installed, use `node tests/field.cjs OBSERVATIONS NEW joint-median` for a 60-light cancellation inside combination, resize, retry and exact FITS round trip. The tenfold workload repeats the same six public lights under distinct names. It measures resource use and recovery. No added independent science coverage.

#### Five paired trials of each reducer

After one warmup pair, alternate process order on the same Mac. Each cell reports the median and range from [the five measured pairs](joint-reducer-cost.json). Every run matched its baseline FITS file. Both pair and sequence reports matched the old CLI byte for byte.

| Method | Lights | Prior seconds | Current seconds | Prior peak bytes | Current peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| median | 6 | 0.38 (0.37–0.38) | 0.35 (0.35–0.35) | 16,678,912 (16,662,528–16,793,600) | 17,154,048 (17,121,280–17,596,416) |
| median | 60 | 5.81 (5.79–5.83) | 4.41 (4.4–4.43) | 27,820,032 (27,787,264–38,240,256) | 17,203,200 (15,974,400–18,055,168) |
| sigma | 6 | 0.38 (0.38–0.39) | 0.36 (0.36–0.36) | 16,711,680 (16,678,912–16,760,832) | 17,121,280 (17,121,280–17,170,432) |
| sigma | 60 | 5.86 (5.85–5.91) | 4.5 (4.49–4.52) | 38,223,872 (27,803,648–39,305,216) | 17,235,968 (16,007,168–18,038,784) |
| trim | 6 | 0.35 (0.35–0.36) | 0.33 (0.33–0.34) | 16,678,912 (16,662,528–16,695,296) | 17,121,280 (17,104,896–18,235,392) |
| trim | 60 | 5.39 (5.39–5.44) | 4.05 (4.03–4.06) | 38,125,568 (25,706,496–38,158,336) | 17,137,664 (15,990,784–17,252,352) |
| max | 6 | 0.35 (0.35–0.35) | 0.33 (0.33–0.33) | 16,695,296 (16,646,144–17,170,432) | 17,104,896 (17,104,896–17,154,048) |
| max | 60 | 5.39 (5.38–5.41) | 4.04 (4.03–4.04) | 27,869,184 (25,722,880–38,141,952) | 17,219,584 (15,908,864–18,022,400) |
| rejection | 6 | 0.39 (0.38–0.39) | 0.36 (0.36–0.36) | 16,695,296 (16,678,912–20,365,312) | 17,137,664 (17,104,896–17,154,048) |
| rejection | 60 | 5.87 (5.85–5.9) | 4.5 (4.49–4.51) | 35,012,608 (26,886,144–38,289,408) | 17,252,352 (15,925,248–18,055,168) |

Across the methods, the largest increase in median peak RSS with ten times as many lights was 0.67%, without adjusting for the manifest. On the six-light stack the new CLI used roughly 0.4 MB more than before. At sixty lights it used less memory and cut median time by 23–25%. All measurements are specific to these files, hardware and direct CLI mode. Resumable runs have a separate cost.

#### Ten offscreen runs of the registered reducers

Use 760 × 590 and 1170 × 800. Each run used 60 lights. The slowest phase by p95 was matching stars. All 60 cancellations retained the previous result, reference, selection and view. Every completed run matched the direct CLI through export and reopen. A local web build overlapped part of the native interaction trials. Use the paired process table above for speed comparisons. These runs use the real Mac host offscreen, without physical gestures or spoken VoiceOver verification.

| Method | Width | Combination turns | Combine p95 / max, ms | Highest phase p95, ms | Slowest cancel, ms | Completed run, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Median | 760 | 1314 | 3.51 / 42.47 | 8.55 | 9.16 | 5.414 |
| Median | 1170 | 1314 | 3.69 / 47.77 | 8.80 | 8.31 | 5.834 |
| Trimmed mean | 760 | 1158 | 3.36 / 53.51 | 9.04 | 8.53 | 5.147 |
| Trimmed mean | 1170 | 1158 | 4.59 / 47.88 | 10.05 | 8.97 | 7.038 |
| Sigma clipping | 760 | 1314 | 3.90 / 49.60 | 8.79 | 8.59 | 5.735 |
| Sigma clipping | 1170 | 1314 | 4.32 / 48.18 | 9.26 | 8.59 | 6.157 |
| Maximum | 760 | 1158 | 3.59 / 47.56 | 8.77 | 9.10 | 5.315 |
| Maximum | 1170 | 1158 | 3.53 / 47.34 | 9.31 | 9.42 | 5.389 |
| Rejection | 760 | 1314 | 3.91 / 44.82 | 8.75 | 8.36 | 5.815 |
| Rejection | 1170 | 1314 | 4.53 / 49.07 | 9.14 | 8.99 | 6.145 |

#### Checkpoint recovery and browser cancellation

Each method reopened all 30 tiles produced by `c7474c3` with no rewrites. With the last two tiles withheld, swapping the first two lights failed before publishing either replacement. Restoring the original order regenerated both tiles exactly. The manifest plus all tiles occupied 4,113,587 bytes per method. Intact replay, interrupted recovery and new direct output matched all five stored file hashes. An attempted output collision left each result intact.

| Method | Resume seconds | Peak RSS, bytes |
| --- | ---: | ---: |
| Median | 2.07 | 25,296,896 |
| Sigma clipping | 2.07 | 24,313,856 |
| Trimmed mean | 2.04 | 26,361,856 |
| Maximum | 2.03 | 26,345,472 |
| Rejection | 2.07 | 24,281,088 |

A longer test caught a real failure after the 18-light fixture passed. The first 60-light Chrome run reported a resource limit during Median. On an empty-input turn the adapter had required the rounded percentage to change. Reproduced on 160 repeated 256 × 256 frames while still at 0%. The [range protocol](../browser-host/README.md#optional-file-ranges) now accepts a strictly increasing work cursor and sends the display string to the editor only on change. The 160-frame regression checks an exact FITS result and at most 100 unique visible stacking percentages. Both Wasm builds passed.

On the same 60-light job, resize the desktop to 760 × 590 or rotate the emulated phone to 844 × 390 after **Stacking** exceeds zero. Cancel, verify the reference, selection, reducer and alignment, then restore the original size, retry and download. Reopen in a fresh document and export Original. Both downloads matched the CLI. There were 39 distinct progress changes observed on animation frames in each browser. These gaps measure repaint intervals during combination. They are separate from the input-to-cancellation measurement. No external request was observed.

| Browser | Cancel, ms | Retry, s | Frame gap p95 / max, ms |
| --- | ---: | ---: | ---: |
| Chrome 1440 × 900 | 32.70 | 7.858 | 16.70 / 16.80 |
| WebKit 390 × 844 emulated touch | 42.50 | 7.348 | 19.00 / 19.00 |

Review found another boundary failure in the development candidate. For a 10° rotation at (20, 14), adding the column offset after the translation rounded the lower limit to 12 while the actual sample was at 11.999999999999998. The shorter strip lost a valid −14.6833076 sample. Compute each absolute endpoint product before adding the translation, in projection order. The failing sample and the other detector comparisons now pass. An empty path list must also fail before computing a tile size.

### Final local replay

Integrated CLI SHA-256 `01e99aa33ebf12cf2d56e5486981a3502dd90b43472a90388f6746610e61a96f` includes the detector metadata fix in [M83](independent-nights.md#m83-common-rectangle-on-development-data). All ten combinations at six and sixty lights matched the stored FITS hashes. At each depth both registration reports matched the previous executable byte for byte. After both fixes, `make mac-test web-test` passed 320 Blood tests, zero lint findings and both Wasm targets. The bridge, reverse, RGB and Hubble comparisons matched all 2,338,916 samples. All 16 matched photo crops were identical. For six lights Chrome and emulated WebKit cancelled in 32.69 and 34.85 ms.

Repeat `node tests/field.cjs INPUT CLI joint-METHOD` for each 60-light method. Cancel during combination, return to the original size, retry and download, then reopen and export again. All ten trials reproduced CLI files, with no external requests. The slowest observed frame gap was 16.8 ms in Chrome and 19.0 ms in phone WebKit. Each cell below gives cancellation in ms and total retry time in seconds. These are single interaction checks on repeated observations, not independent nights or physical phone measurements.

| Method | Chrome 1440 × 900 | WebKit 390 × 844 |
| --- | ---: | ---: |
| `median` | 28.64 / 7.861 | 42.10 / 7.355 |
| `sigma` | 33.08 / 7.860 | 44.85 / 7.352 |
| `trim` | 29.46 / 7.357 | 43.89 / 6.849 |
| `max` | 30.84 / 7.351 | 43.59 / 6.846 |
| `rejection` | 29.32 / 7.857 | 41.32 / 7.350 |

## BM-087 · Separate rotated field

**Freeze before retrieval, 29 December 2026.** [The seven positions and identifiers](joint-rotated.json) are from [ESA Hubble TAP](https://hst.esac.esa.int/tap-server/tap/) `ehst.archive`, `obs_type='HST'`, WFC3/IR. The [WFC3 distortion guide](https://hst-docs.stsci.edu/wfc3dhb/chapter-4-wfc3-images-distortion-correction-and-astrodrizzle/4-1-wfc3-geometric-distortion) describes using 47 Tuc as a calibration field. These HST pointings are centered about 0.1° from the earlier close group. Use individual [MAST](https://mast.stsci.edu/) `_flt.fits` products. Do not fetch a drizzled mosaic. Use the first 1, 3 and 2 F160W exposures longer than 350 s in visits 04, 08 and 09 of 11931, ordered by start time then ID. Visit 04 supplies the reference. Choose the closest F110W exposure over 100 s from 11453 to (5.616°, −72.068°) in the tangent plane, earliest on ties. The fields are centered within a few arcseconds across the three visits. This tests substantial rotation with more common area than in local 97. Proper motions, crowding and guide-star pointing error can still limit cross-identification. No new parameter fitting on these observations.

Keep local 97 [geometry, alignment, sampling, quality, timing and comparison rules](#local-97--independent-visits-frozen-before-retrieval) intact. Use CLI `ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c`. The [joint test](../tests/joint_trial.py) verifies the corrected header and the coordinate-free copy have identical pixels and compares both complete reports. Only the coordinate-free copies go to either engine for stacking. Mask the potential patterns and ties in every detector for geometry and common photometry. Keep the same arrays for the affine and spline controls. Check the original file hashes before and after each stage. The optional geometry screen does not replace the five paired trials.

```sh
python3 tests/joint_trial.py "$cli" "$siril" "$cache" "$receipts" --split rotated --stage sources --fetch
python3 tests/joint_trial.py "$cli" "$siril" "$cache" "$geometry" --split rotated --stage geometry
python3 tests/joint_trial.py "$cli" "$siril" "$cache" "$paired" --split rotated
```

On the original five-image development control the revised harness reproduced the four passes and 192 positive common stars. On the original six-image holdout it reproduced three failing lights and only 93 common stars. The solved and coordinate-free reports matched on both sets. Both wrong-proposal and wrong-prefix controls failed before scoring. The measurement harness now terminates the measured process group on timeout, with the original 60 s cap and no change to the command.

### Rotated holdout result · corner coverage failed

With the selection at `7c60205`, job 10082 obtained the seven [source digests](joint-rotated-sha256.json) from MAST. No embedded CHECKSUM or DATASUM was available. Job 10239 ran the geometry stage on these hashes. The solved and stripped reports matched exactly. The six-light network linked 15 edges with 2,031 ties on 240 tracks. The witness yielded 1,321 reference checks and 231 common positive stars.

| F160W light | Independent stars | Linear controls RMS, px | Optical cubic RMS, px [95%] | Center | Corner counts in test order | Worst populated p95 change, px |
| --- | ---: | --- | --- | ---: | --- | ---: |
| ibbw08muq | 872 | 4.147525 / 4.191711 | 0.103169 [0.090841, 0.115985] | 255 | 30 / 0 / 90 / 21 | −3.393592 |
| ibbw08mwq | 867 | 4.016309 / 4.063448 | 0.105035 [0.092409, 0.119029] | 274 | 37 / 0 / 89 / 14 | −3.392905 |
| ibbw08n1q | 869 | 4.091682 / 4.159380 | 0.101567 [0.088388, 0.116395] | 266 | 40 / 0 / 83 / 15 | −3.469334 |
| ibbw09mtq | 788 | 3.977290 / 4.008388 | 0.092664 [0.085405, 0.100044] | 282 | 36 / 0 / 22 / 10 | −4.096327 |
| ibbw09mvq | 741 | 4.016741 / 4.005699 | 0.095202 [0.084701, 0.108187] | 263 | 30 / 0 / 23 / 17 | −3.997415 |

Each light passed its position gates. Across all five, none had a witness in the `x > 760, y < 253` corner after matching and exclusions. The process exited 1 on the required four-corner check. Retain the exclusion masks, reference and all five failures of coverage. Keep the prior failed field. Use the same frozen comparison for the paired quality measurements after the M31 run. It cannot certify this field. A full pass still needs a disjoint sequence with independent anchors in every required region.

## Rotated sequence quality and repeatability

Job 10441 completed five alternating pairs on the same six F160W lights. The locked CLI `ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c` and Siril 1.4.6 each returned one repeatable pixel digest. Median process times 0.36 s and 0.86 s (ranges 0.36–0.36 and 0.84–0.86 s), RSS 16,809,984 and 74,334,208 bytes, retained 4,118,400 and 28,831,900 bytes. These small registration tests are separate from the three full workflow comparisons.

| Result on 231 common positive stars | Median relative flux | Sky scatter | SNR | Median paired SNR change from control to Blood Moon [95%] | Control / Blood Moon FWHM (px) | Pairs |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Blood Moon | 1.0017986 | 0.11141 | 162.31948 | — | 1.466352 / 1.466352 | 128 |
| Affine | 0.5963261 | 0.14926 | 51.82794 | 78.190043 [61.944183, 93.340950] | 1.196866 / 1.460098 | 56 |
| Sky spline | 1.0006147 | 0.11427 | 160.64053 | 1.579914 [0.556633, 3.284507] | 1.499098 / 1.466352 | 128 |
| Siril | 0.5050519 | 0.15865 | 50.63646 | 83.529860 [63.041138, 100.177630] | 1.318307 / 1.464404 | 109 |

Paired widths use the intersection of valid fits for that comparison. The uncertainty comes from 2,000 resampled stellar lists with seed 42. Every single-support site (72,576) matched the reference. One other sample differed within one float32 rounding step. Blood Moon retained 2,373 negatives. Siril left no negative output, including 957 negative nonzero means reconstructed from the registered files. Its output matched the nonnegative nonzero-only rule. These sampling differences limit interpretation of the width and SNR ratios.

The final assertion failed solely on the missing corner. Preserve the full failure. BM-087 needs a disjoint sequence with coverage in all four corners. Do not tune against these exposures.

## BM-087 · SWEEPS coverage lock

Jobs 11937, 11943, 11945, 11946, 11952–11954, 11957–11961. One independent Galactic bulge sequence. Preserve the missing corner and earlier failures above. Use the same CLI as the previous rotation, Siril 1.4.6, the same [geometry and comparison](#local-97--independent-visits-frozen-before-retrieval) and all their limits. No change to fitting or measurement. Keep all six F160W lights and the separate F110W position check. Stop after the result.

Credit NASA, ESA, STScI, R. Rich and [HST 14711](https://www.stsci.edu/public/hst_status/hst_status_2017042_7517.html). The [ESA archive](https://hst.esac.esa.int/tap-server/tap/) supplied public metadata. A cluster search found NGC 3603, but one corner of its reference failed to overlap at any of 25 test sites. No images from that search were opened. A bounded query of `ehst.archive` for `obs_type='HST'`, WFC3/IR in F160W or F110W and exposure duration ≥100 s reached the 48,000-row cap. No assertion of completeness. Select SWEEPS-BULGE4 for equal or similar exposure durations, rotation, proximity in time, separation from earlier fields and all four corners covered in the archive geometry. No measured stellar positions or pixels used.

[Fixed observations](sweeps-plan.json). Within HST 14711 choose the first F160W exposure, the earliest five subsequent F160W exposures rotated more than 5 degrees from it and the F110W center nearest the reference. Resolve time ties by observation ID. The five rotations are approximately 179–180 degrees, within 2.15 arcsec of the reference center, 110 days later. The F110W exposure is 0.15 arcsec away. All 25 test sites in each reference corner overlap all six other archive footprints using bilinear position interpolation at the centers of a 20 × 20 grid. This does not certify astrometric coverage. The geometry test still requires measured external stars, at least 250 per comparison and all four corners represented. Keep the 0.5 px RMS, strict improvements over the two linear controls and no corner p95 loss. Require the complete original sampling, 100-star, 50-width, flux, resolution and paired SNR tests in five alternating trials.

[Sealed CLI, Siril, roster and 19 scripts](sweeps-lock.json), lock SHA-256 `52545d1a3d6deecc922360944766acd9c53760f57375496a34c5f4401044cd9f` before retrieval. Duplicate ID, filter swap, unrotated input, wrong proposal, malformed ID and wrong order controls refused. Use [the source reader](../tests/sweeps.py) with two new destinations and compare all seven original FLT files and both receipts. Use only a verified copy for geometry and the paired trials. Keep the receipts separately from image data. Original and solved versus stripped detector checks are unchanged.

```sh
python3 -B tests/sweeps.py sources "$cli" "$siril" "$raw" "$receipt" "$geometry"
python3 -B tests/sweeps.py sources "$cli" "$siril" "$second" "$second_receipt" "$geometry"
cmp "$receipt" "$second_receipt"
for f in "$raw"/id7n*_flt.fits; do cmp "$f" "$second/${f##*/}" || exit 1; done
python3 -B tests/sweeps.py geometry "$cli" "$siril" "$raw" "$receipt" "$geometry"
python3 -B tests/sweeps.py paired "$cli" "$siril" "$raw" "$receipt" "$paired"
```

Jobs 11963 and 12169 at `c43651e` acquired all [seven original FLTs](sweeps-sha256.json) twice. Each set totaled 116,375,040 bytes. The two sets were identical, including the independent F110W exposure. Receipt SHA-256 `67f8d098d6441ed991200ee0ce45e786cecbabcf80d926faf2406deb85ff3234`. The products have no embedded checksums. Compare the receipt before each run. Predicted overlap cannot establish measured corner coverage.

### BM-087 · SWEEPS decision

Jobs 12194, 12199 and 12249 on `834ed0e`. [Recorded geometry, five pairs and reference check](sweeps-results.json). The solved and stripped reports agreed exactly. All 15 edges were present with 4,525 ties, 412 tracks and 3,798 reference checks. Of 415 common controls, 414 had positive flux in every light. Each of the 20 corner comparisons had 105–149 independent stars. Every corner p95 fell by at least 11.71 px. The field covers the corner missing on the previous rotation.

| Exposure relative to id7n08ydq | Stars | Linear RMS px, two controls | Joint RMS px | 95% interval px |
|---|---:|---:|---:|---:|
| id7n03qxq | 2,197 | 5.89785 / 5.90533 | 0.07985 | 0.07095–0.08910 |
| id7n03qzq | 2,195 | 5.87333 / 5.88349 | 0.07323 | 0.06947–0.07743 |
| id7n03r1q | 2,154 | 5.85649 / 5.85629 | 0.07556 | 0.07010–0.08205 |
| id7n03r3q | 2,195 | 6.02776 / 6.03037 | 0.07493 | 0.06868–0.08214 |
| id7n04rvq | 2,165 | 5.79960 / 5.79342 | 0.08351 | 0.07066–0.09842 |

Five alternating pairs completed with one pixel digest per application. Blood Moon median 0.37 s (all five 0.37 s), 17.105 MB peak RSS (17.072–17.187) and 4,118,400 retained bytes. Siril 0.90 s (0.90–0.92), 73.925 MB (73.646–74.154) and 28,831,886 bytes. All 1,028,196 Blood Moon samples matched the reconstruction exactly, including all 3,787 single-support sites and 1,374 negative outputs.

**The reference export failed.** In all five trials, converting the first Siril registered plane back to detector units gave p99.9 absolute error 0.000121206958 versus the fixed requirement below 0.0001. Maximum 0.001956761. For each trial 1,334 samples reached or exceeded the limit. The trials stopped before comparing aperture flux, widths and SNR.

The same percentile is already present in the nearest representable normalized float32 plane. For each original sample `x` evaluated as float64, compute `abs(x - float64(float32(x / 65535)) * 65535)`. The 99.9th percentile is 0.000121206958 and the maximum is 0.001949430. Every actual error was at least this per-sample minimum. No binary32 export at that fixed scale can meet this absolute check on this input. Keep the failed threshold and both previous rotations unchanged. BM-087 remains open for a complete comparison on eligible independent data. Stop here.
