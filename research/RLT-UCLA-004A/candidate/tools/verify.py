#!/usr/bin/env python3
"""Fail-closed check of the RLT-UCLA-004A candidate. Python 3.8+, git 2.34+, standard library only.

usage: verify.py [--selftest] REPO_DIR
Run from any directory. Exit 0 means every check passed; anything else is a HOLD.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tarfile, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PKG = os.path.dirname(HERE)
BASE = "053513016e14d7dbae03ec73477c4e728fa778f7"; PREREG = "030b0b15e6ac6e8df36df044af59c4600de769f8"; N = 0

def need(c, m):
    global N
    if not c: raise SystemExit("HOLD: " + m)
    N += 1; print("ok   " + m)

def git(repo, *a, check=True):
    r = subprocess.run(["git", "-C", repo, *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if check and r.returncode: raise SystemExit("HOLD: git " + " ".join(a) + ": " + r.stderr.decode().strip())
    return r.stdout.decode(errors="replace").strip() if check else r.returncode

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def manifest(pkg):
    want = dict(reversed(l.split("  ", 1)) for l in open(os.path.join(pkg, "MANIFEST.sha256")).read().splitlines())
    have = {os.path.relpath(os.path.join(d, f), pkg) for d, _, fs in os.walk(pkg) for f in fs if "__pycache__" not in d} - {"MANIFEST.sha256"}
    if have != set(want): return "file set differs: " + ", ".join(sorted(have ^ set(want))[:5])
    bad = [f for f in want if sha(os.path.join(pkg, f)) != want[f]]
    return "hash differs: " + bad[0] if bad else None

def adjudicate(raw, repo):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "tools/adjudicate.py"), raw, os.path.join(PKG, "test-matrix.json"), repo], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return r.stdout if r.returncode == 0 else None

def main():
    args = [a for a in sys.argv[1:] if a != "--selftest"]
    if len(args) != 1: raise SystemExit(__doc__)
    repo = args[0]; tmp = tempfile.mkdtemp(prefix="rlt004a-")
    try:
        m = manifest(PKG); need(m is None, "manifest covers every package file and every hash matches" if m is None else m)
        for f in ("PREREGISTRATION.md", "ROADMAP.md", "test-matrix.json"):
            need(git(repo, "rev-parse", f"{PREREG}:research/RLT-UCLA-004A/{f}") == git(repo, "hash-object", os.path.join(PKG, f)), f + " unchanged since registration")
        M = json.load(open(os.path.join(PKG, "test-matrix.json"))); commits = {k: v["commit"] for k, v in M["configurations"].items()}
        commits["C3"] = "e8c1e9b842e6e7fa85a453e0423d3a149cd6fc32"
        for k, c in commits.items(): need(git(repo, "rev-parse", c + "^{tree}") == M["configurations"][k]["tree"], k + " tree matches registration")
        scope = {"C1": ["src/flux_frc.F"], "C2": ["Examples/code_check/do_test_roms.sh"]}; scope["C3"] = scope["C2"] + scope["C1"]
        for k, s in scope.items(): need(sorted(git(repo, "diff", "--name-only", BASE, commits[k]).split("\n")) == sorted(s), k + " changes only " + ", ".join(s))
        with tarfile.open(os.path.join(HERE, "raw-evidence.tar.xz")) as t:
            for x in t.getmembers():
                if x.name.startswith("/") or ".." in x.name.split("/") or not (x.isfile() or x.isdir() or x.islnk()): raise SystemExit("HOLD: unsafe archive member " + x.name)
            t.extractall(tmp)
        raw = os.path.join(tmp, "raw"); out = adjudicate(raw, repo)
        need(out is not None and out == open(os.path.join(HERE, "results.json"), "rb").read(), "results.json is reproduced byte for byte from raw evidence")
        R = json.loads(out)
        for x in R["cells"]:
            k = x["id"].split("-")[0]; c = x["stock"]["checked_out_commit"]; want = M["configurations"][k]["tree"]
            if git(repo, "rev-parse", c + "^{tree}") != want:
                extra = git(repo, "diff", "--name-only", BASE, c)
                if k != "C0" or extra != "research/RLT-UCLA-004A/C0-TRIGGER.md": raise SystemExit("HOLD: checked-out tree for " + x["id"])
        need(True, "all 64 stock jobs checked out the registered tree (C0 pull request: plus its trigger file)")
        dg = {}
        for x in R["cells"]:
            for l in ("stock", "instrumented"): dg.setdefault(x["id"].split("-")[1], set()).add(x[l]["image_digest"])
        need(all(len(v) == 1 and next(iter(v)).startswith("sha256:") for v in dg.values()) and len(dg) == 2, "one image digest per compiler")
        ptr = dict(reversed(l.split("  ")) for l in open(os.path.join(HERE, "input-pointers-b07cf2b2.sha256")).read().splitlines()); src = R["inputs"]["source_files"]
        need(len(src) == 18 and all(h == [ptr.get(f)] for f, h in src.items()), "18 input files match the pinned data commit")
        need(R["inputs"]["content_identical_across_all_jobs_and_compilers"], "input contents identical across jobs and compilers")
        need(R["cells_total"] == R["lanes_agree"] == R["predictions_met"] == 64, "64 cells: lanes agree and predictions met")
        need(all(R["hypotheses_supported"].values()) and len(R["hypotheses_supported"]) == 7, "H1-H7 decisions follow from evidence")
        need(all(R["controls_as_expected"].values()) and len(R["controls_as_expected"]) == 14, "14 controls behaved as registered")
        if "--selftest" in sys.argv:
            def edit(p, a, b):
                s = open(p, "rb").read(); assert a in s; os.unlink(p); open(p, "wb").write(s.replace(a, b))
            good = open(os.path.join(HERE, "results.json"), "rb").read()
            p = raw + "/I/D1-PREKPP-intel-Flux_frc/test.out"; keep = open(p, "rb").read(); edit(p, b"CODE CORRECT", b"does not match benchmark"); need(adjudicate(raw, repo) != good, "selftest: altered verdict is detected"); open(p, "wb").write(keep)
            p = raw + "/I/CELL-C1-gnu-Flux_frc/logs/test_old.log"; keep = open(p, "rb").read(); edit(p, b"4.2246121356567610E-03", b"4.2246121356567611E-03"); need(adjudicate(raw, repo) != good, "selftest: last-digit change in a diagnostic is detected"); open(p, "wb").write(keep)
            p = raw + "/I/CELL-C2-gnu-Filament/source.txt"; os.unlink(p); need(adjudicate(raw, repo) is None, "selftest: missing evidence stops adjudication")
            q = os.path.join(tmp, "pkg"); shutil.copytree(PKG, q, ignore=shutil.ignore_patterns("__pycache__", "*.xz")); need(manifest(q) is not None, "selftest: missing file breaks the manifest")
        print(f"PASS: {N} checks")
    finally: shutil.rmtree(tmp, ignore_errors=True)
main()
