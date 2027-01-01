#!/usr/bin/env python3
"""Would Candidate 1's verifier accept each planted disk defect? Results and manifest are regenerated first,
as a mistaken but self-consistent package would have them. usage: candidate1_gaps.py REPO_DIR > OUT.json"""
import hashlib, json, os, shutil, subprocess, sys, tarfile, tempfile
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, T); sys.dont_write_bytecode = True
import verify as V, controls as K
repo = os.path.abspath(sys.argv[1]); tmp = tempfile.mkdtemp(prefix="rlt004a-gap-"); raw = V.extract(tmp); pkg = tmp + "/p/RLT-UCLA-004A"; shutil.copytree(V.C1, pkg); out = []
def trial():
    r = subprocess.run([sys.executable, "-I", pkg + "/candidate/tools/adjudicate.py", raw, pkg + "/test-matrix.json", repo], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode: return "stopped", "adjudicator: " + r.stderr.decode().strip().split("\n")[-1]
    open(pkg + "/candidate/results.json", "wb").write(r.stdout)
    with tarfile.open(pkg + "/candidate/raw-evidence.tar.xz", "w") as t: t.add(raw, "raw")
    fs = sorted(V.files(pkg) - {"MANIFEST.sha256"}); open(pkg + "/MANIFEST.sha256", "w").write("".join(f"{V.G.sha_file(pkg + '/' + f)}  {f}\n" for f in fs))
    r = subprocess.run([sys.executable, "-I", pkg + "/candidate/tools/verify.py", repo], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return ("accepted", r.stdout.decode().strip().split("\n")[-1]) if r.returncode == 0 else ("stopped", r.stderr.decode().strip().split("\n")[-1])
try:
    for name, code, text, f in [("no_defect", None, "Unmodified evidence", lambda e: None)] + K.DISK:
        e = K.Edit(raw); f(e); v, m = trial(); e.undo(); out.append(dict(defect=name, description=text, candidate1=v, detail=m.replace(tmp, ""), candidate2_gate=code)); print(name, v, m[:110], file=sys.stderr, flush=True)
    json.dump(out, sys.stdout, indent=1); print()
finally: shutil.rmtree(tmp)
