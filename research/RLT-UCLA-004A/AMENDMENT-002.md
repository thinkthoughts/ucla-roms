# RLT-UCLA-004A Amendment-002

**Registered:** 2026-12-31, after reading lanes S and I, before the runs below.
**Authority:** Approval C (scratch diagnostics). Drafted by Claude; for Dan Hawkley's review.

## Observation that prompted it (post hoc)

Across lanes S and I, each Intel-compiled real case has exactly two result
variants, separated perfectly by CPU vendor: one on AMD runners, one on Intel
runners. The largest relative difference is 6.9e-14. The four diagnostic sums
also differ. GNU builds gave one result on every CPU.

All five D1 jobs ran on AMD, so D1 has not been tested on Intel CPUs.

## H7 (new)

With `ifx`, the exact-zero acceptance test depends on the runner's CPU vendor.

**Test R2:** D1 (`4427f7a3`, Intel compiler) for the five real cases, six
replicates each, 30 jobs. GitHub assigns the CPU.

**Predictions**

- AMD runners: every job passes.
- Intel runners: at least one case fails, with relative differences below 1e-10.

**Rejected if** every job on an Intel CPU passes. **Unresolved** for any case that
never lands on an Intel CPU.

## Effect on H3

A failure on Intel CPUs below the 1e-10 attribution bound counts as rounding,
not as evidence against H3. A larger difference counts against H3. Acceptance
stays exact zero: such a job is still recorded as a failure.
