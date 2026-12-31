#!/usr/bin/env python3
"""Derive RLT-UCLA-004A results from raw evidence. Standard library only.

usage: adjudicate.py RAW_DIR TEST_MATRIX_JSON REPO_DIR > results.json
"""
import collections, glob, hashlib, json, os, re, subprocess, sys

RAW, MATRIX, REPO = sys.argv[1:4]
BASE = "053513016e14d7dbae03ec73477c4e728fa778f7"
BOUND = 1e-10
REAL = ["Rivers_real", "Pipes_real", "Flux_frc", "bgc_real_BEC", "bgc_real_MARBL"]
GNU_PUSH = {"C0": "53048519644", "C1": "53048519179", "C2": "53048519898", "C3": "53048519467"}
INTEL_PR = {"C0": "53048522386", "C1": "53048526183", "C2": "53048526441", "C3": "53048528495"}
GNU_PR = {"C0": "53048522295", "C1": "53048526124", "C2": "53048526401", "C3": "53048528546"}
ALL_S = sorted(os.listdir(f"{RAW}/S"))
UNAVAILABLE = "UNAVAILABLE"

def text(p, need=True):
    if not os.path.exists(p):
        if need: raise SystemExit("missing evidence: " + p)
        return ""
    return open(p, encoding="utf-8-sig", errors="replace").read()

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

def bench(case, comp):
    ex = "bgc_real" if case.startswith("bgc") else case
    s = "github_gnu" if comp == "gnu" else "github_ifx"
    r = subprocess.run(["git", "-C", REPO, "show", f"{BASE}:Examples/{ex}/code_check/benchmark.result_{s}"], stdout=subprocess.PIPE, check=True)
    return table(r.stdout.decode(errors="replace"))

def verdict(o):
    if "cannot stat 'roms'" in o: return "fail_compile"
    if "ERROR: Model execution failed" in o: return "fail_run"
    if "CODE CORRECT" in o: return "pass"
    if "does not match benchmark" in o: return "fail_benchmark"
    return "unknown"

def stock(run, case):
    n = case.replace("bgc_real_BEC", "bgc_real (BEC)").replace("bgc_real_MARBL", "bgc_real (MARBL)")
    f = [p for p in glob.glob(f"{RAW}/S/{run}/*.txt") if re.sub(r"^\d+_Test ", "", os.path.basename(p)[:-4]) == n]
    if len(f) != 1: raise SystemExit(f"stock log for {run} {case}: {len(f)}")
    t = "\n".join(re.sub(r"^\S+Z ", "", l) for l in text(f[0]).splitlines())
    concl = [j["conclusion"] for j in json.load(open(f"{RAW}/S/{run}/jobs.json"))["jobs"] if j["name"] == "Test " + n]
    v = verdict(t); m = re.search(r"Process completed with exit code (\d+)", t)
    if (concl == ["success"]) != (v == "pass"): raise SystemExit(f"job result disagrees with log: {run} {case}")
    i = t.find("./print_output_logs.sh")
    cache = "hit" if re.search(r"Cache restored|Cache hit for", t) else "miss" if "Cache not found" in t else UNAVAILABLE
    d = re.search(r"Digest: (sha256:\w{64})", t); c = re.search(r"git log -1 --format=%H\s*\n(\w{40})", t); cpu = re.search(r"Model name:\s*(.*)", t)
    return dict(run_id=int(run), verdict=v, exit=int(m.group(1)) if m else 0, input_cache=cache, image_digest=d.group(1) if d else UNAVAILABLE,
                checked_out_commit=c.group(1) if c else UNAVAILABLE, cpu=cpu.group(1).strip() if cpu else UNAVAILABLE), (table(t[i:]) if i >= 0 and v != "pass" else [])

JOBLOG = {}
for r in ("53052082459", "53054140905"):
    for p in glob.glob(f"{RAW}/joblogs/{r}/*.txt"):
        m = re.search(r"Digest: (sha256:\w{64})", text(p)); JOBLOG[re.sub(r"^\d+_", "", os.path.basename(p)[:-4])] = m.group(1) if m else UNAVAILABLE

def inst(name, lane="I"):
    p = f"{RAW}/{lane}/{name}"; s = dict(l.split("=", 1) for l in text(p + "/source.txt").split("\n") if "=" in l)
    o = text(p + "/test.out"); log = text(p + "/logs/test_old.log", False); t = table(log)
    f = p + "/logs/test_old.log"; h = hashlib.sha256(open(f, "rb").read()).hexdigest() if os.path.exists(f) else UNAVAILABLE + ": model never ran"
    return dict(name=name, verdict=verdict(o), exit=int(re.search(r"test_exit=(\d+)", text(p + "/test.txt")).group(1)), commit=s["commit"], tree=s["tree"], cpu=s["cpu"],
                compiler=text(p + "/toolchain.txt").split("\n")[0], image_digest=JOBLOG.get(name, UNAVAILABLE),
                partit_errors=int(re.search(r"partit_errors=(\d+)", text(p + "/input.txt")).group(1)), steps=len(t), model_log_sha256=h), t

M = json.load(open(MATRIX)); cells = []; tab = {}
for c in M["cells"]:
    k, comp, case = c["configuration"], c["compiler"], c["case"]
    s, st = stock((GNU_PUSH if comp == "gnu" else INTEL_PR)[k], case); i, it = inst(f"CELL-{k}-{comp}-{case}"); tab[k, comp, case] = it
    reps = [stock(GNU_PR[k], case)[0]] if comp == "gnu" else []
    agree = s["verdict"] == i["verdict"] and s["exit"] == i["exit"] and all(r["verdict"] == s["verdict"] and r["exit"] == s["exit"] for r in reps)
    if i["tree"] != M["configurations"][k]["tree"]: raise SystemExit("tree mismatch " + c["id"])
    d = rel(st, it) if st else None
    cells.append(dict(id=c["id"], stock=s, instrumented=i, stock_replicate=reps[0] if reps else None, lanes_agree=agree,
                      lane_table_difference=d if d is not None else (UNAVAILABLE + ": stock logs omit the table for passing and uncompiled cases"),
                      difference_from_benchmark=rel(it, bench(case, comp)) if it else UNAVAILABLE + ": model never ran",
                      prediction_met=(s["verdict"] == "pass") == (c["predicted"]["result"] == "pass") and s["exit"] == c["predicted"]["exit_code"]))
V = {x["id"]: x for x in cells}
for x in cells:
    k, comp, case = x["id"].split("-", 2); v = x["stock"]["verdict"]; base = V[f"C0-{comp}-{case}"]
    if not x["lanes_agree"]: cl = "UNRESOLVED"
    elif v == "pass": cl = None
    elif v == "fail_compile":
        same = base["stock"]["verdict"] == "fail_compile"
        cl = ("EXPECTED_PROPAGATION" if k in ("C2", "C3") and x["stock"]["exit"] != base["stock"]["exit"] else "INHERITED") if same else "INTRODUCED"
    elif base["stock"]["verdict"] == v:
        r = rel(tab[k, comp, case], tab["C0", comp, case]); cl = "INHERITED" if r is not None and r <= BOUND else "UNRESOLVED"
    elif base["stock"]["verdict"] == "fail_compile":
        r = rel(tab["C0", "intel", case], tab[k, comp, case]); x["difference_from_intel_C0"] = r
        cl = "INHERITED_UNMASKED" if V[f"C0-intel-{case}"]["stock"]["verdict"] == v and r is not None and r <= BOUND else "UNRESOLVED"
    else: cl = "INTRODUCED"
    x["classification"] = cl

diag = {}
for n in sorted(os.listdir(f"{RAW}/I")):
    g, k, comp, case = n.split("-", 3)
    if g == "CELL": continue
    r, t = inst(n); r["difference_from_benchmark"] = rel(t, bench(case, comp)) if t else UNAVAILABLE + ": model never ran"
    if k == "C1" and g != "N5" and t: r["identical_to_C1"] = t == tab["C1", "gnu", case]
    sh = text(f"{RAW}/I/{n}/shim.txt", False).strip()
    if sh: r["shim"] = sh
    diag.setdefault(g, []).append(r)
r2 = []
for n in sorted(os.listdir(f"{RAW}/R2")):
    r, t = inst(n, "R2"); case = re.sub(r"-r\d$", "", n.split("-", 3)[3]); r["case"] = case; r["difference_from_benchmark"] = rel(t, bench(case, "intel")); r["cpu_vendor"] = "AMD" if r["cpu"].startswith("AMD") else "Intel"; r2.append(r)

# Input data
src, con, raw = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set); jobs = 0; scal = set(); prob = set()
for lane in ("I", "R2"):
    for n in sorted(os.listdir(f"{RAW}/{lane}")):
        jobs += 1; comp = "intel" if "-intel-" in n else "gnu"
        for l in text(f"{RAW}/{lane}/{n}/input-files.sha256").splitlines():
            h, f = l.split(); (raw[comp, f] if re.search(r"\.\d\.nc$", f) else src[f]).add(h)
        j = json.loads(text(f"{RAW}/{lane}/{n}/input-content.json")); scal.add(j["scalars_checked"]); prob |= {f"{p[0]}: {p[2]}" for p in j["scalar_problems"]}
        for f, v in j["files"].items(): con[f].add(json.dumps(v, sort_keys=True))
inputs = dict(jobs=jobs, source_files={f: sorted(h) for f, h in sorted(src.items())}, source_files_constant=all(len(h) == 1 for h in src.values()),
              files_content_hashed=len(con), content_identical_across_all_jobs_and_compilers=all(len(v) == 1 for v in con.values()),
              split_files_byte_identical_between_compilers=sum(raw["gnu", f] == raw["intel", f] for c, f in raw if c == "gnu"), split_files=sum(c == "gnu" for c, f in raw),
              scalar_comparisons_per_job=sorted(scal), problems=sorted(prob))

ok = lambda g, v: all(r["verdict"] == v for r in diag[g]); by = {r["name"]: r for g in diag.values() for r in g}
amd = [r for r in r2 if r["cpu_vendor"] == "AMD"]; itl = [r for r in r2 if r["cpu_vendor"] == "Intel"]
fails = [x for x in cells if x["classification"]]
H = {
 "H1": all(V[f"C0-gnu-{c['id']}"]["stock"]["verdict"] == "fail_compile" and V[f"C1-gnu-{c['id']}"]["stock"]["verdict"] != "fail_compile" for c in M["cases"]),
 "H2": all(V[f"C0-intel-{c}"]["classification"] == "INHERITED" and V[f"C1-gnu-{c}"]["classification"] == "INHERITED_UNMASKED" for c in REAL),
 "H3": ok("D1", "pass") and ok("D2", "pass") and len(diag["D1"]) == len(diag["D2"]) == 5 and all(r["difference_from_benchmark"] <= BOUND for r in r2) and all(by[f"{g}-C1-gnu-{c}"]["identical_to_C1"] for g in ("D3a", "D3b") for c in ("Rivers_ana", "Pipes_ana")),
 "H4": inputs["problems"] == [f"sample_edata.{i}.nc: part missing" for i in range(6)] and all(r["identical_to_C1"] and r["partit_errors"] == 0 for r in diag["D5"]) and len(diag["D5"]) == 5,
 "H5": all(s["conclusion"] in ("success", "skipped") for r in ALL_S for j in json.load(open(f"{RAW}/S/{r}/jobs.json"))["jobs"] for s in j["steps"] if s["name"].startswith("Print logs"))
       and any("print_output_logs.sh: line 31" in text(p) for p in glob.glob(f"{RAW}/S/{GNU_PUSH['C0']}/*.txt")),
 "H6": not any(x["classification"] == "INTRODUCED" for x in cells) and all((V[f"{a}-{k}-{c['id']}"]["stock"]["verdict"] == "pass") == (V[f"{b}-{k}-{c['id']}"]["stock"]["verdict"] == "pass") for a, b in (("C0", "C2"), ("C1", "C3")) for k in ("gnu", "intel") for c in M["cases"]),
 "H7": bool(itl) and all(r["verdict"] == "pass" for r in amd) and any(r["verdict"] != "pass" for r in itl) and all(r["difference_from_benchmark"] < BOUND for r in itl)}
exp = {"N1-C0-intel-Filament": ("fail_compile", 1), "N1-C2-intel-Filament": ("fail_compile", 2), "N1-C1-gnu-Filament": ("fail_compile", 1), "N1-C3-gnu-Filament": ("fail_compile", 2),
       "N2-C0-intel-Filament": ("pass", 0), "N2-C2-intel-Filament": ("fail_run", 3), "N2-C1-gnu-Filament": ("pass", 0), "N2-C3-gnu-Filament": ("fail_run", 3),
       "N3-C2-intel-bgc_real_BEC": ("fail_compile", 1), "N3-C3-gnu-bgc_real_BEC": ("fail_compile", 1), "N4-C2-intel-bgc_real_BEC": ("fail_benchmark", 1), "N4-C3-gnu-bgc_real_BEC": ("fail_benchmark", 1),
       "N4b-C3-gnu-bgc_real_BEC": ("pass", 0), "N5-C1-gnu-Filament": ("fail_benchmark", 1)}
controls = {n: (by[n]["verdict"], by[n]["exit"]) == e for n, e in exp.items()}
out = dict(study="RLT-UCLA-004A", cells_total=len(cells), predictions_met=sum(x["prediction_met"] for x in cells), lanes_agree=sum(x["lanes_agree"] for x in cells),
           classification_counts=dict(sorted(collections.Counter(f"{x['id'].split('-')[1]}:{x['classification'] or 'PASS'}" for x in cells).items())),
           hypotheses_supported=H, controls_as_expected=controls, inputs=inputs,
           max_table_difference_between_failing_replicates=max(x["lane_table_difference"] for x in fails if isinstance(x["lane_table_difference"], float)),
           cells=cells, diagnostics=diag, r2_replicates=r2)
json.dump(out, sys.stdout, indent=1, sort_keys=True); print()
