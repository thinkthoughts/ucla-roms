# RLT-UCLA-004A Roadmap

Everything after Phase 0 waits for approval.

| Phase | Work | Needs | Gate to continue |
|---|---|---|---|
| 0. Register | Evidence capture, preregistration, matrix | Done | **Approval of this package** |
| 1. Freeze | Create C0-C3 branches in the fork; verify tree hashes | Approval A | All four trees match the matrix |
| 2. GNU | 32 cells, then reruns of failures | Approval A | C0 GNU result recorded |
| 3. Intel | 32 cells, then reruns of failures | Approval B (route) | At least C0 executes |
| 4. Diagnose | D1-D5 and N1-N5 | Approval C (scratch patches) | H1-H6 each decided or marked unresolved |
| 5. Adjudicate | Classify all cells; write the report | None | Independent review |
| 6. Upstream | Any PR edit, comment or new PR | Separate approval for each | Not part of 004A |

## Intel routes

| Route | Change needed | Assessment |
|---|---|---|
| I1. Pull requests inside the fork | Base branch with no `/` in its name; no workflow edit | **Recommended.** The Intel workflow accepts pull requests whose base matches `*`, which excludes names containing `/`. Untested in this fork |
| I2. Research-only workflow on a fork branch | One new workflow file | Fallback; keep it outside C0-C3 trees |
| I3. Same container on the VPS | None in the repository | Independent of GitHub; image access unconfirmed |
| I4. Maintainer approves the pending upstream run | Upstream action | Would give direct evidence for #113 only (#261) |

C0 needs a pull request with at least one change. Use a documentation-only
commit and confirm that `src`, `ci` and `Examples` trees equal the baseline's.

## Diagnostics

| ID | Test | Decides |
|---|---|---|
| D1 | Unmodified `4427f7a3` (last commit before the KPP merge), Intel, five failing cases | H3 |
| D2 | C1 with only `src/lmd_kpp.F` restored to `4427f7a3`, GNU, five cases | H3 |
| D3 | D2 split into its two changed lines (`Vtsq` factor and floor; `ghat` sign), all KPP cases | H3, and why Rivers_ana and Pipes_ana pass |
| D4 | Compare every scalar in the source and partitioned NetCDF files | H4 |
| D5 | C1 with `partit` writing scalars uncompressed; diagnostics must be identical to C1 | H4 |

D2 uses C1 because the pre-KPP source also carries the GNU compile defect.

## Findings already worth separate follow-up

These are outside both PRs and are recorded, not fixed.

1. **`ci/print_output_logs.sh` line 31.** `if $example == "bgc_real"` runs the
   case name as a command. `print_compilation_logs.sh` has the correct form,
   `if [ $example == "bgc_real" ]`. The BEC and MARBL log sections never print.
2. **`Tools-Roms/partit.F` line 597.** Compression and shuffle are requested for
   scalars, and the error is printed without stopping.
3. **`Examples/bgc_real/code_check/do_test_roms.sh`** is a separate script, so
   #113's failure checks do not reach the two `bgc_real` jobs.
4. **#113's early exits skip the script's cleanup**, leaving copied files and
   build products in the case directory. Harmless on disposable CI runners;
   check for local use.
5. **Benchmarks on `main` predate the KPP correction.** Upstream's `development`
   branch has newer Intel benchmarks; its GNU benchmarks are still from 2025.

## Deadline

Upstream run #261 (current #113 head, `77345533`) also awaits approval. #259 and
#260 expired after 30 days, so #261 should expire about 2027-01-01 05:04 UTC.
