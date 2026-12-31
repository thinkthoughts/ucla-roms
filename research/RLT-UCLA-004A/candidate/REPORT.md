# RLT-UCLA-004A Developer Candidate Report

**Status:** developer candidate, 2026-12-31. Awaiting VPS acceptance.
**Baseline:** CESR-lab/ucla-roms `05351301`.
**AI disclosure:** Claude; ran the CI experiments, wrote the tools and drafted this report.

## Result

**Neither PR introduced a failure in any of the 64 registered cells.** Every
failure is already in the baseline or is an existing failure reported earlier
by #113. All 64 predictions were met, and both execution lanes agree on all 64.

| | GNU | Intel (`ifx`) |
|---|---|---|
| C0 baseline | 0/8 pass; `flux_frc.F` fails to compile | 3/8 pass; 5 miss benchmarks |
| C1 (#112) | 3/8 pass; 5 miss benchmarks | 3/8, same as C0 |
| C2 (#113) | 0/8 pass; same compile error, reported at once | 3/8, same as C0 |
| C3 (both) | 3/8 pass; 5 miss benchmarks | 3/8, same as C0 |

| Class | Cells |
|---|---|
| `INHERITED` | 30 (GNU C0: 8; GNU C2 `bgc_real`: 2; Intel: 20) |
| `INHERITED_UNMASKED` | 10 (GNU C1 and C3) |
| `EXPECTED_PROPAGATION` | 6 (GNU C2) |
| `INTRODUCED`, `ENVIRONMENT`, `UNRESOLVED` | 0 |
| Pass | 18 |

Upstream runs #259 and #260 remain `NOT_EXECUTED`: no job ran in either.

## Hypotheses

| ID | Decision | Basis |
|---|---|---|
| H1 GNU compile failure is inherited; #112 fixes it | Supported | 8/8 cases fail in C0 and compile in C1 |
| H2 The five mismatches are inherited | Supported | Intel C0 fails the same five; Intel C0 and GNU C1 agree within 1.5e-12 (bound 1e-10) |
| H3 The KPP correction causes the mismatches | Supported, for these five cases | See below |
| H4 `partit` scalar errors leave results unaffected | Supported | 48 scalar copies correct in all 137 jobs; removing the errors leaves GNU diagnostics identical |
| H5 `print_output_logs.sh` line 31 is noise | Supported | The step succeeds wherever it runs |
| H6 #113 introduces no failure | Supported | No pass turned into a failure |
| H7 `ifx` acceptance depends on CPU vendor | Supported | 18/18 AMD jobs pass; 12/12 Intel-CPU jobs fail |

### KPP causal tests

The pre-correction commit `4427f7a3` differs from the baseline in two lines of
`src/lmd_kpp.F`.

| Case | Baseline mismatch | Both lines restored | `Vtsq` line only | `ghat` line only |
|---|---|---|---|---|
| Rivers_real | 2.5e-3 | **pass** | 7.1e-4 | 2.5e-3 |
| Pipes_real | 8.5e-3 | **pass** | 8.5e-3 | 3.8e-3 |
| Flux_frc | 6.6e-2 | **pass** | 6.6e-2 | 1.5e-3 |
| bgc_real (BEC) | 1.5e-3 | **pass** | 3.7e-4 | 1.5e-3 |
| bgc_real (MARBL) | 1.5e-3 | **pass** | 3.7e-4 | 1.5e-3 |

Largest relative difference from the benchmark, GNU. Restoring both lines also
passes all five under Intel on AMD runners. Both lines contribute in every case.

**Why Rivers_ana and Pipes_ana pass.** `analytical.F` gives them zero wind
stress, heat flux and salt flux. The turbulent velocity scale is then zero, so
the changed `Vtsq` term is zero either way, and the changed `ghat` branch needs
surface cooling, which is absent. Measured results agree: restoring either line
leaves their diagnostics identical.

This establishes why the benchmarks differ. It makes no judgment about which
KPP form is physically right. The commit message describes the change as a
deliberate correction.

## New finding: Intel results depend on the runner's CPU

With `ifx`, every real case gives one result on AMD CPUs and another on Intel
CPUs, differing by at most 6.9e-14. The acceptance test requires exactly zero.
At the pre-KPP commit, whose benchmarks are current, all 18 AMD jobs passed and
all 12 Intel-CPU jobs failed, by 1.4e-15 to 1.2e-14.

**Consequence:** refreshing the benchmarks alone would leave Intel CI passing or
failing according to the runner GitHub assigns. GNU results were identical on
every CPU. The cause inside `ifx` or its libraries was not investigated.

## Controls

All 14 behaved as registered (Amendment-001, A3).

- **#113 closes a real gap.** When the model finishes its output and then exits
  with an error, the baseline script reports success on both compilers. With
  #113 the job fails with the model's exit code.
- **`bgc_real` keeps that gap.** It has its own script. N4b shows a `bgc_real`
  job passing although the model returned an error.
- **#113 leaves files behind on failure.** Its early exit skips cleanup, so
  copied sources stay in the case directory, plus the `roms` binary and NetCDF
  output after a run failure.

## Safeguards

- **Cache:** compiler sharing did occur; for example, GNU jobs in the C0-C2 pull
  requests restored files split by the Intel `partit`. The effect is nil: the
  102 split files differ in bytes between compilers, while their contents are
  identical in all 137 cache-free jobs.
- **Trees:** all pull-request merge commits had the registered trees. C0 differed
  only by `C0-TRIGGER.md`.
- **Images:** one digest per compiler throughout.
- **Inputs:** all 18 files match the pinned data commit.
- **`sample_edata.nc`** is never split; `partit` reports that it has no
  partitionable dimensions. This occurs in every job, passing ones included.

## Deviations

1. The first lane I run, 53048761236, was cancelled. A library search in the
   research harness hung on the Intel image before any Intel test began. One GNU
   job in it failed on a container registry login (`ENVIRONMENT`). Its results
   are unused; its job list is archived.
2. H7 and test R2 were added after results were seen (Amendment-002) and
   registered before R2 ran.
3. Repeated Intel failures match within 6.9e-14, not bit for bit, because of the
   CPU effect. They count as the same signature under the 1e-10 bound.

## Unavailable evidence

| Item | Reason |
|---|---|
| Diagnostics table for passing stock jobs | The stock workflow discards it; lane I supplies it |
| Mismatch values for upstream run #208 | Logs need a sign-in; run is scheduled for deletion |
| Any upstream Intel result for #112 or #113 | #259 and #260 expired; #261 was awaiting approval |

## Limits

Eight cases, 6 MPI ranks, two container images. The results support no claim
about physical accuracy, other compilers or production scale.

## Decisions for Dan Hawkley (nothing done)

1. Whether to tell the maintainers about the stale benchmarks and the CPU effect.
2. Whether #113 should also cover `bgc_real` and clean up on early exit.
3. Whether to offer separate fixes for `print_output_logs.sh` and `partit`.
