# RLT-UCLA-004A Amendment-001

**Registered:** 2026-12-31, before any registered test ran.
**Approved by:** Dan Hawkley (Approvals A, B and C, subject to this amendment).
**Independent review, as reported by Dan Hawkley:** confirmed the 64 registered
cells, both PR scopes, and all 54 archived evidence hashes.

`PREREGISTRATION.md`, `ROADMAP.md` and `test-matrix.json` stay as committed in
`030b0b15`. Where this file differs, this file governs.

## Two execution lanes

| Lane | How | Purpose |
|---|---|---|
| S (stock) | Unmodified upstream workflows. GNU: push of each configuration. Intel: pull requests inside the fork | **Authoritative for the 64 cells** |
| I (instrumented) | A research-only workflow on its own branch checks out each configuration by commit and runs the same commands, recording extra evidence | Replicate of every cell; host for D1-D5 and controls |

Lane I exists because the stock workflows discard the evidence this amendment
requires: hashes, compiler versions and the logs of passing cases. Its workflow
file never enters C0-C3. Disagreement between lanes makes a cell `UNRESOLVED`.

## A1. Input-data cache

Both stock workflows use the cache key `roms-input-<hash of get_input_files.sh>`,
which omits the compiler. The cached directory includes files split by the
compiler-specific `partit`. The GNU workflow also triggers on pull requests, so
GNU and Intel jobs in one PR can share split files.

- Lane I uses no cache. Every job downloads inputs and builds its own `partit`.
- Each lane I job records SHA-256 for every input file, a content hash of every
  variable in every source and split file, the CPU, and the compiler version.
- Source inputs must match the Git LFS SHA-256 pointers at `b07cf2b2`.
- Lane S records each job's cache hit or miss. A cross-compiler hit is flagged,
  and lane I decides whether it mattered.
- The image digest is taken from each job's log and must be constant per compiler.

## A2. Checked-out tree

- C1, C2 and C3 pull requests use the exact configuration commits against a
  base branch equal to the baseline. No trigger commit is needed.
- C0 needs a difference to open a pull request. It uses one commit adding only
  `research/RLT-UCLA-004A/C0-TRIGGER.md`.
- For each Intel job, the merge commit named in the log is fetched and its tree
  compared with the registered tree. For C0, the tree must equal the baseline
  after removing that one file.
- Lane I records `git rev-parse HEAD^{tree}` and the patch SHA-256 in the job.

## A3. Controls on configurations where they are observable

The baseline compile error hides failure controls on GNU C0 and C2.

| ID | Compiler and configurations | Case | Expected |
|---|---|---|---|
| N1a | Intel C0, C2 | Filament | Both fail; C2 stops at compile |
| N1b | GNU C1, C3 | Filament | Both fail; C3 stops at compile |
| N2a | Intel C0, C2 | Filament | C0 false pass; C2 fails at run |
| N2b | GNU C1, C3 | Filament | C1 false pass; C3 fails at run |
| N3 | Intel C2, GNU C3 | bgc_real_BEC | Fails late; #113's check is absent |
| N4 | Intel C2, GNU C3 | bgc_real_BEC | Run failure unreported; job still fails on its benchmark |
| N4b | GNU C3 with D2's KPP restore | bgc_real_BEC | False pass, if D2 makes this case pass; otherwise uninformative |
| N5 | GNU C1 | Filament | Fails the benchmark comparison |

N1/N3 inject a syntax error in `src/main.F`. N2/N4 use an `mpirun` shim that runs
the real model to completion and then returns 3.

N4 as first registered predicted a false pass. That was a mistake: `bgc_real`
already fails its benchmark. N4 is restated and N4b added.

## A4. KPP remains a hypothesis

H3 is supported only if **all** of these hold:

1. D1: Intel at `4427f7a3` passes all five cases. That commit differs from the
   baseline only in two lines of `src/lmd_kpp.F`.
2. D2: GNU C1 with that file restored passes all five cases.
3. D3a restores only the `Vtsq` line and D3b only the `ghat` line; together they
   show which change matters in each case, including Rivers_ana and Pipes_ana.

A smaller mismatch that is still nonzero is reported as partial, not support.

## A5. Raw diagnostics and unavailable evidence

- Lane I uploads the full model log, comparison log, compile log and records for
  every job, passing or failing.
- Evidence that cannot be obtained is entered as `UNAVAILABLE` with a reason.
  An empty or missing field is an error in the package.

## A6. Acceptance unchanged

Section 6 of the preregistration stands in full. Benchmarks are read-only. N5
alters a copy inside one disposable job.

## Boundaries

No change to PR #112 or #113, no contact with maintainers, no benchmark
regeneration.
