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

## Restart

First write the synthetic bridge, disconnection and identity controls. Test the old CLI, then add the opt-in table and independently reproduce the fit. Check reports before adding sampling or UI.
