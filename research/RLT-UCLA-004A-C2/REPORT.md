# RLT-UCLA-004A Candidate 2 Report

**Status:** developer candidate, 2026-12-31. Awaiting independent VPS acceptance.
**Authority:** Amendment-003. **AI disclosure:** Claude; wrote the tools and this report.

## Summary

The scientific results are the same as Candidate 1's. Candidate 2 adds no model
run. It replaces acceptance checks that were too weak to support those results.

- All 64 classifications equal registration: 30 `INHERITED`, 10
  `INHERITED_UNMASKED`, 6 `EXPECTED_PROPAGATION`, 18 passes, 0 `INTRODUCED`,
  0 `UNRESOLVED`.
- A second, separately written classifier reaches the same 64 results.
- Candidate 1's `results.json` is reproduced byte for byte.

## What was wrong with Candidate 1's verifier

Candidate 1 checked that its package was self-consistent. A package built from
defective evidence could still pass. To measure this, 19 defects were planted in
the evidence, with results and manifest regenerated each time.

| | Accepted the defect | Stopped it |
|---|---|---|
| Candidate 1 | **18** | 1 |
| Candidate 2 | 0 | **19**, each by its own gate |

The accepted defects include an `UNRESOLVED` cell, missing jobs, an incomplete
input inventory, other container images, other source trees, a benchmark swap
and a mismatch relabeled as a pass. Details: `candidate1-gaps.json`.

The real evidence has none of these defects. Candidate 1's conclusions stand;
its verifier was insufficient evidence for them.

## Gates

Defined in Amendment-003 and implemented in `tools/gates.py`. Coverage:

| Evidence | Jobs | Inventory | Image | Source |
|---|---|---|---|---|
| Lane I cells, diagnostics, controls | 107 | Yes | Yes | Yes |
| R2 replicates | 30 | Yes | Yes | Yes |
| Stock cells | 64 | `UNAVAILABLE` | Yes | Yes |
| Stock replicates | 40 | `UNAVAILABLE` | Yes | Yes |

The stock workflows record a cache hit or miss and no file list.

**Controls:** 23 planted defects, 19 on disk and 4 on audited data in memory. The
in-memory ones reach gates that an earlier gate would otherwise stop first.

**One addition to the registered gates:** `RESULT` requires every job, including
diagnostics and controls, to have its expected outcome. Expected outcomes for
D3a and D3b were observed in Candidate 1, not predicted.

## CPU vendor: association, not mechanism

**Observed.** With `ifx`, every case tested on both vendors gives one diagnostics
table per vendor. The tables are identical for Filament and differ for the other
six cases, by at most 6.9e-14. At the pre-KPP commit:

| Case | AMD | Intel |
|---|---|---|
| Rivers_real | 2 of 2 pass | 4 of 4 fail |
| Pipes_real | 4 of 4 pass | 2 of 2 fail |
| Flux_frc | 5 of 5 pass | 1 of 1 fails |
| bgc_real (BEC) | 3 of 3 pass | 3 of 3 fail |
| bgc_real (MARBL) | 4 of 4 pass | 2 of 2 fail |

GNU tables are identical across vendors in the six cases that ran on both.
Pipes_ana under either compiler, and Rivers_ana under GNU, ran only on AMD in
unpatched jobs, so they say nothing about vendor.

**Not established.** Why this happens. Plausible mechanisms, such as math
libraries choosing different code by processor, were not tested. GitHub assigned
the CPUs, the study did not, and vendor comes bundled with processor generation
and host. Flux_frc rests on a single Intel replicate.

**Practical reading.** Under the exact-zero rule, Intel CI outcomes went with the
vendor of the assigned runner in every replicate.

## Corrections to Candidate 1's wording

1. "Depends on" and "CPU effect" are replaced by the association above.
2. "GNU results were identical on every CPU" holds for the six cases tested on
   both vendors.
3. Candidate 1's `vps_rerun.sh` ran a job without checking its evidence. Use
   Candidate 2's `vps_rerun.py`.

## Portability note

Python 3.12 changed `sum()` to compensate for rounding. At an exact-zero
criterion this can change a verdict, and it did for one job during development.
The gates add left to right, as `test_roms.py` does.

## Limits

- These checks were written after the results were known. They test the
  integrity of the package and add no scientific confirmation.
- The artifact and the runner log both come from GitHub. Agreement between them
  detects mix-ups, not a compromise of GitHub.
- Each stock job's image and commit are read from its own log.
- The VPS runner was tested with a stand-in for Docker. Real container execution
  is untested.
- The scientific limits in Candidate 1's report still apply.

## State

PR #112, PR #113 and all benchmarks are unchanged. No maintainer was contacted.
