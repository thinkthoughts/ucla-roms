# RLT-UCLA-004A: Independent CI Failure Adjudication

**Status:** registered 2026-12-31; awaiting approval. No registered test has been run.
**Upstream:** CESR-lab/ucla-roms. **Baseline:** `053513016e14d7dbae03ec73477c4e728fa778f7` (`main`).
**Companions:** `ROADMAP.md`, `test-matrix.json`, `evidence/EVIDENCE.md`.
**AI disclosure:** Claude; collected the evidence and drafted these files.

This is independent research. It implies no endorsement by UCLA, CESR-lab or [C]Worthy.

## 1. Question

For each failing CI job on PR #112 and PR #113: was the failure already in the
baseline, introduced by the PR, caused by the environment, or a correct report
of an underlying failure?

## 2. Configurations

| ID | Contents | Commit | Tree |
|---|---|---|---|
| C0 | Unmodified baseline | `05351301` | `017c263e` |
| C1 | PR #112 (`src/flux_frc.F`) | `dbee06dc` | `9fc180ef` |
| C2 | PR #113 (`Examples/code_check/do_test_roms.sh`) | `77345533` | `6c629a9f` |
| C3 | #112 + #113 | created on approval | `f0da263e` |

Full hashes are in `test-matrix.json`. The C3 tree was computed with
`git merge-tree --write-tree`; it merges cleanly. The existing branch
`rlt-ucla/integration-002` (tree `14ac20f6`) is close to C3 but lacks the last
#113 commit, "Keep the model log when the run fails", so it is prior evidence
and not C3.

Each configuration runs 8 cases under GNU and Intel: 64 cells.

## 3. What was known before registration

These observations come from existing runs and shaped the hypotheses. The
registered runs are therefore confirmatory for H1-H5, not blind.

1. **Intel runs #259 and #260 executed no jobs.** GitHub's annotation on both:
   the run needed approval and expired. They say nothing about either PR's
   code. #260 also targeted `38135295`, an older #113 commit.
2. **Intel run #208 is a natural C0 control.** PR #100 adds three lines to a
   bashrc file; its `src`, `ci` and `Examples` trees equal the baseline's.
   Five cases failed (Rivers_real, Pipes_real, Flux_frc, bgc_real BEC,
   bgc_real MARBL) and three passed (Rivers_ana, Pipes_ana, Filament).
3. **GNU, C1:** the same five cases fail and the same three pass.
4. **GNU, C2:** all eight fail to compile `flux_frc.F`, the defect #112 addresses.
5. **GNU, C0 has never been run by itself.** The nearest run (`afc9c105`) also
   carries an unrelated S-coordinate change.
6. In the five GNU mismatches, step 0 equals the benchmark in every printed
   digit and differences begin at step 1.

## 4. Hypotheses

| ID | Hypothesis | Rejected if |
|---|---|---|
| H1 | The GNU compile failure is inherited and #112 removes it | C0 GNU compiles, or C1 GNU fails to compile |
| H2 | The five benchmark mismatches are inherited; #112 only makes them visible under GNU by letting the build finish | C0 Intel passes any of the five, or C0 Intel and C1 GNU differ by more than the section 6 bound |
| H3 | The mismatches come from the KPP correction `fc3ced5f` (merged 2026-03-06), which postdates every benchmark in `main` | Pre-KPP commit `4427f7a3` on Intel still mismatches, or reverting only `src/lmd_kpp.F` leaves the mismatch |
| H4 | `partit` reports `ocean_time` errors because it requests compression on scalar variables; the variable is still written, and results are unaffected | A partitioned file lacks a scalar or holds a wrong value, or model diagnostics change when scalars are written uncompressed |
| H5 | `print_output_logs.sh` line 31 is an inherited shell defect that adds noise and does not change any job's result | The step exits nonzero because of it, or C0 behaves differently |
| H6 | #113 introduces no failure; it reports existing ones earlier | Any case passes in C0 and fails in C2, or passes in C1 and fails in C3, with no underlying compile or run failure |

**Open problem for H3.** Rivers_ana and Pipes_ana also define `LMD_KPP` and
`LMD_NONLOCAL`, yet they pass. H3 is accepted only with an explanation for
that. If H3 is rejected, bisect the `src` commits from `23b05bf7` to `4427f7a3`.

**Known confound for H4.** The three passing cases use analytic grid, initial
and surface forcing, so their success cannot show that the partitioned files
are sound.

## 5. Classification

Each failing cell gets exactly one primary class.

| Class | Rule |
|---|---|
| `NOT_EXECUTED` | No job ran. Never counted as a pass or a code failure |
| `ENVIRONMENT` | Failure occurs outside repository code (image, runner, network, approval) and clears when only the environment changes |
| `INHERITED` | C0 shows the same signature with the same compiler |
| `INHERITED_UNMASKED` | C0 stops at an earlier stage with this compiler, and the later failure is shown in C0 by the other compiler |
| `INTRODUCED` | C0 reaches the same stage without the failure, and the failure repeats in 2 of 2 reruns |
| `EXPECTED_PROPAGATION` | #113 returns nonzero for a compile or run failure also present without #113 |
| `UNRESOLVED` | None of the above is met |

A **signature** is the stage reached, the first error, the exit code, and, for
runs that finish, the diagnostics table. `INHERITED` compares the first two and
the table; exit codes may differ under #113 and are reported separately.

## 6. Acceptance criteria (unchanged)

- A case passes only if `test_roms.py` finds **exactly zero** difference in all
  four diagnostic sums and finds `wrote history` in the log.
- No `benchmark.result_*` file, `test_roms.py`, `benchmark.in`, compiler flag,
  time step count, or input file changes in C0-C3.
- **Attribution bound, for diagnosis only:** two compilers show the same
  behavior if every step's diagnostics agree to a relative difference of 1e-10.
  The existing GNU and Intel benchmarks agree to 7.2e-13 or better; the
  largest mismatch in each failing case is 1.5e-3 to 6.6e-2. This bound can never turn a failure
  into a pass.
- If benchmarks prove stale, the outcome is a report to the maintainers.
  Regenerating them is a scientific decision for the model's owners.

## 7. Controls

| ID | Control | Expected |
|---|---|---|
| N1 | Inject a Fortran syntax error, C0 and C2 | Both fail; C2 stops at compile |
| N2 | Model exits nonzero after writing complete output, C0 and C2 | C0 passes wrongly; C2 fails |
| N3 | N1 on `bgc_real`, C2 | Fails through the older path: `bgc_real` has its own script, which #113 leaves unchanged |
| N4 | N2 on `bgc_real`, C2 | Passes wrongly, which would confirm a coverage gap in #113 |
| N5 | Change one digit of a scratch benchmark copy | Case fails |
| R1 | Repeat every failing cell once | Same signature |

N1-N5 use scratch copies and are never pushed as part of a configuration.

## 8. Limits

- Intel job logs upstream need a GitHub sign-in, so run #208 is read by
  per-job result only. Its mismatch values are unknown.
- Intel has not been shown to run in the fork or locally.
- GitHub assigns different CPU models between jobs. The CPU is recorded for
  every cell.
- Results cover these cases on 6 MPI ranks. They support no claim about
  physical accuracy or other machines.

## 9. Changes to this plan

Any deviation is added below with date and reason before the affected result is
read. The registered text above stays as committed.

_None._
