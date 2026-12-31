#!/bin/bash
# Independent rerun of one lane I job in the pinned container.
# STATUS: written for VPS acceptance; NOT executed by the developer (no Docker available).
# usage: vps_rerun.sh JOB_ID REPO_DIR EMPTY_WORK_DIR     e.g. CELL-C1-gnu-Flux_frc
set -euo pipefail
[ $# = 3 ] || { sed -n 4p "$0"; exit 2; }
HERE=$(cd "$(dirname "$0")/.." && pwd); ID=$1; REPO=$(cd "$2" && pwd); mkdir -p "$3"; W=$(cd "$3" && pwd)
[ -z "$(ls -A "$W")" ] || { echo "HOLD: work directory must be empty"; exit 2; }
eval "$(python3 -I - "$HERE/harness" "$ID" <<'PY'
import json, shlex, sys
j = [x for f in ("matrix-run1.json", "matrix.json") for x in json.load(open(sys.argv[1] + "/" + f)) if x["id"] == sys.argv[2]]
assert len(j) == 1, "unknown job"
for k in ("ref", "compiler", "example", "bgc", "patches", "shim"): print(f"J_{k}={shlex.quote(j[0][k])}")
PY
)"
case $J_compiler in
  gnu) IMG=ghcr.io/dafyddstephenson/roms_gfortran_build_env@sha256:461bc586f351f1b6f8121f910f0e35571f22fcdbfd2d6104b3c66d52684a6eea; RUN="micromamba run -n roms-ci" ;;
  intel) IMG=ghcr.io/cworthy-ocean/marbl_ifx_openmpi@sha256:c8799de2d9b93d82eea021d7d593e93ea0472771ee8b47778de31f6b5b6b1d2b; RUN="" ;;
  *) echo "HOLD: compiler"; exit 2 ;;
esac
git clone -q --no-checkout "$REPO" "$W/roms"; git -C "$W/roms" fetch -q "$REPO" "$J_ref"; git -C "$W/roms" checkout -q --detach "$J_ref"
cp -r "$HERE/harness" "$W/h"; mkdir "$W/out"
docker run --rm -v "$W:/w" -e ID="$ID" -e COMPILER="$J_compiler" -e EXAMPLE="$J_example" -e BGC="$J_bgc" -e PATCHES="$J_patches" -e SHIM="$J_shim" \
  -e ROMS_ROOT=/w/roms -e H=/w/h -e OUT=/w/out "$IMG" bash -ec "export PATH=./:\$PATH:/w/roms/Tools-Roms
bash /w/h/job.sh source; $RUN bash /w/h/job.sh setup; bash /w/h/job.sh input; $RUN bash /w/h/job.sh content > /w/out/content.txt 2>&1; $RUN bash /w/h/job.sh test"
cat "$W/out/test.txt" "$W/out/source.txt"
