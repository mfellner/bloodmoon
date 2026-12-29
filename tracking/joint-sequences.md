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
