#!/usr/bin/env python3
"""Fail-closed acceptance of RLT-UCLA-004A Candidate 2. Python 3.8+, git 2.34+, standard library only.

usage: verify.py [--controls] REPO_DIR
Exit 0 means every gate passed. Anything else is a HOLD.
--controls also plants each registered defect and requires the matching gate to stop it.
"""
import hashlib, json, os, shutil, subprocess, sys, tarfile, tempfile
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); sys.dont_write_bytecode = True
import gates as G
HERE = os.path.dirname(T); C1 = os.path.join(os.path.dirname(HERE), "RLT-UCLA-004A"); SEAL = "e5959177b59bcc80644d0313fe8cf47f051ce3a2"
HARNESS = C1 + "/candidate/harness"; EXPECTED = HERE + "/expected"

def files(d): return {os.path.relpath(os.path.join(p, f), d) for p, _, fs in os.walk(d) for f in fs if "__pycache__" not in p}
def ok(m): print("ok   " + m, flush=True)

def package(repo):
    want = dict(reversed(l.split("  ", 1)) for l in G.read(HERE + "/MANIFEST.sha256", "MANIFEST").splitlines())
    G.need(files(HERE) - {"MANIFEST.sha256"} == set(want), "MANIFEST", "file set differs: " + str(sorted((files(HERE) - {"MANIFEST.sha256"}) ^ set(want))[:3]))
    for f, h in want.items(): G.need(G.sha_file(f"{HERE}/{f}") == h, "MANIFEST", f)
    ok(f"Candidate 2 manifest: {len(want)} files")
    tree = {l.split("\t")[1]: l.split()[2] for l in G.git(repo, "ls-tree", "-r", SEAL + ":research/RLT-UCLA-004A").splitlines()}
    G.need(files(C1) == set(tree), "CANDIDATE1", "file set changed")
    for f, h in tree.items():
        b = open(f"{C1}/{f}", "rb").read(); G.need(hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest() == h, "CANDIDATE1", "changed: " + f)
    ok(f"Candidate 1 unchanged since {SEAL[:8]}: {len(tree)} files")

def extract(dst):
    with tarfile.open(C1 + "/candidate/raw-evidence.tar.xz") as t:
        for x in t.getmembers(): G.need(not x.name.startswith("/") and ".." not in x.name.split("/") and (x.isfile() or x.isdir() or (x.islnk() and not x.linkname.startswith("/") and ".." not in x.linkname.split("/"))), "ARCHIVE", "unsafe member " + x.name)
        t.extractall(dst)
    return dst + "/raw"

def science(raw, repo, classes):
    r = subprocess.run([sys.executable, "-I", C1 + "/candidate/tools/adjudicate.py", raw, C1 + "/test-matrix.json", repo], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    G.need(r.returncode == 0 and r.stdout == open(C1 + "/candidate/results.json", "rb").read(), "SCIENCE", "Candidate 1 results are not reproduced")
    R = json.loads(r.stdout); G.need({c["id"]: c["classification"] for c in R["cells"]} == classes, "SCIENCE", "the two implementations classify differently")
    G.need(len(R["hypotheses_supported"]) == 7 and all(R["hypotheses_supported"].values()) and len(R["controls_as_expected"]) == 14 and all(R["controls_as_expected"].values()), "SCIENCE", "hypotheses or controls")

def summary(a): return dict(study="RLT-UCLA-004A", candidate=2, classifications=a["classes"], r2_by_case=a["r2"], cpu_vendor_association=G.association(a["jobs"], a["stock"]))

def main():
    args = [a for a in sys.argv[1:] if a != "--controls"]
    if len(args) != 1: raise SystemExit(__doc__)
    repo = os.path.abspath(args[0]); tmp = tempfile.mkdtemp(prefix="rlt004a-c2-")
    try:
        package(repo); raw = extract(tmp); M = json.load(open(C1 + "/test-matrix.json"))
        a = G.audit(raw, repo, HARNESS, EXPECTED, M); G.check_results(a["jobs"], EXPECTED)
        ok("JOBSET: 107 lane I, 30 R2 and 104 stock jobs, exactly as registered"); ok("INVENTORY, CONTENT: 120 input files and 48 scalar copies verified in each of 137 jobs")
        ok("IMAGE, SOURCE, BINDING: 241 jobs, including diagnostics, replicates and stock replicates"); ok("COMPARATOR, RESULT: exact-zero verdicts recomputed; every job has its expected result")
        ok("CLASS: 64 classifications equal registration; 0 INTRODUCED, 0 UNRESOLVED"); ok("R2COUNT, VENDOR, COVERAGE: six replicates per case, both vendors in every case")
        science(raw, repo, a["classes"]); ok("SCIENCE: Candidate 1 results reproduced; two implementations agree")
        G.need(json.load(open(HERE + "/summary.json")) == summary(a), "SUMMARY", "summary.json differs from evidence"); ok("SUMMARY: summary.json follows from evidence")
        if "--controls" in sys.argv:
            import controls; controls.run(raw, repo, a, M)
        print("PASS")
    except G.Hold as e: print("HOLD " + str(e)); sys.exit(1)
    finally: shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": main()
