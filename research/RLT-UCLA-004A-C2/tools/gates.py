"""RLT-UCLA-004A Candidate 2 acceptance gates. Python 3.8+, git, standard library only.

Every function raises Hold(code, message) on the first problem. Evidence is read
directly from raw files; Candidate 1's results.json is never used as an input.
"""
import collections, hashlib, json, os, re, subprocess

BASE = "053513016e14d7dbae03ec73477c4e728fa778f7"
BOUND = 1e-10
REAL = ["Rivers_real", "Pipes_real", "Flux_frc", "bgc_real_BEC", "bgc_real_MARBL"]
CASES = REAL + ["Rivers_ana", "Pipes_ana", "Filament"]
RUNS = {"I": ("53052082459", "193728a54dfe2761228ecf40dd6efdf9d4aff164", "matrix-run1.json", 107),
        "R2": ("53054140905", "874688b5cd8bd66ef87225a47972870d7778410c", "matrix.json", 30)}
C0T = "167e4d1e71a5fff4ec2bc2bceb70926cf49cbd98"
COMMITS = {"C0": BASE, "C1": "dbee06dc1f69abd7e0b0a999bc316fb3e6bf3f2b", "C2": "7734553384abb90d4cb1568aa036c278e372aafb", "C3": "e8c1e9b842e6e7fa85a453e0423d3a149cd6fc32"}
# run: (configuration, compiler, role, commit checked out)
STOCK = {"53048519644": ("C0", "gnu", "cell", BASE), "53048519179": ("C1", "gnu", "cell", COMMITS["C1"]),
         "53048519898": ("C2", "gnu", "cell", COMMITS["C2"]), "53048519467": ("C3", "gnu", "cell", COMMITS["C3"]),
         "53048522386": ("C0", "intel", "cell", "c3e0fe884ad45d5c52996d2c9ba69450189aa244"), "53048526183": ("C1", "intel", "cell", "5824dfb2aaed1df9066838b8393a6b0a3ba56140"),
         "53048526441": ("C2", "intel", "cell", "81fe3af20856ddf1278533e301717dc750ff893b"), "53048528495": ("C3", "intel", "cell", "4e167a326b2a856612af92da97f9ce08267663ed"),
         "53048522295": ("C0", "gnu", "replicate", "c3e0fe884ad45d5c52996d2c9ba69450189aa244"), "53048526124": ("C1", "gnu", "replicate", "5824dfb2aaed1df9066838b8393a6b0a3ba56140"),
         "53048526401": ("C2", "gnu", "replicate", "81fe3af20856ddf1278533e301717dc750ff893b"), "53048528546": ("C3", "gnu", "replicate", "4e167a326b2a856612af92da97f9ce08267663ed"),
         "53048519494": ("C0", "gnu", "replicate", C0T)}
IMAGE = {"gnu": "sha256:461bc586f351f1b6f8121f910f0e35571f22fcdbfd2d6104b3c66d52684a6eea", "intel": "sha256:c8799de2d9b93d82eea021d7d593e93ea0472771ee8b47778de31f6b5b6b1d2b"}
VENDOR = [("AMD", re.compile(r"AMD EPYC [0-9A-Z]{4} \d+-Core Processor")),
          ("Intel", re.compile(r"(?:Intel\(R\) Xeon\(R\)|INTEL\(R\) XEON\(R\)) (?:PLATINUM |Platinum )?[0-9]{4}[A-Z]{0,2}(?:-C)?(?: CPU @ \d\.\d\dGHz)?"))]

class Hold(Exception):
    def __init__(self, code, msg): super().__init__(f"{code}: {msg}"); self.code = code

def need(c, code, msg):
    if not c: raise Hold(code, msg)

def read(p, code):
    need(os.path.isfile(p), code, "missing " + "/".join(p.split("/")[-3:]))
    return open(p, encoding="utf-8-sig", errors="replace").read()

def sha_file(p):
    with open(p, "rb") as f: return hashlib.sha256(f.read()).hexdigest()

_cache = {}
def git(repo, *a, raw=False):
    k = (repo,) + a
    if k not in _cache:
        r = subprocess.run(["git", "-C", repo] + list(a), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        need(r.returncode == 0, "SOURCE", "git " + " ".join(a) + ": " + r.stderr.decode(errors="replace").strip()); _cache[k] = r.stdout
    return _cache[k] if raw else _cache[k].decode(errors="replace").strip()

def vendor(cpu):
    hit = [n for n, p in VENDOR if p.fullmatch(cpu)]
    need(len(hit) == 1, "VENDOR", f"unrecognized CPU {cpu!r}"); return hit[0]

def table(t):
    out, on = [], False
    for l in t.splitlines():
        if "STEP" in l and "KINETIC" in l:
            if out: break
            on = True; continue
        p = l.split()
        if on and len(l) > 94 and len(p) == 5:
            try: out.append([float(x) for x in p])
            except ValueError: pass
    return out

def rel(a, b):
    if not a or len(a) != len(b): return None
    return max(abs(x - y) / max(abs(y), 1e-300) if x != y else 0.0 for u, v in zip(a, b) for x, y in zip(u[1:], v[1:]))

def verdict(o):
    if "cannot stat 'roms'" in o: return "fail_compile"
    if "ERROR: Model execution failed" in o: return "fail_run"
    if "CODE CORRECT" in o: return "pass"
    if "does not match benchmark" in o: return "fail_benchmark"
    return "unknown"

def load_matrix(harness, name):
    J = json.load(open(os.path.join(harness, name))); need(len({j["id"] for j in J}) == len(J), "JOBSET", "duplicate job in " + name)
    return {j["id"]: j for j in J}

class Expected:
    """Pinned inventory, derived from the baseline's own download list."""
    def __init__(self, folder, repo):
        names = re.search(r"files=\((.*?)\)", git(repo, "show", BASE + ":ci/get_input_files.sh"), re.S).group(1)
        src = re.findall(r'"([^"]+\.nc)"', names); need(len(src) == 18, "INVENTORY", "baseline download list")
        self.sources = src; self.split = [f for f in src if f != "sample_edata.nc"]   # no partitionable dimensions
        self.names = set(src) | {f"{f[:-3]}.{k}.nc" for f in self.split for k in range(6)}
        self.bytes = {c: dict(reversed(l.split("  ")) for l in read(f"{folder}/input-bytes-{c}.sha256", "INVENTORY").splitlines()) for c in ("gnu", "intel")}
        self.content = dict(reversed(l.split("  ")) for l in read(f"{folder}/input-content.sha256", "INVENTORY").splitlines())
        for d in (self.bytes["gnu"], self.bytes["intel"], self.content): need(set(d) == self.names and len(d) == 120, "INVENTORY", "pinned inventory is incomplete")

def canon(v): return hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()

def check_inputs(d, comp, patches, exp, who):
    rows = [l.split() for l in read(d + "/input-files.sha256", "INVENTORY").splitlines()]
    need(all(len(r) == 2 for r in rows), "INVENTORY", who + ": malformed byte-hash record")
    names = [r[1] for r in rows]; need(len(names) == 120 and set(names) == exp.names, "INVENTORY", f"{who}: byte-hash record lists {len(names)} files; differs by {sorted(set(names) ^ exp.names)[:3]}")
    j = json.loads(read(d + "/input-content.json", "INVENTORY")); files = j["files"]
    need(set(files) == exp.names, "INVENTORY", f"{who}: content record differs by {sorted(set(files) ^ exp.names)[:3]}")
    for h, f in rows: need(h == exp.bytes[comp][f], "CONTENT", f"{who}: bytes of {f}")
    for f, v in files.items(): need(canon(v) == exp.content[f], "CONTENT", f"{who}: contents of {f}")
    n = 0
    for f in exp.split:
        for k in range(6):
            for v, e in files[f].items():
                if e["shape"]: continue
                g = files[f"{f[:-3]}.{k}.nc"].get(v); n += 1
                need(g and (g["type"], g["scalar_hex"]) == (e["type"], e["scalar_hex"]), "CONTENT", f"{who}: scalar {v} in part {k} of {f}")
    need(n == 48, "CONTENT", f"{who}: {n} scalar copies, expected 48")
    m = re.search(r"^partit_errors=(\d+)$", read(d + "/input.txt", "INVENTORY"), re.M)
    need(m and int(m.group(1)) == (0 if "partit_scalar" in patches else 48), "CONTENT", who + ": partit message count")

def check_source(d, j, repo, harness, who):
    s = dict(l.split("=", 1) for l in read(d + "/source.txt", "SOURCE").splitlines() if "=" in l)
    need(s.get("commit") == j["ref"], "SOURCE", who + ": commit"); need(s.get("tree") == git(repo, "rev-parse", j["ref"] + "^{tree}"), "SOURCE", who + ": tree")
    want = [f"{sha_file(f'{harness}/patches/{p}.patch')}  {p}.patch" for p in j["patches"].split()]
    need(read(d + "/patches.sha256", "SOURCE").splitlines() == want, "SOURCE", who + ": patches")
    touched = sorted(l.split("|")[0].strip() for l in read(d + "/applied.diffstat", "SOURCE").splitlines() if "|" in l)
    should = sorted(f for p in j["patches"].split() for f in re.findall(r"^\+\+\+ b/(\S+)", read(f"{harness}/patches/{p}.patch", "SOURCE"), re.M))
    need(len(touched) == len(should) and all(a == b or (a.startswith(".../") and b.endswith(a[4:])) for a, b in zip(touched, should)), "SOURCE", who + ": files changed by patches")
    sfx = "github_gnu" if j["compiler"] == "gnu" else "github_ifx"; folder = f"{BASE}:Examples/{j['example']}/code_check/"
    h = lambda spec: hashlib.sha256(git(repo, "show", spec, raw=True)).hexdigest()
    exp = [h(folder + "benchmark.result_" + sfx), h(folder + "benchmark.in"), h(BASE + ":Examples/code_check/test_roms.py")]
    got = [l.split()[0] for l in read(d + "/acceptance.sha256", "SOURCE").splitlines()]; need(len(got) == 3, "SOURCE", who + ": acceptance record")
    if "benchmark_digit" in j["patches"]: need(got[0] != exp[0] and got[1:] == exp[1:], "SOURCE", who + ": planted benchmark")
    else: need(got == exp, "SOURCE", who + ": acceptance files differ from the baseline")
    return s

def benchmark(repo, j):
    sfx = "github_gnu" if j["compiler"] == "gnu" else "github_ifx"
    return table(git(repo, "show", f"{BASE}:Examples/{j['example']}/code_check/benchmark.result_{sfx}", raw=True).decode(errors="replace"))

def plain_sums(rows):
    """Left-to-right addition, as in test_roms.py. Python 3.12+ sum() compensates rounding and can change an exact-zero verdict."""
    out = [0.0] * 4
    for r in rows:
        for i in range(4): out[i] += r[i + 1]
    return out

def check_result(d, j, repo, who):
    o = read(d + "/test.out", "COMPARATOR"); v = verdict(o); m = re.search(r"^test_exit=(\d+)$", read(d + "/test.txt", "COMPARATOR"), re.M)
    need(v != "unknown" and m, "COMPARATOR", who + ": no result"); code = int(m.group(1)); need((v == "pass") == (code == 0), "COMPARATOR", who + ": exit code contradicts verdict")
    log = d + "/logs/test_old.log"; t = table(read(log, "COMPARATOR")) if os.path.exists(log) else []
    need(bool(t) == (v != "fail_compile"), "COMPARATOR", who + ": diagnostics table")
    if t:
        need([int(r[0]) for r in t] == list(range(11 if j["case"].startswith("bgc") else 21)), "COMPARATOR", who + ": steps")
        if "benchmark_digit" not in j["patches"] and v in ("pass", "fail_benchmark"):
            exact = plain_sums(t) == plain_sums(benchmark(repo, j))
            need(exact == (v == "pass") and "wrote history" in read(log, "COMPARATOR"), "COMPARATOR", who + ": exact-zero rule gives a different verdict")
    shim = d + "/shim.txt"
    need(os.path.exists(shim) == bool(j["shim"]), "COMPARATOR", who + ": shim record")
    if j["shim"]: need(read(shim, "COMPARATOR").strip() == "real_exit=0 reported_exit=3", "COMPARATOR", who + ": shim record")
    return v, code, t

def check_job(d, j, repo, harness, exp):
    """All gates that apply to one evidence folder. Shared with the VPS runner."""
    who = j["id"]; s = check_source(d, j, repo, harness, who); check_inputs(d, j["compiler"], j["patches"], exp, who)
    v, code, t = check_result(d, j, repo, who)
    want = "GNU Fortran (conda-forge gcc 13.3.0-2) 13.3.0" if j["compiler"] == "gnu" else "ifx (IFX) 2025.0.4 20241205"
    need(read(d + "/toolchain.txt", "IMAGE").split("\n")[0].strip() == want, "IMAGE", who + ": compiler version")
    return dict(cpu=s.get("cpu", ""), verdict=v, exit=code, table=t, commit=s["commit"], tree=s["tree"])

def one_digest(t, comp, who):
    d = set(re.findall(r"Digest: (sha256:[0-9a-f]{64})", t)); need(d == {IMAGE[comp]}, "IMAGE", f"{who}: {sorted(d) or 'no digest'}")

def logs_by_job(folder, prefix=""):
    out = {}
    for f in os.listdir(folder):
        m = re.fullmatch(r"\d+_" + prefix + r"(.+)\.txt", f)
        if m: need(m.group(1) not in out, "JOBSET", "two logs for " + m.group(1)); out[m.group(1)] = os.path.join(folder, f)
    return out

def strip_time(t): return "\n".join(re.sub(r"^\S+Z ", "", l) for l in t.splitlines())

def audit(raw, repo, harness, folder, matrix):
    """All gates over the full archive. Returns a summary; raises Hold."""
    exp = Expected(folder, repo); jobs = {}; stock = {}
    for lane, (run, head, name, count) in RUNS.items():
        M = load_matrix(harness, name); need(len(M) == count, "JOBSET", f"{lane}: matrix size")
        need(set(os.listdir(f"{raw}/{lane}")) == set(M), "JOBSET", f"{lane}: artifacts differ by {sorted(set(os.listdir(f'{raw}/{lane}')) ^ set(M))[:3]}")
        L = logs_by_job(f"{raw}/joblogs/{run}"); need(set(L) == set(M) | {"plan"}, "JOBSET", f"{lane}: runner logs differ by {sorted(set(L) ^ set(M) ^ {'plan'})[:3]}")
        rec = json.load(open(f"{raw}/joblogs/{run}/jobs.json")); need(len(rec) == count + 1 and {r["name"]: r["conclusion"] for r in rec} == dict.fromkeys(set(M) | {"plan"}, "success"), "JOBSET", f"{lane}: job records")
        info = json.load(open(f"{raw}/joblogs/{run}/run.json")); need(str(info["id"]) == run and info["head_sha"] == head, "SOURCE", f"{lane}: harness commit")
        for f in ["job.sh", "nccontent.py", "shim/mpirun"] + ["patches/" + p for p in sorted(os.listdir(harness + "/patches"))]:
            need(hashlib.sha256(git(repo, "show", f"{head}:rlt004a/{f}", raw=True)).hexdigest() == sha_file(f"{harness}/{f}"), "SOURCE", f"{lane}: harness file {f}")
        need(json.loads(git(repo, "show", f"{head}:rlt004a/matrix.json")) == list(M.values()), "SOURCE", f"{lane}: job matrix")
        for n, j in M.items():
            r = check_job(f"{raw}/{lane}/{n}", j, repo, harness, exp); t = strip_time(read(L[n], "JOBSET")); one_digest(t, j["compiler"], n)
            need(re.findall(r"git log -1 --format=%H\n([0-9a-f]{40})", t) == [head, j["ref"]], "BINDING", n + ": checkouts in the runner log")
            for k in ("commit", "tree", "cpu"): need(re.findall(rf"^{k}=(.*)$", t, re.M) == [r[k]], "BINDING", f"{n}: {k}")
            need(re.findall(r"^test_exit=(\d+)$", t, re.M) == [str(r["exit"])] and verdict(t) == r["verdict"], "BINDING", n + ": result")
            r["vendor"] = vendor(r["cpu"]); r["job"] = j; jobs[n] = r
    need(set(os.listdir(raw + "/S")) == set(STOCK), "JOBSET", "stock runs")
    for run, (cfg, comp, role, commit) in STOCK.items():
        L = logs_by_job(f"{raw}/S/{run}", "Test "); nm = {c: c.replace("bgc_real_BEC", "bgc_real (BEC)").replace("bgc_real_MARBL", "bgc_real (MARBL)") for c in CASES}
        need(set(L) == set(nm.values()), "JOBSET", f"stock {run}: logs"); info = json.load(open(f"{raw}/S/{run}/run.json")); rec = json.load(open(f"{raw}/S/{run}/jobs.json"))["jobs"]
        concl = {r["name"]: r["conclusion"] for r in rec}; need(len(rec) == 8 and set(concl) == {"Test " + x for x in nm.values()}, "JOBSET", f"stock {run}: records")
        need(info["head_sha"] == (C0T if cfg == "C0" and run != "53048519644" else COMMITS[cfg]) and ("ifx" if comp == "intel" else "gfortran") in info["name"], "SOURCE", f"stock {run}: head")
        tree = git(repo, "rev-parse", commit + "^{tree}")
        if tree != matrix["configurations"][cfg]["tree"]: need(cfg == "C0" and git(repo, "diff", "--name-only", BASE, commit) == "research/RLT-UCLA-004A/C0-TRIGGER.md", "SOURCE", f"stock {run}: tree")
        for c in CASES:
            t = strip_time(read(L[nm[c]], "JOBSET")); who = f"stock {run} {c}"; one_digest(t, comp, who)
            need(re.findall(r"git log -1 --format=%H\n([0-9a-f]{40})", t) == [commit], "SOURCE", who + ": checkout")
            v = verdict(t); m = re.search(r"Process completed with exit code (\d+)", t); code = int(m.group(1)) if m else 0
            need((concl["Test " + nm[c]] == "success") == (v == "pass") == (code == 0), "BINDING", who + ": result")
            cpu = re.findall(r"^Model name:\s*(.*?)\s*$", t, re.M); need(len(cpu) == 1, "VENDOR", who + ": CPU record"); i = t.find("./print_output_logs.sh")
            stock[run, c] = dict(config=cfg, compiler=comp, role=role, verdict=v, exit=code, vendor=vendor(cpu[0]), table=table(t[i:]) if i >= 0 and v.startswith("fail_b") else [])
    classes = classify(jobs, stock, matrix); r2 = replicates(jobs)
    return dict(jobs=jobs, stock=stock, classes=classes, r2=r2)

def classify(jobs, stock, matrix):
    """Independent implementation of preregistration section 5, compared with the registration."""
    S = {(s["config"], s["compiler"], c): s for (r, c), s in stock.items() if s["role"] == "cell"}; out = {}
    for c in matrix["cells"]:
        k, comp, case = c["configuration"], c["compiler"], c["case"]; I = jobs[f"CELL-{k}-{comp}-{case}"]; s = S[k, comp, case]; b = S["C0", comp, case]
        reps = [x for (r, e), x in stock.items() if x["role"] == "replicate" and (x["config"], x["compiler"], e) == (k, comp, case)]
        agree = all((x["verdict"], x["exit"]) == (s["verdict"], s["exit"]) for x in [I] + reps); ok = agree and s["verdict"] in ("pass", "fail_compile", "fail_benchmark")
        for x in [s] + reps:
            if x["table"]: z = rel(x["table"], I["table"]); ok = ok and z is not None and z <= BOUND
        near = lambda a, b: (lambda z: z is not None and z <= BOUND)(rel(a["table"], b["table"])); got = "UNRESOLVED"
        if not ok: pass
        elif s["verdict"] == "pass": got = None
        elif b["verdict"] == "pass": got = "INTRODUCED"
        elif s["verdict"] == "fail_compile": got = "INTRODUCED" if b["verdict"] != "fail_compile" else "INHERITED" if s["exit"] == b["exit"] else "EXPECTED_PROPAGATION" if k in ("C2", "C3") else "UNRESOLVED"
        elif b["verdict"] == s["verdict"]: got = "INHERITED" if near(I, jobs[f"CELL-C0-{comp}-{case}"]) else "UNRESOLVED"
        elif comp == "gnu" and S["C0", "intel", case]["verdict"] == s["verdict"] and near(jobs[f"CELL-C0-intel-{case}"], I): got = "INHERITED_UNMASKED"
        out[c["id"]] = got
    bad = [i for i, g in out.items() if g in ("INTRODUCED", "UNRESOLVED")]; need(not bad, "CLASS", f"{len(bad)} cell(s) INTRODUCED or UNRESOLVED: {bad[:3]}")
    for c in matrix["cells"]: need(out[c["id"]] == c["predicted"]["class"], "CLASS", f"{c['id']}: {out[c['id']]}, registered {c['predicted']['class']}")
    need(len(out) == 64, "CLASS", "cell count"); return out

def replicates(jobs):
    out = {}
    for c in REAL:
        names = sorted(n for n, r in jobs.items() if r["job"]["group"] == "R2" and r["job"]["case"] == c)
        need(names == [f"R2-PREKPP-intel-{c}-r{k}" for k in range(1, 7)], "R2COUNT", f"{c}: {len(names)} replicates")
        seen = collections.Counter((jobs[n]["vendor"], jobs[n]["verdict"]) for n in names); need({v for v, _ in seen} == {"AMD", "Intel"}, "COVERAGE", f"{c}: only {sorted({v for v, _ in seen})}")
        out[c] = {f"{v}:{r}": k for (v, r), k in sorted(seen.items())}
    return out

def expected_result(folder, job, vend):
    e = json.load(open(folder + "/job-results.json"))[job]
    if "any" in e: return tuple(e["any"])
    need(vend in e["by_vendor"], "VENDOR", f"{job}: result is vendor-dependent and vendor is {vend!r}"); return tuple(e["by_vendor"][vend])

def check_results(jobs, folder):
    need(set(json.load(open(folder + "/job-results.json"))) == set(jobs), "RESULT", "expected-result list")
    for n, r in jobs.items():
        w = expected_result(folder, n, r["vendor"]); need((r["verdict"], r["exit"]) == w, "RESULT", f"{n}: {r['verdict']}/{r['exit']}, expected {w[0]}/{w[1]}")
    for c in REAL: need(jobs[f"D5-C1-gnu-{c}"]["table"] == jobs[f"CELL-C1-gnu-{c}"]["table"], "RESULT", f"D5 {c}: diagnostics differ from C1")
    for g in ("D3a", "D3b"):
        for c in ("Rivers_ana", "Pipes_ana"): need(jobs[f"{g}-C1-gnu-{c}"]["table"] == jobs[f"CELL-C1-gnu-{c}"]["table"], "RESULT", f"{g} {c}: diagnostics differ from C1")

def association(jobs, stock):
    """Describe how tables group by CPU vendor. An observed association; it identifies no mechanism."""
    out = {}
    def add(key, vend, t): out.setdefault(key, collections.defaultdict(list))[vend].append(t)
    for r in jobs.values():
        j = r["job"]
        if r["table"] and not j["patches"]: add((j["compiler"], "pre-KPP" if j["config"] == "PREKPP" else "baseline source", j["case"]), r["vendor"], r["table"])
    for (_, c), s in stock.items():
        if s["table"]: add((s["compiler"], "baseline source", c), s["vendor"], s["table"])
    rows = []
    for (comp, src, c), v in sorted(out.items()):
        d = {k: len({json.dumps(t) for t in ts}) for k, ts in v.items()}
        cross = max((rel(a, b) for a in v.get("AMD", []) for b in v.get("Intel", [])), default=None)
        rows.append(dict(compiler=comp, source=src, case=c, runs={k: len(t) for k, t in sorted(v.items())}, distinct_tables_within_vendor=dict(sorted(d.items())), largest_difference_between_vendors=cross))
    return rows
