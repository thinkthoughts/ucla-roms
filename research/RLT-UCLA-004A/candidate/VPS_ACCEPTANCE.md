# RLT-UCLA-004A VPS Acceptance Roadmap

Each stage ends in PASS or HOLD. Stop at the first HOLD.

| Stage | Purpose | Needs | Approx. size |
|---|---|---|---|
| V1 | Identity: bundle hash and candidate commit | git, sha256sum | Small |
| V2 | Rederive every conclusion from raw evidence | Python 3.8+, git 2.34+ | 300 MB free disk |
| V3 | Rerun selected jobs in the pinned containers | Docker, network | Container images |
| V4 | Independent review of rules and wording | A reviewer | None |

## V1. Identity

```bash
sha256sum -c RLT-UCLA-004A-candidate.bundle.sha256
git clone https://github.com/thinkthoughts/ucla-roms rlt004a && cd rlt004a
git bundle verify ../RLT-UCLA-004A-candidate.bundle
git fetch ../RLT-UCLA-004A-candidate.bundle '+refs/*:refs/rlt004a/*'
git checkout --detach refs/rlt004a/heads/rlt-ucla/004a-ci-adjudication
git rev-parse HEAD    # compare with the commit in the handoff message
```

## V2. Rederivation

```bash
python3 -I research/RLT-UCLA-004A/candidate/tools/verify.py --selftest .
```

PASS requires exit 0 and a final `PASS:` line. The script checks the manifest,
registration files, configuration trees and PR scopes, rebuilds `results.json`
byte for byte, and confirms that tampered evidence is detected.

## V3. Independent reruns

`tools/vps_rerun.sh` was written for this stage and has **not been executed**,
because the development environment had no Docker service. Treat a script error
as a tooling HOLD, separate from a scientific HOLD.

```bash
S=research/RLT-UCLA-004A/candidate/tools/vps_rerun.sh
bash $S CELL-C1-gnu-Flux_frc . /tmp/v3-a
```

| Job | Expected `test_exit` | Tests |
|---|---|---|
| `CELL-C0-gnu-Filament` | 1 | Inherited compile error |
| `CELL-C1-gnu-Filament` | 0 | #112 fixes it |
| `CELL-C1-gnu-Flux_frc` | 1 | Mismatch appears once the build completes |
| `D2-C1-gnu-Flux_frc` | 0 | KPP cause |
| `CELL-C0-intel-Flux_frc` | 1 | Mismatch is in the baseline |
| `N2-C1-gnu-Filament` | 0 | Failure hidden without #113 |
| `N2-C3-gnu-Filament` | 3 | Failure reported with #113 |
| `N4b-C3-gnu-bgc_real_BEC` | 0 | Gap in `bgc_real` |
| `D1-PREKPP-intel-Flux_frc` | 0 on an AMD CPU, 1 on an Intel CPU | CPU effect |

Use a new empty work directory for each job. For GNU jobs that finish,
`out/logs/test_old.log` should give the same diagnostics table as the archive.

## V4. Review questions

1. Do the rules in `adjudicate.py` match preregistration section 5 and both amendments?
2. Is H3 worded no more strongly than D1-D3 allow?
3. Is Amendment-002 clearly marked as prompted by observed results?

## After acceptance

Separate approval is needed for each upstream action. Fork pull requests 1-4 are
test vehicles and can be closed unmerged.
