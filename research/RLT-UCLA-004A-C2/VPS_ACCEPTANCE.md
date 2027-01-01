# RLT-UCLA-004A Candidate 2: VPS Acceptance

Stop at the first HOLD. This replaces Candidate 1's acceptance steps.

**Needs:** git 2.34+, Python 3.8+, 1 GB free disk for V1-V3; Docker for V4.

## V1. Identity

```bash
sha256sum -c RLT-UCLA-004A-candidate-2.bundle.sha256
git clone https://github.com/thinkthoughts/ucla-roms rlt004a && cd rlt004a
git bundle verify ../RLT-UCLA-004A-candidate-2.bundle
git fetch ../RLT-UCLA-004A-candidate-2.bundle '+refs/*:refs/rlt004a/*'
git checkout --detach refs/rlt004a/heads/rlt-ucla/004a-ci-adjudication
git rev-parse HEAD    # compare with the commit in the handoff message
C2=research/RLT-UCLA-004A-C2
```

## V2. Evidence gates and planted defects

```bash
python3 -I $C2/tools/verify.py --controls .
```

PASS needs exit 0 and a last line of `PASS`.

## V3. Runner, without Docker

```bash
python3 -I $C2/tools/vps_rerun.py plan --all . > plan.jsonl
python3 -I $C2/tools/testing/test_runner.py .
```

PASS needs `137 selection(s) valid` and a last line starting `PASS:`. The second
command uses a stand-in for Docker and never starts a container.

## V4. Reruns in the real containers

```bash
python3 -I $C2/tools/vps_rerun.py run CELL-C1-gnu-Flux_frc . /tmp/v4-1
```

Use a new empty directory for each job. Suggested set:

| Job | Expected | Tests |
|---|---|---|
| `CELL-C0-gnu-Filament` | `fail_compile` | Inherited compile error |
| `CELL-C1-gnu-Filament` | `pass` | #112 fixes it |
| `CELL-C1-gnu-Flux_frc` | `fail_benchmark` | Mismatch appears once the build completes |
| `D2-C1-gnu-Flux_frc` | `pass` | KPP cause |
| `CELL-C0-intel-Flux_frc` | `fail_benchmark` | Mismatch is in the baseline |
| `N2-C1-gnu-Filament` | `pass` | Failure hidden without #113 |
| `N2-C3-gnu-Filament` | `fail_run` | Failure reported with #113 |
| `N4b-C3-gnu-bgc_real_BEC` | `pass` | Gap in `bgc_real` |
| `D1-PREKPP-intel-Flux_frc` | AMD `pass`; Intel `fail_benchmark` | CPU association |

**Reading the outcome**

- `PASS`: source, patches, inputs, image, verdict and diagnostics all agree. GNU
  diagnostics must equal the archive exactly; `ifx` diagnostics within 1e-10.
- `HOLD RESULT`: the evidence is sound and the science differs. Report it.
- Any other `HOLD`: a tooling, environment or evidence problem. It says nothing
  about the science. `container.log` in the work directory has the details.

For the last job, one machine shows one vendor. A matching outcome is consistent
with the association and leaves its mechanism open.

## V5. Independent review

1. Do `gates.py` and Amendment-003 say the same thing?
2. Are 23 controls enough, and does each target its stated gate?
3. Is the vendor wording no stronger than the table supports?

Upstream actions each need separate approval.
