#!/usr/bin/env python3
"""Tests vps_rerun.py with a stand-in for Docker. usage: test_runner.py REPO_DIR"""
import json, os, shutil, subprocess, sys, tempfile
S = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(S); sys.path.insert(0, T); sys.dont_write_bytecode = True
import gates as G, verify as V, vps_rerun as W
repo = os.path.abspath(sys.argv[1]); tmp = tempfile.mkdtemp(prefix="rlt004a-run-"); raw = V.extract(tmp); n = 0
def ok(m): global n; n += 1; print("ok   " + m, flush=True)
def go(job, replay=None, vendor="AuthenticAMD", fault="", dirty=False, docker=True):
    w = tempfile.mkdtemp(dir=tmp)
    if dirty: open(w + "/old", "w").close()
    r = replay or job; env = dict(os.environ, RLT_REPLAY=f"{raw}/{'R2' if r.startswith('R2-') else 'I'}/{r}", RLT_VENDOR=vendor, RLT_FAULT=fault)
    if docker: env["PATH"] = S + ":" + env["PATH"]
    p = subprocess.run([sys.executable, "-I", T + "/vps_rerun.py", "run", job, repo, w], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); o = p.stdout.decode().strip()
    ph = open(w + "/phases.txt").read().split() if os.path.exists(w + "/phases.txt") else []; shutil.rmtree(w); return p.returncode, o, ph
def passes(job, **k):
    c, o, ph = go(job, **k); assert c == 0 and o.startswith("PASS") and ph == ["source", "setup", "input", "content", "test"], (job, c, o, ph); ok(f"replay {job} on {json.loads(o[5:])['cpu_vendor']}: {json.loads(o[5:])['verdict']}")
def holds(what, code, job, **k):
    c, o, _ = go(job, **k); assert c == 1 and o.startswith("HOLD " + code + ":"), (what, c, o); ok(f"{what}: {o[:90]}")
def rejects(what, job, change):
    h = tempfile.mkdtemp(dir=tmp) + "/h"; shutil.copytree(W.HARNESS, h)
    for f in ("matrix-run1.json", "matrix.json"): J = json.load(open(f"{h}/{f}")); change(J); json.dump(J, open(f"{h}/{f}", "w"))
    try: W.select(job, repo, h)
    except G.Hold as e: assert e.code in ("SELECT", "JOBSET"), e; ok(f"selection, {what}: {e}"); return
    raise AssertionError(what + " accepted")
def setf(job, **v):
    def f(J):
        for j in J:
            if j["id"] == job: j.update(v)
    return f
try:
    for lane, (run, head, name, cnt) in G.RUNS.items():
        for i in G.load_matrix(W.HARNESS, name):
            s = dict(l.split("=", 1) for l in open(f"{raw}/{lane}/{i}/source.txt").read().splitlines()); j = W.select(i, repo); assert (j["ref"], j["tree"]) == (s["commit"], s["tree"]), i
            assert [l.split()[1][:-6] for l in open(f"{raw}/{lane}/{i}/patches.sha256")] == j["patches"].split() and os.path.exists(f"{raw}/{lane}/{i}/shim.txt") == bool(W.environment(j)["SHIM"]), i
    ok("selection of all 137 jobs equals what the archived jobs recorded")
    F = "CELL-C1-gnu-Flux_frc"
    rejects("unknown job", "CELL-C9-gnu-Flux_frc", lambda J: None); rejects("duplicate job", F, lambda J: J.append(dict(J[0], id=F)))
    rejects("C1 pointing at C0's commit", F, setf(F, ref=G.BASE)); rejects("label changed to C3", F, setf(F, config="C3")); rejects("Intel image for a GNU job", F, setf(F, image="ghcr.io/cworthy-ocean/marbl_ifx_openmpi:0.0"))
    rejects("wrong case", F, setf(F, example="Filament")); rejects("D2 without its patch", "D2-C1-gnu-Flux_frc", setf("D2-C1-gnu-Flux_frc", patches="")); rejects("N2 without the failing launcher", "N2-C3-gnu-Filament", setf("N2-C3-gnu-Filament", shim=""))
    for j in ["CELL-C0-gnu-Filament", "CELL-C1-gnu-Filament", F, "D2-C1-gnu-Flux_frc", "D5-C1-gnu-Flux_frc", "CELL-C0-intel-Flux_frc", "N1-C3-gnu-Filament", "N2-C1-gnu-Filament", "N2-C3-gnu-Filament", "N4b-C3-gnu-bgc_real_BEC", "N5-C1-gnu-Filament", "D1-PREKPP-intel-Flux_frc"]: passes(j)
    passes("R2-PREKPP-intel-Flux_frc-r1", vendor="GenuineIntel"); passes("D1-PREKPP-intel-Flux_frc", replay="R2-PREKPP-intel-Flux_frc-r1", vendor="GenuineIntel")
    holds("wrong image digest", "IMAGE", F, fault="image"); holds("missing input file", "INVENTORY", F, fault="input_missing"); holds("lost patch record", "SOURCE", "D2-C1-gnu-Flux_frc", fault="patch_lost")
    holds("changed GNU diagnostic", "RESULT", F, fault="last_digit"); holds("evidence of another configuration", "RESULT", "D2-C1-gnu-Flux_frc", replay=F)
    holds("AMD-type result on an Intel CPU", "RESULT", "D1-PREKPP-intel-Flux_frc", vendor="GenuineIntel"); holds("unrecognized CPU vendor", "VENDOR", "D1-PREKPP-intel-Flux_frc", vendor="OtherVendor")
    for p in ("source", "setup", "input", "content", "test"): holds(f"{p} phase fails", "CONTAINER", F, fault="phase_" + p)
    holds("work directory in use", "WORKDIR", F, dirty=True)
    if not shutil.which("docker"): holds("Docker absent", "DOCKER", F, docker=False)
    print(f"PASS: {n} runner checks")
finally: shutil.rmtree(tmp, ignore_errors=True)
