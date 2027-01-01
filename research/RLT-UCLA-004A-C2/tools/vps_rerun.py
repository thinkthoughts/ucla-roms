#!/usr/bin/env python3
"""Independent rerun of one registered job in its pinned container.

  vps_rerun.py plan  JOB|--all REPO          show and validate the selection; needs no Docker
  vps_rerun.py run   JOB REPO EMPTY_WORKDIR  rerun in Docker, then check the evidence
  vps_rerun.py check JOB REPO WORKDIR        check the evidence of an earlier run

Exit 0 is PASS. HOLD RESULT means the science differs; any other HOLD is a tooling or evidence problem.
Real container execution was not available to the developer; see VPS_ACCEPTANCE.md.
"""
import json, os, re, shutil, subprocess, sys, tarfile
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); sys.dont_write_bytecode = True
import gates as G
HERE = os.path.dirname(T); C1 = os.path.join(os.path.dirname(HERE), "RLT-UCLA-004A"); HARNESS = C1 + "/candidate/harness"; EXPECTED = HERE + "/expected"
NAME = {"gnu": "ghcr.io/dafyddstephenson/roms_gfortran_build_env", "intel": "ghcr.io/cworthy-ocean/marbl_ifx_openmpi"}; TAG = {"gnu": "1.0", "intel": "0.0"}
REF = dict(G.COMMITS, PREKPP="4427f7a31d3f7ea8ea76b5711eab802cb22754ac")
# group: (patches, uses failing launcher, allowed configuration-compiler pairs)
A = {"CELL": ("", "", {(c, k) for c in G.COMMITS for k in ("gnu", "intel")}), "D1": ("", "", {("PREKPP", "intel")}), "R2": ("", "", {("PREKPP", "intel")}), "D2": ("kpp_restore", "", {("C1", "gnu")}),
     "D3a": ("kpp_vtsq_only", "", {("C1", "gnu")}), "D3b": ("kpp_ghat_only", "", {("C1", "gnu")}), "D5": ("partit_scalar", "", {("C1", "gnu")}),
     "N1": ("syntax_error", "", {("C0", "intel"), ("C2", "intel"), ("C1", "gnu"), ("C3", "gnu")}), "N2": ("", "1", {("C0", "intel"), ("C2", "intel"), ("C1", "gnu"), ("C3", "gnu")}),
     "N3": ("syntax_error", "", {("C2", "intel"), ("C3", "gnu")}), "N4": ("", "1", {("C2", "intel"), ("C3", "gnu")}), "N4b": ("kpp_restore", "1", {("C3", "gnu")}), "N5": ("benchmark_digit", "", {("C1", "gnu")})}
RUN_SH = """set -eu
export PATH="./:$PATH:$ROMS_ROOT/Tools-Roms"
grep -m1 '^vendor_id' /proc/cpuinfo > "$OUT/host.txt"
bash "$H/job.sh" source
$WRAP bash "$H/job.sh" setup
bash "$H/job.sh" input
$WRAP bash "$H/job.sh" content > "$OUT/content.txt" 2>&1
$WRAP bash "$H/job.sh" test
echo complete > "$OUT/complete.txt"
"""

def select(job, repo, harness=HARNESS):
    """Find a job and require every field to agree with the registration, independently of the matrix files."""
    hits = [j for n in ("matrix-run1.json", "matrix.json") for j in G.load_matrix(harness, n).values() if j["id"] == job]
    G.need(len(hits) == 1, "SELECT", f"{job}: {len(hits)} matching jobs"); j = hits[0]; g, k, c, e = j["group"], j["config"], j["compiler"], j["case"]
    G.need(g in A and k in REF and c in NAME and e in G.CASES, "SELECT", job + ": unknown group, configuration, compiler or case")
    G.need(re.fullmatch(re.escape(f"{g}-{k}-{c}-{e}") + (r"-r[1-6]" if g == "R2" else ""), job), "SELECT", job + ": ID disagrees with its fields")
    G.need(j["ref"] == REF[k], "SELECT", f"{job}: commit is not {k}"); G.need((k, c) in A[g][2], "SELECT", f"{job}: {k} with {c} is outside group {g}")
    G.need((j["patches"], j["shim"]) == A[g][:2], "SELECT", job + ": patches or launcher differ from group " + g)
    G.need((j["example"], j["bgc"]) == (("bgc_real", e[9:]) if e.startswith("bgc") else (e, "")), "SELECT", job + ": example")
    G.need(j["image"] == f"{NAME[c]}:{TAG[c]}", "SELECT", job + ": image"); tree = G.git(repo, "rev-parse", j["ref"] + "^{tree}")
    M = json.load(open(C1 + "/test-matrix.json"))["configurations"]
    if k in M: G.need(tree == M[k]["tree"], "SELECT", job + ": tree differs from registration")
    else: G.need(G.git(repo, "diff", "--name-only", j["ref"], G.BASE) == "src/lmd_kpp.F", "SELECT", job + ": pre-KPP commit scope")
    G.need(job in json.load(open(EXPECTED + "/job-results.json")), "SELECT", job + ": no expected result")
    return dict(j, tree=tree, image=f"{NAME[c]}@{G.IMAGE[c]}")

def environment(j):
    return dict(ID=j["id"], COMPILER=j["compiler"], EXAMPLE=j["example"], BGC=j["bgc"], PATCHES=j["patches"], SHIM=j["shim"], ROMS_ROOT="/w/roms", H="/w/h", OUT="/w/out", WRAP="micromamba run -n roms-ci" if j["compiler"] == "gnu" else "")

def sh(code, *a, **k):
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **k); G.need(r.returncode == 0, code, " ".join(a[:3]) + ": " + r.stdout.decode(errors="replace").strip()[-400:]); return r.stdout.decode(errors="replace")

def run(j, repo, work):
    G.need(not os.path.exists(work) or not os.listdir(work), "WORKDIR", "work directory must be empty"); docker = shutil.which("docker"); G.need(docker, "DOCKER", "docker not found")
    os.makedirs(work + "/out"); sh("PREPARE", "git", "init", "-q", work + "/roms"); sh("PREPARE", "git", "-C", repo, "push", "-q", work + "/roms", j["ref"] + ":refs/heads/rlt004a"); sh("PREPARE", "git", "-C", work + "/roms", "checkout", "-q", "--detach", j["ref"])
    shutil.copytree(HARNESS, work + "/h", ignore=shutil.ignore_patterns("__pycache__")); open(work + "/run.sh", "w").write(RUN_SH)
    sh("DOCKER", docker, "pull", j["image"]); open(work + "/out/image.txt", "w").write(sh("DOCKER", docker, "image", "inspect", "--format", "{{json .RepoDigests}}", j["image"]))
    a = [docker, "run", "--rm", "--entrypoint", "bash", "-v", work + ":/w", "-w", "/w"]
    for k, v in environment(j).items(): a += ["-e", f"{k}={v}"]
    with open(work + "/container.log", "wb") as f: r = subprocess.run(a + [j["image"], "/w/run.sh"], stdout=f, stderr=subprocess.STDOUT)
    G.need(r.returncode == 0, "CONTAINER", f"container exited {r.returncode}; see {work}/container.log")

def reference(job):
    lane = "R2" if job.startswith("R2-") else "I"
    with tarfile.open(C1 + "/candidate/raw-evidence.tar.xz") as t:
        try: f = t.extractfile(f"raw/{lane}/{job}/logs/test_old.log")
        except KeyError: return []
        return G.table(f.read().decode(errors="replace"))

def check(j, repo, work):
    d = work + "/out"; G.need(G.read(d + "/complete.txt", "CONTAINER").strip() == "complete", "CONTAINER", "run did not finish")
    G.need(f"{NAME[j['compiler']]}@{G.IMAGE[j['compiler']]}" in json.loads(G.read(d + "/image.txt", "IMAGE")), "IMAGE", "container image digest")
    r = G.check_job(d, j, repo, HARNESS, G.Expected(EXPECTED, repo))
    v = {"AuthenticAMD": "AMD", "GenuineIntel": "Intel"}.get(G.read(d + "/host.txt", "VENDOR").split(":")[-1].strip(), "unrecognized")
    w = G.expected_result(EXPECTED, j["id"], v); G.need((r["verdict"], r["exit"]) == w, "RESULT", f"{r['verdict']}/{r['exit']} on {v}, expected {w[0]}/{w[1]}")
    ref = reference(j["id"]); z = G.rel(r["table"], ref) if r["table"] else None
    G.need(bool(ref) == bool(r["table"]), "RESULT", "diagnostics table presence")
    if ref: G.need(z is not None and (z == 0 if j["compiler"] == "gnu" else z <= G.BOUND), "RESULT", f"diagnostics differ from the archive by {z}")
    return dict(job=j["id"], verdict=r["verdict"], exit=r["exit"], cpu_vendor=v, cpu=r["cpu"], difference_from_archive=z)

def main():
    a = sys.argv[1:]
    try:
        if len(a) == 3 and a[0] == "plan":
            repo = os.path.abspath(a[2]); ids = sorted(json.load(open(EXPECTED + "/job-results.json"))) if a[1] == "--all" else [a[1]]
            for i in ids: j = select(i, repo); print(json.dumps(dict(job=i, commit=j["ref"], tree=j["tree"], image=j["image"], environment=environment(j)), indent=None if len(ids) > 1 else 1))
            print(f"PASS: {len(ids)} selection(s) valid", file=sys.stderr)
        elif len(a) == 4 and a[0] in ("run", "check"):
            repo, work = os.path.abspath(a[2]), os.path.abspath(a[3]); j = select(a[1], repo)
            if a[0] == "run": run(j, repo, work)
            print("PASS " + json.dumps(check(j, repo, work)))
        else: raise SystemExit(__doc__)
    except G.Hold as e: print("HOLD " + str(e)); sys.exit(1)
if __name__ == "__main__": main()
