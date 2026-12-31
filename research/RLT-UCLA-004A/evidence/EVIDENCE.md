# Evidence collected before registration (2026-12-31)

Everything here was read from existing runs or source. No ROMS build was run.

## Upstream Intel runs

| Run | PR and commit | Jobs run | Result shown by GitHub |
|---|---|---|---|
| [#259](https://github.com/CESR-lab/ucla-roms/actions/runs/46593347735) | #112, `dbee06dc` | 0 | "This workflow run required approval but was not approved before it expired." |
| [#260](https://github.com/CESR-lab/ucla-roms/actions/runs/46596664689) | #113, `38135295` | 0 | Same annotation |
| [#261](https://github.com/CESR-lab/ucla-roms/actions/runs/46814340206) | #113, `77345533` | 0 | Awaiting approval |
| [#208](https://github.com/CESR-lab/ucla-roms/actions/runs/26981712050) | #100, `428a196a` | 8 | 5 failed with exit code 1, 3 passed |

Run #208's page says it is archived and scheduled for deletion, so its results
are transcribed here. Failed: Pipes_real, Rivers_real, Flux_frc, bgc_real (BEC),
bgc_real (MARBL). Passed: Rivers_ana, Pipes_ana, Filament.

## Fork GNU runs

| Run | Branch and commit | Failed | Reason |
|---|---|---|---|
| 46587882177 | ur-002, `afc9c105` | 8/8 | Compile, `flux_frc` |
| 46590892605 | ur-003 (#112), `dbee06dc` | 5/8 | Benchmark mismatch |
| 46592872963 | integration-001, `9faf58de` | 8/8 | Not analyzed; outside C0-C3 |
| 46595139243 | ur-004, `38135295` | 8/8 | Not analyzed; superseded #113 commit |
| 46595978017 | integration-002, `34716e03` | 5/8 | Benchmark mismatch |
| 46814333824 | ur-004 (#113), `77345533` | 8/8 | Compile, `flux_frc` |

All 48 jobs used image digest `sha256:461bc586...4a6eea`.

## Benchmark mismatches, run 46590892605

Largest relative difference over all steps. Run 46595978017 gives the same
values to the two digits shown.

| Case | Kinetic | Barotropic | Max CFL | Vertical CFL | First difference |
|---|---|---|---|---|---|
| Rivers_real | 1.3e-3 | 1.6e-5 | 4.3e-4 | 2.5e-3 | Step 1 |
| Pipes_real | 9.3e-4 | 1.9e-4 | 8.5e-3 | 7.8e-3 | Step 1 |
| Flux_frc | 8.8e-4 | 1.9e-4 | 6.6e-2 | 6.6e-2 | Step 1 |
| bgc_real (BEC) | 4.0e-4 | 1.4e-6 | 1.4e-3 | 1.5e-3 | Step 1 |
| bgc_real (MARBL) | 4.0e-4 | 1.4e-6 | 1.4e-3 | 1.5e-3 | Step 1 |

In the same cases the GNU and Intel benchmarks agree with each other to 7.2e-13
or better. In `main`, the newest benchmark dates from 2025-07-27; the KPP
correction `fc3ced5f` is dated 2026-02-23. The input data repository has not
changed since 2025-06-07.

## `ocean_time` errors

- The message is printed 12 times in each of the 48 jobs: 6 ranks for each of
  `roms_init_trace.nc` and `roms_init_bgc.nc`. `sample_grd_riv.nc` gives 36
  more for other variables, including `spherical` and `cent_lat`.
- It comes from `partit` in the "Get input data" step, before ROMS is built for
  the case. The NetCDF reason is "Invalid argument".
- A probe against netcdf-c 4.10.1 returned the same error (-36) when deflate or
  shuffle was requested on a scalar. The variable still existed, accepted a
  value and read back correctly. CI may use another library version, so D4 and
  D5 test the real files.

## `print_output_logs.sh`

All 42 executions of the script printed "line 31: <case>: command not found"
seven times, once per case name. All 42 steps still concluded "success".

## Log integrity

`gnu-logs.sha256` lists the 48 job logs and 6 job records. The archive itself,
`RLT-UCLA-004A-gnu-logs.tar.xz`, is kept outside git. SHA-256:
`84214a6be09a0e3088e07538cd896508fa92ab7630d653aa283504a9b64272c9`
