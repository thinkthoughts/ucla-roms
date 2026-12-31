#!/bin/bash
# RLT-UCLA-004A lane I: same commands as the stock workflows, plus evidence capture.
# usage: job.sh setup|input|test   (environment: ID COMPILER EXAMPLE BGC PATCHES SHIM ROMS_ROOT H OUT)
set -o pipefail
mkdir -p "$OUT"
case "$1" in
source)
  cd "$ROMS_ROOT"; git config --global --add safe.directory "$ROMS_ROOT"
  { echo "commit=$(git rev-parse HEAD)"; echo "tree=$(git rev-parse 'HEAD^{tree}')"; echo "cpu=$(lscpu | sed -n 's/^Model name: *//p' | head -1)"; } > "$OUT/source.txt"
  : > "$OUT/patches.sha256"
  for p in $PATCHES; do git apply "$H/patches/$p.patch" || exit 90; (cd "$H/patches"; sha256sum "$p.patch") >> "$OUT/patches.sha256"; done
  git diff --stat > "$OUT/applied.diffstat"; cat "$OUT/source.txt" ;;
setup)
  cd "$ROMS_ROOT"
  { mpifort --version 2>&1 | head -1; mpirun --version 2>&1 | head -3; nc-config --version 2>&1; nf-config --version 2>&1; h5cc -showconfig 2>/dev/null | grep -m1 'HDF5 Version'; python3 --version; } > "$OUT/toolchain.txt"
  cat "$OUT/toolchain.txt"
  rsync -a ci/ci_makefiles/ "$ROMS_ROOT"
  (cd Work && make nhmg COMPILER=$COMPILER) > "$OUT/setup.log" 2>&1
  (cd Tools-Roms && make COMPILER=$COMPILER) >> "$OUT/setup.log" 2>&1
  test -x Tools-Roms/partit || { echo "partit missing"; tail -40 "$OUT/setup.log"; exit 91; } ;;
input)
  cp "$ROMS_ROOT/ci/get_input_files.sh" "$ROMS_ROOT/Examples/input_data/"; cd "$ROMS_ROOT/Examples/input_data/"
  ./get_input_files.sh > "$OUT/input.log" 2>&1; echo "input_exit=$?" > "$OUT/input.txt"
  sha256sum *.nc > "$OUT/input-files.sha256"
  grep -c 'Cannot create variable' "$OUT/input.log" | sed 's/^/partit_errors=/' >> "$OUT/input.txt"; cat "$OUT/input.txt" ;;
content)
  python3 "$H/nccontent.py" "$ROMS_ROOT/Examples/input_data" "$OUT/input-content.json" "$ROMS_ROOT/Tools-Roms/partit" ;;
test)
  for s in Examples/code_check Examples/bgc_real/code_check; do
    f="$ROMS_ROOT/$s/do_test_roms.sh"; sed -i -e "s/make /make COMPILER=$COMPILER /g" "$f"
    [ "$COMPILER" = intel ] && sed -i -e "s/mpirun/mpirun --oversubscribe/g" "$f"; done
  if [ -n "$SHIM" ]; then REAL_MPIRUN=$(command -v mpirun); export REAL_MPIRUN; export SHIM_LOG="$OUT/shim.txt"; export PATH="$H/shim:$PATH"; fi
  [ "$COMPILER" = gnu ] && a=github_gnu || a=github_ifx
  cd "$ROMS_ROOT/Examples/$EXAMPLE/code_check/"
  sha256sum benchmark.result_$a benchmark.in "$ROMS_ROOT/Examples/code_check/test_roms.py" | sed "s|$ROMS_ROOT/||" > "$OUT/acceptance.sha256"
  ./do_test_roms.sh $a $BGC > "$OUT/test.out" 2>&1; echo "test_exit=$?" | tee "$OUT/test.txt"
  mkdir -p "$OUT/logs"; cp -p *.log "$OUT/logs/" 2>/dev/null; ls -la > "$OUT/leftover.txt"; cat "$OUT/test.out"; exit 0 ;;
esac
