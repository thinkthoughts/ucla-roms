# RLT-UCLA-004A Amendment-003

**Registered:** 2026-12-31, before Candidate 2 tools were written.
**Requested by:** Dan Hawkley, following review of Candidate 1 (`e5959177`).
**AI disclosure:** Claude; drafted this amendment and the Candidate 2 tools.

## Scope

Candidate 2 hardens acceptance of the **same evidence**. It adds no model run,
changes no scientific result, and leaves the exact-zero benchmark criterion and
both upstream PRs as they are. All checks are written after the results were
known, so they test the package's integrity and add no confirmatory evidence.

## Preservation

Candidate 1 stays byte for byte at `research/RLT-UCLA-004A`, including its
verifier, manifest and raw archive. Candidate 2 lives in this sibling directory
and reads Candidate 1's archive in place. Its verifier requires the Candidate 1
tree to equal the tree at `e5959177`.

## Gates

Every gate stops acceptance (HOLD) on failure, with a named code.

| Code | Requirement |
|---|---|
| `CLASS` | Each of the 64 classifications equals the one registered in `test-matrix.json`; zero `INTRODUCED`, zero `UNRESOLVED` |
| `JOBSET` | The exact registered set of jobs is present: 107 lane I, 30 R2, and 13 stock runs of 8 |
| `INVENTORY` | Every lane I and R2 job lists exactly the expected 120 input files, in both the byte-hash and content records |
| `CONTENT` | In every job, each file matches its pinned hash, and every split scalar matches its source, recomputed from the record |
| `IMAGE` | Every job, including diagnostics, controls, R2 and stock replicates, used the pinned image for its compiler |
| `SOURCE` | Every job ran the registered commit and tree, with exactly the registered patches and unmodified acceptance files |
| `BINDING` | Each job's artifact agrees with the separate GitHub runner log on commit, tree, CPU and exit code |
| `COMPARATOR` | Each pass or benchmark failure is recomputed from the model log using the exact-zero rule |
| `R2COUNT` | Exactly six replicates for each of the five cases |
| `VENDOR` | Every CPU matches an explicit AMD or Intel pattern; anything else stops |
| `COVERAGE` | Both vendors occur for each of the five cases |

Input inventories exist only for lane I and R2. Stock jobs record a cache hit or
miss and nothing more, so their inventories stay `UNAVAILABLE`.

## Planted negative controls

For each gate, at least one defect is planted in a copy of the evidence. The
gate must stop with its **own** code; stopping for another reason is a failure.
Each defect is also given to the Candidate 1 verifier, with its results and
manifest regenerated, to record whether Candidate 1 would have accepted it.

## VPS runner

The runner is rewritten so that configuration selection can be inspected
without Docker, and rerun evidence passes through the same per-job gates. It is
validated here with a stand-in for Docker that replays archived evidence. That
tests selection, source preparation, ordering and checks. Real container
execution remains for the VPS.

## Wording of H7

The evidence supports an **association**: with `ifx`, results group by CPU vendor.
The numerical mechanism is unestablished. CPU vendor was assigned by GitHub, not
by this study, and comes bundled with other host differences. Candidate 2 reports
H7 in those terms; this replaces Candidate 1's phrases "depends on" and "CPU
effect".
