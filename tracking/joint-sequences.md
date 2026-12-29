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
